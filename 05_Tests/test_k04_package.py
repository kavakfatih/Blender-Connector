"""Offline archive builder tests using a dummy executable (not frozen evidence)."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import warnings
import zipfile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("package_k04", ROOT/"06_Installers/Windows/package_k04.py")
pkg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pkg)


class K04PackageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.exe = self.root/"dummy.exe"
        self.exe.write_bytes(b"dummy synthetic package test")
        self.arc,self.digest = pkg.build(self.exe,self.root/"dist","a"*40)

    def rehash(self):
        self.digest.write_text(hashlib.sha256(self.arc.read_bytes()).hexdigest()+"\n",encoding="ascii")

    def test_roundtrip_exact_allowlist(self):
        dest = self.root/"extract"
        pkg.extract(self.arc,self.digest,dest)
        self.assertEqual({p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file()},
                         set(pkg.FILES)|{pkg.MANIFEST})
        self.assertEqual((dest/"BlenderConnectorK04Candidate.exe").read_bytes(),self.exe.read_bytes())
        self.assertEqual(json.loads((dest/pkg.MANIFEST).read_text())["source_commit"],"a"*40)
        with self.assertRaisesRegex(ValueError,"fresh extraction"):
            pkg.extract(self.arc,self.digest,dest)

    def test_outer_tamper_refused(self):
        with self.arc.open("ab") as f:
            f.write(b"tamper")
        target = self.root/"extract"
        with self.assertRaisesRegex(ValueError,"archive digest mismatch"):
            pkg.extract(self.arc,self.digest,target)
        self.assertFalse(target.exists())

    def test_extra_and_traversal_members_refused(self):
        with zipfile.ZipFile(self.arc,"a") as z:
            z.writestr("../outside.txt","unsafe")
        self.rehash()
        with self.assertRaisesRegex(ValueError,"unexpected archive members"):
            pkg.extract(self.arc,self.digest,self.root/"extract")
        self.assertFalse((self.root/"outside.txt").exists())

    def test_duplicate_member_refused(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore",UserWarning)
            with zipfile.ZipFile(self.arc,"a") as z:
                z.writestr(pkg.FILES[0],b"duplicate")
        self.rehash()
        with self.assertRaisesRegex(ValueError,"unexpected archive members"):
            pkg.extract(self.arc,self.digest,self.root/"extract")

    def test_inner_hash_tamper_refused_even_with_new_zip_digest(self):
        with zipfile.ZipFile(self.arc) as z:
            members = {name:z.read(name) for name in z.namelist()}
        members[pkg.FILES[0]] = b"modified"
        with zipfile.ZipFile(self.arc,"w") as z:
            for name,data in members.items():
                z.writestr(name,data)
        self.rehash()
        with self.assertRaisesRegex(ValueError,"file digest mismatch"):
            pkg.extract(self.arc,self.digest,self.root/"extract")

    def test_refuse_overwrite_and_invalid_commit(self):
        with self.assertRaisesRegex(ValueError,"refuse overwrite"):
            pkg.build(self.exe,self.root/"dist","b"*40)
        with self.assertRaisesRegex(ValueError,"invalid source commit"):
            pkg.build(self.exe,self.root/"invalid","wrong")
