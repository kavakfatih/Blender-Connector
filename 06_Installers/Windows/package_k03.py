"""Build an allowlisted K03 offline validation ZIP, verify its hashes and extract for CI."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import zipfile

VERSION = "0.0.13-k03-test"
ROOT = Path(__file__).resolve().parents[2]
NAME = "BlenderConnector_K03_Windows_v" + VERSION
ADDON = "04_Blender_Addon/blender_connector/"
FILES = (
    "BlenderConnectorK03Test.exe", "Test-K03Package.ps1", "K03_PACKAGE.md",
    *(ADDON + name for name in ("__init__.py","bridge.py","snapshot.py","pilot_host.py",
        "write_gate.py","write_http.py","write_transport.py","k02_host.py")),
    "05_Tests/k02_blender_smoke.py", "05_Tests/k03_blender_stdio_smoke.py",
)
MANIFEST = "manifest.json"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def build(exe, out, commit):
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("invalid source commit")
    out.mkdir(parents=True, exist_ok=True)
    blobs = {}
    for name in FILES:
        source = exe if name.endswith(".exe") else ROOT / (
            "06_Installers/Windows/" + name if "/" not in name else name)
        if not source.is_file() or source.is_symlink():
            raise ValueError("missing regular package file")
        blobs[name] = source.read_bytes()
    manifest = {"version":VERSION,"source_commit":commit,"mode":"headless-test-only",
                "files":{name:sha(blob) for name,blob in blobs.items()}}
    archive = out / (NAME+".zip")
    digest = out / (NAME+".sha256")
    if archive.exists() or digest.exists():
        raise ValueError("refuse overwrite")
    with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for name,blob in blobs.items():
            z.writestr(name,blob)
        z.writestr(MANIFEST,json.dumps(manifest,sort_keys=True,indent=2)+"\n")
    digest.write_text(sha(archive.read_bytes())+"\n",encoding="ascii")
    return archive, digest


def extract(archive, digest, target):
    expected = digest.read_text(encoding="ascii").strip()
    if not re.fullmatch(r"[0-9a-f]{64}",expected) or sha(archive.read_bytes()) != expected:
        raise ValueError("archive digest mismatch")
    if target.exists():
        raise ValueError("fresh extraction directory required")
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        if sorted(names) != sorted((*FILES,MANIFEST)):
            raise ValueError("unexpected archive members")
        manifest = json.loads(z.read(MANIFEST))
        if (set(manifest) != {"version","source_commit","mode","files"} or manifest["version"]!=VERSION
                or manifest["mode"]!="headless-test-only" or not re.fullmatch(r"[0-9a-f]{40}",manifest["source_commit"])
                or set(manifest["files"])!=set(FILES)):
            raise ValueError("invalid manifest")
        for name in FILES:
            if sha(z.read(name)) != manifest["files"][name]:
                raise ValueError("file digest mismatch")
        # Every member is an exact allowlisted portable path; never use extractall.
        target.mkdir(parents=True)
        try:
            for name in (*FILES,MANIFEST):
                dest = target / name
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(z.read(name))
        except Exception:
            shutil.rmtree(target)
            raise
    print("K03_ARCHIVE_SHA256",expected)
    print("K03_PACKAGE_VERIFIED",VERSION,manifest["source_commit"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--exe",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--commit",required=True)
    p.add_argument("--extract",required=True,type=Path)
    args = p.parse_args()
    archive,digest = build(args.exe,args.out,args.commit)
    extract(archive,digest,args.extract)
