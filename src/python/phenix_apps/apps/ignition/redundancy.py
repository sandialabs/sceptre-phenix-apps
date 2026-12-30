"""Windows redundancy metadata and the per-start guest configuration."""

import copy
from ipaddress import IPv4Address, IPv6Address, ip_address
from typing import Annotated, Any, Final, Literal
from uuid import UUID, uuid4

from box import Box
from pydantic import BaseModel, ConfigDict, Field, model_validator

from phenix_apps.common.metadata import Hostname, Interface, MetadataBlock

# Ignition's default HTTP port
WEB_PORT: Final[int] = 8088


class RedundancyPair(MetadataBlock):
    master: Hostname
    backup: Hostname
    master_interface: Interface | None = None
    backup_interface: Interface | None = None
    port: Annotated[int, Field(ge=1, le=65535)] = 8060
    timeout: Annotated[int, Field(ge=1)] = 900
    poll_interval: Annotated[int, Field(ge=1)] = 2
    request_timeout: Annotated[int, Field(ge=1)] = 5
    web_port: Annotated[int, Field(ge=1, le=65535)] = WEB_PORT


class IgnitionMetadata(MetadataBlock):
    redundancy: list[RedundancyPair] = Field(default_factory=list)

    @model_validator(mode="after")
    def unique_members(self) -> "IgnitionMetadata":
        seen: set[str] = set()
        for pair in self.redundancy:
            for host in (pair.master, pair.backup):
                if host.casefold() in seen:
                    raise ValueError(
                        f"redundancy gateway '{host}' appears in more than one role"
                    )
                seen.add(host.casefold())
        return self


class ManagedGateway(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    hostname: Hostname
    role: Literal["Master", "Backup"]
    peer: Hostname
    local_ip: str
    peer_ip: str
    port: Annotated[int, Field(ge=1, le=65535)] = 8060
    timeout: Annotated[int, Field(ge=1)] = 900
    poll_interval: Annotated[int, Field(ge=1)] = 2
    request_timeout: Annotated[int, Field(ge=1)] = 5
    web_port: Annotated[int, Field(ge=1, le=65535)] = WEB_PORT
    run_id: UUID = Field(default_factory=uuid4)
    # Gateway Network identities; images are cloned, so the guest's own may repeat
    uuid: UUID | None = None
    peer_uuid: UUID | None = None


def validate_gateway(node: Box) -> None:
    hostname = node.general.hostname
    if (
        node.get("external")
        or (node.get("hardware") or {}).get("os_type", "").lower() != "windows"
        or (node.get("general") or {}).get("snapshot") is False
        or "disable-injects" in (node.get("labels") or {})
    ):
        raise ValueError(
            f"ignition redundancy gateway '{hostname}' requires injectable Windows"
        )


def _c2_hosts(node: Box) -> list[str]:
    waits = (node.get("delay") or {}).get("c2") or []
    return [wait["hostname"] for wait in waits if wait.get("hostname")]


def boot_settings(node: Box) -> dict[str, Any]:
    """How phenix will start the VM; {} when it starts with the experiment.

    phenix saves unset fields as empty ones, and when several delays are set it
    uses user, then c2, then timer.
    """
    settings: dict[str, Any] = {}
    if node.general.get("do_not_boot"):
        settings["do_not_boot"] = True
    delay = node.get("delay") or {}
    if delay.get("user"):
        settings["user"] = True
    elif hosts := _c2_hosts(node):
        settings["c2"] = sorted(hosts)
    elif delay.get("timer"):
        settings["timer"] = delay["timer"]
    return settings


def _waits_on(nodes: dict[str, Box], name: str, target: str) -> bool:
    seen: set[str] = set()
    pending = [name]
    while pending:
        current = pending.pop()
        if current == target:
            return True
        if current not in seen and current in nodes:
            seen.add(current)
            pending += _c2_hosts(nodes[current])
    return False


def set_boot(node: Box, delay: Any, do_not_boot: bool | None) -> None:
    for fields, key, value in (
        (node, "delay", delay),
        (node.general, "do_not_boot", do_not_boot),
    ):
        fields.pop(key, None)
        if value is not None:
            fields[key] = value


def mirror_boot(nodes: dict[str, Box], master: str, backup: str) -> None:
    """Start the backup the way its master starts."""
    source, target = nodes[master], nodes[backup]
    # cleared first: what the backup waited on before no longer matters
    set_boot(target, None, None)
    delay = copy.deepcopy(source.get("delay"))
    if delay and delay.get("c2"):
        # phenix waits forever for VMs that wait on each other
        delay["c2"] = [
            wait
            for wait in delay["c2"]
            if not _waits_on(nodes, wait.get("hostname"), backup)
        ]
    set_boot(target, delay, source.general.get("do_not_boot"))


def gateway_address(node: Box, interface: str | None) -> str:
    validate_gateway(node)
    hostname = node.general.hostname
    interfaces = (node.get("network") or {}).get("interfaces") or []
    candidates = [
        iface
        for iface in interfaces
        if iface.get("type", "ethernet") == "ethernet"
        and (iface.get("name") == interface if interface else iface.get("address"))
    ]
    if len(candidates) != 1 or not candidates[0].get("address"):
        raise ValueError(
            f"ignition redundancy gateway '{hostname}' requires one addressed "
            f"Ethernet interface; select its interface explicitly"
        )
    address: IPv4Address | IPv6Address = ip_address(candidates[0]["address"])
    if address.is_loopback or address.is_unspecified or address.is_multicast:
        raise ValueError(f"ignition redundancy gateway '{hostname}' has unusable IP")
    return str(address)


def resolve_pairs(
    config: IgnitionMetadata, gateways: dict[str, Box]
) -> dict[str, ManagedGateway]:
    desired: dict[str, ManagedGateway] = {}
    for pair in config.redundancy:
        addresses = []
        for name, interface in (
            (pair.master, pair.master_interface),
            (pair.backup, pair.backup_interface),
        ):
            host = gateways.get(name)
            if host is None or not host.get("topology"):
                raise ValueError(
                    f"ignition redundancy gateway '{name}' must be a gateway "
                    "host present in the topology"
                )
            addresses.append(gateway_address(host.topology, interface))
        if addresses[0] == addresses[1]:
            raise ValueError("ignition redundancy peers must have different IPs")
        if ip_address(addresses[0]).version != ip_address(addresses[1]).version:
            raise ValueError("ignition redundancy peers must use the same IP version")
        members: tuple[tuple[str, str, Literal["Master", "Backup"]], ...] = (
            (pair.master, pair.backup, "Master"),
            (pair.backup, pair.master, "Backup"),
        )
        uuids = (uuid4(), uuid4())
        for index, (name, peer, role) in enumerate(members):
            desired[name] = ManagedGateway(
                hostname=name,
                peer=peer,
                role=role,
                local_ip=addresses[index],
                peer_ip=addresses[1 - index],
                port=pair.port,
                timeout=pair.timeout,
                poll_interval=pair.poll_interval,
                request_timeout=pair.request_timeout,
                web_port=pair.web_port,
                uuid=uuids[index],
                peer_uuid=uuids[1 - index],
            )
    return desired
