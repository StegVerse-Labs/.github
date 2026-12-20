#!/usr/bin/env python3
"""searchability_cures — a proposed shared field specification, validator and
census tool for RECORD-SEARCHABILITY-CURES-001 (queue item GEN 02).

This is a contribution to that item, not a claim on it. The item is addressed
to lanes holding the chain writers; this seat holds none. What is here is the
part that needs no writer: the three fields specified in one place, a validator
a writer can call before it appends, an additive cure-entry form, and a census
that reads a chain and names, per entry and per pair, which fields are lacking.

THE THREE FIELDS (proposed form)

  back_reference        CURE-1, settlement class.
      A non-empty list. Each element: {"chain": str, "ref": str|int, "hash": str?}
      "ref" is the sequence or pair identifier of the attempt settled.
      A reference without a hash is accepted and reported WEAK: it cannot be
      checked against a rewrite of the entry it names.

  governing_rule        CURE-2, every governed entry.
      Either a non-empty list of {"artifact_id": str, "date": str, "hash": str?}
      (a list, because more than one dated artifact can govern one entry),
      or {"status": "ABSENT", "gap": str} naming the gap on the entry's face.

  reopening_condition   CURE-3, indeterminate class.
      {"evidence": [str, ...] (non-empty), "reopens": str}

ADDITIVE CURE ENTRY (retro-fit; the original entry is never edited)
      {"kind": "searchability_cure",
       "cures": {"chain": str, "ref": str|int, "hash": str?},
       "supplies": {<field name>: <field value>, ...}}
  A cure entry must itself validate, and is counted only if it stands LATER on
  the chain than the entry it names (or on another chain, when cross_chain is
  allowed by the caller).

CLASSES. Which entries are settlement class, governed, or indeterminate is a
fact about each chain's own vocabulary, which this seat has not read. The
census therefore takes a classifier: a function entry -> set of class names
from {"settlement", "governed", "indeterminate"}. A default is provided that
reads an explicit "entry_class" list on the entry; a kinds table can be passed
instead. The census never guesses a class.

Bounds. FIXTURE grade. The tool reads entries; it does not judge whether a
named rule artifact exists or whether a back-reference names the right attempt.
Those are the non-author verifier's readback.

GEN 02: a cure's hash must be a non-empty string when present, and a reference
is never a bool (Gemini O-CURES-01); a cure entry that falls in a class owes
that class's field (O-CURES-02); the census reports information held under a
non-standard field name as UNDER_ALIAS, and population_table() gives the
per-chain update state (both for the queue item's GEN 03).

GEN 03: the classifier of the chain a cure entry stands on decides whether the
cure counts (CODEX F-CX3-01, Gemini O-CURES-04). The interface for cures on
other chains (other_classifiers, and the two refusals) follows CODEX's
candidate GEN03 so one set of probes serves both; the code here is CC-B's own.
A governing-rule element's hash, where present, must be a non-empty string
(Gemini O-CURES-03). A blank, boolean or empty value under an alias key is not
information (Gemini O-CURES-05).

Stdlib only. Authored by ClaudeCode seat CC-B. Patent pending (U.S. Prov. App. No. 64/198,910)
"""
import json

REQUIRED = {"settlement": "back_reference", "governed": "governing_rule", "indeterminate": "reopening_condition"}
FIELDS = tuple(REQUIRED.values())
CURE_KIND = "searchability_cure"


def _is_str(x):
    return isinstance(x, str) and x.strip() != ""


def _holds_information(x):
    """GEN 03 (answers Gemini O-CURES-05): does a value under a non-standard key
    carry something? A blank or whitespace string, a bool, None and an empty
    container do not."""
    if isinstance(x, bool) or x is None:
        return False
    if isinstance(x, str):
        return x.strip() != ""
    if isinstance(x, (list, dict)):
        return any(_holds_information(v) for v in (x.values() if isinstance(x, dict) else x))
    return isinstance(x, (int, float))


def _is_ref(x):
    """A reference to an entry: a non-empty string or an integer. Not a bool."""
    return _is_str(x) or (isinstance(x, int) and not isinstance(x, bool))


def validate_field(name, value):
    """Returns (ok, problems, weak). weak=True where the value is acceptable
    but carries no hash to check against."""
    p, weak = [], False
    if name == "back_reference":
        if not isinstance(value, list) or not value:
            return False, ["BACK_REFERENCE_NOT_A_NON_EMPTY_LIST"], False
        for i, r in enumerate(value):
            if not isinstance(r, dict) or not _is_str(r.get("chain")) or not _is_ref(r.get("ref")):
                p.append("BACK_REFERENCE_%d_LACKS_CHAIN_OR_REF" % i)
            elif "hash" in r and not _is_str(r["hash"]):
                p.append("BACK_REFERENCE_%d_HASH_NOT_A_NON_EMPTY_STRING" % i)
            elif not _is_str(r.get("hash")):
                weak = True
    elif name == "governing_rule":
        if isinstance(value, dict) and value.get("status") == "ABSENT":
            if not _is_str(value.get("gap")):
                p.append("GOVERNING_RULE_ABSENT_WITHOUT_NAMED_GAP")
        elif isinstance(value, list) and value:
            for i, r in enumerate(value):
                if not isinstance(r, dict) or not _is_str(r.get("artifact_id")) or not _is_str(r.get("date")):
                    p.append("GOVERNING_RULE_%d_LACKS_ARTIFACT_ID_OR_DATE" % i)
                elif "hash" in r and not _is_str(r["hash"]):
                    p.append("GOVERNING_RULE_%d_HASH_NOT_A_NON_EMPTY_STRING" % i)
                elif "hash" not in r:
                    weak = True
        else:
            p.append("GOVERNING_RULE_NEITHER_A_LIST_NOR_ABSENT")
    elif name == "reopening_condition":
        if not isinstance(value, dict) or not isinstance(value.get("evidence"), list) or not value["evidence"] \
                or not all(_is_str(x) for x in value["evidence"]):
            p.append("REOPENING_CONDITION_LACKS_EVIDENCE_LIST")
        if not isinstance(value, dict) or not _is_str(value.get("reopens")):
            p.append("REOPENING_CONDITION_LACKS_REOPENS")
    else:
        p.append("UNKNOWN_FIELD_%s" % name)
    return (not p), p, weak


def default_classifier(entry):
    c = entry.get("entry_class") or []
    return {x for x in c if x in REQUIRED}


def kinds_classifier(table):
    """table: {kind: [class, ...]}"""
    return lambda e: {x for x in table.get(e.get("kind"), []) if x in REQUIRED}


def validate_entry(entry, classifier=default_classifier):
    """For a writer to call before appending. Returns (ok, problems)."""
    problems = []
    if entry.get("kind") == CURE_KIND:
        c, s = entry.get("cures"), entry.get("supplies")
        if not isinstance(c, dict) or not _is_str(c.get("chain")) or not _is_ref(c.get("ref")):
            problems.append("CURE_LACKS_CHAIN_OR_REF")
        # GEN 02 (answers Gemini O-CURES-01): a hash key, if present, must be a
        # non-empty string. "hash": None is not a hash and not an omission.
        if isinstance(c, dict) and "hash" in c and not _is_str(c["hash"]):
            problems.append("CURE_HASH_NOT_A_NON_EMPTY_STRING")
        if not isinstance(s, dict) or not s:
            problems.append("CURE_SUPPLIES_NOTHING")
        else:
            for k, v in s.items():
                ok, p, _ = validate_field(k, v)
                problems += p
        # GEN 02 (answers Gemini O-CURES-02): a cure entry written onto a governed
        # chain is itself an entry of that chain. If the classifier puts it in a
        # class, it owes that class's field like any other entry, so the writer
        # check and the census agree.
    for cls in sorted(classifier(entry)):
        f = REQUIRED[cls]
        if f not in entry:
            problems.append("%s_ENTRY_LACKS_%s" % (cls.upper(), f.upper()))
        else:
            problems += validate_field(f, entry[f])[1]
    return (not problems), problems


def make_cure_entry(chain_id, ref, entry_hash, supplies):
    e = {"kind": CURE_KIND, "cures": {"chain": chain_id, "ref": ref}, "supplies": supplies}
    if entry_hash:
        e["cures"]["hash"] = entry_hash
    ok, problems = validate_entry(e)
    if not ok:
        raise ValueError("cure entry does not validate: %s" % problems)
    return e


def census(entries, chain_id, classifier=default_classifier, ref_key="seq", pair_key=None, other_chains=(), aliases=None, other_classifiers=None):
    """entries: the chain, in order. ref_key: the field cure entries use to name
    an entry of this chain. pair_key: if given, results are also rolled up per
    pair. other_chains: [(chain_id, entries)] searched for cross-chain cures.
    Per entry the census reports, for each field its classes require:
      PRESENT | PRESENT_WEAK | INVALID | LACKING | CURED_BY <where> | CURED_WEAK_BY <where>
      | UNDER_ALIAS <name>
    aliases (GEN 02, for queue item GEN 03's standardization case): {field: [key, ...]}.
    An entry that lacks the standard field but carries a non-empty value under a
    listed key holds the information under a non-standard name. It is reported
    UNDER_ALIAS and counted apart: the work on it is standardization by an additive
    cure entry, not discovery. It still counts as open until that cure stands.
    other_classifiers (GEN 03): {foreign_chain_id: classifier}. A cure entry is an
    entry of the chain it stands on, so the classifier of THAT chain decides
    whether it is a valid entry there: the caller's classifier for a same-chain
    cure, the originating chain's classifier for a cure on another chain. A
    foreign chain holding a cure aimed at this chain, with no callable classifier
    supplied for it, raises ValueError and no census is returned. A foreign chain
    may not carry this chain's id. A foreign chain holding no cure aimed here
    needs no classifier. The tool cannot tell whether a supplied classifier is
    the chain's true policy; that is the caller's."""
    aliases = aliases or {}
    foreign = list(other_chains)
    if any(cid == chain_id for cid, _ in foreign):
        raise ValueError("OTHER_CHAIN_ID_COLLIDES_WITH_TARGET")
    other_classifiers = other_classifiers or {}
    cures = []
    for cid, es in [(chain_id, entries)] + foreign:
        for pos, e in enumerate(es):
            target = e.get("cures")
            if e.get("kind") != CURE_KIND or not isinstance(target, dict) or target.get("chain") != chain_id:
                continue
            origin = classifier if cid == chain_id else other_classifiers.get(cid)
            if not callable(origin):
                raise ValueError("OTHER_CHAIN_CLASSIFIER_REQUIRED:%s" % cid)
            if validate_entry(e, origin)[0]:
                cures.append((cid, pos, e))
    rows, totals = [], {f: {"required": 0, "present": 0, "weak": 0, "invalid": 0, "lacking": 0, "cured": 0, "under_alias": 0} for f in FIELDS}
    for pos, e in enumerate(entries):
        classes = sorted(classifier(e))
        if not classes:
            continue
        row = {"ref": e.get(ref_key), "classes": classes, "fields": {}}
        if pair_key:
            row["pair"] = e.get(pair_key)
        for cls in classes:
            f = REQUIRED[cls]; t = totals[f]; t["required"] += 1
            if f in e:
                ok, _, weak = validate_field(f, e[f])
                if ok:
                    row["fields"][f] = "PRESENT_WEAK" if weak else "PRESENT"; t["present"] += 1; t["weak"] += weak
                    continue
                state = "INVALID"; t["invalid"] += 1
            else:
                state = "LACKING"
            hit = None
            for cid, cpos, c in cures:
                same_ref = str(c["cures"]["ref"]) == str(e.get(ref_key))
                later = cid != chain_id or cpos > pos
                hash_ok = "hash" not in c["cures"] or (_is_str(e.get("hash")) and c["cures"]["hash"] == e["hash"])
                if same_ref and later and hash_ok and f in c["supplies"]:
                    weak = validate_field(f, c["supplies"][f])[2] or "hash" not in c["cures"]
                    hit = ("CURED_WEAK_BY " if weak else "CURED_BY ") + "%s#%s" % (cid, c.get(ref_key, cpos + 1))
                    break
            if hit:
                if state == "INVALID":
                    t["invalid"] -= 1
                row["fields"][f] = hit; t["cured"] += 1
            else:
                alias = next((k for k in aliases.get(f, []) if _holds_information(e.get(k))), None)
                if state == "LACKING" and alias:
                    row["fields"][f] = "UNDER_ALIAS %s" % alias; t["under_alias"] += 1
                else:
                    row["fields"][f] = state
                    if state == "LACKING":
                        t["lacking"] += 1
        rows.append(row)
    out = {"chain": chain_id, "entries_read": len(entries), "entries_in_a_class": len(rows), "totals": totals, "rows": rows}
    if pair_key:
        pairs = {}
        for r in rows:
            p = pairs.setdefault(str(r.get("pair")), {})
            for f, s in r["fields"].items():
                bad = s in ("LACKING", "INVALID") or s.startswith("UNDER_ALIAS")
                p[f] = "LACKING" if (bad or p.get(f) == "LACKING") else "OK"
        out["pairs"] = pairs
        out["pairs_lacking"] = {f: sorted(k for k, v in pairs.items() if v.get(f) == "LACKING") for f in FIELDS}
    out["open"] = sum(t["lacking"] + t["invalid"] + t["under_alias"] for t in totals.values())
    out["update_state"] = "CURED" if out["open"] == 0 else "IN_PROGRESS"
    return out


def population_table(censuses, held=None):
    """The per-chain update state the queue item's GEN 03 asks for: one row per
    population, CURED / IN_PROGRESS / HELD (with the holding lane's reason).
    censuses: list of census() results. held: {chain_id: reason} for chains whose
    cure entries are another lane's act; a held chain is listed even if it was
    not read (then it has no counts)."""
    held = dict(held or {})
    rows = []
    for c in censuses:
        row = {"chain": c["chain"], "entries_read": c["entries_read"], "open": c["open"],
               "lacking": {f: c["totals"][f]["lacking"] for f in FIELDS},
               "under_alias": {f: c["totals"][f]["under_alias"] for f in FIELDS},
               "update_state": c["update_state"]}
        if c["chain"] in held:
            row["update_state"] = "HELD"; row["held_reason"] = held.pop(c["chain"])
        rows.append(row)
    for chain, reason in sorted(held.items()):
        rows.append({"chain": chain, "entries_read": None, "open": None, "update_state": "HELD", "held_reason": reason})
    return rows


def load(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]
