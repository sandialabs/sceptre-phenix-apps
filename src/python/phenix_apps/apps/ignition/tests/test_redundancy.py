"""Pair validation, per-start state, and offline Windows bootstrap behavior."""

import base64
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from box import Box

from phenix_apps.apps.ignition.app import TEMPLATES_DIR, WINDOWS, Ignition
from phenix_apps.apps.ignition.redundancy import (
    IgnitionMetadata,
    ManagedGateway,
    boot_settings,
    resolve_pairs,
)
from phenix_apps.common.metadata import parse_metadata
from phenix_apps.testing.readme import readme_yaml

pytestmark = pytest.mark.app_class(cls=Ignition, name="ignition")


def gateway(name, ip, **metadata):
    return Box(
        {
            "hostname": name,
            "metadata": {"type": "gateway", **metadata},
            "topology": {
                "general": {"hostname": name, "snapshot": True},
                "hardware": {"os_type": "windows"},
                "network": {
                    "interfaces": [{"name": "eth0", "type": "ethernet", "address": ip}]
                },
            },
        }
    )


def metadata(**overrides):
    return {
        "redundancy": [{"master": "OT-scada", "backup": "OT-scada-backup", **overrides}]
    }


def configure_app(app, **backup_config):
    app.dryrun = False
    app.app_dir = Path(app.app_dir)
    hosts = [
        gateway("OT-scada", "192.0.2.1"),
        gateway("OT-scada-backup", "192.0.2.2", **backup_config),
    ]
    app.metadata = Box(metadata())
    app.extract_nodes_type.side_effect = lambda role: hosts if role == "gateway" else []
    app.extract_node.side_effect = lambda name: next(
        (host.topology for host in hosts if host.hostname == name), None
    )
    return hosts


@pytest.mark.parametrize(
    "override",
    [
        {"backup": "OT-scada"},
        {"port": "8060"},
        {"port": True},
        {"port": 0},
        {"timeout": 0},
        {"timeout": "300"},
        {"poll_interval": 0},
        {"web_port": 65536},
        {"master": "../unsafe"},
        {"master_interface": "eth0;whoami"},
    ],
)
def test_invalid_pair_metadata_is_rejected(override):
    with pytest.raises(ValueError, match="invalid metadata"):
        parse_metadata(IgnitionMetadata, metadata(**override), "ignition", "app")


def test_overlapping_pairs_are_rejected_case_insensitively():
    value = metadata()
    value["redundancy"].append({"master": "ot-SCADA", "backup": "other-gateway"})
    with pytest.raises(ValueError, match="more than one role"):
        parse_metadata(IgnitionMetadata, value, "ignition", "app")


def test_multiple_independent_pairs():
    value = metadata()
    value["redundancy"].append({"master": "master-2", "backup": "backup-2"})
    hosts = {
        name: gateway(name, f"192.0.2.{index}")
        for index, name in enumerate(
            ("OT-scada", "OT-scada-backup", "master-2", "backup-2"), 1
        )
    }
    desired = resolve_pairs(
        parse_metadata(IgnitionMetadata, value, "ignition", "app"), hosts
    )
    assert {name: item.peer for name, item in desired.items()} == {
        "OT-scada": "OT-scada-backup",
        "OT-scada-backup": "OT-scada",
        "master-2": "backup-2",
        "backup-2": "master-2",
    }


def test_readme_redundancy_example_is_valid():
    examples = readme_yaml(TEMPLATES_DIR.parent / "README.md", "Redundancy")
    app = next(
        value[0]
        for value in examples
        if isinstance(value, list) and "redundancy" in value[0].get("metadata", {})
    )
    config = parse_metadata(IgnitionMetadata, app["metadata"], "ignition", "app")
    hosts = {
        entry["hostname"]: gateway(entry["hostname"], f"192.0.2.{index}")
        for index, entry in enumerate(app["hosts"], 1)
    }
    assert set(resolve_pairs(config, hosts)) == {"OT-scada", "OT-scada-backup"}


@pytest.mark.parametrize("missing", ["host", "topology", "windows", "snapshot"])
def test_pair_requires_present_injectable_windows_hosts(mock_app, missing):
    hosts = configure_app(mock_app)
    if missing == "host":
        hosts.pop()
    elif missing == "topology":
        hosts[1].topology = None
    elif missing == "windows":
        hosts[1].topology.hardware.os_type = "linux"
    else:
        hosts[1].topology.general.snapshot = False
    with pytest.raises(ValueError, match="gateway"):
        mock_app._prepare_redundancy(hosts)
    mock_app.add_inject.assert_not_called()


def test_multinic_requires_selector_and_uses_selected_address(mock_app):
    hosts = configure_app(mock_app)
    hosts[1].topology.network.interfaces.append(
        Box({"name": "eth1", "address": "198.51.100.2"})
    )
    with pytest.raises(ValueError, match="select its interface"):
        mock_app._prepare_redundancy(hosts)
    mock_app.metadata = Box(metadata(backup_interface="eth1"))
    desired = mock_app._prepare_redundancy(hosts)
    assert desired["OT-scada"].peer_ip == "198.51.100.2"
    assert desired["OT-scada-backup"].local_ip == "198.51.100.2"


@pytest.mark.parametrize("ip", ["192.0.2.1", "127.0.0.1", "0.0.0.0", "224.0.0.1"])
def test_unusable_or_identical_peer_addresses(mock_app, ip):
    hosts = configure_app(mock_app)
    hosts[1].topology.network.interfaces[0].address = ip
    with pytest.raises(ValueError, match="IP"):
        mock_app._prepare_redundancy(hosts)


def test_peer_addresses_must_use_the_same_ip_version(mock_app):
    hosts = configure_app(mock_app)
    hosts[1].topology.network.interfaces[0].address = "2001:db8::2"
    with pytest.raises(ValueError, match="same IP version"):
        mock_app._prepare_redundancy(hosts)


@pytest.mark.parametrize(
    "config",
    [
        {"connected_rtus": ["rtu-1"]},
        {"gwbk": "/restore.gwbk"},
        {"api": True},
        {"historian": {"ip": "192.0.2.3", "user": "ignition", "database": "db"}},
        {"connected_rtus": ["rtu-1"], "perspective": True},
    ],
)
def test_backup_cannot_be_independently_configured(mock_app, config):
    hosts = configure_app(mock_app, **config)
    with pytest.raises(ValueError, match="native redundancy synchronize"):
        mock_app._prepare_redundancy(hosts)


def injected_setup(app, name):
    """What the setup script delivered to a gateway was told to configure"""
    script = Path(app.app_dir, name, "99-ignition-redundancy.ps1").read_text()
    payload = re.search(r"FromBase64String\('([^']+)'\)", script).group(1)
    return ManagedGateway.model_validate_json(base64.b64decode(payload))


def test_pair_only_gateways_get_bootstrap_and_no_device_trees(mock_app):
    configure_app(mock_app)
    mock_app.pre_start()
    for name, role in (("OT-scada", "Master"), ("OT-scada-backup", "Backup")):
        assert not Path(mock_app.app_dir, name, "devices").exists()
        assert injected_setup(mock_app, name).role == role
    assert {
        call.kwargs["inject"]["dst"] for call in mock_app.add_inject.call_args_list
    } == {
        "/phenix/startup/98-ignition.ps1",
        "/phenix/startup/99-ignition-redundancy.ps1",
        "/phenix/ignition-redundancy.ps1",
        "/phenix/ignition-redundancy-tags.txt",
    }


def seed_master(app, mocker, hosts):
    hosts[0].metadata.update(connected_rtus=["rtu-1"], perspective={"project": "nera"})
    mocker.patch.object(
        app,
        "_resolve_devices",
        return_value=[
            {
                "name": "rtu-1",
                "points": [
                    {"name": f"point-{i}", "type": "analog-read", "address": i}
                    for i in range(3)
                ],
            }
        ],
    )
    mocker.patch.object(app, "_write_device_tree", return_value=[])
    mocker.patch(
        "phenix_apps.apps.ignition.app.device_tag_folder",
        return_value={
            "name": "rtu-1",
            "tagType": "Folder",
            "tags": [
                {
                    "name": "outstation",
                    "tagType": "Folder",
                    "tags": [
                        {"name": f"p{i}", "opcItemPath": f"ns=1;s=[rtu-1]p{i}"}
                        for i in range(3)
                    ],
                }
            ],
        },
    )


@pytest.mark.parametrize("backup_first", [False, True])
def test_only_master_is_seeded_and_both_expect_its_tags(mock_app, mocker, backup_first):
    hosts = configure_app(mock_app)
    seed_master(mock_app, mocker, hosts)
    if backup_first:
        hosts.reverse()

    mock_app.pre_start()

    seeded = {
        call.kwargs["hostname"]
        for call in mock_app.add_inject.call_args_list
        if call.kwargs["inject"]["dst"].startswith(WINDOWS.tag_dir + "/")
    }
    assert seeded == {"OT-scada"}
    for host in ("OT-scada", "OT-scada-backup"):
        expected = mock_app.app_dir / host / "ignition-redundancy-tags.txt"
        assert expected.read_text().splitlines() == [
            f"ns=1;s=[rtu-1]p{i}" for i in range(3)
        ]


def attach_topology(app, hosts):
    """Let the app edit injections on the hosts' topology nodes, as phenix saves them"""
    app.experiment.spec.topology.nodes = [host.topology for host in hosts]
    nodes = {n.general.hostname: n for n in app.experiment.spec.topology.nodes}

    def add(hostname, inject):
        nodes[hostname].setdefault("injections", []).append(inject)

    app.add_inject.side_effect = add
    return nodes


def test_successive_starts_leave_no_injections_from_earlier_roles(
    mock_app, mocker, tmp_path
):
    hosts = configure_app(mock_app)
    seed_master(mock_app, mocker, hosts)
    nodes = attach_topology(mock_app, hosts)
    user = {"src": "/user/start.ps1", "dst": "/phenix/startup/user.ps1"}
    nodes["OT-scada"].injections = [user]

    def destinations(name):
        return [inject["dst"] for inject in nodes[name].injections]

    mock_app.pre_start()
    first = destinations("OT-scada")
    assert "/phenix/startup/user.ps1" in first
    assert f"{WINDOWS.tag_dir}/tags.json" in first
    mock_app.pre_start()
    assert destinations("OT-scada") == first

    mock_app.metadata = Box(metadata(master="OT-scada-backup", backup="OT-scada"))
    hosts[0].metadata = Box({"type": "gateway"})
    mock_app.pre_start()
    assert not any(d.startswith(WINDOWS.tag_dir) for d in destinations("OT-scada"))

    mock_app.metadata = Box({})
    mock_app.pre_start()
    assert not any("redundancy" in d for name in nodes for d in destinations(name))
    assert "/phenix/startup/user.ps1" in destinations("OT-scada")


@pytest.mark.parametrize("paired", [False, True])
def test_only_restores_the_app_injected_are_removed(mock_app, tmp_path, paired):
    hosts = configure_app(mock_app)
    if not paired:
        mock_app.metadata = Box({})
        hosts[0].metadata.api = True
    nodes = attach_topology(mock_app, hosts)

    def restores():
        injects = nodes["OT-scada"].get("injections", [])
        return [i["src"] for i in injects if i["dst"] == "/restore.gwbk"]

    settings = hosts[0].metadata
    gwbk = tmp_path / "master.gwbk"
    gwbk.write_bytes(b"fixture")
    hosts[0].metadata = Box({"type": "gateway", "gwbk": str(gwbk)})
    mock_app.pre_start()
    assert restores() == [str(gwbk)]
    hosts[0].metadata = settings
    mock_app.pre_start()
    assert restores() == []

    nodes["OT-scada"].injections.append(
        {"src": "/user/own.gwbk", "dst": "/restore.gwbk"}
    )
    mock_app.pre_start()
    assert restores() == ["/user/own.gwbk"]


def start_with(app, nodes, **settings):
    """Pre-start with the master's boot settings, saved as phenix saves them"""
    empty = {"timer": "", "user": False, "c2": None}
    delay = settings.get("delay")
    nodes["OT-scada"]["delay"] = Box({**empty, **delay}) if delay else None
    nodes["OT-scada"].general["do_not_boot"] = settings.get("do_not_boot")
    app.pre_start()
    return boot_settings(nodes["OT-scada-backup"])


def test_backup_starts_the_way_its_master_does(mock_app, capfd):
    nodes = attach_topology(mock_app, configure_app(mock_app))
    backup = nodes["OT-scada-backup"]
    backup["delay"] = {"timer": "2m"}

    assert start_with(mock_app, nodes) == {"timer": "2m"}
    assert "starts later than its master" in capfd.readouterr().err
    assert start_with(mock_app, nodes, delay={"timer": "5m"}) == {"timer": "5m"}
    assert start_with(mock_app, nodes, delay={"user": True}) == {"user": True}
    assert start_with(mock_app, nodes, do_not_boot=True) == {"do_not_boot": True}
    c2 = {"c2": [{"hostname": "IT-dc", "useUUID": True}]}
    assert start_with(mock_app, nodes, delay=c2) == {"c2": ["IT-dc"]}
    assert backup.delay.c2[0].useUUID is True

    # the backup's own setting returns with the master's or the pair gone
    assert start_with(mock_app, nodes) == {"timer": "2m"}
    start_with(mock_app, nodes, do_not_boot=True)
    mock_app.metadata = Box({})
    assert start_with(mock_app, nodes, do_not_boot=True) == {"timer": "2m"}


def test_mirrored_c2_delay_never_waits_on_the_backup_itself(mock_app):
    hosts = configure_app(mock_app)
    relay = gateway("relay", "192.0.2.3")
    relay.topology["delay"] = {"c2": [{"hostname": "OT-scada-backup"}]}
    nodes = attach_topology(mock_app, [*hosts, relay])
    waits = ("OT-scada-backup", "relay", "IT-dc")
    delay = {"c2": [{"hostname": name} for name in waits]}
    assert start_with(mock_app, nodes, delay=delay) == {"c2": ["IT-dc"]}


def test_every_start_assigns_new_distinct_identities(mock_app):
    hosts = configure_app(mock_app)
    seen = set()
    for _ in range(3):
        mock_app.pre_start()
        master = injected_setup(mock_app, "OT-scada")
        backup = injected_setup(mock_app, "OT-scada-backup")
        assert (master.peer_uuid, backup.peer_uuid) == (backup.uuid, master.uuid)
        seen |= {master.uuid, backup.uuid}
    assert len(seen) == 6

    # a restored master keeps the identity its other peers know
    gwbk = mock_app.app_dir / "master.gwbk"
    gwbk.write_bytes(b"fixture")
    hosts[0].metadata.gwbk = str(gwbk)
    desired = mock_app._prepare_redundancy(hosts)
    assert desired["OT-scada"].uuid is None
    assert desired["OT-scada"].peer_uuid == desired["OT-scada-backup"].uuid


@pytest.mark.parametrize("backup_first", [False, True])
@pytest.mark.parametrize("open_client", [False, True])
def test_backup_mirrors_master_perspective_launcher(
    mock_app, mocker, backup_first, open_client
):
    hosts = configure_app(mock_app)
    hosts[0].metadata.update(
        connected_rtus=["rtu-1"],
        perspective={"project": "nera", "open_client": open_client},
    )
    if backup_first:
        hosts.reverse()
    mocker.patch.object(
        mock_app, "_resolve_devices", return_value=[{"name": "rtu-1", "points": []}]
    )
    mocker.patch.object(mock_app, "_write_device_tree", return_value=[])

    mock_app.pre_start()

    launchers = [
        call.kwargs
        for call in mock_app.add_inject.call_args_list
        if call.kwargs["inject"]["dst"]
        == "/phenix/user-startup/99-ignition-perspective.ps1"
    ]
    if not open_client:
        assert launchers == []
        return
    assert len(launchers) == 2
    by_host = {call["hostname"]: call["inject"] for call in launchers}
    assert by_host["OT-scada-backup"] == by_host["OT-scada"]
    script = Path(by_host["OT-scada-backup"]["src"]).read_bytes()
    assert b"\r\n" in script
    assert b"'http://localhost:8088/data/perspective/client/nera'" in script
    assert b"Start-Process 'firefox.exe'" in script
    assert b"while ($status -ne '200')" in script


def test_perspective_launchers_use_the_configured_web_port(mock_app, mocker):
    hosts = configure_app(mock_app)
    seed_master(mock_app, mocker, hosts)
    mock_app.metadata = Box(metadata(web_port=9090))
    client = Box(
        {
            "hostname": "hmi",
            "metadata": {"type": "perspective"},
            "topology": {"hardware": {"os_type": "windows"}},
        }
    )
    mock_app.extract_nodes_type.side_effect = lambda role: (
        hosts if role == "gateway" else [client]
    )
    mock_app.extract_node_ip.side_effect = None
    mock_app.extract_node_ip.return_value = "192.0.2.1"

    mock_app.pre_start()

    scripts = {
        call.kwargs["hostname"]: Path(call.kwargs["inject"]["src"]).read_text()
        for call in mock_app.add_inject.call_args_list
        if call.kwargs["inject"]["dst"].endswith("99-ignition-perspective.ps1")
    }
    path = ":9090/data/perspective/client/nera'"
    assert f"'http://localhost{path}" in scripts["OT-scada"]
    assert f"'http://localhost{path}" in scripts["OT-scada-backup"]
    assert f"'http://192.0.2.1{path}" in scripts["hmi"]


@pytest.mark.parametrize("restore", [False, True])
def test_backup_does_not_receive_stale_master_tags(mock_app, restore):
    hosts = configure_app(mock_app)
    stale = Path(mock_app.app_dir, "OT-scada", "tags")
    stale.mkdir(parents=True)
    (stale / "tags.json").write_text("[]")
    Path(stale.parent, "99-ignition-perspective.ps1").write_text("stale launcher")
    if restore:
        gwbk = Path(mock_app.app_dir, "master.gwbk")
        gwbk.write_bytes(b"fixture")
        hosts[0].metadata.gwbk = str(gwbk)

    mock_app.pre_start()

    assert not any(
        call.kwargs["hostname"] == "OT-scada-backup"
        and (
            call.kwargs["inject"]["dst"].startswith(WINDOWS.tag_dir + "/")
            or call.kwargs["inject"]["dst"]
            == "/phenix/user-startup/99-ignition-perspective.ps1"
        )
        for call in mock_app.add_inject.call_args_list
    )


def test_backup_launchers_are_scoped_to_each_pair(mock_app, mocker):
    hosts = configure_app(mock_app)
    hosts.extend(
        [
            gateway("master-2", "192.0.2.3"),
            gateway("backup-2", "192.0.2.4"),
        ]
    )
    mock_app.metadata.redundancy.append({"master": "master-2", "backup": "backup-2"})
    for host, rtu in ((hosts[0], "rtu-1"), (hosts[2], "rtu-2")):
        host.metadata.update(
            connected_rtus=[rtu],
            api=True,
            perspective={"project": host.hostname},
        )
    mocker.patch.object(
        mock_app,
        "_resolve_devices",
        side_effect=lambda rtus, polling: (
            [{"name": rtus[0].hostname, "points": []}] if rtus else []
        ),
    )
    mocker.patch.object(mock_app, "_write_device_tree", return_value=[])

    mock_app.pre_start()

    launchers = {
        call.kwargs["hostname"]: call.kwargs["inject"]["src"]
        for call in mock_app.add_inject.call_args_list
        if call.kwargs["inject"]["dst"]
        == "/phenix/user-startup/99-ignition-perspective.ps1"
    }
    assert launchers["OT-scada-backup"] == launchers["OT-scada"]
    assert launchers["backup-2"] == launchers["master-2"]
    assert launchers["OT-scada-backup"] != launchers["backup-2"]


def test_master_gwbk_is_staged_before_pair_bootstrap(mock_app, tmp_path):
    hosts = configure_app(mock_app)
    gwbk = tmp_path / "master.gwbk"
    gwbk.write_bytes(b"fixture")
    hosts[0].metadata.gwbk = str(gwbk)
    mock_app.pre_start()
    calls = mock_app.add_inject.call_args_list
    destinations = [c.kwargs["inject"]["dst"] for c in calls]
    assert destinations.index("/restore.gwbk") < destinations.index(
        "/phenix/startup/99-ignition-redundancy.ps1"
    )


@pytest.fixture
def powershell():
    executable = shutil.which("powershell.exe") or shutil.which("pwsh")
    if not executable:
        pytest.skip("PowerShell is required for offline Windows helper tests")
    return executable


def guest_library(tmp_path):
    """The guest functions with a file in place of the Windows registry"""
    library = tmp_path / "ignition-redundancy.ps1"
    store = tmp_path / "status.json"
    library.write_text(
        (TEMPLATES_DIR / library.name).read_text()
        + rf"""
function Get-PhenixStatusText {{if(Test-Path '{store}'){{Get-Content '{store}' -Raw}}}}
function Set-PhenixStatusText($Text) {{[IO.File]::WriteAllText('{store}',$Text)}}
"""
    )
    return library


def run_powershell(powershell, script, tmp_path, code=0):
    library = guest_library(tmp_path)
    prefix = f"$ErrorActionPreference='Stop'; . '{library}'; $root='{tmp_path}'; "
    encoded = base64.b64encode((prefix + script).encode("utf-16-le")).decode()
    result = subprocess.run(
        [powershell, "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == code, result.stderr
    return result.stdout.strip()


def test_windows_refuses_identity_write_while_service_running(powershell, tmp_path):
    output = run_powershell(
        powershell,
        r"""
function Get-Service { [pscustomobject]@{Status='Running'} }
try {
    Set-PhenixIdentity $root ([Guid]::NewGuid().ToString())
    throw 'Unexpected write'
} catch {
    if($_.Exception.Message -notmatch 'must be stopped'){throw}
}
if(Test-Path (Join-Path $root 'config')){throw 'Files changed'}
'OK'
""",
        tmp_path,
    )
    assert output == "OK"


def test_windows_native_settings_preserve_policy_and_unrelated_keys(
    powershell, tmp_path
):
    output = run_powershell(
        powershell,
        r"""
function Get-Service { [pscustomobject]@{Status='Stopped'} }
$dir=Join-Path $root 'config/resources/core/ignition/gateway-network-settings'
New-Item -ItemType Directory -Path $dir -Force | Out-Null
$ganPath=Join-Path $dir 'config.json'
Write-PhenixJson $ganPath @{securityPolicy='ApprovedOnly';whitelist=@('other');receiveQueueMax=42}
$xmlPath=Join-Path $root 'redundancy.xml'
[IO.File]::WriteAllText($xmlPath,'<?xml version="1.0"?><!DOCTYPE properties SYSTEM "http://java.sun.com/dtd/properties.dtd"><properties><entry key="unrelated">keep</entry></properties>')
$desired=[pscustomobject]@{role='Backup';local_ip='192.0.2.2';peer_ip='192.0.2.1';port=8060}
Set-PhenixRedundancySettings $root $desired 900000
$text=Get-Content $xmlPath -Raw
if($text -notmatch '<!DOCTYPE properties SYSTEM "http://java.sun.com/dtd/properties.dtd">'){throw 'Invalid Java properties DOCTYPE'}
$xml=[xml](Get-Content $xmlPath -Raw)
$values=@{}
foreach($entry in $xml.properties.entry){$values[$entry.key]=$entry.InnerText}
if($values['redundancy.noderole'] -ne 'Backup' -or $values['redundancy.gan.host'] -ne '192.0.2.1'){throw 'Wrong native settings'}
if($values['unrelated'] -ne 'keep'){throw 'Unrelated XML lost'}
$gan=Get-Content $ganPath -Raw|ConvertFrom-Json
if($gan.securityPolicy -ne 'ApprovedOnly' -or -not $gan.requireSSL -or -not $gan.requireTwoWayAuth -or $gan.receiveQueueMax -ne 42 -or $gan.whitelist[0] -ne 'other'){throw 'Policy or unrelated settings changed'}
if((Get-PhenixJoinWait $root) -ne 900000){throw 'Join wait not written'}
Set-PhenixStandalone $root
$xml=[xml](Get-Content $xmlPath -Raw)
$role=$xml.properties.entry|Where-Object{$_.key -eq 'redundancy.noderole'}
$hostEntry=$xml.properties.entry|Where-Object{$_.key -eq 'redundancy.gan.host'}
if($role.InnerText -ne 'Independent' -or $hostEntry.InnerText -ne ''){throw 'Pair was not removed'}
if((Get-Content $xmlPath -Raw) -notmatch '<!DOCTYPE properties SYSTEM "http://java.sun.com/dtd/properties.dtd">'){throw 'Invalid DOCTYPE on retry'}
'OK'
""",
        tmp_path,
    )
    assert output == "OK"


def test_windows_native_settings_reject_unexpected_doctype(powershell, tmp_path):
    output = run_powershell(
        powershell,
        r"""
function Get-Service { [pscustomobject]@{Status='Stopped'} }
$path=Join-Path $root 'redundancy.xml'
$original='<?xml version="1.0"?><!DOCTYPE properties SYSTEM "http://example.invalid/unexpected.dtd"><properties/>'
[IO.File]::WriteAllText($path,$original)
try {
    Set-PhenixStandalone $root
    throw 'Unexpected DOCTYPE accepted'
} catch {
    if($_.Exception.Message -notmatch 'Invalid native redundancy.xml DOCTYPE'){throw}
}
if([IO.File]::ReadAllText($path) -ne $original){throw 'Invalid document changed'}
'OK'
""",
        tmp_path,
    )
    assert output == "OK"


def test_windows_incoming_approval_requires_the_assigned_uuid(powershell, tmp_path):
    output = run_powershell(
        powershell,
        r"""
function Get-Service { [pscustomobject]@{Status='Stopped'} }
$incomingRoot=Join-Path $root 'config/resources/core/ignition/gateway-network-incoming'
$uuid=[Guid]::NewGuid().ToString()
function Add-Incoming($name,$id,$status) {
    $dir=Join-Path $incomingRoot $name
    New-Item -ItemType Directory -Path $dir -Force|Out-Null
    Write-PhenixJson (Join-Path $dir 'config.json') @{connectionId=($name+'|'+$id);securityStatus=$status;other='keep'}
}
function Read-Incoming($name){Get-Content (Join-Path $incomingRoot ($name+'/config.json')) -Raw|ConvertFrom-Json}
Add-Incoming 'peer' $uuid 'PendingApproval'
Add-Incoming 'peer-backup' $uuid 'PendingApproval'
Add-Incoming 'impostor' ([Guid]::NewGuid()) 'PendingApproval'
Add-Incoming 'denied-other' ([Guid]::NewGuid()) 'Denied'
$incoming=@(Find-PhenixIncoming $root $uuid)
if($incoming.Count -ne 2){throw 'Both names of the peer were not found'}
Approve-PhenixIncoming $incoming
foreach($name in @('peer','peer-backup')){
    $item=Read-Incoming $name
    if($item.securityStatus -ne 'Approved' -or $item.other -ne 'keep'){throw 'Approval failed'}
}
if((Read-Incoming 'impostor').securityStatus -ne 'PendingApproval'){throw 'Unknown UUID approved'}
Add-Incoming 'peer' $uuid 'Denied'
$permanent=$false
try {Find-PhenixIncoming $root $uuid|Out-Null} catch [NotSupportedException] {$permanent=$true}
if(-not $permanent){throw 'Denied peer was not permanent'}
'OK'
""",
        tmp_path,
    )
    assert output == "OK"


def test_windows_native_good_state_alone_is_not_ready(powershell, tmp_path):
    output = run_powershell(
        powershell,
        r"""
function Get-NetTCPConnection { @() }
$desired=[pscustomobject]@{role='Master';peer_ip='192.0.2.2';port=8060}
$local=@{ContextStatus='RUNNING';RedundancyStatus='Master';RedundantState='Good';RedundantNodeActiveStatus='Active'}
$peer=@{ContextStatus='RUNNING';RedundancyStatus='Backup';RedundantState='Good';RedundantNodeActiveStatus='Cold'}
$incoming=[pscustomobject]@{config=[pscustomobject]@{securityStatus='Approved'}}
if(Test-PhenixPairReady $desired $local $peer $incoming){throw 'No socket accepted'}
function Get-NetTCPConnection { [pscustomobject]@{RemoteAddress='192.0.2.2';RemotePort=65000;LocalPort=8060} }
if(-not(Test-PhenixPairReady $desired $local $peer $incoming)){throw 'Healthy pair rejected'}
$peer.RedundantState='OutOfDate'
if(Test-PhenixPairReady $desired $local $peer $incoming){throw 'Unsynchronized pair accepted'}
'OK'
""",
        tmp_path,
    )
    assert output == "OK"


def test_windows_firewall_updates_only_owned_rules(powershell, tmp_path):
    output = run_powershell(
        powershell,
        r"""
$script:rules=@{}
$script:calls=@()
function Get-NetFirewallRule { $script:rules.Values }
function New-NetFirewallRule {
    param($Name,$DisplayName,$Group,$Direction,$Enabled,$Action,$Profile,$Protocol,$LocalAddress,$RemoteAddress,$LocalPort,$RemotePort)
    $script:rules[$Name]=[pscustomobject]@{Name=$Name;Group=$Group}
    $script:calls+=@{operation='new';local=$LocalAddress;remote=$RemoteAddress;localPort=$LocalPort;remotePort=$RemotePort}
}
function Set-NetFirewallRule {
    param($Name,$Direction,$Enabled,$Action,$Profile,$Protocol,$LocalAddress,$RemoteAddress,$LocalPort,$RemotePort)
    $script:calls+=@{operation='set';local=$LocalAddress;remote=$RemoteAddress;localPort=$LocalPort;remotePort=$RemotePort}
}
$script:rules['unrelated']=[pscustomobject]@{Name='unrelated';Group='User'}
$desired=[pscustomobject]@{role='Master';local_ip='192.0.2.1';peer_ip='192.0.2.2';port=8060}
Set-PhenixPeerFirewall $desired
Set-PhenixPeerFirewall $desired
if(($script:calls.operation -join ',') -ne 'new,new,set,set'){throw 'Rules not idempotent'}
if(@($script:calls|Where-Object{$_.local -ne '192.0.2.1' -or $_.remote -ne '192.0.2.2'}).Count){throw 'Rules not peer scoped'}
'OK'
""",
        tmp_path,
    )
    assert output == "OK"


def test_windows_gateway_info_decodes_native_binary_response(powershell, tmp_path):
    output = run_powershell(
        powershell,
        r"""
function Invoke-WebRequest {
    [pscustomobject]@{Content=[Text.Encoding]::UTF8.GetBytes($script:response)}
}
$desired=[pscustomobject]@{request_timeout=5;web_port=8088}
$script:response='ContextStatus=RUNNING;Version=8.3.1;PlatformName=peer=test;RedundancyStatus=Backup;RedundantState=Good;RedundantNodeActiveStatus=Cold;'
$info=Get-PhenixGatewayInfo 'localhost' $desired ([DateTime]::UtcNow.AddSeconds(30))
if($info.RedundancyStatus -ne 'Backup' -or $info.PlatformName -ne 'peer=test'){throw 'Native status was not decoded'}
foreach($case in @(
    @{response='ContextStatus=RUNNING;Version=8.3.1;ContextStatus=RUNNING';error='Ambiguous native gateway-info response'},
    @{response='Version=8.3.1';error='Invalid native gateway-info response'},
    @{response='ContextStatus=RUNNING;Version=8.1.1';error='Ignition redundancy requires Ignition 8.3'}
)) {
    $script:response=$case.response
    try { Get-PhenixGatewayInfo 'localhost' $desired ([DateTime]::UtcNow.AddSeconds(30)); throw 'Expected an error' }
    catch { if($_.Exception.Message -ne $case.error){throw} }
}
'OK'
""",
        tmp_path,
    )
    assert output == "OK"


def test_windows_service_stop_uses_bounded_wait(powershell, tmp_path):
    output = run_powershell(
        powershell,
        r"""
$script:service=[pscustomobject]@{Status='Running'}
$script:service | Add-Member ScriptMethod Stop { $this.Status='StopPending' }
$script:service | Add-Member ScriptMethod WaitForStatus {
    param($status,$timeout)
    if($status -ne 'Stopped' -or $timeout.TotalSeconds -gt 2){throw 'Unbounded stop'}
    $this.Status='Stopped'
}
$script:service | Add-Member ScriptMethod Refresh { }
function Get-Service { $script:service }
function Stop-Service { throw 'Blocking Stop-Service must not be used' }
Stop-PhenixIgnition ([DateTime]::UtcNow.AddSeconds(2))
if($script:service.Status -ne 'Stopped'){throw 'Service was not stopped'}
Stop-PhenixIgnition ([DateTime]::UtcNow.AddSeconds(2))
'OK'
""",
        tmp_path,
    )
    assert output == "OK"


def test_windows_pending_certificate_approval_ignores_unrelated_certificates(
    powershell, tmp_path
):
    output = run_powershell(
        powershell,
        r"""
function Get-Service { [pscustomobject]@{Status='Stopped'} }
function Certificate($name) {
    $rsa=[Security.Cryptography.RSA]::Create(2048)
    $request=[Security.Cryptography.X509Certificates.CertificateRequest]::new(('CN='+$name),$rsa,[Security.Cryptography.HashAlgorithmName]::SHA256,[Security.Cryptography.RSASignaturePadding]::Pkcs1)
    return $request.CreateSelfSigned([DateTimeOffset]::UtcNow.AddDays(-1),[DateTimeOffset]::UtcNow.AddDays(30))
}
$peer=Certificate 'peer'
$other=Certificate 'other'
foreach($side in @('client','server')){
    $dir=Join-Path $root ('config/local/ignition/gateway-network/'+$side+'/security/pki/rejected')
    New-Item -ItemType Directory -Path $dir -Force|Out-Null
    [IO.File]::WriteAllBytes((Join-Path $dir 'peer.der'),$peer.Export([Security.Cryptography.X509Certificates.X509ContentType]::Cert))
    [IO.File]::WriteAllBytes((Join-Path $dir 'other.der'),$other.Export([Security.Cryptography.X509Certificates.X509ContentType]::Cert))
}
$pending=@(Get-PhenixPendingCertificates $root $peer.Thumbprint)
if($pending.Count -ne 2){throw 'Wrong pending certificate selection'}
Approve-PhenixCertificates $pending $peer
foreach($side in @('client','server')){
    $dir=Join-Path $root ('config/local/ignition/gateway-network/'+$side+'/security/pki')
    if(-not(Test-Path (Join-Path $dir ('trusted/certs/'+$peer.Thumbprint+'.der')))){throw 'Peer not trusted'}
    if(-not(Test-Path (Join-Path $dir 'rejected/other.der'))){throw 'Unrelated certificate removed'}
}
if(@(Get-PhenixPendingCertificates $root $peer.Thumbprint).Count){throw 'Approval not idempotent'}
'OK'
""",
        tmp_path,
    )
    assert output == "OK"


def test_windows_probe_captures_certificate_without_trusting_tls_handshake(
    powershell, tmp_path
):
    output = run_powershell(
        powershell,
        r"""
Add-Type -TypeDefinition @'
using System;
using System.Net;
using System.Net.Sockets;
using System.Net.Security;
using System.Security.Authentication;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Threading;
public sealed class TestTlsServer : IDisposable {
    private readonly TcpListener listener;
    private readonly Thread thread;
    public readonly X509Certificate2 Certificate;
    public bool Rejected;
    public int Port { get { return ((IPEndPoint)listener.LocalEndpoint).Port; } }
    public TestTlsServer() {
        var rsa = RSA.Create(2048);
        var request = new CertificateRequest("CN=peer", rsa, HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1);
        Certificate = request.CreateSelfSigned(DateTimeOffset.UtcNow.AddDays(-1), DateTimeOffset.UtcNow.AddDays(1));
        listener = new TcpListener(IPAddress.Loopback, 0);
        listener.Start();
        thread = new Thread(() => {
            try {
                using(var client = listener.AcceptTcpClient())
                using(var ssl = new SslStream(client.GetStream())) {
                    try {
                        ssl.AuthenticateAsServer(Certificate, false, SslProtocols.Tls12, false);
                        Rejected = ssl.ReadByte() == -1;
                    }
                    catch(AuthenticationException) { Rejected = true; }
                    catch(System.IO.IOException) { Rejected = true; }
                }
            } catch(SocketException) { }
        });
        thread.IsBackground = true;
        thread.Start();
    }
    public void Dispose() { listener.Stop(); thread.Join(5000); Certificate.Dispose(); }
}
'@
$server=[TestTlsServer]::new()
try {
    $desired=[pscustomobject]@{peer_ip='127.0.0.1';local_ip='127.0.0.1';port=$server.Port;request_timeout=5}
    $certificate=Get-PhenixPeerCertificate $desired ([DateTime]::UtcNow.AddSeconds(20))
    if($certificate.Thumbprint -ne $server.Certificate.Thumbprint){throw 'Wrong certificate observed'}
    $certificate.Dispose()
} finally { $server.Dispose() }
if(-not $server.Rejected){throw 'Probe accepted an untrusted TLS session'}
'OK'
""",
        tmp_path,
    )
    assert output == "OK"


# One simulated gateway: the service, its files, and the peer as gwinfo shows it.
SIMULATION = r"""
$script:service='Running'; $script:starts=0; $script:stops=0; $script:polls=0
$script:log=@(); $script:waits=@(); $script:onStart={}; $script:onPoll={}
$script:peer=@{ContextStatus='RUNNING';RedundancyStatus='Master';RedundantNodeActiveStatus='Active'}
$uuid=[Guid]::NewGuid().ToString()
$gan=Join-Path $root 'config/resources/core/ignition/gateway-network-settings'
$tags=Join-Path $root 'config/resources/core/ignition/tag-definition/default'
New-Item -ItemType Directory -Path $gan,$tags -Force|Out-Null
[IO.File]::WriteAllText((Join-Path $gan 'config.json'),'{"securityPolicy":"ApprovedOnly"}')
[IO.File]::WriteAllText((Join-Path $root 'redundancy.xml'),'<?xml version="1.0"?><!DOCTYPE properties SYSTEM "http://java.sun.com/dtd/properties.dtd"><properties><entry key="redundancy.joinwaittime">45000</entry></properties>')
function Seed($count){[IO.File]::WriteAllText((Join-Path $tags 'tags.json'),(ConvertTo-Json @(1..$count|ForEach-Object{@{name=[string]$_;opcItemPath="ns=1;s=[rtu-1]p$_"}})).Replace('=','\u003d'))}
[IO.File]::WriteAllText((Join-Path $root 'ignition-redundancy-tags.txt'),"ns=1;s=[rtu-1]p1`nns=1;s=[rtu-1]p2`nns=1;s=[rtu-1]p3`n")
function Setting($key){([xml](Get-Content (Join-Path $root 'redundancy.xml') -Raw)).properties.entry|Where-Object{$_.key -eq $key}|ForEach-Object InnerText}
function Status {Read-PhenixStatus}
function Start-Sleep {}
function Get-Service {[pscustomobject]@{Status=$script:service}}
function Start-Service {
    if($script:service -eq 'Running'){return}
    $script:service='Running'; $script:starts++
    $script:log+="start:$($script:peer.RedundantNodeActiveStatus)"
    $script:waits+=(Setting 'redundancy.joinwaittime')
    & $script:onStart
}
function Stop-PhenixIgnition {if($script:service -ne 'Stopped'){$script:service='Stopped';$script:stops++;$script:log+='stop'}}
function Set-PhenixPeerFirewall {}
function Get-PhenixPeerCertificate {
    $rsa=[Security.Cryptography.RSA]::Create(2048)
    $request=[Security.Cryptography.X509Certificates.CertificateRequest]::new('CN=peer',$rsa,[Security.Cryptography.HashAlgorithmName]::SHA256,[Security.Cryptography.RSASignaturePadding]::Pkcs1)
    $request.CreateSelfSigned([DateTimeOffset]::UtcNow.AddDays(-1),[DateTimeOffset]::UtcNow.AddDays(1))
}
function Get-NetTCPConnection {[pscustomobject]@{RemoteAddress=$desired.peer_ip;RemotePort=8060;LocalPort=8060}}
function Get-PhenixGatewayInfo($address) {
    if($address -eq 'localhost'){
        if($script:service -ne 'Running'){throw 'local gateway is down'}
        $active=if($desired.role -eq 'Master'){'Active'}else{'Cold'}
        return @{ContextStatus='RUNNING';RedundancyStatus=$desired.role;RedundantState='Good';RedundantNodeActiveStatus=$active}
    }
    $script:polls++
    & $script:onPoll
    if(-not $script:peer){throw 'peer is unreachable'}
    $info=$script:peer.Clone(); $info.RedundantState='Good'; return $info
}
$desired=[pscustomobject]@{run_id='current';hostname='gw';role='Backup';peer='peer';uuid=$uuid;peer_uuid=[Guid]::NewGuid().ToString();local_ip='192.0.2.2';peer_ip='192.0.2.1';port=8060;timeout=60;poll_interval=0;request_timeout=1}
function Run {Invoke-PhenixRedundancy $desired $root $root (Join-Path $root 'restore.gwbk')}
"""


@pytest.mark.parametrize(
    "script",
    [
        pytest.param(
            r"""
$script:peer=$null
$script:onPoll={
    if($script:polls -eq 5){$script:peer=@{ContextStatus='RUNNING';RedundancyStatus='Master';RedundantNodeActiveStatus='Undecided'}}
    if($script:polls -eq 9){$script:peer.RedundantNodeActiveStatus='Active'}
}
$script:onStart={Seed 3}
Run
if((Status).status -ne 'ready'){throw (Status).error}
if(($script:log -join ',') -ne 'stop,start:Active,stop,start:Active'){throw "$($script:log)"}
if(($script:waits -join ',') -ne '60000,45000'){throw "Join wait: $($script:waits)"}
if((Setting 'redundancy.noderole') -ne 'Backup'){throw 'Wrong role'}
if((Get-PhenixIdentity $root) -ne $uuid){throw 'Wrong identity'}
""",
            id="backup-is-held-until-master-is-active",
        ),
        pytest.param(
            r"""
$script:onPoll={
    if($script:starts -eq 1 -and -not $script:dropped){$script:dropped=$script:polls;$script:peer=$null}
    if($script:dropped -and $script:polls -eq $script:dropped+4){
        $script:peer=@{ContextStatus='RUNNING';RedundancyStatus='Master';RedundantNodeActiveStatus='Active'}
        Seed 3
    }
}
Run
if((Status).status -ne 'ready'){throw (Status).error}
if($script:starts -ne 3){throw "Backup kept running without its master: $($script:log)"}
""",
            id="backup-stops-again-when-master-restarts",
        ),
        pytest.param(
            r"""
Seed 3
$script:onStart={
    if($script:starts -eq 1){[IO.File]::WriteAllText((Join-Path $root 'config/local/ignition/gateway-network/uuid.txt'),'the-master-identity')}
}
Run
if((Status).status -ne 'ready'){throw (Status).error}
if((Get-PhenixIdentity $root) -ne $uuid){throw 'Synchronized identity was kept'}
""",
            id="identity-overwritten-by-sync-is-repaired",
        ),
        pytest.param(
            r"""
$desired.timeout=2; Seed 1
Run
if((Status).status -ne 'failed' -or (Status).step -ne 'tag-sync'){throw "$(Status)"}
if((Status).error -notmatch 'missing 2 of 3 RTU tags, such as ns=1;s=\[rtu-1\]p2'){throw (Status).error}
if((Setting 'redundancy.noderole') -ne 'Independent'){throw 'Incomplete backup kept its role'}
if((Setting 'redundancy.joinwaittime') -ne '45000'){throw 'Join wait was not restored'}
if($script:service -ne 'Running'){throw 'Gateway left stopped'}
""",
            id="backup-missing-rtu-tags-becomes-independent",
        ),
        pytest.param(
            r"""
$desired.timeout=2; $script:peer=$null
Run
if((Status).status -ne 'failed' -or (Status).step -ne 'master-active'){throw "$(Status)"}
if((Status).error -notmatch 'peer is unreachable'){throw (Status).error}
if((Setting 'redundancy.noderole') -ne 'Independent'){throw 'Unsynchronized backup kept its role'}
if($script:service -ne 'Running'){throw 'Gateway left stopped'}
""",
            id="backup-without-master-becomes-independent",
        ),
        pytest.param(
            r"""
$desired.timeout=2
function Get-NetTCPConnection {}
Run
if((Status).status -ne 'failed' -or (Status).step -ne 'native-sync'){throw "$(Status)"}
if((Setting 'redundancy.noderole') -ne 'Independent'){throw 'Unsynchronized backup kept its role'}
if($script:service -ne 'Running'){throw 'Gateway left stopped'}
""",
            id="backup-that-never-connects-becomes-independent",
        ),
        pytest.param(
            r"""
$script:service='Stopped'; Set-PhenixIdentity $root $uuid; $script:service='Running'
foreach($status in @('ready','failed')) {
    Write-PhenixStatus @{run_id='current';status=$status}
    Run
}
if($script:log.Count -or $script:polls -or (Status).status -ne 'failed'){throw 'Reboot repeated setup'}
$desired.run_id='next'; Seed 3
Run
if((Status).status -ne 'ready' -or -not $script:starts){throw 'New start did not run setup'}
""",
            id="setup-runs-once-per-experiment-start",
        ),
        pytest.param(
            r"""
Seed 3
Write-PhenixStatus @{run_id='current';status='starting';join_wait=30000}
Run
if((Status).status -ne 'ready'){throw (Status).error}
if((Setting 'redundancy.joinwaittime') -ne '30000'){throw 'Raised join wait was treated as the original'}
""",
            id="reboot-during-setup-resumes",
        ),
        pytest.param(
            r"""
$script:service='Stopped'
Set-PhenixRedundancySettings $root $desired 60000
$script:service='Running'; $desired.timeout=2; $script:peer=$null
Write-PhenixStatus @{run_id='current';status='starting';join_wait=45000}
function Get-PhenixGatewayNetwork {throw 'file in use'}
Run
if((Status).status -ne 'failed' -or (Status).step -ne 'preflight'){throw "$(Status)"}
if((Setting 'redundancy.noderole') -ne 'Independent'){throw 'Resumed backup was not rolled back'}
if((Setting 'redundancy.joinwaittime') -ne '45000'){throw 'Join wait was not restored'}
if($script:service -ne 'Running'){throw 'Gateway left stopped'}
""",
            id="resumed-backup-that-fails-early-becomes-independent",
        ),
        pytest.param(
            r"""
Seed 3
$script:service='Stopped'
Set-PhenixRedundancySettings $root $desired 60000
$script:service='Running'
Set-PhenixStatusText '{"run_id":"cur'
Run
if((Status).status -ne 'ready'){throw (Status).error}
if((Setting 'redundancy.joinwaittime') -ne '30000'){throw 'Raised join wait was kept'}
""",
            id="unreadable-status-runs-setup-again",
        ),
        pytest.param(
            r"""
$desired.timeout=2; Seed 3
$script:onStart={if($script:starts -eq 2){Seed 1}}
Run
if((Status).status -ne 'failed' -or $script:starts -lt 2){throw "$(Status)"}
if((Setting 'redundancy.noderole') -ne 'Independent'){throw 'Backup that lost tags kept its role'}
""",
            id="backup-that-loses-tags-when-finalizing-becomes-independent",
        ),
        pytest.param(
            r"""
$desired.timeout=2; Seed 3
$script:onStart={if($script:starts -eq 2){Seed 1;$script:peer=$null}}
Run
if((Status).status -ne 'failed' -or (Status).step -ne 'master-active'){throw "$(Status)"}
if((Setting 'redundancy.noderole') -ne 'Independent'){throw 'Backup kept its role without a fresh tag check'}
""",
            id="backup-that-loses-its-master-when-finalizing-becomes-independent",
        ),
        pytest.param(
            r"""
$desired.timeout=2; Seed 3
$master=$script:peer; $script:peer=$null
$standalone=${function:Set-PhenixStandalone}
function Set-PhenixStandalone {throw 'file in use'}
Run
if((Setting 'redundancy.noderole') -ne 'Backup'){throw 'Rollback failure was not simulated'}
if($script:service -ne 'Stopped' -or $script:starts){throw 'Unsafe backup was started'}
if((Status).status -ne 'starting' -or (Status).error -notmatch 'rollback failed: file in use'){throw "$(Status)"}

# the service starts by itself at boot
$script:service='Running'
Run
if($script:service -ne 'Stopped' -or $script:starts){throw 'Unsafe backup was started after a reboot'}

${function:Set-PhenixStandalone}=$standalone
$script:service='Running'
Run
if((Status).status -ne 'failed' -or (Setting 'redundancy.noderole') -ne 'Independent'){throw "$(Status)"}
if((Setting 'redundancy.joinwaittime') -ne '45000'){throw 'Join wait was not restored'}
if($script:service -ne 'Running'){throw 'Independent gateway left stopped'}
""",
            id="backup-that-cannot-be-rolled-back-stays-stopped-until-retried",
        ),
        pytest.param(
            r"""
$script:service='Stopped'
Set-PhenixRedundancySettings $root $desired 60000
Write-PhenixStatus @{run_id='current';status='failed';join_wait=45000}
$script:peer=$null; $script:onPoll={if($script:service -eq 'Running'){throw 'Unsafe backup was started'}}
$desired.timeout=2
Run
if((Setting 'redundancy.noderole') -ne 'Independent'){throw 'Failed backup kept its role'}
if(($script:log -join ',') -ne 'start:'){throw "$($script:log)"}
""",
            id="failed-backup-still-in-its-role-is-not-just-started",
        ),
        pytest.param(
            r"""
$script:service='Stopped'; Seed 3
Run
if((Status).status -ne 'ready'){throw (Status).error}
if(($script:log -join ',') -ne 'start:Active,stop,start:Active'){throw "$($script:log)"}
""",
            id="stopped-gateway-is-configured-before-its-first-start",
        ),
        pytest.param(
            r"""
$script:service='Stopped'; Seed 3
$config=Join-Path $gan 'config.json'
Remove-Item $config
$script:onStart={[IO.File]::WriteAllText($config,'{"securityPolicy":"ApprovedOnly"}')}
Run
if((Status).status -ne 'ready'){throw (Status).error}
if($script:starts -ne 3){throw "$($script:log)"}
""",
            id="gateway-that-never-ran-is-started-first",
        ),
        pytest.param(
            r"""
$desired.role='Master'; $desired.uuid=$null; Seed 3
$script:service='Stopped'
$script:peer=@{ContextStatus='RUNNING';RedundancyStatus='Backup';RedundantNodeActiveStatus='Cold'}
$dir=Join-Path $root 'config/resources/core/ignition/gateway-network-incoming/gw-backup'
New-Item -ItemType Directory -Path $dir -Force|Out-Null
Write-PhenixJson (Join-Path $dir 'config.json') @{connectionId=('gw-backup|'+$desired.peer_uuid);securityStatus='Approved'}
$restore=Join-Path $root '__restore_1.gwbk'
[IO.File]::WriteAllText($restore,'gwbk')
$script:onStart={if($script:starts -eq 1){$script:roleAtRestore=[string](Setting 'redundancy.noderole');Remove-Item $restore}}
Run
if((Status).status -ne 'ready'){throw (Status).error}
if($script:roleAtRestore -or $script:starts -ne 2){throw "Configured before the restore: $($script:log)"}
""",
            id="gwbk-is-restored-before-the-gateway-is-configured",
        ),
        pytest.param(
            r"""
Seed 3
$script:failures=0
function Set-PhenixPeerFirewall {if($script:failures -lt 2){$script:failures++;throw 'file in use'}}
Run
if((Status).status -ne 'ready'){throw (Status).error}
if($script:failures -ne 2){throw 'Failure was not simulated'}
""",
            id="transient-error-before-the-gateway-stops-is-retried",
        ),
        pytest.param(
            r"""
$script:seen=@()
$script:onPoll={if($script:polls -eq 3){$script:seen+=(Status)};if($script:polls -gt 3){$script:peer=@{ContextStatus='RUNNING';RedundancyStatus='Master';RedundantNodeActiveStatus='Active'}}}
$script:peer=$null; Seed 3
Run
if((Status).status -ne 'ready'){throw (Status).error}
if($script:seen[0].status -ne 'starting' -or $script:seen[0].step -ne 'master-active' -or $script:seen[0].waiting -notmatch 'not reachable'){throw "$($script:seen)"}
""",
            id="current-step-is-recorded-while-running",
        ),
        pytest.param(
            r"""
foreach($status in @('ready','failed')) {
    $script:service='Stopped'; Set-PhenixIdentity $root 'the-master-identity'; $script:service='Running'
    Write-PhenixStatus @{run_id='current';status=$status}
    Run
    if((Get-PhenixIdentity $root) -ne $uuid){throw 'Changed identity was kept'}
    if($script:service -ne 'Running'){throw 'Gateway left stopped'}
}
if($script:stops -ne 2 -or $script:polls){throw 'Reboot repeated setup'}
Run
if($script:stops -ne 2){throw 'Gateway restarted without need'}
$desired.uuid=$null
$script:service='Stopped'; Set-PhenixIdentity $root 'restored-identity'; $script:service='Running'
Run
if((Get-PhenixIdentity $root) -ne 'restored-identity'){throw 'Restored identity was replaced'}
""",
            id="reboot-repairs-only-a-changed-uuid",
        ),
        pytest.param(
            r"""
[IO.File]::WriteAllText((Join-Path $root 'restore.gwbk'),'staged')
Run
if((Status).status -ne 'failed' -or (Status).step -ne 'restore-readiness'){throw "$(Status)"}
if($script:stops){throw 'Unrestored gateway was configured'}
""",
            id="unrestored-gwbk-is-reported",
        ),
        pytest.param(
            r"""
$desired.role='Master'; Seed 3
$script:peer=$null
$dir=Join-Path $root 'config/resources/core/ignition/gateway-network-incoming/gw-backup'
$script:onPoll={
    if($script:polls -eq 3){
        $script:peer=@{ContextStatus='RUNNING';RedundancyStatus='Backup';RedundantNodeActiveStatus='Cold'}
        New-Item -ItemType Directory -Path $dir -Force|Out-Null
        Write-PhenixJson (Join-Path $dir 'config.json') @{connectionId=('gw-backup|'+$desired.peer_uuid);securityStatus='PendingApproval'}
    }
}
Run
if((Status).status -ne 'ready'){throw (Status).error}
if((Get-Content (Join-Path $dir 'config.json') -Raw|ConvertFrom-Json).securityStatus -ne 'Approved'){throw 'Backup was not approved'}
if((Setting 'redundancy.joinwaittime') -ne '45000'){throw 'Master join wait changed'}
""",
            id="master-approves-backup",
        ),
    ],
)
def test_windows_setup(powershell, tmp_path, script):
    output = run_powershell(powershell, SIMULATION + script + "\n'OK'", tmp_path)
    *log, last = output.splitlines()
    assert last == "OK"
    assert log
    assert all(line.startswith("[ IGNITION ] Redundancy: ") for line in log)


def test_windows_setup_logs_to_the_phenix_startup_log(powershell, tmp_path):
    log = tmp_path / "phenix-startup.log"
    script = rf"""
Seed 3; $script:peer=$null
$script:onPoll={{if($script:polls -eq 20){{$script:peer=@{{ContextStatus='RUNNING';RedundancyStatus='Master';RedundantNodeActiveStatus='Active'}}}}}}
& {{Run; Run}} > '{log}'
"""
    run_powershell(powershell, SIMULATION + script, tmp_path)
    lines = log.read_text().splitlines()
    prefix = "[ IGNITION ] Redundancy: "
    assert lines[0] == prefix + "setting up as the Backup of peer"
    waiting = "waiting at master-active: the master is not reachable: "
    assert [line for line in lines if waiting in line] == [
        prefix + waiting + "peer is unreachable"
    ]
    assert lines[-2:] == [
        prefix + "ready",
        prefix + "setup already ran for this experiment start: ready",
    ]


def test_windows_boot_script_stops_the_gateway_only_once_per_start(
    powershell, mock_app, tmp_path
):
    configure_app(mock_app)
    mock_app.pre_start()
    run_id = injected_setup(mock_app, "OT-scada").run_id
    boot = (mock_app.app_dir / "OT-scada" / "98-ignition.ps1").read_text()
    boot = boot.replace("C:\\phenix\\", f"{tmp_path}/").replace("C:\\", f"{tmp_path}/")
    script = tmp_path / "boot.ps1"
    script.write_text(boot)
    output = run_powershell(
        powershell,
        rf"""
$script:calls=@()
$service=[pscustomobject]@{{Status='Running'}}
$service|Add-Member ScriptMethod Refresh {{}}
function Get-Service {{$service}}
function Stop-Service {{$script:calls+='stop';$service.Status='Stopped'}}
function Start-Service {{$script:calls+='start'}}
. '{script}'|Out-Null
if(($script:calls -join ',') -ne 'stop'){{throw "First boot: $($script:calls)"}}
$script:calls=@(); $service.Status='Running'
Write-PhenixStatus @{{run_id='{run_id}';status='ready'}}
. '{script}'|Out-Null
if($script:calls.Count){{throw "Reboot: $($script:calls)"}}
$script:calls=@(); $service.Status='Running'
Set-PhenixStatusText '{{"run_id":'
. '{script}'|Out-Null
if(($script:calls -join ',') -ne 'stop'){{throw "Unreadable status: $($script:calls)"}}
'OK'
""",
        tmp_path,
    )
    assert output.endswith("OK")


@pytest.mark.parametrize(
    ("role", "started"),
    [(None, True), ("Independent", True), ("Master", True), ("Backup", False)],
)
def test_windows_gateway_is_started_when_setup_cannot_run(
    powershell, mock_app, tmp_path, role, started
):
    configure_app(mock_app)
    mock_app.pre_start()
    directory = mock_app.app_dir / "OT-scada"
    setup = (directory / "99-ignition-redundancy.ps1").read_text()
    script = tmp_path / "setup.ps1"
    settings = tmp_path / "redundancy.xml"
    data = "C:\\Program Files\\Inductive Automation\\Ignition\\data\\"
    assert data in setup
    setup = setup.replace(data, f"{tmp_path}/")
    script.write_text(setup.replace("C:\\phenix\\", f"{tmp_path}/missing/"))
    if role:
        settings.write_text(
            f'<properties><entry key="redundancy.noderole">{role}</entry></properties>'
        )
    output = run_powershell(
        powershell,
        rf"""
function Start-Service {{$script:started=$true}}
try {{ . '{script}' }} catch {{ $script:failed=$true }}
if(-not $script:failed){{throw 'Failure was hidden'}}
if([bool]$script:started -ne ${str(started).lower()}){{throw "Started: $script:started"}}
'OK'
""",
        tmp_path,
    )
    assert output.endswith("OK")
