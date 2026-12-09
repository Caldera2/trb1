$ErrorActionPreference = 'Stop'
python -m compileall -q tools tests monitoring
if ($LASTEXITCODE -ne 0) { throw 'Python compilation failed.' }
python -m unittest discover -s tests
if ($LASTEXITCODE -ne 0) { throw 'Offline regression tests failed.' }
python tools/check_documentation_links.py
if ($LASTEXITCODE -ne 0) { throw 'Documentation link validation failed.' }
python -m json.tool checks/forward_demo/CAPITAL_RISK_CONFIG.json | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Capital configuration JSON is invalid.' }
python -m json.tool checks/forward_demo/APPROVAL_TEMPLATE.json | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Approval template JSON is invalid.' }
