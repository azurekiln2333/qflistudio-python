# Execution and review

The approved frozen contract and local design were reviewed before marking this
record in_progress. The root owns Git/PR/CI. Workers edit disjoint scopes in one
isolated worktree and must preserve each other's changes.

1. Add common byte-oriented execution options without changing the legacy ABI.
   Cover embedded NUL, argv, leased imports, output FD separation, compile without
   side effects, cancellation, cleanup and repeated legacy calls on hosted C tests.
2. Build real PIE action/CLI adapters against the app's final runtime bytes.
   Cover strict JSON/UTF-8, duplicate keys, request paths/ownership, output framing,
   lease identity, finite stdin, limits, nonzero exits and bytecode rerun.
   Apply amendment 1: required boolean stdinPresent, canonical 32-hex sessionId,
   explicit empty-input cases and preaccept versus correlated error coverage.
   Apply amendment 2 at 9e74ae678acf87573700161c38bc83e4aa09334f: preserve JSON
   numeric tokens, distinguish structural rejection from semantic errors, enforce
   canonical positive int64 lease strings and 240-byte UTF-8 entry paths. Keep
   snapshot preparation/limits owned by Next and cover search-only ancestors.
   Apply amendment 3 at 2ceb001003b4185b01544242116bb7fb0d07e1e4: prove compiled
   ABI mismatch rejects before accepted and escaped semantic NUL rejects after it.
   Apply amendment 5 at 67b384e0be946af43796852ceb920f15ee0b5c42: validate
   decoded package syntax at 3..223 ASCII bytes and echo valid differing names.
   Cover raw/escaped boundaries, malformed closed leases and correlated semantic
   failures. Keep Next identity checks distinct from driver syntax validation.
   Amendment 4 opaque IDs retain their separate visible-ASCII grammar.
3. Add pure universal Android packaging, exact producer/provenance, inventory and
   package inspection. Follow the frozen candidate/gate/promotion record schema.
   Execute the four frozen canonical capability vectors on hosted runners and
   reject queryModes on every Python nonquery action without adding query support.
   Bind direct same-run/attempt outputs and promote unchanged original bytes
   only after the actual pinned Next gate passes. Keep absent pins explicit.
4. Pin Core's delivered green implementation, integrate its shared OHOS receiver
   and Python adapter, and compare generated shared source/capability bytes.
5. Coordinate Next-UID two-APK hosted validation and central signer equality.
   Do not substitute shell-only or own-app execution for the integration gate.
6. Review each change, commit explicit files, push the feature branch and keep the
   PR open until every required exact-head run passes. Read failed logs with gh.
7. Merge only green source, validate main, update specs/evidence, remove merged
   branch refs and move the detached worktree into the recycler. Retain this task
   in progress until external integration gates pass; component merge is not
   task completion or publication acceptance.

No local build/test/analyzer/install/formatter/generator or artifact download.
Static reads and allowed text checks only. Unknown Core/Next implementations are
external dependencies, not permission to invent API names or weaken acceptance.
