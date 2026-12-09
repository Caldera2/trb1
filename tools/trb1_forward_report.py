"""Compatibility entry point; implementation moved to ../monitoring/reports/trb1_forward_report.py"""

from _compat import bridge
_module = bridge(__file__, '../monitoring/reports/trb1_forward_report.py', globals())
if __name__ == "__main__":
    _module.main()
