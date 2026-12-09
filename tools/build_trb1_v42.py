"""Compatibility entry point; implementation moved to build/build_trb1_v42.py"""

from _compat import bridge
_module = bridge(__file__, 'build/build_trb1_v42.py', globals())
if __name__ == "__main__":
    _module.main()
