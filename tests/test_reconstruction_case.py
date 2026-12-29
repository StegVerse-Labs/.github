"""RECONSTRUCTION-CASE-SERVICE-001, Leg B: the case engine on fictional fixtures and hostile inputs."""
import contextlib
import importlib.util
import io
import json
import shutil
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "fixtures" / "reconstruction-case"
spec = importlib.util.spec_from_file_location("reconstruction_case", ROOT / "tools" / "reconstruction_case" / "case.py")
case = importlib.util.module_from_spec(spec)
spec.loader.exec_module(case)


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.dir = self.tmp / "in"
        shutil.copytree(FIX / "reconciled", self.dir)

    def records(self):
        return [json.loads(l) for l in (self.dir / "records.jsonl").read_text().splitlines()]

    def write(self, rows):
        (self.dir / "records.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))

    def edit(self, rid, **change):
        rows = self.records()
        for r in rows:
            if r["record_id"] == rid:
                r.update(change)
                for k in [k for k, v in r.items() if v is None]:
                    del r[k]
        self.write(rows)

    def set_case(self, **change):
        p = self.dir / "case.json"
        p.write_text(json.dumps({**json.loads(p.read_text()), **change}))

    def run_case(self):
        return case.execute(self.dir)

    def refused(self, code):
        packet, public = self.run_case()
        self.assertEqual(packet["determination"], "REFUSED", packet)
        self.assertEqual(packet["refusal"]["code"], code)
        self.assertEqual(packet["price_usd"], "0.00")
        self.assertIsNone(public)
        return packet

    def cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = case.main([str(a) for a in args])
        return code, out.getvalue()


class Fixtures(Base):
    def test_reconciled(self):
        packet, public = self.run_case()
        self.assertEqual(packet["determination"], "RECONCILED")
        self.assertEqual(packet["totals"], {"asset": "USDC", "quoted_value": "1000", "price_difference": "6", "unfilled": "0", "fees": "3.485",
                                            "adjustments": "0", "expected_proceeds": "990.515", "actual_proceeds": "990.515", "unexplained": "0"})
        self.assertEqual(public["price_usd"], "25.00")
        self.assertEqual([c["result"] for c in packet["checkpoints"]], ["OPENING", "OPENING", "MATCH", "MATCH"])

    def test_unexplained_difference_is_not_closed_with_an_estimate(self):
        packet, _ = case.execute(FIX / "unexplained")
        self.assertEqual(packet["determination"], "DIFFERENCE_UNEXPLAINED")
        self.assertEqual(packet["totals"]["unexplained"], "15")
        self.assertEqual(packet["estimates_not_counted"][0]["amount"], "15")
        self.assertEqual(packet["checkpoints"][-1]["difference"], "-15")

    def test_deductions_sum_to_the_gap_and_name_distinct_events(self):
        packet, _ = self.run_case()
        t = packet["totals"]
        self.assertEqual(sum(Decimal(l["deduction"]) for l in packet["lines"]), Decimal(t["quoted_value"]) - Decimal(t["expected_proceeds"]))
        events = [l["event_ref"] for l in packet["lines"]]
        self.assertEqual(len(events), len(set(events)))


class Delivery(Base):
    def test_same_inputs_same_bytes_and_verify(self):
        for n in ("a", "b"):
            self.assertEqual(self.cli("run", self.dir, "--out", self.tmp / n)[0], 0)
        for f in ("packet.json", "packet.md", "public-record.json"):
            self.assertEqual((self.tmp / "a" / f).read_bytes(), (self.tmp / "b" / f).read_bytes())
        args = ("verify", self.dir, "--packet", self.tmp / "a" / "packet.json", "--public", self.tmp / "a" / "public-record.json")
        self.assertEqual(self.cli(*args), (0, "MATCH\n"))
        self.edit("E1", amount="2.486")
        self.assertEqual(self.cli(*args), (1, "DIFFERS\n"))

    def test_edited_packet_fails_verify(self):
        self.cli("run", self.dir, "--out", self.tmp / "o")
        p = self.tmp / "o" / "packet.json"
        p.write_bytes(p.read_bytes().replace(b'"990.515"', b'"990.516"', 1))
        self.assertEqual(self.cli("verify", self.dir, "--packet", p)[0], 1)

    def test_public_record_holds_nothing_from_the_customer(self):
        packet, public = self.run_case()
        self.assertEqual(set(public), {"schema", "case_id", "opened_at", "delete_by", "determination", "price_usd", "packet_sha256", "engine_sha256", "terms_sha256"})
        text = json.dumps(public)
        for private in ("990.515", "trade-1001", "USDC", packet["nonce"], packet["question"], *[i["sha256"] for i in packet["inputs"].values()]):
            self.assertNotIn(private, text)

    def test_public_hash_depends_on_the_private_nonce(self):
        before = self.run_case()[1]["packet_sha256"]
        self.set_case(nonce="0" * 64)
        self.assertNotEqual(before, self.run_case()[1]["packet_sha256"])

    def test_open_states_terms_and_never_overwrites(self):
        d = self.tmp / "new"
        args = ("open", d, "--opened-at", "2026-12-26T18:00:00Z", "--delete-by", "2027-01-25", "--settlement-asset", "USDC")
        code, out = self.cli(*args)
        self.assertEqual(code, 0)
        for phrase in ("$25 per case", "$6.50", "200 records", "private key", "2027-01-25"):
            self.assertIn(phrase, out)
        self.assertEqual(self.cli(*args)[0], 2)
        for f in ("records.jsonl", "settlement.csv"):
            shutil.copy(self.dir / f, d / f)
        self.assertEqual(case.execute(d)[0]["refusal"]["code"], "CASE_FIELDS_INVALID")  # no question yet
        c = json.loads((d / "case.json").read_text())
        (d / "case.json").write_text(json.dumps({**c, "question": "Where did it go?"}))
        self.assertEqual(case.execute(d)[0]["determination"], "RECONCILED")

    def test_open_refuses_a_deletion_date_before_opening(self):
        self.assertEqual(self.cli("open", self.tmp / "n", "--opened-at", "2026-12-26T18:00:00Z", "--delete-by", "2026-12-25", "--settlement-asset", "USDC")[0], 2)

    def test_refused_run_removes_an_old_public_record(self):
        self.cli("run", self.dir, "--out", self.tmp / "o")
        self.edit("Q1", kind="NOPE")
        self.assertEqual(self.cli("run", self.dir, "--out", self.tmp / "o")[0], 2)
        self.assertFalse((self.tmp / "o" / "public-record.json").exists())


class Price(Base):
    def test_price_steps(self):
        for count, price in ((1, "25"), (200, "25"), (201, "31.50"), (300, "31.50"), (301, "38.00"), (1000, "77.00")):
            self.assertEqual(case.price_for(count)[0], Decimal(price), count)

    def test_overage_must_be_accepted_first(self):
        rows = self.records()
        extra = [{"record_id": f"Z{i}", "at": rows[-1]["at"], "kind": "BALANCE", "asset": "USDC", "amount": "0"} for i in range(200)]
        self.write(rows + extra)
        self.assertIn("$31.50", self.refused("OVERAGE_NOT_ACCEPTED")["refusal"]["detail"])
        self.set_case(overage_accepted=True)
        self.assertEqual(self.run_case()[0]["price_usd"], "31.50")


class Unknowns(Base):
    def codes(self):
        packet, _ = self.run_case()
        return packet, [u["code"] for u in packet["named_unknowns"]]

    def test_fee_without_a_ledger_event_is_not_counted(self):
        self.edit("E2", event_ref=None)
        packet, codes = self.codes()
        self.assertEqual((codes, packet["totals"]["unexplained"]), (["NO_LEDGER_EVENT"], "1"))

    def test_two_deductions_cannot_share_one_event(self):
        self.edit("E2", event_ref="fee-2001")
        packet, codes = self.codes()
        self.assertEqual((codes, packet["totals"]["unexplained"]), (["LEDGER_EVENT_REUSED"], "1"))

    def test_missing_fill_is_unfilled_not_hidden(self):
        self.write([r for r in self.records() if r["record_id"] != "F2"])
        packet, _ = self.run_case()
        self.assertEqual(packet["totals"]["unfilled"], "400")
        self.assertEqual(packet["determination"], "DIFFERENCE_UNEXPLAINED")

    def test_fill_without_quote(self):
        self.edit("F2", quote_ref="Q9")
        self.assertIn("FILL_NOT_TIED_TO_QUOTE", self.codes()[1])

    def test_unsettled_payout(self):
        (self.dir / "settlement.csv").write_text("settlement_id,at,asset,amount,payout_ref\n")
        packet, codes = self.codes()
        self.assertEqual((codes, packet["totals"]["actual_proceeds"]), (["PAYOUT_NOT_SETTLED"], "0"))

    def test_settlement_amount_differs(self):
        p = self.dir / "settlement.csv"
        p.write_text(p.read_text().replace("990.515", "990"))
        packet, codes = self.codes()
        self.assertEqual((codes, packet["totals"]["unexplained"]), (["PAYOUT_AMOUNT_DIFFERS"], "0.515"))

    def test_zero_gap_with_a_broken_checkpoint_is_not_a_clean_result(self):
        self.edit("B1", amount="3")
        self.assertEqual(self.run_case()[0]["determination"], "RECONCILED_WITH_NAMED_UNKNOWNS")

    def test_more_received_than_explained(self):
        p = self.dir / "settlement.csv"
        p.write_text(p.read_text().replace("990.515", "995.515"))
        packet, _ = self.run_case()
        self.assertEqual(packet["totals"]["unexplained"], "-5")
        self.assertIn("You received 5 USDC more than the record explains", case.render(packet))

    def test_other_asset_cost_is_reported_not_deducted(self):
        packet, _ = self.run_case()
        self.assertEqual(packet["paid_in_other_assets"][0]["value"], "1")
        self.assertNotIn("N1", [l["ref"] for l in packet["lines"]])

    def test_identical_repeat_is_counted_once(self):
        rows = self.records()
        self.write(rows[:6] + [rows[5]] + rows[6:])
        packet, _ = self.run_case()
        self.assertEqual((packet["repeated_records_counted_once"], packet["determination"]), (["E1"], "RECONCILED"))


class Refusals(Base):
    def test_secrets_and_personal_data_are_refused_without_echo(self):
        for text, kind in (("-----BEGIN PRIVATE KEY-----", "PRIVATE_KEY"), ("sk_live_" + "a1" * 12, "API_SECRET"), ("seed phrase: apple pear", "SECRET_FIELD"), ("person@example.com", "EMAIL_ADDRESS")):
            with self.subTest(kind):
                self.set_case(question=text)
                packet = self.refused("FORBIDDEN_CONTENT")
                self.assertIn(kind, packet["refusal"]["detail"])
                self.assertNotIn(text, json.dumps(packet) + case.render(packet))

    def test_numbers_must_be_exact_text(self):
        for bad in (2.485, "2,485", "1e3", "NaN", "Infinity", " 2", "2\n", "02", "٣", True, None):
            with self.subTest(repr(bad)):
                rows = self.records()
                rows[5]["amount"] = bad
                self.write(rows)
                self.refused("NUMBER_NOT_EXACT")

    def test_negative_fee(self):
        self.edit("E1", amount="-2.485")
        self.refused("NUMBER_NEGATIVE")

    def test_exact_at_extreme_precision(self):
        self.write([r for r in self.records() if r["record_id"] in ("Q1", "F1")])
        big, tiny = "9" * 30, "0." + "0" * 29 + "1"
        self.edit("Q1", quantity=big, price=tiny)
        self.edit("F1", quantity=big, price="0")
        (self.dir / "settlement.csv").write_text("settlement_id,at,asset,amount,payout_ref\n")
        self.assertEqual(self.run_case()[0]["totals"]["price_difference"], "0." + "9" * 30)

    def test_conflicting_repeat(self):
        rows = self.records()
        self.write(rows + [{**rows[-1], "amount": "1"}])
        self.refused("RECORD_ID_CONFLICT")

    def test_malformed_inputs(self):
        f = self.dir / "records.jsonl"
        good = f.read_text()
        for text, code in (("", "NO_RECORDS"), ("[]\n", "INPUT_NOT_JSON"), ('{"kind":"FEE","kind":"QUOTE"}\n', "INPUT_NOT_JSON"), ('{"kind":["FEE"]}\n', "RECORD_KIND_UNKNOWN"),
                           ("\n".join(reversed(good.splitlines())), "RECORDS_OUT_OF_ORDER"), (good.replace('"label": "Venue fee"', '"label": "Venue fee", "name": "x"'), "RECORD_FIELDS_INVALID")):
            with self.subTest(code):
                f.write_text(text)
                self.refused(code)
        f.write_bytes(b"\xff\xfe")
        self.refused("INPUT_NOT_UTF8")
        f.unlink()
        self.refused("INPUT_MISSING")

    def test_symlinked_input(self):
        f = self.dir / "settlement.csv"
        f.unlink()
        f.symlink_to(FIX / "reconciled" / "settlement.csv")
        self.refused("INPUT_MISSING")

    def test_settlement_format(self):
        f = self.dir / "settlement.csv"
        good = f.read_text()
        for text in ("", "a,b\n", good + good.splitlines()[1] + "\n", good.splitlines()[0] + "\nS1,2026-12-01T10:09:00Z,USDC\n"):
            f.write_text(text)
            self.refused("SETTLEMENT_INVALID")

    def test_changed_terms(self):
        self.set_case(terms_sha256="0" * 64)
        self.refused("TERMS_CHANGED")

    def test_terms_state_the_ratified_price(self):
        text = (ROOT / "tools" / "reconstruction_case" / "TERMS.md").read_text()
        self.assertIn(f"${case.BASE_PRICE} per case", text)
        self.assertIn(f"${case.OVERAGE_PRICE} for each additional {case.OVERAGE_RECORDS}", text)
        self.assertIn(f"Up to {case.BASE_RECORDS} records", text)


if __name__ == "__main__":
    unittest.main()
