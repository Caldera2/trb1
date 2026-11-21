"""Archive a named official public source; no terminal integration."""
import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ALLOWED = {"ons.gov.uk", "ec.europa.eu", "ecb.europa.eu", "destatis.de", "bankofengland.co.uk", "boj.or.jp", "stat.go.jp", "bls.gov", "bea.gov", "federalreserve.gov"}


def fetch(name, url):
    host = urllib.parse.urlparse(url).hostname or ""
    if not any(host == domain or host.endswith("."+domain) for domain in ALLOWED):
        raise RuntimeError("Not a named official source")
    if not name.replace("_", "").replace("-", "").isalnum():
        raise RuntimeError("Unsafe snapshot name")
    target = ROOT / "sources"
    target.mkdir(parents=True, exist_ok=True)
    metadata = {"url": url, "retrieved_utc": datetime.now(timezone.utc).isoformat()}
    path = target / (name + ".body")
    meta = target / (name + ".json")
    if path.exists() and meta.exists():
        return json.loads(meta.read_text())
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "text/html,application/json,application/xml,text/calendar,*/*"})
        with urllib.request.urlopen(request, timeout=20) as response:
            raw = response.read()
            metadata.update(status=response.status, response_url=response.url, content_type=response.headers.get("Content-Type"),
                            bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(), snapshot=path.name)
            path.write_bytes(raw)
    except (urllib.error.URLError, TimeoutError) as error:
        metadata.update(status=getattr(error, "code", "ERROR"), error=str(error), snapshot=None)
    meta.write_text(json.dumps(metadata, indent=2)+"\n", encoding="utf-8")
    return metadata


if __name__ == "__main__":
    print(json.dumps(fetch(sys.argv[1], sys.argv[2]), indent=2))
