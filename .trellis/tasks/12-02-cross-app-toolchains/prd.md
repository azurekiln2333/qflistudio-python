# Python cross-app toolchains

User-approved on December 2, 2026. This follows the completed product rollout.
The current immutable Next contract is amendment 5,
`67b384e0be946af43796852ceb920f15ee0b5c42`,
`.trellis/tasks/12-02-cross-app-toolchains/design.md`. Its schema is authoritative.
The original approval used `8be1e97651bd7a3ebd64e1ef2018bd5328b8ee5c`.

Users run Python projects from QFLIStudio through an installed toolchain package,
with finite input, program arguments, separate output streams and explicit stop.
The language application retains its identity and embedded MicroPython engine.
Android identity is `com.azurekiln.qfli.pyflow.toolchain`; OHOS stays
`com.azurekiln.qfli.pyflow`.

## Acceptance

- A pure Android module publishes one universal arm64-v8a/x86_64 APK with true
  PIE action and Python command drivers, no launcher, components or permissions.
- Drivers use the exact runtime library bytes from the same-run application APK.
  Both native inventories, post-strip hashes and 16 KiB ELF/ZIP alignment pass.
- Run source and bytecode, syntax-only analysis and nonexecuting bytecode compile
  have real runtime cases. Commands describe their supported grammar honestly.
- Finite raw stdin, UTF-8 arguments, bounded protocol output and exact exit status
  survive the entire adapter boundary. Compilation writes only session output.
- One canonical capability document projects Android and OHOS separately. Unknown
  or unavailable operations are not advertised from package presence.
- The app-android.yml producer uploads exactly one
  `qfli-toolchain-pyflow-android` artifact with the prescribed APK path, provenance,
  source/run/attempt identities and SHA256SUMS. Release metadata has four fields.
- Core's green merged codec/catalog/receiver revision is pinned before OHOS wiring.
  Authenticated Want identity, bounded transport, lifecycle and cancellation use
  that shared implementation. Device-only evidence is recorded separately.
- Real GitHub-hosted two-APK tests prove Next-UID execution, current signer-set
  equality, I/O, cancellation, API 29+ and actual 16 KiB x86_64 page behavior.
  A shell launch or successful package build does not close those gates.
- Every source/workflow change passes exact-head PR CI before merge. Final main
  workflows pass, no open PRs or non-main branches remain, and worktrees are
  retained in the approved recycler. No local dynamic validation or downloads.
