"""Use the existing native tester without closing MT5 or touching trading charts."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parent
CHECKS = ROOT.parents[1]
sys.path.insert(0, str(CHECKS / "basket_run"))
sys.path.insert(0, str(CHECKS / "restart"))
import run_checks
run_checks.ROOT = ROOT
if sys.argv[1] == "harness":
    run_checks.run("EURUSD", True)
else:
    run_checks.run(sys.argv[1])
