"""Compatibility entry point; implementation moved to ../monitoring/supervisor/trb1_forward_control.py"""

from _compat import bridge
_module = bridge(__file__, '../monitoring/supervisor/trb1_forward_control.py', globals())
if __name__ == "__main__":
    _module.main()
