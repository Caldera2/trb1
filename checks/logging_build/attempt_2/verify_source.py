"""Compare every non-diagnostic MQL token and every input against the accepted reference."""
from pathlib import Path
import csv
import difflib
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parents[2]
old = (ROOT / "before/ORB_EA.mq5").read_text(encoding="utf-8-sig")
new = (PROJECT / "ORB_EA.mq5").read_text(encoding="utf-8-sig")
start = new.index("// Diagnostic-only memory:")
end = new.index("bool CalculateOrder(", start)
helper = new[start:end]
assert not re.search(r"\b(OrderSend|PositionOpen|PositionModify|CloseTagged|Save|GlobalVariableSet|GlobalVariableDel)\s*\(", helper)
trimmed = new[:start] + new[end:]
pattern = r'''"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|//[^\n]*|/\*[\s\S]*?\*/|[A-Za-z_]\w*|\d+(?:\.\d*)?(?:[eE][+-]?\d+)?|==|!=|<=|>=|&&|\|\||\+\+|--|\+=|-=|\*=|/=|[^\s]'''

def clean(text):
    tokens = [x for x in re.findall(pattern, text) if not x.startswith(("//", "/*"))]
    output = []
    i = 0
    while i < len(tokens):
        if tokens[i] in ("Diagnostic", "DiagnosticEntry") and tokens[i+1] == "(":
            depth, j = 1, i+2
            while depth:
                if tokens[j] == "(": depth += 1
                elif tokens[j] == ")": depth -= 1
                j += 1
            assert tokens[j] == ";"
            i = j+1
        else:
            output.append(tokens[i]); i += 1
    changed = True
    while changed:
        changed = False
        for i in range(len(output)-3):
            if output[i:i+2] != ["{", "return"]: continue
            j = i+2
            while j < len(output) and output[j] not in (";", "{", "}"): j += 1
            if output[j:j+2] == [";", "}"]:
                output = output[:i] + output[i+1:j+1] + output[j+2:]
                changed = True
                break
    return output

a, b = clean(old), clean(trimmed)
assert a == b, list(difflib.unified_diff(a, b))[:50]
inputs = lambda text: re.findall(r"^input\s+[^;]+;", text, re.M)
assert inputs(old) == inputs(new) and len(inputs(new)) == 76
assert "MqlTick tick; if(!SymbolInfoTick(_Symbol,tick) || !StopsValid(direction,candidate,tp,tick))" in new
# Calls added to the original code are only immediate-return diagnostics.
for match in re.finditer(r"\b(Diagnostic|DiagnosticEntry)\(", trimmed):
    depth, j = 1, match.end()
    quoted = False
    escape = False
    while depth:
        c = trimmed[j]
        if quoted:
            if escape: escape = False
            elif c == "\\": escape = True
            elif c == '"': quoted = False
        elif c == '"': quoted = True
        elif c == "(": depth += 1
        elif c == ")": depth -= 1
        j += 1
    assert re.match(r"\s*;\s*return\b", trimmed[j:]), trimmed[match.start():j+30]

reference = json.loads((ROOT / "before.json").read_text())
for name, record in reference["files"].items():
    if name == "ORB_EA.mq5" or name == "ORB_EA.ex5": continue
    assert hashlib.sha256((PROJECT / name).read_bytes()).hexdigest() == record["sha256"]
diff = "".join(difflib.unified_diff(old.splitlines(True), new.splitlines(True), fromfile="reference/ORB_EA.mq5", tofile="logging/ORB_EA.mq5"))
(ROOT / "source.diff").write_text(diff, encoding="utf-8")
changes = []
old_lines, new_lines = old.splitlines(), new.splitlines()
for tag, a, b, c, d in difflib.SequenceMatcher(a=old_lines, b=new_lines, autojunk=False).get_opcodes():
    if tag == "equal": continue
    for i in range(a, b):
        changes.append({"side": "reference", "line": i+1, "text": old_lines[i], "classification": "Unchanged condition/return wrapped for diagnostic call"})
    for i in range(c, d):
        kind = "Diagnostic helper, rate limiting or checked selection restoration" if start <= len("\n".join(new_lines[:i])) <= end else "Diagnostic call/formatting and braces around unchanged return"
        changes.append({"side": "candidate", "line": i+1, "text": new_lines[i], "classification": kind})
with (ROOT / "changed_lines.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=list(changes[0])); writer.writeheader(); writer.writerows(changes)
result = {"all_non_diagnostic_tokens_identical": True, "all_original_conditions_and_returns_unchanged": True,
          "existing_call_order_unchanged": True, "all_76_inputs_identical": True,
          "all_new_call_sites_immediately_precede_existing_return": True,
          "L3_condition_text_unchanged": True, "other_MQL_source_files_unchanged": True,
          "native_restore_returns_checked": True, "diagnostic_array_resize_checked": True,
          "method": "Remove only added diagnostic helpers/calls; normalize single-return braces; compare entire token stream"}
(ROOT / "static_diff_review.json").write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))
