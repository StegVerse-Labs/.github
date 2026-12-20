# Three-fixture forensic evidence and replay pilot

Discharge is a filed receipt in the coordination folder; an in-chat summary discharges nothing.

Goal: `DFIR-EVIDENCE-REPLAY-PILOT-001`; owner [#3550](https://github.com/StegVerse-Labs/.github/issues/3550).
Canonical [handoff](../../docs/DFIR_EVIDENCE_REPLAY_PILOT_MIRROR_HANDOFF.md).
This is an offline reference/conformance pilot: 2,414 bytes of selected public
dataset evidence, 24 expected observations, no third-party Python dependencies,
accounts, API calls, executable samples, credentials or resident service.

## Run from the repository root

```sh
python -m unittest tests.test_dfir_fixture_pilot
python scripts/dfir_fixture_pilot.py run --manifest data/dfir-pilot/manifest.json --expected data/dfir-pilot/expected.json
```

For a report file, add `--out <new-report-path>`. Input files cannot be output
targets. Exit 0 means the declared reference observations match; exit 1 means
MISMATCH or a typed FAIL_CLOSED. It is not a governance ALLOW.

An investigator can produce a separate result without receiving the answers:

```sh
python scripts/dfir_fixture_pilot.py analyze --manifest data/dfir-pilot/manifest.json --out /tmp/dfir-candidate.json
python scripts/dfir_fixture_pilot.py run --manifest data/dfir-pilot/manifest.json --expected data/dfir-pilot/expected.json --candidate /tmp/dfir-candidate.json
```

The reference parser never reads expected.json. The evaluator verifies candidate
identity, every observation and exact locator against the source-derived
reference before scoring; missing findings lower recall, duplicate findings
cannot inflate scores, and unsupported interpretations/locators fail closed.
The supplied candidate is still a deterministic parser result. No StegAgent or
external LLM investigation was run in this pilot.

## Evidence and provenance

| Fixture | Bytes | Origin / derivation | Supported observation |
|---|---:|---|---|
| `fixtures/nitroba-control.pcap` | 540 | Original PCAP global header plus original records 1, 2, 4, 6, 7, 8, unchanged | Six IPv4 packet headers, source/destination, protocol and capture time; exact packet/byte spans |
| `fixtures/localpits-secure.log` | 1,850 | Complete `dnspits-logs-day2/log/secure` member from internaldns_logs.zip | Seventeen host/process/message records, exact lines/byte spans; absent year/zone remain null |
| `fixtures/textedit-email.txt` | 24 | Complete `Apple TextEdit/document1.txt` member from nps-2010-emails.zip | One provider-documented ASCII email pattern, exact byte span |

Provider pages: [Nitroba scenario](https://digitalcorpora.org/corpora/scenarios/nitroba-university-harassment-scenario/),
[NPS email-search dataset](https://digitalcorpora.org/corpora/disk-images/nps-2010-emails/),
[Digital Corpora terms](https://digitalcorpora.org/about-digitalcorpora/terms-of-use/).
The manifest retains exact source URLs, byte lengths, retrieval times, SHA-256s,
rights reference and extraction mapping. Default CC0 applies to original
scenario/test material, with provider copyright exclusions retained. Only
selected scenario/test bytes are included; no software or protected solutions.
This establishes the permission basis for these research fixtures, not a blanket
permission to republish every artifact on the seven training sites.

The entire 56,180,821-byte Nitroba source capture was retrieved and its SHA-256
matched the separately published provider value
`2b77a9eaefc1d6af163d1ba793c96dbccacb04e6befdf1a0b01f8c67553ec2fb`.
The other two archives' full digests were computed on TLS retrieval and pinned;
no separately published SHA-256 was found for them. Never upgrade these local
pins into independently authenticated original acquisition/custody evidence.
Original collectors, original acquisition times and acquisition authority remain
explicitly unknown. Reproducing an archive extraction proves derivation, not the
truth or completeness of the source scenario.

## Reproduce source derivations

If the three original objects are already in a local cache:

```sh
python scripts/prepare_dfir_fixtures.py --manifest data/dfir-pilot/manifest.json --source-dir /path/to/source-cache
```

Or add `--download` to retrieve the three exact allowlisted public objects
(58,398,514 bytes total) and check all full source digests. The source cache is
separate from evidence and not committed. The preparer compares all derived
bytes with the committed fixtures without rewriting them. The normal pilot
runner remains offline; CI uses the committed small fixtures and needs no
provider access. [Source-derivation receipt](../../receipts/dfir-pilot-source-derivation.json).

## Measurement and interpretation

The deterministic result binds the normalized manifest, candidate and expected
observation set to replay digests. Two fresh reads must return equal canonical
analysis; tests also compare fresh normal and optimized Python processes.
Parser source SHA-256 and Python version are recorded as lineage. Wall time is
measured separately and excluded from deterministic equality. Monetary compute
cost is NOT_MEASURED; zero external API calls is not a claim that compute is free.

Expected observations are an author-curated reference set. Packet values came
from a separate fixed-offset inspection of selected source records; host values
from fixed-column source-log inspection; the email address is provider-documented.
All 24 match with zero unexpected or missing facts. This is local fixture
conformance, not an independently held-out estimate of agent accuracy or evidence
of incident-detection skill. Public benchmark contamination is not ruled out.
Unseen-case and independent-review results remain unmeasured.

During construction, a wrong hand-written PCAP UTC time caused 6 mismatches;
an independent epoch conversion confirmed `2008-07-22T01:51:07Z`. The expectation
was corrected, and a regression now proves that wrong golden time causes
MISMATCH. This is a reference-data correction, not a performance improvement.

The parsers support classic Ethernet/IPv4 PCAP, RFC3164-shaped UTF-8 log records,
and uncompressed UTF-8 email-pattern search. They do not implement packet
reassembly, protocol threat detectors, filesystem parsing, compressed documents,
RAM acquisition, attribution, legal admissibility or production automation.
Log year/timezone are never inferred from archive names, neighboring packets or
retrieval time. Findings preserve uncertainty and make no incident inference.

Negative tests exercise changed/missing/oversized evidence; missing rights,
source pins and acquisition overclaims; traversal/symlinks; malformed PCAP/logs;
unsupported formats; timestamp ambiguity; evidence containing instructions;
forged locators/claims; duplicates; missing findings; invalid expectations;
authority escalation; input-overwrite prevention; and fresh-process replay.
An instruction-in-data test shows the deterministic parser treats text as data;
it does not establish the prompt-injection resistance of an LLM agent.

## Continuing safely

Registry state stays `PROPOSED`; native claim/fence remain null. Source tests and
CI do not authorize production execution, release or propagation. A non-author
reviewer should reproduce the committed fixture outputs, inspect rights and
source pins, and separately reproduce the full-source derivations if available.
Then any integration into StegAgents, StegGuardian or StegScholar proceeds under
its existing owner and admitted scope. No user-operated second device is needed.
