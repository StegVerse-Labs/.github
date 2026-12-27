"""Existing GitHub Contents API CAS adapter; transport is injected by authorized lane.

No secrets, no external dependency, no token reader, no network at import.
File SHA is the precondition; this solves one-file concurrent append only,
not arbitrary multi-file atomicity or holder-authentication/absence proof.
"""
from __future__ import annotations
from urllib.parse import quote, urlencode
from .ledger import *
import base64, re

class GitHubContentsStore:
    def __init__(self, transport, *, owner, repo, branch, path):
        # transport(method, relative_api_path, json_body_or_none) -> (status, dict)
        # Must use an authorized GitHub surface; submitter authority is separate.
        if not all(isinstance(v,str) and re.fullmatch(r"[A-Za-z0-9_.-]+",v) for v in (owner,repo)): raise ReceiptError("invalid repository")
        if not isinstance(branch,str) or not branch or branch.startswith("refs/") or ".." in branch or not re.fullmatch(r"[A-Za-z0-9_./-]+",branch): raise ReceiptError("invalid explicit branch")
        if not isinstance(path,str) or path.startswith("/") or any(s in ("",".","..") for s in path.split("/")) or not re.fullmatch(r"[A-Za-z0-9_./-]+",path): raise ReceiptError("invalid ledger path")
        self.transport=transport; self.branch=branch
        self.url=f"/repos/{owner}/{repo}/contents/{quote(path,safe='/')}"
    def read(self):
        status,res=self.transport("GET",self.url+"?"+urlencode({"ref":self.branch}),None)
        if status==404: raise MissingLedger("file not readable or absent")
        if status!=200 or not isinstance(res,dict) or res.get("type")!="file" or res.get("encoding")!="base64": raise ReceiptError("GitHub file read unavailable")
        try: raw=base64.b64decode("".join(res["content"].split()),validate=True);return Snapshot(raw,res["sha"])
        except (KeyError,ValueError,TypeError) as e: raise ReceiptError("invalid GitHub snapshot") from e
    def compare_and_swap(self,expected_blob,raw):
        body={"message":"Append conditional F08 receipt record", "branch":self.branch,"content":base64.b64encode(raw).decode("ascii")}
        if expected_blob is not None: body["sha"]=expected_blob
        try: status,res=self.transport("PUT",self.url,body)
        except Exception as e: raise IndeterminateWrite("write outcome unavailable; reconcile file/readback before retry") from e
        if status in (409,422): raise ConditionalConflict("GitHub rejected conditional head update")
        if status not in (200,201): raise IndeterminateWrite("write not confirmed; reconcile before retry")
        try: result=CommitResult(res["content"]["sha"],res["commit"]["sha"])
        except (KeyError,TypeError) as e: raise IndeterminateWrite("commit receipt malformed") from e
        if result.blob_sha!=git_blob_sha(raw) or not isinstance(result.revision,str) or not re.fullmatch(r"[0-9a-f]{40}",result.revision): raise IndeterminateWrite("commit receipt does not match proposed content")
        return result
