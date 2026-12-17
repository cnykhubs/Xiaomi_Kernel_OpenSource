#!/usr/bin/env python3
"""Mirror selected public GitLab dump images at one resolved revision."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://gitlab.com/api/v4"
PROJECT = "Android-Dumps/poco/surya"
REF = "V14.0.1.0.SJGMIXM"
NAMES = ("boot.img", "dtbo.img", "dtb.img", "vendor_boot.img")
# GitHub rejects ordinary Git objects >= 100 MiB. Keep a safety margin.
MAX_BYTES = 90 * 1024 * 1024
DEST = Path("stock-dump") / REF


def request(path, query=None):
    url = API + path
    if query:
        url += "?" + urllib.parse.urlencode(query)
    req = urllib.request.Request(url, headers={"User-Agent": "surya-stock-mirror/1"})
    for attempt in range(4):
        try:
            return urllib.request.urlopen(req, timeout=120)
        except urllib.error.HTTPError as exc:
            if exc.code != 429 or attempt == 3:
                raise
            retry_after = exc.headers.get("Retry-After", "")
            delay = min(int(retry_after), 60) if retry_after.isdigit() else 10 * (2 ** attempt)
            print("GitLab returned HTTP 429; retrying in", delay, "seconds", flush=True)
            time.sleep(delay)


def json_request(path, query=None):
    with request(path, query) as response:
        data = json.load(response)
        next_page = response.headers.get("X-Next-Page", "")
    return data, next_page


def run():
    project = "/projects/" + urllib.parse.quote(PROJECT, safe="")
    commit, _ = json_request(project + "/repository/commits/" + urllib.parse.quote(REF, safe=""))
    revision = commit["id"]
    if len(revision) != 40 or any(c not in "0123456789abcdef" for c in revision):
        raise ValueError("Unexpected GitLab commit ID")
    print("Resolved dump ref", REF, "to", revision, flush=True)
    found = {name: [] for name in NAMES}
    page = "1"
    while page:
        entries, next_page = json_request(project + "/repository/tree", {
            "ref": revision, "recursive": "true", "per_page": 100, "page": page,
        })
        for entry in entries:
            if entry.get("type") == "blob" and entry.get("name") in found:
                found[entry["name"]].append(entry["path"])
        if next_page and (not next_page.isdigit() or int(next_page) <= int(page)):
            raise ValueError("Invalid GitLab pagination")
        # Some GitLab installations omit pagination headers.
        page = next_page or (str(int(page) + 1) if len(entries) == 100 else "")
    for name, paths in found.items():
        print(name + ": " + (", ".join(paths) if paths else "not found"), flush=True)
        if len(paths) > 1:
            raise ValueError("Multiple candidates for " + name + "; select manually")
    if not found["boot.img"]:
        raise ValueError("boot.img not found in this dump revision; nothing was mirrored")
    DEST.mkdir(parents=True, exist_ok=True)
    manifest = {"project": PROJECT, "ref": REF, "commit": revision, "files": []}
    for name, paths in found.items():
        if not paths:
            continue
        source = paths[0]
        path = project + "/repository/files/" + urllib.parse.quote(source, safe="") + "/raw"
        target = DEST / name
        temporary = DEST / (name + ".part")
        digest = hashlib.sha256()
        size = 0
        try:
            with request(path, {"ref": revision}) as response, temporary.open("wb") as out:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > MAX_BYTES:
                        raise ValueError(name + " exceeds the 90 MiB Git safety limit")
                    digest.update(chunk)
                    out.write(chunk)
            with temporary.open("rb") as f:
                header = f.read(128)
            if not header or header.startswith(b"version https://git-lfs.github.com/spec/v1"):
                raise ValueError(name + " is empty or an unresolved Git LFS pointer")
            if name == "boot.img" and not header.startswith(b"ANDROID!"):
                raise ValueError("boot.img does not have an Android boot image header")
            if name == "vendor_boot.img" and not header.startswith(b"VNDRBOOT"):
                raise ValueError("vendor_boot.img does not have an Android vendor boot header")
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)
        manifest["files"].append({"source_path": source, "name": name,
                                  "size": size, "sha256": digest.hexdigest()})
        print("Downloaded", source, "->", target, size, "bytes", flush=True)
    (DEST / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    try:
        run()
    except (urllib.error.URLError, OSError, ValueError, KeyError) as exc:
        message = "Stock mirror failed: " + str(exc)
        print(message, file=sys.stderr)
        if os.environ.get("GITHUB_ACTIONS") == "true":
            escaped = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
            print("::error::" + escaped, flush=True)
        sys.exit(1)
