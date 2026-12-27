# Reconstruction case engine

Leg B of `RECONSTRUCTION-CASE-SERVICE-001`. It takes one customer's redacted records and says where the difference between a quote and the money received went. Authority NONE.

It does not take in cases from the public (Leg A), deliver packets or collect payment (Leg C).

## Run a case

```
python3 tools/reconstruction_case/case.py open   CASE --opened-at 2026-12-26T18:00:00Z --delete-by 2027-01-25 --settlement-asset USDC
python3 tools/reconstruction_case/case.py run    CASE --out OUT
python3 tools/reconstruction_case/case.py verify CASE --packet OUT/packet.json --public OUT/public-record.json
```

`open` prints `TERMS.md` and writes `case.json`. Fill in `question`. Set `overage_accepted` to `true` only when the customer has accepted the price for more than 200 records. **Keep `CASE` and `OUT` out of any repository.** Only `public-record.json` may go on the record.

## Inputs

All numbers are decimals written as text, such as `"2.485"`. Times are UTC and end in `Z`.

`records.jsonl` holds one record per line, in time order. Every record has `record_id`, `at`, `kind` and `asset`.

| Kind | Also needs | May have |
|---|---|---|
| `QUOTE` | `quantity`, `price` | |
| `FILL` | `quantity`, `price` | `quote_ref`, `event_ref` |
| `FEE` | `amount`, `label` | `event_ref`, `basis`, `rate` with `rate_ref` |
| `ADJUSTMENT` (signed) | `amount`, `label` | `event_ref`, `basis`, `rate` with `rate_ref` |
| `DEPOSIT`, `PAYOUT` | `amount` | `event_ref` |
| `BALANCE` (a checkpoint) | `amount` | |

`event_ref` names the ledger event behind a record. `basis` is `RECEIPT` or `ESTIMATE`.

`settlement.csv` has the header `settlement_id,at,asset,amount,payout_ref`.

## Rules it follows

- Expected proceeds = quoted value − price difference − unfilled quantity − fees + adjustments. The arithmetic is exact and never rounded.
- A deduction counts only if it names a ledger event no other deduction uses.
- Estimates are listed and never used to close a gap.
- A cost paid in another asset is reported, not deducted, because it never touched the proceeds.
- Balances are replayed between checkpoints, so a break is placed between two named records.
- Private keys, API secrets, passwords and email addresses are refused. The refusal names the line, never the value. This is a pattern check, so it cannot catch every name or address.

## Results

`RECONCILED`, `RECONCILED_WITH_NAMED_UNKNOWNS`, `DIFFERENCE_UNEXPLAINED` or `REFUSED` (no charge).

The packet hash in the public record is mixed with a random value that only the packet holds, so nobody can guess a customer's amounts from it.

## Test

`python3 -m unittest tests.test_reconstruction_case`. The cases in `tests/fixtures/reconstruction-case/` are fictional.
