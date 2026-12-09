"""Compatibility entry point; implementation moved to build/build_trb1_research_observer.py"""

from _compat import bridge
_module = bridge(__file__, 'build/build_trb1_research_observer.py', globals())
if __name__ == "__main__":
    _module.main()
