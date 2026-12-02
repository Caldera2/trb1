"""Back up non-secret workspace files to content-addressed private release parts.

No local archive is written. gh's credential stays in memory. This does not
delete files, change MT5, or execute any trading function.
"""
from __future__ import annotations

import argparse
import gc
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "checks/github_backup_2026-12-02/state"
REPO = "Caldera2/trb1"
TAG = "snapshot-2026-12-02"
TEXT = {".py", ".ps1", ".mq5", ".mqh", ".json", ".ini", ".md", ".txt", ".log", ".csv", ".yaml", ".yml", ".body", ".before", ".bat", ".cmd", ".set", ".htm", ".html", ".chr"}
SECRET = re.compile(rb"gh[pousr]_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{40,}|sk-(?:proj-)?[A-Za-z0-9_-]{35,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----")
TERMINALS = {"terminal", "atomic_terminal", "isolated_terminal", "detail_terminal", "research_terminal"}


def dump(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def excluded(rel: Path) -> str | None:
    parts = [p.lower() for p in rel.parts]
    if parts[0] == ".git": return "Git internals; reachable history is preserved by git push"
    if parts[:3] == ["checks", "github_backup_2026-12-02", "state"]: return "Backup control metadata (published separately)"
    if "__pycache__" in parts: return "Rebuildable Python cache"
    if "ebwebview" in parts: return "Browser cache and authentication state"
    if rel.name.lower().startswith(".env") or rel.suffix.lower() in {".key", ".pem", ".pfx", ".p12"}: return "Credential/key configuration"
    if any(p in TERMINALS for p in parts) and any(p in {"config", "mail", "mailbox", "certificates", "certs"} for p in parts): return "MT5 account/private configuration"
    return None


def inventory() -> None:
    entries, omitted, objects = [], [], {}
    total = 0
    for folder, dirs, files in os.walk(ROOT):
        for name in list(dirs):
            rel = (Path(folder) / name).relative_to(ROOT)
            reason = excluded(rel)
            if reason:
                omitted.append({"path": rel.as_posix() + "/", "reason": reason})
                dirs.remove(name)
        for name in sorted(files):
            path = Path(folder) / name
            rel = path.relative_to(ROOT)
            reason = excluded(rel)
            if reason:
                omitted.append({"path": rel.as_posix(), "reason": reason}); continue
            before = path.stat()
            digest = hashlib.sha256()
            tail = b""
            with path.open("rb") as source:
                for block in iter(lambda: source.read(1024 * 1024), b""):
                    digest.update(block)
                    if path.suffix.lower() in TEXT and SECRET.search(tail + block):
                        raise RuntimeError(f"Secret-like content requires review: {rel}")
                    tail = block[-256:]
            after = path.stat()
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise RuntimeError(f"File changed while snapshotting: {rel}")
            sha = digest.hexdigest()
            entries.append({"path": rel.as_posix(), "size": after.st_size, "sha256": sha, "mtime_ns": after.st_mtime_ns})
            objects.setdefault(sha, rel.as_posix())
            total += after.st_size
    result = {"schema": 1, "repo": REPO, "tag": TAG, "snapshot_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "files": entries, "objects": objects, "excluded": omitted, "logical_bytes": total}
    dump(STATE / "inventory.json", result)
    unique_bytes = sum((ROOT / rel).stat().st_size for rel in objects.values())
    print(json.dumps({"files": len(entries), "unique_objects": len(objects), "logical_gib": round(total / 1024**3, 3), "unique_gib": round(unique_bytes / 1024**3, 3), "omitted_groups": len(omitted)}), flush=True)


def session():
    import requests
    token = subprocess.check_output(["gh", "auth", "token"], text=True).strip()
    s = requests.Session()
    s.headers.update({"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    return s


def api(s, method, url, **kwargs):
    # urllib3 also uses this socket timeout while sending the request body.
    # Large release parts can take several minutes over a phone hotspot.
    if method == "POST" and url.startswith("https://uploads.github.com/"):
        # A file-like body lets urllib3 send small blocks instead of one huge
        # SSL sendall, and a fresh connection avoids stale upload keep-alives.
        body = kwargs.pop("data")
        headers = dict(kwargs.pop("headers", {}))
        headers.update({"Connection": "close", "Content-Length": str(len(body))})
        with type(s)() as fresh:
            fresh.headers.update(s.headers)
            response = fresh.request(method, url, data=io.BytesIO(body), headers=headers, timeout=(600, 600), **kwargs)
    else:
        response = s.request(method, url, timeout=(600, 600), **kwargs)
    if not response.ok:
        raise RuntimeError(f"GitHub {method} failed: HTTP {response.status_code}, {response.text[:300]}")
    return response.json()


def upload(commit: str) -> None:
    inv = json.loads((STATE / "inventory.json").read_text(encoding="utf-8"))
    s = session()
    repo_url = f"https://api.github.com/repos/{REPO}"
    metadata = api(s, "GET", repo_url)
    if metadata.get("private") is not True: raise RuntimeError("Backup repository must remain private")
    progress_path = STATE / "upload_progress.json"
    if progress_path.exists():
        progress = json.loads(progress_path.read_text(encoding="utf-8"))
        if progress["commit"] != commit: raise RuntimeError("Do not mix backup commits")
        release = api(s, "GET", repo_url + "/releases/" + str(progress["release_id"]))
    else:
        release = api(s, "POST", repo_url + "/releases", json={"tag_name": TAG, "target_commitish": commit, "name": "trb1 workspace backup — 2 December 2026", "body": "Private sanitized backup. Source/reports are in Git. Release ZIP parts contain deduplicated binary/history objects; backup_manifest.json maps objects to original paths. Restore with tools/restore_release_backup.py. Excludes credential configuration, browser login caches, rebuildable Python cache and Git internals. This does not run or deploy MT5.", "draft": True})
        progress = {"commit": commit, "release_id": release["id"], "parts": [], "object_parts": {}}
        dump(progress_path, progress)
    upload_url = release["upload_url"].split("{", 1)[0]
    assets = {a["name"]: a for a in api(s, "GET", repo_url + f"/releases/{release['id']}/assets?per_page=100")}

    def send(name, payload, content_type):
        sha = hashlib.sha256(payload).hexdigest()
        if name in assets:
            asset = assets[name]
        else:
            asset = api(s, "POST", upload_url, params={"name": name}, data=payload, headers={"Content-Type": content_type})
            assets[name] = asset
        if asset.get("state") != "uploaded" or asset.get("size") != len(payload) or asset.get("digest") != "sha256:" + sha:
            raise RuntimeError(f"Remote digest/size/state mismatch: {name}")
        return {"name": name, "id": asset["id"], "size": len(payload), "sha256": sha, "url": asset["browser_download_url"]}

    remaining = [(sha, rel) for sha, rel in inv["objects"].items() if sha not in progress["object_parts"]]
    while remaining:
        number = len(progress["parts"]) + 1
        buffer = io.BytesIO()
        written = []
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as archive:
            while remaining:
                sha, rel = remaining.pop(0)
                actual = hashlib.sha256()
                with (ROOT / rel).open("rb") as source, archive.open("objects/" + sha, "w", force_zip64=True) as target:
                    for block in iter(lambda: source.read(1024 * 1024), b""):
                        actual.update(block); target.write(block)
                if actual.hexdigest() != sha: raise RuntimeError(f"Source changed since inventory: {rel}")
                written.append(sha)
                if buffer.tell() >= 64 * 1024**2: break
        payload = buffer.getvalue()
        name = f"trb1-objects-{number:03d}.zip"
        print(f"Uploading {name}: {len(payload)/1024**2:.1f} MiB, {len(written)} objects", flush=True)
        part = send(name, payload, "application/zip")
        progress["parts"].append(part)
        for sha in written: progress["object_parts"][sha] = name
        dump(progress_path, progress)
        print(f"Verified {name}: server SHA-256 matches; {len(progress['object_parts'])}/{len(inv['objects'])} objects", flush=True)
        del payload, buffer
        gc.collect()
    manifest = {k: v for k, v in inv.items() if k != "objects"}
    manifest.update({"git_commit": commit, "parts": progress["parts"], "object_parts": progress["object_parts"]})
    payload = (json.dumps(manifest, separators=(",", ":")) + "\n").encode()
    manifest_asset = send("backup_manifest.json", payload, "application/json")
    remote = api(s, "GET", repo_url + f"/releases/{release['id']}/assets?per_page=100")
    lookup = {x["name"]: x for x in remote}
    for part in progress["parts"] + [manifest_asset]:
        item = lookup[part["name"]]
        if item.get("digest") != "sha256:" + part["sha256"] or item["size"] != part["size"]: raise RuntimeError("Final remote verification failed")
    if set(progress["object_parts"]) != set(inv["objects"]): raise RuntimeError("Incomplete object coverage")
    published = api(s, "PATCH", repo_url + f"/releases/{release['id']}", json={"draft": False})
    verification = {"status": "VERIFIED", "repo_private": True, "release_url": published["html_url"], "tag": TAG, "git_commit": commit, "files": len(inv["files"]), "logical_bytes": inv["logical_bytes"], "unique_objects": len(inv["objects"]), "uploaded_bytes": sum(x["size"] for x in progress["parts"]), "parts": progress["parts"], "manifest_asset": manifest_asset, "verification": "Every object rehashed while archiving; every uploaded ZIP and manifest matched GitHub's server SHA-256 and size; complete object coverage checked.", "excluded": inv["excluded"]}
    dump(STATE / "verification.json", verification)
    print(json.dumps({k: v for k, v in verification.items() if k not in {"parts", "excluded"}}, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--inventory", action="store_true")
    parser.add_argument("--upload", action="store_true")
    parser.add_argument("--commit")
    args = parser.parse_args()
    if args.inventory: inventory()
    if args.upload:
        if not args.commit: parser.error("--commit is required")
        upload(args.commit)
