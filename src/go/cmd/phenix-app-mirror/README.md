### mirror

The `mirror` app configures cluster-wide packet mirroring for specific VLANs
to a specific interface on a predefined node using GRE tunnels.

For example, let's assume the app is configured as follows in the scenario
file:

```yaml
apiVersion: phenix.sandia.gov/v2
kind: Scenario
metadata:
  name: foobar
  annotations:
    topology: traffic-gen
spec:
  apps:
  - name: mirror
    metadata:
      version: v1
      tapName: capture-mirror
    hosts:
    - hostname: monitor
      metadata:
        interface: IF0
        vlans:
        - EXP_1
```

| App metadata field | Default | Meaning |
| --- | --- | --- |
| `tapName` | random `<8 chars>-mirror` | Host tap name created on each cluster host for the mirror network. Set it in `v1` metadata when another host-side control needs to know the tap name before `post-start`; it must be a safe Linux interface name of at most 15 characters. |
| `skipTargetIsolation` | `false` | Set `true` to leave out the two target rules described below, so the target's mirror interface can send anything on the mirror VLAN. |

| Host metadata field | Default | Meaning |
| --- | --- | --- |
| `interface` | required | Interface on the target VM that receives mirrored traffic. This is not the cluster-host mirror tap name. |

Given the above configuration, each cluster host participating in the
experiment except for the cluster host the `monitor` VM is scheduled on will
create a GRE tunnel port in OVS to the cluster host the `monitor` VM is
scheduled on. Each cluster host will also create an OVS mirror that includes
taps from all VMs with an interface in the `EXP_1` VLAN that are not routers
or firewalls, using the GRE tunnel as the destination port for the mirrored
traffic, except for the cluster host the `monitor` VM is scheduled on, which
will instead use the tap of the `IF0` interface for the `monitor` VM as the
mirror destination.

The target VM only receives mirrored traffic, so post-start also adds two
OpenFlow rules on the cluster host the target is scheduled on, for its tap on
the mirror VLAN:

1. Priority 40001: allow ARP from the target's own mirror MAC and address.
2. Priority 40000: drop everything else the tap sends.

That keeps the targets from reaching each other, or the cluster host taps, over
the mirror VLAN. Deleting the mirror deletes the rules.
