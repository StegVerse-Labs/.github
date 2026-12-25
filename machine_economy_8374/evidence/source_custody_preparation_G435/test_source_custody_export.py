import json, tempfile, unittest, zipfile
from pathlib import Path
from source_custody_export import export, verify, REQUIRED, SafetyError, canonical
class Custody(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)/"root"; self.root.mkdir()
        self.out=Path(self.tmp.name)/"source.zip"
        self.files=sorted(REQUIRED)
        for f in self.files: (self.root/f).write_text("# synthetic nonpayment source\n")
    def tearDown(self): self.tmp.cleanup()
    def run_export(self, files=None):
        return export(self.root,self.out,self.files if files is None else files,"1"*40,"2026-12-25T00:00:00Z")
    def test_roundtrip(self):
        self.run_export(); r=verify(self.out)
        self.assertEqual(r["disposition"],"BYTE_MATCH_ONLY")
        self.assertEqual(r["owner_authentication"],"NOT_VERIFIED")
    def test_missing(self):
        (self.root/"endpoint.py").unlink()
        with self.assertRaises(SafetyError): self.run_export()
    def test_denied_secret_file(self):
        (self.root/"specimen_payer.py").write_text("# not exported")
        with self.assertRaises(SafetyError): self.run_export(self.files+["specimen_payer.py"])
    def test_secret_pattern(self):
        (self.root/"endpoint.py").write_text("private_key = 'synthetic_sensitive_012345'")
        with self.assertRaises(SafetyError): self.run_export()
    def test_symlink(self):
        p=self.root/"endpoint.py"; p.unlink();p.symlink_to(self.root/"public_proxy.py")
        with self.assertRaises(SafetyError): self.run_export()
    def test_missing_allowlist(self):
        with self.assertRaises(SafetyError): self.run_export(["endpoint.py"])
    def test_traversal(self):
        with self.assertRaises(SafetyError): self.run_export(self.files+["../outside.py"])
    def test_tamper(self):
        self.run_export()
        other=self.out.with_name("tampered.zip")
        with zipfile.ZipFile(self.out) as a, zipfile.ZipFile(other,"w") as b:
            for name in a.namelist(): b.writestr(name,b"changed" if name=="source/endpoint.py" else a.read(name))
        with self.assertRaises(SafetyError): verify(other)
    def test_unlisted_member(self):
        self.run_export()
        with zipfile.ZipFile(self.out,"a") as a: a.writestr("extra.txt","not reviewed")
        with self.assertRaises(SafetyError): verify(self.out)
    def test_no_authority_claim(self):
        self.run_export(); other=self.out.with_name("fake.zip")
        with zipfile.ZipFile(self.out) as a, zipfile.ZipFile(other,"w") as b:
            for name in a.namelist():
                data=a.read(name)
                if name=="manifest.json":
                    m=json.loads(data); m["owner_authenticated_receipt_ref"]="invented";data=canonical(m)
                b.writestr(name,data)
        with self.assertRaises(SafetyError): verify(other)
if __name__=="__main__": unittest.main()
