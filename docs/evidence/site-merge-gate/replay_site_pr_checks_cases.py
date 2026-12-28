"""Offline controls for the Site PR check review."""

import unittest

from replay_site_pr_checks import verify


class SitePRChecks(unittest.TestCase):
    def setUp(self):
        repo = {"id": 976792416}
        self.base = "a" * 40
        self.head = "b" * 40
        self.name = "Site Bootstrap / pull_request"
        self.pr = {
            "number": 1760,
            "base": {"ref": "main", "sha": self.base, "repo": repo},
            "head": {"sha": self.head},
        }
        self.review = {
            "repository_id": repo["id"], "pull_number": 1760,
            "base_sha": self.base, "head_sha": self.head,
            "required_checks": {self.name: {"workflow_id": 11, "app_id": 15368}},
        }
        self.check = {
            "name": self.name, "head_sha": self.head, "app": {"id": 15368},
            "status": "completed", "conclusion": "success", "check_suite": {"id": 23},
        }
        self.run_data = {
            "workflow_id": 11, "repository": repo, "event": "pull_request",
            "head_sha": self.head, "status": "completed", "conclusion": "success",
            "check_suite_id": 23, "run_number": 19, "pull_requests": [self.pr],
        }
        self.evidence = {
            "workflow_total_count": 1, "check_total_count": 1,
            "workflow_runs": [self.run_data], "check_runs": [self.check],
        }

    def refused(self, message):
        with self.assertRaisesRegex(ValueError, message):
            verify(self.review, self.evidence)

    def test_exact_readbacks_match(self):
        self.assertEqual(verify(self.review, self.evidence), "REVIEWED_PR_CHECKS_MATCH")

    def test_partial_page_refused(self):
        for key in ("workflow_total_count", "check_total_count"):
            with self.subTest(key=key):
                self.evidence[key] += 1
                self.refused("readback is incomplete")
                self.evidence[key] -= 1

    def test_missing_check_refused(self):
        self.evidence.update(check_runs=[], check_total_count=0)
        self.refused("missing or ambiguous")

    def test_duplicate_name_refused(self):
        self.evidence["check_runs"].append(dict(self.check, app={"id": 77}))
        self.evidence["check_total_count"] += 1
        self.refused("missing or ambiguous")

    def test_untrusted_or_non_successful_check_refused(self):
        for field, value in (("app", {"id": 77}), ("head_sha", self.base),
                             ("status", "queued"), ("conclusion", "neutral"),
                             ("conclusion", "skipped"), ("conclusion", "failure")):
            with self.subTest(field=field, value=value):
                original = self.check[field]
                self.check[field] = value
                self.refused("job SHA, issuer or conclusion")
                self.check[field] = original

    def test_missing_check_suite_run_refused(self):
        self.run_data["check_suite_id"] += 1
        self.refused("workflow run is missing or ambiguous")

    def test_wrong_or_non_successful_workflow_refused(self):
        for field, value in (("event", "push"), ("workflow_id", 12),
                             ("repository", {"id": 1}), ("head_sha", self.base),
                             ("conclusion", "failure")):
            with self.subTest(field=field):
                original = self.run_data[field]
                self.run_data[field] = value
                self.refused("workflow does not prove success")
                self.run_data[field] = original

    def test_newer_pending_workflow_refuses_older_green_job(self):
        self.evidence["workflow_runs"].append(dict(
            self.run_data, run_number=20, check_suite_id=24, status="in_progress",
            conclusion=None,
        ))
        self.evidence["workflow_total_count"] += 1
        self.refused("newer workflow run")

    def test_stale_base_or_wrong_pr_refused(self):
        self.pr["base"]["sha"] = "c" * 40
        self.refused("reviewed PR and base")
        self.pr["base"]["sha"] = self.base
        self.pr["number"] += 1
        self.refused("reviewed PR and base")


if __name__ == "__main__":
    unittest.main()
