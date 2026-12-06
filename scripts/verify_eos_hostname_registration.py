#!/usr/bin/env python3
"""Read-only EOS registration and retained executor-receipt consistency check.

This checks committed records. It makes no HTTP requests or provider changes and
does not claim current public health, independent observation, or native admission.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from canonical_task_registration_transition import canon, index_shard_of, vector_record_of
from cosv import encode_task
from goal_scope_seal import validate_sealed_scope

TASK = "EOS-CLOUDFLARE-HOSTNAME-001"
REQUEST = "control/canonical-task-registration-requests/EOS__CLOUDFLARE__HOSTNAME__CODEX__01.json"
EVIDENCE = "evidence/eos-hostname-20261202/provider-and-public-readback.json"
ORIGINAL = "evidence/eos-hostname-20261202/original-instructions.json"


def verify(root: Path) -> dict:
    def load(path):
        return json.loads((root / path).read_text(encoding="utf-8"))

    def require(ok, predicate):
        if not ok:
            raise ValueError(predicate)

    request, evidence, original = load(REQUEST), load(EVIDENCE), load(ORIGINAL)
    require(request["task_id"] == original["task_id"] == evidence["task_id"] == TASK, "TASK_IDENTITY_MATCH")
    # Git blob hash pins the exact original instruction bytes, not re-serialized JSON.
    raw = (root / ORIGINAL).read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    require(blob == "50844364969566d94b60d4155beb14bdd03b5764", "ORIGINAL_INSTRUCTION_BYTES_PRESERVED")
    raw_evidence = (root / EVIDENCE).read_bytes()
    evidence_blob = hashlib.sha1(b"blob " + str(len(raw_evidence)).encode() + b"\0" + raw_evidence).hexdigest()
    require(evidence_blob == "33b794d3994daa6f82c81be5d922b5de78f33d74", "ORIGINAL_EXECUTOR_RECEIPT_BYTES_PRESERVED")
    registry = load("data/canonical-task-registry.json")
    rows = [row for row in registry["tasks"] if row["task_id"] == TASK]
    require(len(rows) == 1, "EXACTLY_ONE_CANONICAL_ROW")
    record = load(f"data/canonical-task-records/{TASK}.json")
    require(rows[0] == record, "ROW_EQUALS_RECORD")
    vector = encode_task(request["vector"]["exact_metrics"])
    expected = dict(request["record"], cosv_task_vector=vector,
                    source_state_vector_ref=f"control/task-vectors/{TASK}.json")
    require(record == expected, "ROW_DERIVES_FROM_MANIFEST")
    import cosv
    require(load(f"control/task-vectors/{TASK}.json") == vector_record_of(request, TASK, vector, cosv),
            "VECTOR_DERIVES_FROM_EXACT_METRICS")
    require(load(f"control/task-vector-index.d/{TASK}.json") == index_shard_of(TASK, vector), "INDEX_DERIVES_FROM_VECTOR")
    seal = validate_sealed_scope(request["sealed_scope"], TASK, request["record"], new_identity=True)
    require(load(f"control/goal-scope-seals/{TASK}.json") == seal, "SCOPE_SEAL_MATCH")
    hostname = original["target"]["change"]["hostname"]
    provider = evidence["provider"]
    require(provider["added_rule"] == {"hostname": hostname, "service": "http://localhost:8828"}, "ONLY_DECLARED_INGRESS")
    require(provider["ingress_api_success"] is True and provider["existing_rules_preserved"] is True,
            "RETAINED_PROVIDER_PRESERVATION_RECEIPT")
    require(provider["after_rule_count"] == provider["prior_rule_count"] + 1 and
            provider["after_version"] == provider["before_version"] + 1, "ONE_ADDITIVE_CONFIGURATION_VERSION")
    require(provider["credential_endpoints_called"] is False, "NO_CREDENTIAL_ENDPOINTS_CALLED")
    dns = provider["dns_readback"]
    require(dns["success"] is True and len(dns["result"]) == 1, "EXACTLY_ONE_DNS_READBACK")
    record_dns = dns["result"][0]
    require(record_dns["name"] == hostname and record_dns["type"] == "CNAME" and record_dns["proxied"] is True,
            "DECLARED_PROXIED_CNAME")
    require(record_dns == provider["dns_create"]["result"] and provider["dns_create"]["success"] is True,
            "DNS_CREATE_EQUALS_READBACK")
    reads = evidence["public_reads"]
    require(len(reads) == 4 and len({read["url"] for read in reads}) == 4, "EXACTLY_FOUR_PUBLIC_READS")
    by_url = {read["url"]: read for read in reads}
    for check in original["verify"]:
        url = check.get("url", f"https://cloudflare-dns.com/dns-query?name={hostname}&type=A")
        read = by_url[url]
        require(read["status"] == check.get("expect_status", 200) and bool(read["observed_at"]), "RECORDED_PUBLIC_HTTP_200")
        body = json.loads(read["body"])
        if check["step"] == "dns":
            require(body["Status"] == 0 and any(answer["name"] == hostname and answer["type"] == 1
                                               for answer in body.get("Answer", [])), "RECORDED_PUBLIC_DNS_ANSWER")
        if check.get("expect_body_contains"):
            require(check["expect_body_contains"] in read["body"], "RECORDED_SERVICE_BODY")
        if check["step"] == "health":
            require(body["service"] == "eos-app" and body["app_chain"] == body["chamber_chain"] == "MATCH", "RECORDED_EOS_CHAIN_MATCH")
        if check["step"] == "no_regression":
            require(body["service"] == "machine-economy-endpoint", "RECORDED_EXISTING_SERVICE_HEALTH")
    return {"task_id": TASK, "disposition": "ALLOW", "registry_generation": registry["generation"],
            "cosv_task_vector": vector, "scope_digest": seal["scope_digest"],
            "evidence_class": "RETAINED_EXECUTOR_RECEIPT_CONSISTENCY", "network_requests": 0,
            "provider_mutations": 0, "independent_public_validation": False, "authority_effect": "NONE"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        result = verify(args.root)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(json.dumps({"task_id": TASK, "disposition": "FAIL_CLOSED", "detail": str(exc), "authority_effect": "NONE"}))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
