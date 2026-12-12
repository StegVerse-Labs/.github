# FIXTURE TRACE - barrier race at the append boundary (2026-12-07)
Grade: FIXTURE evidence. Scratch copy of anchor_chain.py (live module untouched),
fee verification stubbed (settled evidence for pi_FIXTURE_RACE), scratch chain.
Control per Tim Zlomke's specification: a barrier after both requests passed
validation, before either appends; both then released through the same append
implementation.

Event sequence:
 1. [req-1] verify_fee: stubbed settled evidence for pi_FIXTURE_RACE
 2. [req-2] verify_fee: stubbed settled evidence for pi_FIXTURE_RACE
 3. [req-1] consumed_check_validation: result=None (payment not consumed)
 4. [req-1] barrier: validation passed; waiting
 5. [req-2] consumed_check_validation: result=None (payment not consumed)
 6. [req-2] barrier: validation passed; waiting
 7. [req-2] barrier: released; entering append boundary
 8. [req-2] consumed_check_in_lock: entries_seen=0 result=None
 9. [req-1] barrier: released; entering append boundary
10. [req-2] appended seq 1 (hash c582dcb5...)
11. [req-1] consumed_check_in_lock: entries_seen=1 result=1
12. [req-1] REFUSED: stripe payment pi_FIXTURE_RACE already backs anchor seq 1 (commit-boundary recheck)

Fixture chain: exactly 1 entry. The earlier validation of the losing request
did NOT carry it through commitment: eligibility was re-derived inside the
protected boundary and the request appended nothing.
