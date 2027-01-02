#!/usr/bin/env python3
"""Reconstruction case engine (RECONSTRUCTION-CASE-SERVICE-001, Leg B). Authority NONE.

  case.py open    DIR --opened-at T --delete-by D --settlement-asset A   start a case folder and state the terms
  case.py run     DIR --out OUT                                         execute the case
  case.py verify  DIR --packet P [--public R]                           recompute a delivered packet

DIR holds the customer's redacted inputs: case.json, records.jsonl, settlement.csv.
OUT receives packet.json and packet.md for the customer, and public-record.json for the record.
Standard library only. No network and no clock: the same inputs always give the same bytes.
The price is the ratified one (PRICING__OF__RECORD__09). README.md describes the input format.
"""
import argparse
import csv
import hashlib
import io
import json
import re
import secrets
import sys
from datetime import date, datetime
from decimal import Decimal, Inexact, localcontext
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE_PRICE, OVERAGE_PRICE = Decimal("25"), Decimal("6.50")
BASE_RECORDS, OVERAGE_RECORDS = 200, 100
NUMBER = re.compile(r"-?(0|[1-9][0-9]{0,29})(\.[0-9]{1,30})?\Z")
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/#-]{0,127}\Z")
CASE_FIELDS = {"schema", "case_id", "opened_at", "delete_by", "nonce", "question", "settlement_asset", "overage_accepted", "terms_sha256"}
SETTLEMENT_FIELDS = ["settlement_id", "at", "asset", "amount", "payout_ref"]
COMMON = {"record_id", "at", "kind", "asset"}
KINDS = {  # kind: (required fields, optional fields)
    "QUOTE": ({"quantity", "price"}, set()),
    "FILL": ({"quantity", "price"}, {"quote_ref", "event_ref"}),
    "FEE": ({"amount", "label"}, {"event_ref", "basis", "rate", "rate_ref"}),
    "ADJUSTMENT": ({"amount", "label"}, {"event_ref", "basis", "rate", "rate_ref"}),
    "DEPOSIT": ({"amount"}, {"event_ref"}),
    "PAYOUT": ({"amount"}, {"event_ref"}),
    "BALANCE": ({"amount"}, set()),
}
# Never accepted, at any point. A hit names the place and the type, never the value.
SCREEN = {
    "PRIVATE_KEY": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY|\b[xyz]prv[A-Za-z0-9]{50,}"),
    "API_SECRET": re.compile(r"\b(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{8,}|\bsk-[A-Za-z0-9_-]{16,}|\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_[A-Za-z0-9]{20,}|\bgithub_pat_\w{20,}"),
    "SECRET_FIELD": re.compile(r"(?i)\b(?:private[ _-]?key|secret[ _-]?key|api[ _-]?(?:key|secret)|seed[ _-]?phrase|mnemonic|password|passphrase)\b\W{0,5}\S"),
    "EMAIL_ADDRESS": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
}


class Refused(Exception):
    def __init__(self, code, detail):
        super().__init__(f"{code}: {detail}")
        self.code, self.detail = code, detail


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def show(value):
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def number(text, where, signed=False):
    if not isinstance(text, str) or not NUMBER.match(text):
        raise Refused("NUMBER_NOT_EXACT", f"{where} must be a plain decimal written as text")
    value = Decimal(text)
    if value < 0 and not signed:
        raise Refused("NUMBER_NEGATIVE", f"{where} must not be negative")
    return value


def token(text, where):
    if not isinstance(text, str) or not TOKEN.match(text):
        raise Refused("FIELD_INVALID", f"{where} must be a short reference without spaces")
    return text


def moment(text, where):
    try:
        if not isinstance(text, str) or not text.endswith("Z"):
            raise ValueError
        return datetime.fromisoformat(text[:-1] + "+00:00")
    except ValueError:
        raise Refused("TIME_INVALID", f"{where} must be a UTC time ending in Z") from None


def unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("a field appears twice")
        out[key] = value
    return out


def parse(text, where):
    try:
        value = json.loads(text, object_pairs_hook=unique_object)
    except ValueError:
        raise Refused("INPUT_NOT_JSON", where) from None
    if not isinstance(value, dict):
        raise Refused("INPUT_NOT_JSON", f"{where} is not an object")
    return value


def price_for(count):
    extra = max(0, count - BASE_RECORDS)
    blocks = -(-extra // OVERAGE_RECORDS)
    return BASE_PRICE + OVERAGE_PRICE * blocks, blocks


def load(folder):
    raw = {}
    for name in ("case.json", "records.jsonl", "settlement.csv"):
        path = folder / name
        if path.is_symlink() or not path.is_file():
            raise Refused("INPUT_MISSING", name)
        raw[name] = path.read_bytes()
        try:
            text = raw[name].decode("utf-8")
        except UnicodeDecodeError:
            raise Refused("INPUT_NOT_UTF8", name) from None
        for n, line in enumerate(text.split("\n"), 1):
            for kind, pattern in SCREEN.items():
                if pattern.search(line):
                    raise Refused("FORBIDDEN_CONTENT", f"{kind} in {name} line {n}")
    case = parse(raw["case.json"].decode(), "case.json")
    if set(case) != CASE_FIELDS or case["schema"] != "stegverse.reconstruction-case/v1":
        raise Refused("CASE_FIELDS_INVALID", "case.json must hold exactly the fields written by `open`")
    if not isinstance(case["case_id"], str) or not re.fullmatch(r"SVRC-[0-9a-f]{16}", case["case_id"]):
        raise Refused("CASE_FIELDS_INVALID", "case_id")
    if not isinstance(case["nonce"], str) or not re.fullmatch(r"[0-9a-f]{64}", case["nonce"]):
        raise Refused("CASE_FIELDS_INVALID", "nonce")
    if not isinstance(case["question"], str) or not case["question"].strip():
        raise Refused("CASE_FIELDS_INVALID", "question: state the discrepancy to explain")
    if not isinstance(case["overage_accepted"], bool):
        raise Refused("CASE_FIELDS_INVALID", "overage_accepted must be true or false")
    opened = moment(case["opened_at"], "opened_at")
    try:
        if date.fromisoformat(case["delete_by"]) < opened.date():
            raise ValueError
    except (TypeError, ValueError):
        raise Refused("CASE_FIELDS_INVALID", "delete_by must be a date on or after the case opened") from None
    token(case["settlement_asset"], "settlement_asset")
    if case["terms_sha256"] != sha((HERE / "TERMS.md").read_bytes()):
        raise Refused("TERMS_CHANGED", "the case was opened under different terms; reopen it under the current ones")
    return case, raw


def read_records(raw, case):
    lines = [(n, l) for n, l in enumerate(raw.decode().split("\n"), 1) if l.strip()]
    if not lines:
        raise Refused("NO_RECORDS", "records.jsonl is empty")
    price, blocks = price_for(len(lines))
    if blocks and not case["overage_accepted"]:
        raise Refused("OVERAGE_NOT_ACCEPTED", f"{len(lines)} records is over the {BASE_RECORDS} in scope; the case would cost ${price:.2f}")
    seen, records, repeated, last = {}, [], [], None
    for n, line in lines:
        where = f"records.jsonl line {n}"
        r = parse(line, where)
        need, may = KINDS.get(r.get("kind") if isinstance(r.get("kind"), str) else None, (None, None))
        if need is None:
            raise Refused("RECORD_KIND_UNKNOWN", where)
        if not COMMON | need <= set(r) or not set(r) <= COMMON | need | may:
            raise Refused("RECORD_FIELDS_INVALID", f"{where}: {r['kind']} takes {sorted(COMMON | need)} and may take {sorted(may)}")
        for field in ("record_id", "asset", "quote_ref", "event_ref", "rate_ref"):
            if field in r:
                token(r[field], f"{where} {field}")
        if "label" in r and (not isinstance(r["label"], str) or not r["label"].strip()):
            raise Refused("FIELD_INVALID", f"{where} label")
        if r.get("basis", "RECEIPT") not in ("RECEIPT", "ESTIMATE"):
            raise Refused("FIELD_INVALID", f"{where} basis must be RECEIPT or ESTIMATE")
        if ("rate" in r) != ("rate_ref" in r):
            raise Refused("FIELD_INVALID", f"{where}: a rate needs a rate_ref, and the reverse")
        r["_at"] = moment(r["at"], f"{where} at")
        for field in ("quantity", "price", "amount", "rate"):
            if field in r:
                r["_" + field] = number(r[field], f"{where} {field}", signed=field == "amount" and r["kind"] in ("ADJUSTMENT", "BALANCE"))
        rid = r["record_id"]
        if rid in seen:
            if seen[rid] != line.strip() and canonical(parse(seen[rid], where)) != canonical(parse(line, where)):
                raise Refused("RECORD_ID_CONFLICT", f"{rid} appears twice with different contents")
            repeated.append(rid)
            continue
        seen[rid] = line.strip()
        if last and r["_at"] < last:
            raise Refused("RECORDS_OUT_OF_ORDER", f"{where} is earlier than the record before it")
        last = r["_at"]
        records.append(r)
    return records, repeated, len(lines), price, blocks


def read_settlement(raw):
    reader = csv.reader(io.StringIO(raw.decode(), newline=""), strict=True)
    try:
        rows = [r for r in reader if r]
    except csv.Error:
        raise Refused("SETTLEMENT_INVALID", "settlement.csv is not valid CSV") from None
    if not rows or rows[0] != SETTLEMENT_FIELDS:
        raise Refused("SETTLEMENT_INVALID", "the header must be " + ",".join(SETTLEMENT_FIELDS))
    out, ids = [], set()
    for n, row in enumerate(rows[1:], 2):
        if len(row) != len(SETTLEMENT_FIELDS):
            raise Refused("SETTLEMENT_INVALID", f"row {n} has the wrong number of columns")
        s = dict(zip(SETTLEMENT_FIELDS, row))
        token(s["settlement_id"], f"settlement row {n} settlement_id")
        token(s["asset"], f"settlement row {n} asset")
        if s["payout_ref"]:
            token(s["payout_ref"], f"settlement row {n} payout_ref")
        moment(s["at"], f"settlement row {n} at")
        if s["settlement_id"] in ids:
            raise Refused("SETTLEMENT_INVALID", f"settlement_id {s['settlement_id']} appears twice")
        ids.add(s["settlement_id"])
        s["_amount"] = number(s["amount"], f"settlement row {n} amount")
        out.append(s)
    return out


def reconcile(case, records, settlement):
    unit = case["settlement_asset"]
    lines, unknowns, estimates, other, used = [], [], [], [], {}

    def unknown(code, ref, detail, amount=None):
        unknowns.append({"code": code, "ref": ref, "detail": detail, "amount": None if amount is None else show(amount)})

    def once(r):
        """True if this record names a ledger event that no earlier record has used."""
        ref = r.get("event_ref")
        if not ref:
            unknown("NO_LEDGER_EVENT", r["record_id"], f"{r['kind']} names no ledger event, so it is not counted", r.get("_amount"))
            return False
        if ref in used:
            unknown("LEDGER_EVENT_REUSED", r["record_id"], f"names the same ledger event as {used[ref]}, so it is not counted", r.get("_amount"))
            return False
        used[ref] = r["record_id"]
        return True

    quotes = {r["record_id"]: r for r in records if r["kind"] == "QUOTE"}
    if not quotes:
        raise Refused("NO_QUOTE", "at least one QUOTE record is needed")
    for q in quotes.values():
        if q["asset"] != unit:
            raise Refused("QUOTE_ASSET_DIFFERS", f"{q['record_id']} is not priced in {unit}")
    quoted = sum((q["_quantity"] * q["_price"] for q in quotes.values()), Decimal(0))
    filled = dict.fromkeys(quotes, Decimal(0))
    price_effect = fees = adjustments = Decimal(0)
    for r in records:
        if r["kind"] == "FILL":
            q = quotes.get(r.get("quote_ref"))
            if q is None or r["asset"] != unit:
                unknown("FILL_NOT_TIED_TO_QUOTE", r["record_id"], "no matching quote in the record, so it is not counted", r["_quantity"] * r["_price"])
                continue
            if not once(r):
                continue
            filled[q["record_id"]] += r["_quantity"]
            gap = r["_quantity"] * (q["_price"] - r["_price"])
            price_effect += gap
            lines.append({"type": "PRICE_DIFFERENCE", "ref": r["record_id"], "event_ref": r["event_ref"], "against": q["record_id"],
                          "arithmetic": f"{show(r['_quantity'])} x ({show(q['_price'])} - {show(r['_price'])})", "deduction": show(gap)})
        elif r["kind"] in ("FEE", "ADJUSTMENT"):
            if r.get("basis") == "ESTIMATE":
                estimates.append({"ref": r["record_id"], "label": r["label"], "asset": r["asset"], "amount": show(r["_amount"])})
                continue
            if not once(r):
                continue
            if r["asset"] != unit:
                # Paid from another balance, so it never touched the settlement proceeds. Reported, not deducted.
                other.append({"type": r["kind"], "ref": r["record_id"], "event_ref": r["event_ref"], "label": r["label"], "asset": r["asset"], "amount": show(r["_amount"]),
                              "value": show(r["_amount"] * r["_rate"]) if "_rate" in r else None, "rate": r.get("rate"), "rate_ref": r.get("rate_ref")})
                continue
            if r["kind"] == "FEE":
                fees += r["_amount"]
            else:
                adjustments += r["_amount"]
            lines.append({"type": r["kind"], "ref": r["record_id"], "event_ref": r["event_ref"], "label": r["label"], "arithmetic": show(r["_amount"]),
                          "deduction": show(r["_amount"] if r["kind"] == "FEE" else -r["_amount"])})
    unfilled = Decimal(0)
    for rid, q in quotes.items():
        left = q["_quantity"] - filled[rid]
        if left:
            unfilled += left * q["_price"]
            lines.append({"type": "UNFILLED_QUANTITY" if left > 0 else "OVERFILLED_QUANTITY", "ref": rid, "event_ref": None,
                          "arithmetic": f"({show(q['_quantity'])} - {show(filled[rid])}) x {show(q['_price'])}", "deduction": show(left * q["_price"])})
    expected = quoted - price_effect - unfilled - fees + adjustments

    payouts = {r["record_id"]: r for r in records if r["kind"] == "PAYOUT"}
    paid, matched = Decimal(0), {}
    for s in settlement:
        if s["asset"] != unit:
            unknown("SETTLED_IN_OTHER_ASSET", s["settlement_id"], f"settled in {s['asset']}, so it is not counted", s["_amount"])
            continue
        paid += s["_amount"]
        p = payouts.get(s["payout_ref"])
        if p is None:
            unknown("SETTLEMENT_WITHOUT_PAYOUT_RECORD", s["settlement_id"], "counted as received, but no payout record matches it", s["_amount"])
        else:
            matched.setdefault(p["record_id"], []).append(s["_amount"])
    for rid, p in payouts.items():
        got = sum(matched.get(rid, []), Decimal(0))
        if rid not in matched:
            unknown("PAYOUT_NOT_SETTLED", rid, "recorded as paid out, but not in the settlement export", p["_amount"])
        elif got != p["_amount"] and p["asset"] == unit:
            unknown("PAYOUT_AMOUNT_DIFFERS", rid, f"recorded {show(p['_amount'])}, settled {show(got)}", p["_amount"] - got)

    checkpoints, running = [], {}
    for r in records:
        a = r["asset"]
        if r["kind"] == "BALANCE":
            if a not in running:
                checkpoints.append({"ref": r["record_id"], "asset": a, "stated": show(r["_amount"]), "replayed": None, "result": "OPENING"})
            else:
                have, since = running[a]
                ok = have == r["_amount"]
                checkpoints.append({"ref": r["record_id"], "asset": a, "stated": show(r["_amount"]), "replayed": show(have), "result": "MATCH" if ok else "DIFFERS",
                                    **({} if ok else {"difference": show(r["_amount"] - have), "since": since})})
            running[a] = (r["_amount"], r["record_id"])
            continue
        if a not in running or r.get("basis") == "ESTIMATE" or r["kind"] == "QUOTE":
            continue
        move = {"FILL": lambda: r["_quantity"] * r["_price"], "FEE": lambda: -r["_amount"], "ADJUSTMENT": lambda: r["_amount"],
                "DEPOSIT": lambda: r["_amount"], "PAYOUT": lambda: -r["_amount"]}[r["kind"]]()
        running[a] = (running[a][0] + move, running[a][1])
    residual = expected - paid
    broken = [c for c in checkpoints if c["result"] == "DIFFERS"]
    if residual:
        determination = "DIFFERENCE_UNEXPLAINED"
    elif unknowns or broken or estimates:
        determination = "RECONCILED_WITH_NAMED_UNKNOWNS"
    else:
        determination = "RECONCILED"
    totals = {"asset": unit, "quoted_value": show(quoted), "price_difference": show(price_effect), "unfilled": show(unfilled), "fees": show(fees),
              "adjustments": show(adjustments), "expected_proceeds": show(expected), "actual_proceeds": show(paid), "unexplained": show(residual)}
    return determination, totals, lines, other, estimates, unknowns, checkpoints


def execute(folder):
    """Return (packet, public record). A refusal is a priced-at-zero packet, never an exception to the caller."""
    engine = sha(Path(__file__).read_bytes())
    case = None
    try:
        with localcontext() as ctx:
            ctx.prec = 200
            ctx.traps[Inexact] = True  # never round
            case, raw = load(folder)
            records, repeated, count, price, blocks = read_records(raw["records.jsonl"], case)
            settlement = read_settlement(raw["settlement.csv"])
            determination, totals, lines, other, estimates, unknowns, checkpoints = reconcile(case, records, settlement)
    except Refused as r:
        packet = {"schema": "stegverse.reconstruction-packet/v1", "case_id": case["case_id"] if case else None, "nonce": case["nonce"] if case else None,
                  "engine_sha256": engine, "determination": "REFUSED", "refusal": {"code": r.code, "detail": r.detail}, "price_usd": "0.00"}
        return packet, None
    packet = {
        "schema": "stegverse.reconstruction-packet/v1", "case_id": case["case_id"], "nonce": case["nonce"], "engine_sha256": engine,
        "terms_sha256": case["terms_sha256"], "opened_at": case["opened_at"], "delete_by": case["delete_by"], "question": case["question"],
        "inputs": {name: {"sha256": sha(data), "size_bytes": len(data)} for name, data in sorted(raw.items())},
        "scope": {"records_submitted": count, "records_in_base_scope": BASE_RECORDS, "overage_blocks": blocks, "settlement_rows": len(settlement), "resolution": "RECEIPT"},
        "price_usd": f"{price:.2f}", "determination": determination, "totals": totals, "lines": lines, "paid_in_other_assets": other, "estimates_not_counted": estimates,
        "named_unknowns": unknowns, "checkpoints": checkpoints, "repeated_records_counted_once": repeated,
    }
    public = {"schema": "stegverse.reconstruction-public-record/v1", "case_id": case["case_id"], "opened_at": case["opened_at"], "delete_by": case["delete_by"],
              "determination": determination, "price_usd": packet["price_usd"], "packet_sha256": sha(canonical(packet)), "engine_sha256": engine,
              "terms_sha256": case["terms_sha256"]}
    return packet, public


def render(packet):
    if packet["determination"] == "REFUSED":
        return f"# Case {packet['case_id'] or '(not opened)'}: refused\n\n{packet['refusal']['code']}: {packet['refusal']['detail']}\n\nNo charge.\n"
    t, unit = packet["totals"], packet["totals"]["asset"]
    cell = lambda x: str(x).replace("|", "\\|").replace("\n", " ")
    head = {"RECONCILED": "The record explains the whole difference.",
            "RECONCILED_WITH_NAMED_UNKNOWNS": "The totals agree, but the record leaves the open points listed below.",
            "DIFFERENCE_UNEXPLAINED": f"You received {t['unexplained'][1:]} {unit} more than the record explains." if t["unexplained"].startswith("-") else f"The record does not explain {t['unexplained']} {unit}."}[packet["determination"]]
    out = [f"# Case {packet['case_id']}", "", f"**{head}**", "", f"Your question: {cell(packet['question'])}", "", f"| | {unit} |", "|---|---|",
           f"| Quoted value | {t['quoted_value']} |", f"| Less price difference | {t['price_difference']} |", f"| Less quantity not filled | {t['unfilled']} |",
           f"| Less fees | {t['fees']} |", f"| Plus adjustments | {t['adjustments']} |", f"| Expected proceeds | {t['expected_proceeds']} |",
           f"| Actual proceeds | {t['actual_proceeds']} |", f"| **Unexplained** | **{t['unexplained']}** |", ""]
    if packet["lines"]:
        out += ["## Each deduction and its ledger event", "", "| Type | Record | Ledger event | Arithmetic | Deduction |", "|---|---|---|---|---|"]
        out += [f"| {cell(l.get('label') or l['type'])} | {l['ref']} | {l['event_ref'] or 'none'} | {l['arithmetic']} | {l['deduction']} |" for l in packet["lines"]] + [""]
    if packet["paid_in_other_assets"]:
        out += ["## Paid in another asset, so not part of the proceeds", ""] + [f"- {cell(o['label'])} ({o['ref']}): {o['amount']} {o['asset']}" + (f", worth {o['value']} {unit} at {o['rate']} ({o['rate_ref']})" if o["value"] is not None else "") for o in packet["paid_in_other_assets"]] + [""]
    if packet["named_unknowns"]:
        out += ["## What the record does not show", ""] + [f"- **{u['code']}** ({u['ref']}): {u['detail']}" + (f". Amount: {u['amount']}" if u["amount"] else "") for u in packet["named_unknowns"]] + [""]
    if packet["estimates_not_counted"]:
        out += ["## Estimates, not counted", ""] + [f"- {cell(e['label'])} ({e['ref']}): {e['amount']} {e['asset']}" for e in packet["estimates_not_counted"]] + [""]
    if packet["checkpoints"]:
        out += ["## Balance checkpoints", ""] + [f"- {c['ref']}, {c['asset']}: stated {c['stated']}" + ("" if c["replayed"] is None else f", replayed {c['replayed']}") + f", {c['result']}" + (f" by {c['difference']} since {c['since']}" if "difference" in c else "") for c in packet["checkpoints"]] + [""]
    out += [f"Price: ${packet['price_usd']}. Your files are deleted by {packet['delete_by']}.", "", "To check this yourself, run `case.py verify` on your own copy of the inputs.", ""]
    return "\n".join(out)


def cmd_open(a):
    folder = Path(a.dir)
    terms = (HERE / "TERMS.md").read_bytes()
    case = {"schema": "stegverse.reconstruction-case/v1", "case_id": "SVRC-" + secrets.token_hex(8), "opened_at": a.opened_at, "delete_by": a.delete_by,
            "nonce": secrets.token_hex(32), "question": "", "settlement_asset": a.settlement_asset, "overage_accepted": False, "terms_sha256": sha(terms)}
    try:
        opened = moment(a.opened_at, "opened_at")
        token(a.settlement_asset, "settlement_asset")
        if date.fromisoformat(a.delete_by) < opened.date():
            raise ValueError
    except (Refused, ValueError):
        print("REFUSED: check --opened-at (UTC, ending in Z), --delete-by (a date on or after it) and --settlement-asset", file=sys.stderr)
        return 2
    folder.mkdir(parents=True, exist_ok=True)
    try:
        with open(folder / "case.json", "x", encoding="utf-8") as f:
            f.write(json.dumps(case, indent=2) + "\n")
    except FileExistsError:
        print("REFUSED: this folder already holds a case", file=sys.stderr)
        return 2
    print(terms.decode())
    print(json.dumps({k: case[k] for k in ("case_id", "opened_at", "delete_by", "terms_sha256")}))
    return 0


def cmd_run(a):
    packet, public = execute(Path(a.dir))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "packet.json").write_bytes(canonical(packet) + b"\n")
    (out / "packet.md").write_text(render(packet), encoding="utf-8")
    if public is None:
        (out / "public-record.json").unlink(missing_ok=True)
        print(json.dumps({"determination": "REFUSED", **packet["refusal"], "price_usd": "0.00"}))
        return 2
    (out / "public-record.json").write_bytes(canonical(public) + b"\n")
    print(canonical(public).decode())
    return 0


def cmd_verify(a):
    packet, public = execute(Path(a.dir))
    ok = Path(a.packet).read_bytes() == canonical(packet) + b"\n"
    if a.public:
        ok = ok and public is not None and Path(a.public).read_bytes() == canonical(public) + b"\n"
    print("MATCH" if ok else "DIFFERS")
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    o = s.add_parser("open"); o.add_argument("dir"); o.add_argument("--opened-at", required=True); o.add_argument("--delete-by", required=True); o.add_argument("--settlement-asset", required=True); o.set_defaults(f=cmd_open)
    r = s.add_parser("run"); r.add_argument("dir"); r.add_argument("--out", required=True); r.set_defaults(f=cmd_run)
    v = s.add_parser("verify"); v.add_argument("dir"); v.add_argument("--packet", required=True); v.add_argument("--public"); v.set_defaults(f=cmd_verify)
    a = p.parse_args(argv)
    return a.f(a)


if __name__ == "__main__":
    sys.exit(main())
