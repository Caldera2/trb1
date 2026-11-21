"""Read MT5 HTML results and run journals without connecting to an account."""
from pathlib import Path
from html.parser import HTMLParser
from collections import Counter
import argparse
import json
import re


def read_text(path):
    data = Path(path).read_bytes()
    encoding = "utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    return data.decode(encoding, errors="replace")


class ReportParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = []
        self.row = []
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        elif tag in ("td", "th"):
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row:
            self.rows.append(self.row)
            self.row = []


def main():
    arg = argparse.ArgumentParser()
    arg.add_argument("report")
    arg.add_argument("journal")
    arg.add_argument("--output", default="checks/full_test_analysis.json")
    args = arg.parse_args()
    parser = ReportParser()
    parser.feed(read_text(args.report))
    fields = {}
    for row in parser.rows:
        for i, cell in enumerate(row[:-1]):
            if cell.endswith(":"):
                fields[cell[:-1]] = row[i + 1]
    text = read_text(args.journal)
    blocks = Counter(re.findall(r"BLOCK ([^\r\n]+)", text))
    ranges = re.findall(r"ORB\|([01])\|(\d{8}) range high=([\d.]+) low=([\d.]+)", text)
    accepted = [line for line in text.splitlines() if "] Accepted ORB|" in line]
    modifications = [line for line in text.splitlines() if "SL improved to" in line]
    time_closes = [line for line in text.splitlines() if "Close: session hard time exit" in line]
    issues = [line for line in text.splitlines() if re.search(
        r"failed|error|retcode=|mismatch|not found|no real ticks|real ticks absent|discarded|generated ticks",
        line, re.I)]
    relevant = [line for line in text.splitlines() if any(term in line.lower() for term in
        ("real ticks begin", "history ticks synchronized", "initial deposit", "final balance", "ticks,", "test passed"))]
    values = dict(re.findall(r"\b(Inp\w+)=(.*)", text))
    preset = dict(line.split("=", 1) for line in read_text("checks/ORB_Defaults_Check_20261021.set").splitlines()
                  if line and not line.startswith(";"))
    discrepancies = []
    for key, expected in preset.items():
        actual = values.get(key)
        if actual is None:
            discrepancies.append({"input": key, "expected": expected, "actual": None})
            continue
        actual = actual.strip()
        try:
            equal = float(actual) == float(expected)
        except ValueError:
            equal = actual == expected
        if not equal:
            discrepancies.append({"input": key, "expected": expected, "actual": actual})
    result = {
        "report_fields": fields,
        "block_counts": dict(blocks),
        "range_days": len(set((s, d) for s, d, hi, lo in ranges)),
        "ranges": ranges,
        "accepted_entries": accepted,
        "stop_modifications": modifications,
        "time_exits": time_closes,
        "issues": issues,
        "data_and_completion_lines": relevant,
        "input_discrepancies": discrepancies,
        "report_rows": parser.rows,
    }
    Path(args.output).write_text(json.dumps(result, indent=2), encoding="utf-8")
    for key in ("Expert", "Symbol", "Period", "Initial Deposit", "History Quality", "Bars", "Ticks",
                "Total Net Profit", "Profit Factor", "Equity Drawdown Maximal", "Balance Drawdown Maximal",
                "Total Trades", "Profit Trades (% of total)", "Loss Trades (% of total)",
                "Average profit trade", "Average loss trade"):
        print(f"{key}: {fields.get(key, 'FIELD NOT FOUND')}")
    print("Block counts:", dict(blocks))
    print("Range days:", result["range_days"])
    print("Accepted entries:", len(accepted), "SL modifications:", len(modifications), "time exits:", len(time_closes))
    print("Input discrepancies:", discrepancies)
    print("Journal issues:", len(issues))
    for line in relevant + issues:
        print(line)


if __name__ == "__main__":
    main()
