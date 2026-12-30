import minimega
import pytest

from phenix_apps.common import utils


class _RecordingMM:
    """Records cc_filter, cc_exec_once and clear_cc_filter calls in order."""

    def __init__(self):
        self.calls = []

    def cc_filter(self, value):
        self.calls.append(("filter", value))

    def cc_exec_once(self, cmd):
        self.calls.append(("exec", cmd))

    def clear_cc_filter(self):
        self.calls.append(("clear",))


def test_mm_cc_filter_clears_the_filter_on_exit_and_on_error():
    mm = _RecordingMM()
    with utils.mm_cc_filter(mm, "uuid=abc"):
        mm.cc_exec_once("true")
    with pytest.raises(RuntimeError), utils.mm_cc_filter(mm, "uuid=def"):
        raise RuntimeError("boom")

    assert mm.calls == [
        ("filter", "uuid=abc"),
        ("exec", "true"),
        ("clear",),
        ("filter", "uuid=def"),
        ("clear",),
    ]


def test_kill_and_delete_helpers_leave_no_filter_behind():
    mm = _RecordingMM()
    utils.mm_kill_process(mm, "uuid=abc", "iperf3")
    utils.mm_delete_file(mm, "uuid=abc", "/tmp/out.json")
    with pytest.raises(ValueError, match="unknown os_type"):
        utils.mm_kill_process(mm, "uuid=abc", "iperf3", os_type="beos")

    assert mm.calls == [
        ("filter", "uuid=abc"),
        ("exec", "pkill iperf3"),
        ("clear",),
        ("filter", "uuid=abc"),
        ("exec", "rm -f /tmp/out.json"),
        ("clear",),
        ("filter", "uuid=abc"),
        ("clear",),
    ]


class _WithFilterMM(_RecordingMM):
    """A minimega client of a binding and a minimega that have cc with-filter.

    Like the binding, cc_with_filter takes one id=value pair for each argument
    and returns a client that sends only cc commands. Commands sent through
    that client are recorded with the pairs they name, joined by a space.
    """

    def __init__(self, supported=True, calls=None, named=None):
        super().__init__()
        if calls is not None:
            self.calls = calls
        self.supported = supported
        self.named = named
        self.probes = 0

    def has_cc_with_filter(self):
        self.probes += 1
        if isinstance(self.supported, Exception):
            raise self.supported
        return self.supported

    def cc_with_filter(self, *filters):
        if not filters or any(f.strip() == "" or " " in f for f in filters):
            raise ValueError(f"not one id=value pair for each argument: {filters!r}")
        return _WithFilterMM(calls=self.calls, named=" ".join(filters))

    def cc_filter(self, value):
        if self.named is not None:
            raise ValueError("a client from cc_with_filter sends only cc commands")
        super().cc_filter(value)

    def clear_cc_filter(self):
        if self.named is not None:
            raise ValueError("a client from cc_with_filter sends only cc commands")
        super().clear_cc_filter()

    def cc_exec_once(self, cmd):
        if self.named is None:
            super().cc_exec_once(cmd)
        else:
            self.calls.append(("exec", cmd, self.named))

    def cc_recv(self, src):
        self.calls.append(("recv", src, self.named))
        return [{"Host": "head", "Data": 7}]


def test_mm_cc_with_filter_names_the_filter_and_sets_none():
    mm = _WithFilterMM()
    with utils.mm_cc_with_filter(mm, "uuid=abc") as cc:
        assert cc is not mm
        cc.cc_exec_once("true")
    with pytest.raises(RuntimeError), utils.mm_cc_with_filter(mm, "uuid=def"):
        raise RuntimeError("boom")

    # no filter is set or cleared, on exit or on error
    assert mm.calls == [("exec", "true", "uuid=abc")]


@pytest.mark.parametrize(
    "supported",
    [
        False,
        minimega.Error("minimega did not answer"),
        OSError("socket closed"),
        # anything but True, such as what a mock returns
        object(),
    ],
)
def test_mm_cc_with_filter_sets_the_filter_without_cc_with_filter(supported):
    mm = _WithFilterMM(supported=supported)
    with utils.mm_cc_with_filter(mm, "uuid=abc") as cc:
        assert cc is mm
        cc.cc_exec_once("true")
    with pytest.raises(RuntimeError), utils.mm_cc_with_filter(mm, "uuid=def"):
        raise RuntimeError("boom")

    assert mm.calls == [
        ("filter", "uuid=abc"),
        ("exec", "true"),
        ("clear",),
        ("filter", "uuid=def"),
        ("clear",),
    ]


def test_mm_cc_with_filter_sets_the_filter_with_an_older_binding():
    # _RecordingMM has neither has_cc_with_filter nor cc_with_filter
    mm = _RecordingMM()
    assert not utils.mm_has_cc_with_filter(mm)
    with utils.mm_cc_with_filter(mm, "uuid=abc") as cc:
        assert cc is mm
        cc.cc_exec_once("true")

    assert mm.calls == [("filter", "uuid=abc"), ("exec", "true"), ("clear",)]


def test_mm_has_cc_with_filter():
    assert utils.mm_has_cc_with_filter(_WithFilterMM())
    assert not utils.mm_has_cc_with_filter(_WithFilterMM(supported=False))
    assert not utils.mm_has_cc_with_filter(_WithFilterMM(supported=minimega.Error("x")))

    # a binding with the probe but without the client is not enough
    class _ProbeOnly(_RecordingMM):
        def has_cc_with_filter(self):
            return True

    assert not utils.mm_has_cc_with_filter(_ProbeOnly())

    class _ClientOnly(_RecordingMM):
        def cc_with_filter(self, *filters):
            return self

    assert not utils.mm_has_cc_with_filter(_ClientOnly())


def test_kill_and_delete_helpers_name_the_filter_where_minimega_can():
    mm = _WithFilterMM()
    utils.mm_kill_process(mm, "name=vm1", "iperf3")
    utils.mm_kill_process(mm, "name=vm2", "iperf3.exe", os_type="windows")
    utils.mm_delete_file(mm, "iperf=1 os=linux", "/tmp/out.json")
    utils.mm_delete_file(mm, "name=vm3", "/iperf_", glob_remove=True)
    utils.mm_delete_file(mm, "name=vm4", "/out.csv", os_type="windows")
    with pytest.raises(ValueError, match="unknown os_type"):
        utils.mm_delete_file(mm, "name=vm1", "/tmp/out.json", os_type="beos")

    # a command with no filter of its own has two items, not three
    assert [(call[0], *call[2:]) for call in mm.calls] == [
        ("exec", "name=vm1"),
        ("exec", "name=vm2"),
        ("exec", "iperf=1 os=linux"),
        ("exec", "name=vm3"),
        ("exec", "name=vm4"),
    ]
    assert [call[1] for call in mm.calls[:3]] == [
        "pkill iperf3",
        "taskkill -f -im iperf3.exe",
        "rm -f /tmp/out.json",
    ]
    assert '-wholename "/iperf_*"' in mm.calls[3][1]
    assert mm.calls[4][1].startswith("cmd /c del /q ")


def test_mm_cc_with_filter_gives_the_binding_one_pair_for_each_argument():
    class _Pairs(_WithFilterMM):
        def cc_with_filter(self, *filters):
            self.calls.append(("pairs", filters))
            return super().cc_with_filter(*filters)

    mm = _Pairs()
    with utils.mm_cc_with_filter(mm, " iperf=1  os=linux ") as cc:
        cc.cc_exec_once("true")
    with utils.mm_cc_with_filter(mm, utils.CC_FILTER_ALL) as cc:
        cc.cc_exec_once("true")

    assert mm.calls == [
        ("pairs", ("iperf=1", "os=linux")),
        ("exec", "true", "iperf=1 os=linux"),
        ("pairs", ("all",)),
        ("exec", "true", "all"),
    ]


@pytest.mark.parametrize(
    "cc_filter",
    ['name="my vm"', "name='my vm'", "name=vm#1", "path=C:\\tmp", "name=$VM"],
)
def test_mm_cc_with_filter_sets_a_filter_that_needs_minimega_quoting(cc_filter):
    # minimega reads these differently in `cc with-filter` and `cc filter`
    mm = _WithFilterMM()
    with utils.mm_cc_with_filter(mm, cc_filter) as cc:
        assert cc is mm
        cc.cc_exec_once("true")

    assert mm.calls == [("filter", cc_filter), ("exec", "true"), ("clear",)]


@pytest.mark.parametrize("cc_filter", [utils.CC_FILTER_ALL, " all "])
def test_mm_cc_with_filter_all_clears_the_filter_without_cc_with_filter(cc_filter):
    mm = _WithFilterMM(supported=False)
    with utils.mm_cc_with_filter(mm, cc_filter) as cc:
        assert cc is mm
        cc.cc_exec_once("true")

    assert mm.calls == [("clear",), ("exec", "true")]


@pytest.mark.parametrize("supported", [True, False])
@pytest.mark.parametrize("cc_filter", ["", "  ", "#name=vm1", "  # name=vm1"])
def test_a_blank_cc_filter_is_rejected(supported, cc_filter):
    mm = _WithFilterMM(supported=supported)
    with pytest.raises(ValueError, match="cc filter is required"):
        with utils.mm_cc_with_filter(mm, cc_filter):
            pass
    with pytest.raises(ValueError, match="cc filter is required"):
        with utils.mm_cc_filter(mm, cc_filter):
            pass

    assert mm.calls == []
