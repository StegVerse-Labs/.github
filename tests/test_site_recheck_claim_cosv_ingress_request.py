import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASK = "SITE-RECHECK-CLAIM-COSV-REMEDIATION-001"
CONSUMER = ROOT / "control/resident-execution-request.d/consume-canonical-work-coordination-bootstrap.py"
REQUEST = ROOT / "control/resident-execution-request.d/canonical-work-site-recheck-claim-cosv-remediation-001.json"

class SiteRecheckClaimCosvIngressRequestTests(unittest.TestCase):
    def test_exact_non_authorizing_request_reuses_existing_consumer(self):
        spec = importlib.util.spec_from_file_location("site_recheck_canonical_work_consumer_test", CONSUMER)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        matches = [item for item in module.mod.REQUEST_SPECS if item["task_id"] == TASK]
        self.assertEqual(len(matches), 1)
        request = json.loads(REQUEST.read_text(encoding="utf-8"))
        module.mod.validate_request(request, matches[0])
        self.assertEqual(ROOT / matches[0]["request_rel"], REQUEST)
        self.assertEqual(matches[0]["consumption_rel"].as_posix(), "receipts/sovereign-host/canonical-work-site-recheck-claim-cosv-remediation-request-consumption.latest.json")
        self.assertFalse(request["advances_state"])
        self.assertFalse(request["request_granted_authority"])
        self.assertFalse(request["second_machine_required"])
        self.assertEqual(request["cosv_task_vector"], "10100000110000")
        self.assertEqual(request["pointer_source"], "control/task-vectors/"+TASK+".json")

if __name__ == "__main__":
    unittest.main()
