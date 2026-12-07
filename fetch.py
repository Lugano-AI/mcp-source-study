#!/usr/bin/env python3
"""Pin, download, verify and statically extract the selected packages.

Reads packages.txt (one package name per line). For each package, fetches the
registry document, pins dist-tags.latest with its tarball URL and integrity
hash, downloads the tarball, verifies the sha512 (and sha1 shasum) against the
registry metadata, and extracts the tarball into pkgs/<safe_name>/ with tarfile's
'data' filter. No npm install, no lifecycle scripts, no package code is ever
executed; the tarballs are only ever read as data.

A package whose lookup, download or hash verification fails is recorded with
status "error" and is not extracted; it is never zero-filled or substituted.

Usage: python3 -I fetch.py
"""
import base64, hashlib, json, pathlib, re, ssl, sys, tarfile, time, urllib.parse, urllib.request

try:
    import certifi
    CA_FILE = certifi.where()
except ImportError:
    CA_FILE = "/etc/ssl/cert.pem" if pathlib.Path("/etc/ssl/cert.pem").exists() else None
SSL_CTX = ssl.create_default_context(cafile=CA_FILE) if CA_FILE else ssl.create_default_context()

HERE = pathlib.Path(__file__).resolve().parent
SAMPLE = HERE / "sample"
PKGS = HERE / "pkgs"
TARBALLS = HERE / "tarballs"
RUN_DATE = "2026-12-07"

for d in (SAMPLE, PKGS, TARBALLS):
    d.mkdir(exist_ok=True)


def get(url, timeout=60):
    fetched_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    req = urllib.request.Request(url, headers={"User-Agent": "lugano-mcp-source-study-repro/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
            return resp.status, resp.read(), fetched_at
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:200], fetched_at
    except Exception as e:
        return 0, f"{type(e).__name__}: {e}"[:200].encode(), fetched_at


def verify(integrity, blob):
    """Return (ok, detail) comparing the registry integrity value to the blob."""
    if not integrity or "-" not in integrity:
        return False, "registry metadata has no integrity value"
    algo, _, b64 = integrity.partition("-")
    want = base64.b64decode(b64)
    got = hashlib.new(algo.replace("sha", "sha"), blob).digest() if algo.startswith("sha") else None
    if got is None:
        return False, f"unsupported integrity algorithm {algo}"
    return got == want, f"{algo} match={got == want}"


def main():
    names = [l.strip() for l in (HERE / "packages.txt").read_text().splitlines() if l.strip()]
    pins = []
    for name in names:
        safe = re.sub(r"[^A-Za-z0-9_.-]", "_", name)
        enc = urllib.parse.quote(name, safe="")
        rec = {"name": name, "run_date": RUN_DATE}
        status, body, reg_at = get(f"https://registry.npmjs.org/{enc}")
        rec["registry_fetched_at"], rec["registry_status"] = reg_at, status
        if status != 200:
            rec.update(status_="error", error=f"registry lookup HTTP {status}")
            rec["status"] = rec.pop("status_")
            pins.append(rec)
            continue
        meta = json.loads(body)
        version = (meta.get("dist-tags") or {}).get("latest")
        info = (meta.get("versions") or {}).get(version) or {}
        dist = info.get("dist") or {}
        rec.update(version=version, tarball_url=dist.get("tarball"), integrity=dist.get("integrity"),
                   shasum=dist.get("shasum"), pinned_at=reg_at)
        if not version or not dist.get("tarball") or not dist.get("integrity"):
            rec["status"] = "error"
            rec["error"] = "registry metadata missing version, tarball or integrity"
            pins.append(rec)
            continue
        tstatus, blob, t_at = get(dist["tarball"])
        rec["tarball_fetched_at"] = t_at
        if tstatus != 200:
            rec["status"] = "error"
            rec["error"] = f"tarball download HTTP {tstatus}"
            pins.append(rec)
            continue
        ok512, detail512 = verify(dist["integrity"], blob)
        rec["sha512_verified"] = ok512
        rec["sha512_detail"] = detail512
        rec["sha1_verified"] = None
        if dist.get("shasum"):
            got1 = hashlib.sha1(blob).hexdigest()
            rec["sha1_verified"] = got1 == dist["shasum"]
        if not ok512:
            rec["status"] = "error"
            rec["error"] = "sha512 mismatch against registry integrity; tarball replaced or corrupted"
            pins.append(rec)
            continue
        tgz = TARBALLS / f"{safe}-{version}.tgz"
        tgz.write_bytes(blob)
        rec["sha256"] = hashlib.sha256(blob).hexdigest()
        dest = PKGS / safe
        dest.mkdir(exist_ok=True)
        n_members = 0
        with tarfile.open(tgz, "r:gz") as tf:
            for m in tf:
                if not (m.name == "package" or m.name.startswith("package/")):
                    continue
            tf.extractall(dest, filter="data")
            n_members = len(tf.getmembers())
        rec["status"] = "ok"
        rec["tarball_file"] = str(tgz.relative_to(HERE))
        rec["members_extracted"] = n_members
        pins.append(rec)
        print(f"ok {name}@{version}", file=sys.stderr)
        time.sleep(0.2)
    out = {"run_date": RUN_DATE, "pins": pins,
           "ok": sum(1 for p in pins if p.get("status") == "ok"), "errors": [p for p in pins if p.get("status") != "ok"]}
    json.dump(out, open(SAMPLE / "pins.json", "w"), indent=1)
    print(json.dumps({"ok": out["ok"], "error_count": len(out["errors"]),
                      "errors": [p["name"] for p in out["errors"]]}, indent=1))


if __name__ == "__main__":
    main()
