"""Six predeclared lower-risk native tests; strategy and demo remain unchanged."""
from pathlib import Path
import datetime as dt
import json
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE))
import study

LEVELS = ("0.1", "0.25")


def folder(level, symbol):
    return HERE / "risk_scaling" / level.replace(".", "p") / symbol


def prepare():
    if (HERE / "prepared.json").exists():
        raise RuntimeError("Already prepared; registration is immutable")
    study.frozen_verify()
    study.disk_check()
    for name, expected in study.EXPECTED.items():
        sub = "MQL5/Include" if name.endswith(".mqh") else "MQL5/Experts"
        study.verify(study.TERMINAL / sub / name, expected)
    registration = f"""# Lower-risk study registration

Registered UTC: {dt.datetime.now(dt.timezone.utc).isoformat()}

User request: more backtests to reduce money lost; user delegated the choice and said not to change the strategy. Chosen mechanism: lower only InpRiskPercent. No demo/live change, no source/build change, no change to filters, entries, SL/TP, BE, exits or guard rules.

Exactly six native cases: 0.1% and 0.25% x EURUSD, GBPUSD, USDJPY. Frozen EX5 SHA-256 {study.EXPECTED['ORB_EA.ex5']}. All 76 frozen inputs retained except risk. $1,000 initial deposit; M5; real ticks; 22 July-20 October 2026 inclusive, ToDate 21 October exclusive; leverage 1:1000; verbosity 2; no optimization, visual or forward mode. One run per case; no iterative tuning. Use the completed 0.5% runs as the control rather than rerun them.

Hypothesis: smaller planned exposure reduces money at risk; it does not improve the entry/exit rules or prove an edge. Planned SL budgets at initial equity are $1 (0.1%), $2.50 (0.25%) and $5 (control). Actual filled losses can exceed these plans. Broker minimum volume may make some setups untradable. Report native net, equity drawdown in dollars/percent, worst realized trade/day, trade count, baseline entries retained/missing/new, and minimum-volume blocks. Reduced trade coverage must be disclosed; zero entries cannot earn a low-loss success claim. These dates have already been examined; do not present this as out-of-sample validation.

Compare both levels completely with the fixed control, then stop. Do not change a setting after inspecting results. Original research registration and outputs remain intact. Existing audit defects remain open; this study does not repair or validate their fault conditions.
"""
    (HERE / "PREREGISTRATION.md").write_text(registration, encoding="utf-8")
    study.save(HERE / "preregistration_hash.json", {"sha256": study.digest(HERE / "PREREGISTRATION.md"), "registered_UTC": study.stamp()})
    cases = []
    for level in LEVELS:
        for symbol in study.SYMBOLS:
            out = folder(level, symbol)
            out.mkdir(parents=True, exist_ok=False)
            source = study.FROZEN_SETS / f"ORB_{symbol}_DEMO.set"
            raw = source.read_bytes()
            old_token = "InpRiskPercent=0.5".encode("utf-16-le")
            if raw.count(old_token) != 1:
                raise RuntimeError("Expected a unique frozen risk input")
            changed = raw.replace(old_token, ("InpRiskPercent=" + level).encode("utf-16-le"))
            a, b = study.inputs(raw.decode("utf-16")), study.inputs(changed.decode("utf-16"))
            differences = {k:{"before":a.get(k),"after":b.get(k)} for k in a.keys() | b.keys() if a.get(k)!=b.get(k)}
            if len(a)!=76 or len(b)!=76 or set(differences)!={"InpRiskPercent"}:
                raise RuntimeError("Unexpected input difference")
            preset = f"risk_{level.replace('.', 'p')}_{symbol}.set"
            (out / preset).write_bytes(changed)
            study.copy(out / preset, study.TERMINAL / "MQL5/Profiles/Tester" / preset)
            (out / "tester.ini").write_text(study.settings_config(level, symbol, preset), encoding="utf-16")
            study.save(out / "input_diff.json", {"input_count":76,"changes":differences,"preset_sha256":study.digest(out / preset)})
            cases.append({"risk_pct":level,"symbol":symbol})
    study.save(HERE / "prepared.json", {"prepared_UTC":study.stamp(),"cases":cases,"baseline":str(BASE / 'risk_scaling/0p5'),"frozen_build":study.EXPECTED['ORB_EA.ex5']})
    print("Prepared six lower-risk cases; frozen strategy unchanged.", flush=True)


def run():
    expected = json.loads((HERE / "preregistration_hash.json").read_text())["sha256"]
    if not (HERE / "before.json").exists():
        live_files = [study.LIVE / "MQL5/Experts/ORB_EA.ex5", study.LIVE / "MQL5/Experts/ORB_EA.mq5"]
        study.save(HERE / "before.json", {"observed_UTC":study.stamp(), "processes":study.processes(),
                   "live_files":{str(p):study.digest(p) for p in live_files}})
    for level in LEVELS:
        for symbol in study.SYMBOLS:
            out = folder(level, symbol)
            if (out / "completion.json").exists():
                value=json.loads((out / "completion.json").read_text())
                if value["state"]!="exited" or not value["report_exists"]:
                    raise RuntimeError("Retained incomplete case; no automatic rerun")
                continue
            study.verify(HERE / "PREREGISTRATION.md", expected)
            study.run_case(level, symbol)
    print("All six lower-risk native cases completed.", flush=True)


if __name__ == "__main__":
    # Override only this process's orchestration. No existing source or registration edits.
    study.run_folder = folder
    study.LEVELS = LEVELS
    if sys.argv[1:] == ["prepare"]:
        prepare()
    elif sys.argv[1:] == ["run"]:
        run()
    else:
        raise SystemExit("Use prepare or run")
