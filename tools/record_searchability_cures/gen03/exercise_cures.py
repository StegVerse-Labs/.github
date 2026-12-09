#!/usr/bin/env python3
"""Fixture exercise for searchability_cures. FIXTURE grade: an invented chain
shaped like a pair chain (two entries per pair), no live record, no clock."""
import hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import searchability_cures as sc

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
results = []
def expect(name, got, want):
    results.append({"case": name, "expected": want, "got": got, "pass": got == want})
V = sc.validate_field
RULE = [{"artifact_id": "FIX-OFFER-v03", "date": "2026-01-02", "hash": "a" * 64}, {"artifact_id": "FIX-SCOPE-REG", "date": "2026-01-02", "hash": "b" * 64}]

# field validation
expect("F01_back_reference_full", V("back_reference", [{"chain": "fix", "ref": "PAIR-1", "hash": "c" * 64}]), (True, [], False))
expect("F02_back_reference_without_hash_is_weak", V("back_reference", [{"chain": "fix", "ref": 7}])[::2], (True, True))
expect("F03_back_reference_empty_list", V("back_reference", [])[0], False)
expect("F04_back_reference_prose_is_not_a_reference", V("back_reference", "settles the earlier attempt")[0], False)
expect("F05_governing_rule_two_artifacts", V("governing_rule", RULE), (True, [], False))
expect("F06_governing_rule_absent_names_gap", V("governing_rule", {"status": "ABSENT", "gap": "no offer generation preserved for this date"})[0], True)
expect("F07_governing_rule_absent_silent", V("governing_rule", {"status": "ABSENT"})[1], ["GOVERNING_RULE_ABSENT_WITHOUT_NAMED_GAP"])
expect("F08_governing_rule_without_date", V("governing_rule", [{"artifact_id": "x"}])[0], False)
expect("F09_reopening_condition_full", V("reopening_condition", {"evidence": ["a later entry citing this pair"], "reopens": "settlement state"})[0], True)
expect("F10_reopening_condition_no_evidence", V("reopening_condition", {"evidence": [], "reopens": "x"})[0], False)

# writer-side validation
ok, p = sc.validate_entry({"entry_class": ["governed", "settlement"], "governing_rule": RULE})
expect("W01_writer_refused_settlement_without_back_reference", (ok, p), (False, ["SETTLEMENT_ENTRY_LACKS_BACK_REFERENCE"]))
expect("W02_writer_accepts_complete_entry", sc.validate_entry({"entry_class": ["governed", "indeterminate"], "governing_rule": {"status": "ABSENT", "gap": "g"},
       "reopening_condition": {"evidence": ["e"], "reopens": "r"}})[0], True)
expect("W03_unclassified_entry_requires_nothing", sc.validate_entry({"kind": "note"}), (True, []))
kc = sc.kinds_classifier({"evaluation": ["governed"], "resubmission": ["governed", "settlement"]})
expect("W04_kinds_table_classifier", sc.validate_entry({"kind": "resubmission", "governing_rule": RULE}, kc)[1], ["SETTLEMENT_ENTRY_LACKS_BACK_REFERENCE"])
try:
    sc.make_cure_entry("fix", 3, None, {"back_reference": []}); bad = False
except ValueError:
    bad = True
expect("W05_cure_entry_must_itself_validate", bad, True)

# a fixture chain: 5 pairs, uncured, then cured additively
def h(e): return hashlib.sha256(json.dumps(e, sort_keys=True).encode()).hexdigest()
chain = []
def add(e):
    e = dict(e, seq=len(chain) + 1); e["hash"] = h(e); chain.append(e); return e
for n in range(1, 6):
    pid = "FIX-PAIR-%02d" % n
    add({"kind": "request", "pair_id": pid, "entry_class": ["governed"]})
    cls = ["governed"] + (["indeterminate"] if n in (3, 4) else []) + (["settlement"] if n == 5 else [])
    add({"kind": "result", "pair_id": pid, "entry_class": cls})
c0 = sc.census(chain, "fix", pair_key="pair_id")
expect("N01_uncured_population_counts", (c0["entries_read"], c0["totals"]["governing_rule"]["lacking"], c0["totals"]["reopening_condition"]["lacking"], c0["totals"]["back_reference"]["lacking"]), (10, 10, 2, 1))
expect("N02_pairs_lacking_named", (len(c0["pairs_lacking"]["governing_rule"]), c0["pairs_lacking"]["reopening_condition"], c0["pairs_lacking"]["back_reference"]), (5, ["FIX-PAIR-03", "FIX-PAIR-04"], ["FIX-PAIR-05"]))
before = [dict(e) for e in chain]
r6 = chain[5]
add(sc.make_cure_entry("fix", r6["seq"], r6["hash"], {"reopening_condition": {"evidence": ["a later entry citing FIX-PAIR-03 under the linkage field"], "reopens": "settlement leg"},
                                                      "governing_rule": {"status": "ABSENT", "gap": "no rule generation preserved for the pair's date"}}))
r8 = chain[7]
add(sc.make_cure_entry("fix", r8["seq"], None, {"reopening_condition": {"evidence": ["e"], "reopens": "r"}}))
c1 = sc.census(chain, "fix", pair_key="pair_id")
row6 = [r for r in c1["rows"] if r["ref"] == 6][0]; row8 = [r for r in c1["rows"] if r["ref"] == 8][0]
expect("N03_cure_with_hash_counts_as_cured", (row6["fields"]["reopening_condition"], row6["fields"]["governing_rule"]), ("CURED_BY fix#11", "CURED_BY fix#11"))
expect("N04_cure_without_hash_is_weak", row8["fields"]["reopening_condition"], "CURED_WEAK_BY fix#12")
expect("N05_originals_never_edited", chain[:10], before)
expect("N06_totals_move_only_by_the_cures", (c1["totals"]["reopening_condition"]["lacking"], c1["totals"]["reopening_condition"]["cured"], c1["totals"]["governing_rule"]["lacking"]), (0, 2, 9))
expect("N07_pair_rollup_after_cure", c1["pairs_lacking"]["reopening_condition"], [])
# cures that must not count
wrong = list(chain); wrong.append({"kind": sc.CURE_KIND, "cures": {"chain": "fix", "ref": 10, "hash": "0" * 64}, "supplies": {"back_reference": [{"chain": "fix", "ref": "FIX-PAIR-01"}]}, "seq": 13})
expect("N08_cure_naming_wrong_hash_not_counted", [r for r in sc.census(wrong, "fix")["rows"] if r["ref"] == 10][0]["fields"]["back_reference"], "LACKING")
early = [{"kind": sc.CURE_KIND, "cures": {"chain": "fix", "ref": 2}, "supplies": {"governing_rule": RULE}, "seq": 0}] + chain
expect("N09_cure_standing_before_its_entry_not_counted", [r for r in sc.census(early, "fix")["rows"] if r["ref"] == 2][0]["fields"]["governing_rule"], "LACKING")
other = [{"kind": sc.CURE_KIND, "cures": {"chain": "fix", "ref": 10, "hash": chain[9]["hash"]}, "supplies": {"back_reference": [{"chain": "fix", "ref": "FIX-PAIR-02", "hash": chain[3]["hash"]}]}, "seq": 1}]
cx = sc.census(chain, "fix", other_chains=[("fix-annotations", other)], other_classifiers={"fix-annotations": sc.default_classifier})
expect("N10_cross_chain_cure_counted_and_located", [r for r in cx["rows"] if r["ref"] == 10][0]["fields"]["back_reference"], "CURED_BY fix-annotations#1")
other_wrong = [dict(other[0], cures={"chain": "another", "ref": 10})]
expect("N11_cure_for_another_chain_ignored", [r for r in sc.census(chain, "fix", other_chains=[("x", other_wrong)])["rows"] if r["ref"] == 10][0]["fields"]["back_reference"], "LACKING")
# an entry written under the cure needs no later cure
chain2 = list(chain); e = {"kind": "result", "pair_id": "FIX-PAIR-06", "entry_class": ["governed", "settlement"], "governing_rule": RULE,
                           "back_reference": [{"chain": "fix", "ref": "FIX-PAIR-05", "hash": chain[9]["hash"]}], "seq": 13}
chain2.append(e)
r13 = [r for r in sc.census(chain2, "fix")["rows"] if r["ref"] == 13][0]
expect("N12_entry_written_with_fields_is_present", r13["fields"], {"governing_rule": "PRESENT", "back_reference": "PRESENT"})
inv = list(chain); inv.append({"kind": "result", "entry_class": ["indeterminate"], "reopening_condition": {"evidence": [], "reopens": ""}, "seq": 13})
ci = sc.census(inv, "fix")
expect("N13_malformed_field_is_invalid_not_present", ([r for r in ci["rows"] if r["ref"] == 13][0]["fields"]["reopening_condition"], ci["totals"]["reopening_condition"]["invalid"]), ("INVALID", 1))
expect("N14_open_count", (c0["open"], c1["open"]), (13, 10))
expect("N15_empty_chain", sc.census([], "fix")["open"], 0)

# GEN 02 regressions (Gemini O-CURES-01, probe C-P5a)
bad_cure = {"kind": sc.CURE_KIND, "cures": {"chain": "fix", "ref": 1, "hash": None}, "supplies": {"governing_rule": RULE}}
expect("G2A_cure_with_null_hash_refused", sc.validate_entry(bad_cure), (False, ["CURE_HASH_NOT_A_NON_EMPTY_STRING"]))
unhashed = [{"kind": "result", "entry_class": ["governed"], "seq": 1}, dict(bad_cure, seq=2)]
expect("G2B_null_hash_cure_not_counted_against_unhashed_entry", sc.census(unhashed, "fix")["rows"][0]["fields"]["governing_rule"], "LACKING")
unhashed2 = [{"kind": "result", "entry_class": ["governed"], "seq": 1},
             {"kind": sc.CURE_KIND, "cures": {"chain": "fix", "ref": 1, "hash": "a" * 64}, "supplies": {"governing_rule": RULE}, "seq": 2}]
expect("G2C_hashed_cure_cannot_bind_to_an_unhashed_entry", sc.census(unhashed2, "fix")["rows"][0]["fields"]["governing_rule"], "LACKING")
unhashed3 = [{"kind": "result", "entry_class": ["governed"], "seq": 1},
             {"kind": sc.CURE_KIND, "cures": {"chain": "fix", "ref": 1}, "supplies": {"governing_rule": RULE}, "seq": 2}]
expect("G2D_hashless_cure_of_unhashed_entry_is_weak_not_strong", sc.census(unhashed3, "fix")["rows"][0]["fields"]["governing_rule"], "CURED_WEAK_BY fix#2")
expect("G2E_bool_is_not_a_reference", sc.validate_entry({"kind": sc.CURE_KIND, "cures": {"chain": "fix", "ref": True}, "supplies": {"governing_rule": RULE}})[1], ["CURE_LACKS_CHAIN_OR_REF"])
expect("G2F_whitespace_ref_refused", sc.validate_field("back_reference", [{"chain": "fix", "ref": "  "}])[0], False)
expect("G2G_back_reference_null_hash_refused", sc.validate_field("back_reference", [{"chain": "fix", "ref": 3, "hash": None}])[0], False)
# GEN 02 regressions (Gemini O-CURES-02, probe C-P5b)
gc = {"kind": sc.CURE_KIND, "entry_class": ["governed"], "cures": {"chain": "fix", "ref": 1, "hash": "a" * 64}, "supplies": {"reopening_condition": {"evidence": ["e"], "reopens": "r"}}}
expect("G2H_governed_cure_entry_owes_its_own_rule_reference", sc.validate_entry(gc), (False, ["GOVERNED_ENTRY_LACKS_GOVERNING_RULE"]))
expect("G2I_governed_cure_entry_with_rule_accepted", sc.validate_entry(dict(gc, governing_rule=RULE)), (True, []))
expect("G2J_unclassed_cure_entry_still_accepted", sc.validate_entry({k: v for k, v in gc.items() if k != "entry_class"}), (True, []))
# GEN 02: information held under a non-standard name (queue item GEN 03)
ali = [{"kind": "resubmission", "entry_class": ["settlement"], "settles_pair_id": "FIX-PAIR-01", "seq": 1, "hash": "b" * 64},
       {"kind": "resubmission", "entry_class": ["settlement"], "settles_pair_id": "", "seq": 2, "hash": "c" * 64},
       {"kind": "resubmission", "entry_class": ["settlement"], "seq": 3, "hash": "d" * 64}]
ca = sc.census(ali, "fix", aliases={"back_reference": ["settles_pair_id"]})
expect("G2K_alias_reported_apart_from_lacking", ([r["fields"]["back_reference"] for r in ca["rows"]], ca["totals"]["back_reference"]["under_alias"], ca["totals"]["back_reference"]["lacking"]),
       (["UNDER_ALIAS settles_pair_id", "LACKING", "LACKING"], 1, 2))
expect("G2L_alias_still_open_until_standardized", (ca["open"], ca["update_state"]), (3, "IN_PROGRESS"))
ali.append(sc.make_cure_entry("fix", 1, "b" * 64, {"back_reference": [{"chain": "fix", "ref": "FIX-PAIR-01"}]}) | {"seq": 4})
ca2 = sc.census(ali, "fix", aliases={"back_reference": ["settles_pair_id"]})
expect("G2M_standardizing_cure_closes_the_alias", (ca2["rows"][0]["fields"]["back_reference"], ca2["totals"]["back_reference"]["under_alias"]), ("CURED_WEAK_BY fix#4", 0))
expect("G2N_without_alias_table_it_reads_lacking", sc.census(ali[:3], "fix")["totals"]["back_reference"]["lacking"], 3)
pt = sc.population_table([c1, sc.census([], "empty-chain")], held={"fix-foreign": "cure entries are the holding lane's own act", "fix": "example hold"})
expect("G2O_population_table_states", [(r["chain"], r["update_state"]) for r in pt], [("fix", "HELD"), ("empty-chain", "CURED"), ("fix-foreign", "HELD")])
expect("G2P_held_unread_chain_has_no_counts", pt[2]["entries_read"], None)

# GEN 03 regressions: the originating chain's classifier decides (CODEX F-CX3-01, Gemini O-CURES-04)
kc3 = sc.kinds_classifier({"result": ["governed"], sc.CURE_KIND: ["governed"]})
orig = {"kind": "result", "seq": 1, "hash": "a" * 64}
cure_bad = {"kind": sc.CURE_KIND, "seq": 2, "cures": {"chain": "fixture", "ref": 1, "hash": "a" * 64},
            "supplies": {"governing_rule": {"status": "ABSENT", "gap": "fixture: no dated rule"}}}
c3 = sc.census([orig, cure_bad], "fixture", classifier=kc3)
expect("G3A_cure_refused_by_its_own_chains_classifier_is_not_credited", ([r["fields"]["governing_rule"] for r in c3["rows"]], c3["open"]), (["LACKING", "LACKING"], 2))
cure_ok = dict(cure_bad, governing_rule={"status": "ABSENT", "gap": "fixture: cure written before any rule artifact"})
c3b = sc.census([orig, cure_ok], "fixture", classifier=kc3)
expect("G3B_valid_control_cure_is_credited", ([r["fields"]["governing_rule"] for r in c3b["rows"]], c3b["open"]), (["CURED_BY fixture#2", "PRESENT"], 0))
expect("G3C_default_classifier_unaffected", sc.census([dict(orig, entry_class=["governed"]), cure_bad], "fixture")["rows"][0]["fields"]["governing_rule"], "CURED_BY fixture#2")
# cures standing on another chain: that chain's classifier governs, not the target's and not the default
foreign_bad = [dict(cure_bad, seq=1)]
def raises(fn):
    try:
        fn(); return None
    except ValueError as ex:
        return str(ex)
expect("G3D_foreign_cure_without_classifier_refused", raises(lambda: sc.census([orig], "fixture", classifier=kc3, other_chains=[("ann", foreign_bad)])), "OTHER_CHAIN_CLASSIFIER_REQUIRED:ann")
expect("G3E_noncallable_foreign_classifier_refused", raises(lambda: sc.census([orig], "fixture", classifier=kc3, other_chains=[("ann", foreign_bad)], other_classifiers={"ann": "governed"})), "OTHER_CHAIN_CLASSIFIER_REQUIRED:ann")
expect("G3F_foreign_chain_may_not_carry_target_id", raises(lambda: sc.census([orig], "fixture", classifier=kc3, other_chains=[("fixture", foreign_bad)], other_classifiers={"fixture": kc3})), "OTHER_CHAIN_ID_COLLIDES_WITH_TARGET")
strict = sc.kinds_classifier({sc.CURE_KIND: ["governed"]}); lax = sc.kinds_classifier({})
expect("G3G_originating_strict_policy_rejects_though_target_is_lax", sc.census([dict(orig, entry_class=["governed"])], "fixture", other_chains=[("ann", foreign_bad)], other_classifiers={"ann": strict})["rows"][0]["fields"]["governing_rule"], "LACKING")
expect("G3H_originating_lax_policy_accepts_though_target_is_strict", sc.census([orig], "fixture", classifier=kc3, other_chains=[("ann", foreign_bad)], other_classifiers={"ann": lax})["rows"][0]["fields"]["governing_rule"], "CURED_BY ann#1")
unrelated = [{"kind": "note", "seq": 1}, {"kind": sc.CURE_KIND, "seq": 2, "cures": {"chain": "elsewhere", "ref": 1}, "supplies": {"governing_rule": RULE}}]
expect("G3I_unrelated_foreign_chain_needs_no_classifier", sc.census([orig], "fixture", classifier=kc3, other_chains=[("misc", unrelated)])["rows"][0]["fields"]["governing_rule"], "LACKING")
expect("G3J_malformed_cures_field_on_foreign_chain_ignored", sc.census([orig], "fixture", classifier=kc3, other_chains=[("misc", [{"kind": sc.CURE_KIND, "cures": "fixture"}])])["open"], 1)
# GEN 03 regressions (Gemini O-CURES-03)
expect("G3K_governing_rule_null_hash_refused", sc.validate_field("governing_rule", [{"artifact_id": "x", "date": "2026-01-01", "hash": None}]), (False, ["GOVERNING_RULE_0_HASH_NOT_A_NON_EMPTY_STRING"], False))
expect("G3L_governing_rule_without_hash_key_still_weak", sc.validate_field("governing_rule", [{"artifact_id": "x", "date": "2026-01-01"}]), (True, [], True))
# GEN 03 regressions (Gemini O-CURES-05)
def alias_state(v):
    e = {"kind": "r", "entry_class": ["settlement"], "seq": 1, "hash": "e" * 64, "settles_pair_id": v}
    return sc.census([e], "fix", aliases={"back_reference": ["settles_pair_id"]})["rows"][0]["fields"]["back_reference"]
expect("G3M_blank_and_boolean_alias_values_are_not_information", [alias_state(v) for v in ("   ", True, False, [], [""], {"a": None})], ["LACKING"] * 6)
expect("G3N_real_alias_values_are_information", [alias_state(v) for v in ("FIX-PAIR-01", 7, ["FIX-PAIR-01"], {"pair": "FIX-PAIR-01"})], ["UNDER_ALIAS settles_pair_id"] * 4)

with open(os.path.join(OUT, "fixture_chain.jsonl"), "w") as f:
    for e in chain: f.write(json.dumps(e, sort_keys=True) + "\n")
json.dump(c1, open(os.path.join(OUT, "fixture_census.json"), "w"), indent=1, sort_keys=True)
summary = {"grade": "FIXTURE", "cases": len(results), "passed": sum(x["pass"] for x in results),
           "module_sha256": hashlib.sha256(open(sc.__file__, "rb").read()).hexdigest(), "results": results}
json.dump(summary, open(os.path.join(OUT, "RUN__RECORD.json"), "w"), indent=1, sort_keys=True, default=str)
for x in results:
    if not x["pass"]: print("FAIL", json.dumps(x, default=str))
print(summary["cases"], summary["passed"])
sys.exit(0 if summary["cases"] == summary["passed"] else 1)
