# Python README acceptance evidence

README files in the docs worktree at HEAD `09d45140c1a827fabfba2f9e51bdb7aa99792e62`:

| Path | Last file commit | Lines |
|---|---|---:|
| `README.md` | `352e54767eef51b1804b55827b5f7f4bb43cf62e` | 55 |
| `docs/README.zh-CN.md` | `087b4ae29e142834b02f7bab0e6d777c06b315eb` | 59 |
| `docs/README.zh-TW.md` | `d2fb98c269ae942cce22f78771c6416fc58d4346` | 59 |
| `docs/development.md` | `42aee36f5c67d0fec9fd10cec0125c9e71504793` | 232 |

The English README uses the required user-facing path. Both translated READMEs live under `docs/` and link to the English README. The `QFLIPyFlow` title matches OHOS `AppScope/app.json5` label resources, the OHOS entry label, Android `android:label`, `lib/main.dart` product profile, and the shared-core product catalog. No title discrepancy was found.

`docs/development.md` preserves the former README's developer details, including engine and platform architecture, historical runtime evidence, offline policy, module and package contracts, debugger details, runner command references, source layout, and related documentation. Its latest file commit is `42aee36f5c67d0fec9fd10cec0125c9e71504793`. The relocated Android runtime evidence link is `native/PLATFORMS.md`, updated in `09d45140c1a827fabfba2f9e51bdb7aa99792e62` (73 lines). The related `native/README.md` is at `0bf2f3805966d2c4381612dd17250b17d7a94237` (371 lines).

`gh release list --repo azurekiln2333/qflistudio-python --limit 5` returned no entries during review. The README makes no GitHub Releases claim.

Coordinator follow-up remains: integrate this evidence file and the README commits on `main`, run and confirm the required hosted CI for the integrated revision, then recycle the docs worktree under the approved recycler path. None of those actions is recorded here as complete.
