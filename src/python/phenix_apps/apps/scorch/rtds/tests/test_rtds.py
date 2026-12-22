import pytest
from box import Box

from phenix_apps.apps.scorch.rtds.rtds import RTDS


class FilterMM:
    """Keeps the cc filter that is set, as minimega does."""

    def __init__(self, with_filter):
        self.with_filter, self.filter = with_filter, None

    def has_cc_with_filter(self):
        return self.with_filter

    def cc_with_filter(self, *filters):
        return FilterMM(self.with_filter)

    def cc_filter(self, value):
        self.filter = value

    def clear_cc_filter(self):
        self.filter = None

    def cc_exec_once(self, cmd):
        pass


@pytest.mark.parametrize("with_filter", [True, False])
def test_cleanup_leaves_no_filter_set(with_filter):
    rtds = RTDS.__new__(RTDS)
    rtds.name, rtds.mm = "rtds", FilterMM(with_filter)
    rtds.metadata = Box({"hostname": "provider"})
    # a command that waits for the VM leaves the filter of the VM set
    rtds.check_process_running = lambda host, _: rtds.mm.cc_filter(f"name={host}")

    rtds.cleanup()

    assert rtds.mm.filter is None
