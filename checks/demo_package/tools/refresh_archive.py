"""Refresh delivery checksums/ZIP only; no document generation or MT5 interaction."""
import hashlib
import json
import zipfile
from pathlib import Path


def main():
    base=Path(__file__).resolve().parent.parent
    files=[p for p in base.rglob("*") if p.is_file()
           and "history" not in p.relative_to(base).parts and "__pycache__" not in p.parts
           and p.suffix!=".pyc" and p.name not in ("SHA256SUMS.json","ORB_DEMO_PACKAGE.zip")]
    checksums={p.relative_to(base).as_posix():{"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"bytes":p.stat().st_size}
               for p in sorted(files)}
    sums=base/"SHA256SUMS.json"
    sums.write_text(json.dumps(checksums,indent=2)+"\n",encoding="utf-8")
    files.append(sums)
    destination=base/"ORB_DEMO_PACKAGE.zip"
    with zipfile.ZipFile(destination,"w",compression=zipfile.ZIP_DEFLATED) as output:
        for path in files:
            output.write(path,path.relative_to(base).as_posix())
    with zipfile.ZipFile(destination) as result:
        assert result.testzip() is None
        for name,item in checksums.items():
            assert hashlib.sha256(result.read(name)).hexdigest()==item["sha256"]
    print(json.dumps({"files":len(files),"bytes":destination.stat().st_size,
                      "archive_sha256":hashlib.sha256(destination.read_bytes()).hexdigest()}))


if __name__=="__main__":
    main()
