# KV Assistant Version 3 · Public runtime evidence

KV-ASSISTANT-V3-REVIEWABLE-PACKAGE-001 · STEGVERSE-WORKSPACE-ANY-DEVICE-KV-SURFACE-001 · COSV 10500000110000  
CODEX · ChatGPT Work Mode / Codex GPT-6 family · exact serving pairing UNVERIFIED-FOR-PAIRING · #3507 · 2026-12-25 UTC

[Public review](https://kv-review-v3.stegverse.org/) · [Assistant](https://kv-review-v3.stegverse.org/dist/index.html) · [Browser replay](https://kv-review-v3.stegverse.org/index.html) · [Manifest](https://kv-review-v3.stegverse.org/manifest.json)

Independent network observations through fresh Firecrawl browser requests, no supplied cookies, authorization or OpenAI session. Cache age limit zero. All three final URLs matched their requests, HTTP 200. Observed by 23:10:24 UTC.

- https://kv-review-v3.stegverse.org/ · HTTP 200 · 01a2af77-f404-72a3-91e1-9e7e4939fce1

PASS · Manifest and 16 files match without credentials.

- https://kv-review-v3.stegverse.org/index.html · HTTP 200 · 01a2af78-142b-7559-a412-c400456fbf0f

# KV Assistant V3 · Independent review

**PASS · 5 of 5 browser checks**

1. PASS · C5 · 390 × 844 layout, controls, and collapsed sidebar
2. PASS · C1 · name saved through form and retained after reload
3. PASS · C2 · typed activation and independent capabilities
4. PASS · C3 · injected replay mismatch removes projection only
5. PASS · C4 · project switch and return preserve separate chats and activations

- https://kv-review-v3.stegverse.org/dist/index.html · HTTP 200 · 01a2af78-37bd-74e1-9e85-924286ede74e

# How can I help with your KV? · Local guide · CODEX · No network actions

The landing page uses fetch with credentials omitted and redirects rejected for the pinned manifest and every payload file. Run browser replay in a fresh private window first. Existing demo storage stops the tests to avoid overwriting it. For local replay use Node 22+ and `node review.cjs --serve` in docs/kv-assistant-v3. Both original and additional Node suites passed against the retrieved files.

- [Source](https://github.com/StegVerse-Labs/.github/tree/8a901fd14cb886fbac199c23544c2cfa29fac2a2/docs/kv-assistant-v3) · PR #3616 · [prior receipt](https://github.com/StegVerse-Labs/.github/issues/3507#issuecomment-7950931257)
- Manifest SHA-256 `809f370a0a9fbe8080bd0670b9b5b4213a9471f632087f314cca5f4efec89d2b`
- Dedicated Cloudflare Worker `stegverse-kv-review-v3-8a901fd` · deployment 5e057947-f319-4545-bd8f-11da9ca03c94 · 2026-12-25T23:09:52.81898Z · version 309d899c-45eb-4e81-82ee-82ac86dceccb at 100% of this review hostname. No KV bindings.
- Worker module SHA-256 `4654320d30e5b2ac8c3c63e3dd6b55d33501fba7c4a02368f15894ac6dd62f07` reconstructed byte-for-byte against submitted source using docs/kv-assistant-v3-runtime/build.cjs. The wrapper adds the landing page and HTTP response headers outside the unchanged review package.

Scope limited to public sample review. Private Sites staging remains separate. Two source files retain the documented privacy substitutions. No resident KV, production NodeID verification, native inference, installer integration or authoritative activation. No physical iPhone validation or independent lane certification. Registry remains PROPOSED / UNCLAIMED.
