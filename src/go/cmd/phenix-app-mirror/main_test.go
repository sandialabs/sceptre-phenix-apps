package main

import (
	"context"
	"errors"
	"log/slog"
	"slices"
	"strings"
	"testing"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
	"inet.af/netaddr"

	"phenix-apps/util"
	"phenix/types"
	"phenix/util/mm"
)

func TestFilterVMs(t *testing.T) {
	t.Parallel()

	var (
		log = slog.Default()
		vms = []string{"vm1", "router1", "vm2", "firewall1"}
	)

	getNodeType := func(name string) string {
		switch name {
		case "router1":
			return "router"
		case "firewall1":
			return "firewall"
		default:
			return "vm"
		}
	}

	tests := []struct {
		name     string
		hmd      MirrorHostMetadata
		expected []string
	}{
		{
			name:     "single vlan",
			hmd:      testMetadata([]string{"100"}, false),
			expected: []string{"vm1", "router1", "vm2", "firewall1"},
		},
		{
			name:     "multiple vlans, no mirror routed",
			hmd:      testMetadata([]string{"100", "101"}, false),
			expected: []string{"vm1", "vm2"},
		},
		{
			name:     "multiple vlans, mirror routed",
			hmd:      testMetadata([]string{"100", "101"}, true),
			expected: []string{"vm1", "router1", "vm2", "firewall1"},
		},
		{
			name:     "empty vms",
			hmd:      testMetadata([]string{"100", "101"}, false),
			expected: []string{},
		},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			t.Parallel()

			var inputVMs []string
			if tt.name != "empty vms" {
				inputVMs = make([]string, len(vms))
				copy(inputVMs, vms)
			}

			got := filterVMs(log, inputVMs, tt.hmd, "target", getNodeType)
			assert.Equal(t, tt.expected, got)
		})
	}
}

func TestFilterVMs_CaseInsensitive(t *testing.T) {
	t.Parallel()

	log := slog.Default()
	vms := []string{"ROUTER1"}
	hmd := testMetadata([]string{"1", "2"}, false)

	getNodeType := func(_ string) string {
		return "ROUTER"
	}

	got := filterVMs(log, vms, hmd, "target", getNodeType)
	assert.Empty(t, got, "Should filter out ROUTER (case insensitive)")
}

func TestMirrorTapNameUsesConfiguredNameOrRandomFallback(t *testing.T) {
	t.Parallel()

	var configured MirrorAppMetadataV1
	configured.TapName = "guarded-mirror"
	assert.Equal(t, "guarded-mirror", mirrorTapName(configured))

	generated := mirrorTapName(MirrorAppMetadataV1{}) //nolint:exhaustruct // empty metadata exercises defaults
	require.Regexp(t, `^[A-Za-z0-9]{8}-mirror$`, generated)
}

func TestIsolationFlowsLetTargetSendOnlyItsOwnARP(t *testing.T) {
	t.Parallel()

	flows := isolationFlows("0x1", "mega_tap7", "00:11:22:33:44:55", netaddr.MustParseIP("10.248.171.254"))
	assert.Equal(t, []string{
		"cookie=0x1,priority=40001,in_port=mega_tap7,dl_src=00:11:22:33:44:55,arp,arp_spa=10.248.171.254,actions=normal",
		"cookie=0x1,priority=40000,in_port=mega_tap7,actions=drop",
	}, flows)
}

func testMetadata(vlans []string, routed bool) MirrorHostMetadata {
	return MirrorHostMetadata{
		Interface:    "",
		VLANs:        vlans,
		HIL:          nil,
		SetupOVS:     false,
		MirrorRouted: routed,
	}
}

func TestMirrorVLANIDTakesAliasOrNumber(t *testing.T) {
	t.Parallel()

	aliases := map[string]int{"mirror": 101}

	id, err := mirrorVLANID(aliases, "mirror")
	require.NoError(t, err)
	assert.Equal(t, 101, id)

	id, err = mirrorVLANID(aliases, "100")
	require.NoError(t, err)
	assert.Equal(t, 100, id)

	_, err = mirrorVLANID(aliases, "missing")
	assert.Error(t, err)
}

func TestCleanupWithoutMirrorStatusIsNoOp(t *testing.T) {
	t.Parallel()

	for name, apps := range map[string]string{
		"no app status":    `{}`,
		"only another app": `{"tap": {"host": "node1"}}`,
	} {
		t.Run(name, func(t *testing.T) {
			t.Parallel()

			exp := testExperiment(t, apps)
			require.NoError(t, cleanup(slog.Default(), exp, false))
		})
	}
}

func TestCleanupRejectsMalformedMirrorStatus(t *testing.T) {
	t.Parallel()

	exp := testExperiment(t, `{"mirror": "not a status"}`)
	require.ErrorContains(t, cleanup(slog.Default(), exp, false), "decoding app status")
}

// testExperiment has the mirror app and no scheduled VMs, so cleanup makes no
// minimega calls.
func testExperiment(t *testing.T, appStatus string) *types.Experiment {
	t.Helper()

	exp, err := util.DecodeExperiment([]byte(`{
		"metadata": {"name": "exp"},
		"spec": {
			"experimentName": "exp",
			"defaultBridge": "phenix",
			"scenario": {"apps": [{"name": "mirror"}]}
		},
		"status": {"apps": ` + appStatus + `}
	}`))
	require.NoError(t, err)

	return exp
}

// fakeMM answers the mirror lookup with stale, the mirror count with mirrors,
// and the VM query with vms. It records the shell commands.
type fakeMM struct {
	mm.MM

	stale   string
	mirrors string
	vms     mm.VMs
	cmds    []string
}

func (f *fakeMM) GetVMInfo(_ ...mm.Option) mm.VMs {
	return f.vms
}

func (f *fakeMM) MeshShellRead(_ context.Context, _, cmd string) (string, error) {
	f.cmds = append(f.cmds, cmd)

	if strings.HasSuffix(cmd, " mirrors") {
		return f.mirrors, nil
	}

	return f.stale, nil
}

func (f *fakeMM) MeshShell(_, cmd string) error {
	f.cmds = append(f.cmds, cmd)

	return nil
}

//nolint:paralleltest // replaces the package-wide mm.DefaultMM
func TestClearMirrorRemovesWhatAKilledStartLeft(t *testing.T) {
	fake := &fakeMM{stale: "6b1d6d52-6f0e-4c2c-9d4f-0d3c4e5f6a7b"} //nolint:exhaustruct // MM unused
	orig := mm.DefaultMM
	mm.DefaultMM = fake //nolint:reassign // DefaultMM is how phenix swaps minimega out

	t.Cleanup(func() { mm.DefaultMM = orig }) //nolint:reassign // restores the swap above

	name := mirrorName("exp", "monitor")
	require.Len(t, name, mirrorNameLength)
	require.Equal(t, name, mirrorName("exp", "monitor"))

	require.NoError(t, clearMirror(slog.Default(), "phenix", name, "node1"))
	assert.Equal(t, []string{
		"ovs-vsctl --bare --columns=_uuid find mirror name=" + name,
		"ovs-vsctl remove bridge phenix mirrors 6b1d6d52-6f0e-4c2c-9d4f-0d3c4e5f6a7b",
		"ovs-vsctl --if-exists del-port phenix " + name,
		"ovs-ofctl del-flows phenix cookie=" + mirrorCookie(name) + "/-1",
	}, fake.cmds)
}

//nolint:paralleltest // replaces the package-wide mm.DefaultMM
func TestCleanupWithoutStatusClearsByName(t *testing.T) {
	fake := &fakeMM{} //nolint:exhaustruct // MM unused
	orig := mm.DefaultMM
	mm.DefaultMM = fake //nolint:reassign // DefaultMM is how phenix swaps minimega out

	t.Cleanup(func() { mm.DefaultMM = orig }) //nolint:reassign // restores the swap above

	exp := mirrorExperiment(t, "exp", "10.248.171.254", "")
	exp.Status.SetSchedule(map[string]string{"monitor": "node1"})

	require.NoError(t, cleanup(slog.Default(), exp, false))

	name := mirrorName("exp", "monitor")
	assert.Equal(t, []string{
		"ovs-vsctl --bare --columns=_uuid find mirror name=" + name,
		"ovs-vsctl --if-exists del-port phenix " + name,
		"ovs-ofctl del-flows phenix cookie=" + mirrorCookie(name) + "/-1",
	}, fake.cmds)
}

// mirrorRows is the answer of ovs-vsctl for a bridge with this many mirrors.
func mirrorRows(count int) string {
	return "[" + strings.Join(slices.Repeat([]string{"uuid"}, count), ", ") + "]"
}

func TestCheckMirrorBudget(t *testing.T) {
	t.Parallel()

	full := mirrorRows(32)
	errShell := errors.New("mesh failed")

	tests := []struct {
		name    string
		out     string
		err     error
		wantErr string
	}{
		{name: "empty", out: "[]", err: nil, wantErr: ""},
		{name: "one left", out: mirrorRows(31), err: nil, wantErr: ""},
		{name: "full", out: full, err: nil, wantErr: errMirrorBudget.Error()},
		{name: "unreadable", out: "no row", err: nil, wantErr: errMirrorList.Error()},
		{name: "command fails", out: "", err: errShell, wantErr: errShell.Error()},
	}

	for _, tt := range tests {
		var sent []string

		shell := func(_ context.Context, host, cmd string) (string, error) {
			sent = append(sent, host+": "+cmd)

			return tt.out, tt.err
		}

		err := checkMirrorBudget(shell, "phenix", "compute1")

		if tt.wantErr == "" {
			require.NoError(t, err, tt.name)
		} else {
			require.ErrorContains(t, err, tt.wantErr, tt.name)
		}

		assert.Equal(t, []string{"compute1: ovs-vsctl get bridge phenix mirrors"}, sent, tt.name)
	}
}

//nolint:paralleltest // replaces the package-wide mm.DefaultMM
func TestSetupTunnelAndMirror(t *testing.T) {
	orig := mm.DefaultMM

	t.Cleanup(func() { mm.DefaultMM = orig }) //nolint:reassign // restores the swap below

	const (
		name   = "0123456789abcde"
		create = "ovs-vsctl -- --id=@i0 get port tap0 -- --id=@o get port " + name +
			" -- --id=@m create mirror name=" + name + " select-dst-port=@i0 select-vlan=101" +
			" output-port=@o external_ids:minimega-namespace=exp1" +
			" external_ids:minimega-kind=app-mirror -- add bridge phenix mirrors @m"
	)

	tests := []struct {
		name       string
		experiment string
		mirrors    string
		wantErr    string
	}{
		{name: "one mirror left", experiment: "exp1", mirrors: mirrorRows(31), wantErr: ""},
		{name: "no mirror left", experiment: "exp1", mirrors: mirrorRows(32), wantErr: errMirrorBudget.Error()},
		{name: "unsafe experiment", experiment: "exp1;id", mirrors: "[]", wantErr: "experiment name"},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			fake := &fakeMM{ //nolint:exhaustruct // MM unused
				mirrors: tt.mirrors,
				vms: mm.VMs{
					{ //nolint:exhaustruct // the fields that the app reads
						Name:     "vm1",
						Networks: []string{"EXP (101)", "MGMT (100)"},
						Taps:     []string{"tap0", "tap1"},
					},
				},
			}
			mm.DefaultMM = fake //nolint:reassign // DefaultMM is how phenix swaps minimega out

			exp, err := util.DecodeExperiment([]byte(`{
				"metadata": {"name": "exp1"},
				"spec": {
					"experimentName": "` + tt.experiment + `",
					"defaultBridge": "phenix",
					"scenario": {"apps": [{"name": "mirror", "hosts": [{"hostname": "monitor"}]}]}
				},
				"status": {"vlans": {"EXP": 101, "MGMT": 100}}
			}`))
			require.NoError(t, err)

			err = setupTunnelAndMirror(
				slog.Default(),
				exp,
				MirrorAppMetadataV1{MirrorBridge: "phenix"}, //nolint:exhaustruct // defaults
				exp.Spec.Scenario().Apps()[0].Hosts()[0],
				testMetadata([]string{"EXP"}, false),
				name,
				netaddr.MustParseIP("10.0.0.1"),
				"compute1",
				[]string{"vm1"},
				false,
			)

			if tt.wantErr != "" {
				require.ErrorContains(t, err, tt.wantErr)
				assert.NotContains(t, strings.Join(fake.cmds, "\n"), "create mirror")

				return
			}

			require.NoError(t, err)
			assert.Equal(t, create, fake.cmds[len(fake.cmds)-1])
		})
	}
}
