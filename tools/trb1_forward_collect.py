"""Compatibility entry point; implementation moved to ../monitoring/collectors/trb1_forward_collect.py"""

from _compat import bridge
_module = bridge(__file__, '../monitoring/collectors/trb1_forward_collect.py', globals())
if __name__ == "__main__":
    _module.main()
