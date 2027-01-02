"""Negative controls for the tested Site merge-tree readback."""
from copy import deepcopy
import unittest

from replay_tested_site_merge import verify


class TestedSiteMerge(unittest.TestCase):
    def setUp(self):
        base, head, tested, tree, landed = [ch * 40 for ch in "abcde"]
        self.approval = dict(repository_id=976792416, pull_number=1760, bootstrap_workflow_id=9,
                             base_sha=base, head_sha=head, tested_sha=tested, tree_sha=tree)
        self.pull = dict(number=1760, state="open", draft=False, merged=False,
                         merge_commit_sha=tested, head={"sha": head},
                         base={"sha": base, "ref": "main", "repo": {"id": 976792416}})
        self.tested = dict(sha=tested, tree={"sha": tree}, parents=[{"sha": base}, {"sha": head}])
        self.main = {"ref": "refs/heads/main", "object": {"type": "commit", "sha": base}}
        self.landed = {**self.tested, "sha": landed}
        self.bootstrap = dict(repository={"id": 976792416}, workflow_id=9, event="push",
                              head_branch="main", head_sha=landed, status="completed",
                              conclusion="success")

    def pre(self):
        return verify(self.approval, self.pull, self.tested, self.main)

    def prepare_post(self):
        self.pull.update(merged=True, state="closed", merge_commit_sha=self.landed["sha"])
        self.main["object"]["sha"] = self.landed["sha"]

    def post(self):
        return verify(self.approval, self.pull, self.tested, self.main,
                      self.landed, self.bootstrap)

    def test_exact_pre_merge(self):
        self.assertEqual(self.pre(), "TESTED_TREE_MATCH")

    def test_post_merge_accepts_new_commit_with_same_tree_and_parents(self):
        self.prepare_post()
        self.assertEqual(self.post(), "LANDED_TREE_AND_BOOTSTRAP_MATCH")

    def test_stale_base_even_when_pull_still_names_the_test_merge(self):
        self.main["object"]["sha"] = "1" * 40
        with self.assertRaisesRegex(ValueError, "current base"):
            self.pre()

    def test_pr_identity_wrong_repository_and_moved_head(self):
        for field, bad_value in (("number", 7), ("head", {"sha": "1" * 40}),
                                 ("base", {**self.pull["base"], "repo": {"id": 7}})):
            with self.subTest(field=field):
                original = self.pull[field]
                self.pull[field] = bad_value
                with self.assertRaisesRegex(ValueError, "pull request identity"):
                    self.pre()
                self.pull[field] = original

    def test_moved_github_merge_ref(self):
        self.pull["merge_commit_sha"] = "1" * 40
        with self.assertRaisesRegex(ValueError, "test-merge ref moved"):
            self.pre()

    def test_tested_tree_rejects_changed_content_even_with_exact_event_sha(self):
        self.tested["tree"]["sha"] = "1" * 40
        with self.assertRaisesRegex(ValueError, "tested checkout"):
            self.pre()

    def test_tested_commit_and_ordered_parents_are_independent_predicates(self):
        original = deepcopy(self.tested)
        for changes in ({"sha": "1" * 40}, {"parents": original["parents"][::-1]},
                        {"parents": original["parents"][:1]}):
            with self.subTest(changes=changes):
                self.tested = {**original, **changes}
                with self.assertRaisesRegex(ValueError, "tested checkout"):
                    self.pre()

    def test_landed_tree_mismatch(self):
        self.prepare_post()
        self.landed["tree"] = {"sha": "1" * 40}
        with self.assertRaisesRegex(ValueError, "landed tree"):
            self.post()

    def test_landed_parents_mismatch_even_with_the_same_tree(self):
        self.prepare_post()
        self.landed["parents"] = self.tested["parents"][:1]
        with self.assertRaisesRegex(ValueError, "ordered parents"):
            self.post()

    def test_success_on_previous_main_does_not_count(self):
        self.prepare_post()
        self.main["object"]["sha"] = "1" * 40
        with self.assertRaisesRegex(ValueError, "current main"):
            self.post()

    def test_post_merge_requires_the_exact_successful_bootstrap_run(self):
        self.prepare_post()
        for field, bad_value in (("workflow_id", 10), ("conclusion", "skipped"),
                                 ("conclusion", "neutral"), ("conclusion", "failure"),
                                 ("head_sha", "1" * 40), ("event", "pull_request"),
                                 ("head_branch", "elsewhere"), ("repository", {"id": 10})):
            with self.subTest(field=field, bad_value=bad_value):
                original = self.bootstrap[field]
                self.bootstrap[field] = bad_value
                with self.assertRaisesRegex(ValueError, "Bootstrap"):
                    self.post()
                self.bootstrap[field] = original

    def test_abbreviated_and_wrongly_typed_approval_fields(self):
        for field, bad_value in (("tested_sha", "ccccccc"), ("pull_number", True),
                                 ("bootstrap_workflow_id", "9")):
            with self.subTest(field=field):
                original = self.approval[field]
                self.approval[field] = bad_value
                with self.assertRaisesRegex(ValueError, "approval"):
                    self.pre()
                self.approval[field] = original


if __name__ == "__main__":
    unittest.main()
