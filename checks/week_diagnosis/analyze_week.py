"""Summarize actual EA tester logs and native MT5 reports for isolation runs."""
from collections import Counter
from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from analyze_tester import ReportParser, read_text


def main():
    results = {}
    defaults = dict(line.split("=", 1) for line in read_text(ROOT.parent / "ORB_Defaults_Check_20261021.set").splitlines())
    for path in sorted(ROOT.glob("*_agent.log")):
        case = path.name.removesuffix("_agent.log")
        text = read_text(path)
        assert "Test passed" in text, case
        assert "from 2026.10.12 00:00 to 2026.10.17 00:00" in text, case
        actual = dict((k, v.strip()) for k, v in re.findall(r"\b(Inp\w+)=(.*)", text))
        expected = dict(line.split("=", 1) for line in read_text(ROOT / (case + ".set")).splitlines())
        assert len(expected) == 76
        mismatches = []
        for key, value in expected.items():
            found = actual.get(key)
            try:
                equal = float(found) == float(value)
            except (ValueError, TypeError):
                equal = found == value
            if not equal:
                mismatches.append([key, value, found])
        assert not mismatches, (case, mismatches)
        ranges = re.findall(r"ORB\|0\|(\d{8}) range high=([\d.]+) low=([\d.]+)", text)
        assert len(ranges) == 5, (case, ranges)
        accepted = re.findall(r"Accepted ORB\|[^\r\n]+", text)
        issues = [line for line in text.splitlines() if re.search(r"failed|error|retcode=|mismatch|real ticks absent|discarded", line, re.I)]
        parser = ReportParser()
        fields = {}
        report = ROOT / (case + ".htm")
        if report.exists():
            parser.feed(read_text(report))
            for row in parser.rows:
                for i, cell in enumerate(row[:-1]):
                    if cell.endswith(":"):
                        fields[cell[:-1]] = row[i + 1]
            assert fields["Total Trades"] == "0", (case, fields)
            assert fields["Total Deals"] == "0", (case, fields)
            assert fields["History Quality"] == "100% real ticks", (case, fields)
        results[case] = {
            "tester_input_changes_from_source_defaults": {k: v for k, v in expected.items() if v != defaults[k]},
            "all_76_inputs_match_preset": not mismatches,
            "pass_counts": dict(Counter(re.findall(r"PASS ([^\r\n]+)", text))),
            "block_counts": dict(Counter(re.findall(r"BLOCK ([^\r\n]+)", text))),
            "ranges": ranges,
            "accepted_entries": accepted,
            "execution_issues": issues,
            "completion_lines": [line for line in text.splitlines() if any(s in line for s in ("final balance", "ticks,", "Test passed"))],
            "native_report_fields": fields,
        }
        print(case, "ranges", len(ranges), "accepted", len(accepted), "blocks", results[case]["block_counts"])
    (ROOT / "analysis.json").write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
