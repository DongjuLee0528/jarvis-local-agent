# Publication and dependency review

## Current decision

The JARVIS-owned code is covered by the root MIT license. The copied shared `AGENTS.md` and `harness/` material retains the separate Personal and Research Use License in `licenses/ai-agent-config-LICENSE`; the root MIT license does not replace it. Approved third-party adaptations retain their source, license, and modification records in `skills/approved/`, `licenses/`, and `THIRD_PARTY_NOTICES.md`.

Five user-provided external checkouts contain 50 original skills. Their local source snapshots remain under Git-ignored `skills/third_party/source_snapshots/`; only the path, revision, hash, and root-license inventory in `skills/EXTERNAL_SOURCE_MANIFEST.json` is a publication candidate. The snapshots are held from Git because their 1,129 files include scripts, examples, and bundled data whose file-level rights and transitive dependencies have not been individually cleared. The 50 corresponding registry entries are inactive references. Approved adaptations use license copies outside the ignored snapshot directory.

The user's `test/` HWP and HWPX documents, `.idea/`, models, runtime, workspace data, logs, credentials, and quarantined material are Git-ignored. The two `test/` documents were not inspected for publication or altered. The local model file is excluded; its artifact provenance and exact verified hash are in `MODEL_PROVENANCE.md`.

## Checks performed

- Inspected Git's tracked and unignored untracked candidate set: 122 files at review time.
- A high-confidence scan found no PEM private-key blocks, GitHub token prefixes, AWS access-key IDs, OpenAI-style keys, or machine-specific home paths in those candidate files. This pattern scan is not a comprehensive secret scan and does not establish that every file is safe to publish.
- Verified the 50 original skill-text hashes against the local snapshots and the presence of their recorded root license files. Root license review is not a script-by-script or asset-by-asset license clearance.
- Checked the active OWASP and Motion Design adaptations have independent source records and tracked license copies. No source snapshot script is granted execution by the JARVIS host.

## Remaining publication and execution gates

- Before publishing the current working tree, inspect the exact staged diff and any newly added files, especially user-created documents. Publication and Git operations remain user-controlled.
- Before activating an inactive skill, review its scripts, data flow, network calls, bundled asset rights, direct and transitive dependencies, and needed host permissions. `skills/EXTERNAL_CANDIDATES.md` records the initial route decision for each original skill.
- The HWP/HWPX path currently uses the user's separately installed `jakal-hwpx==1.0`. A fresh environment needs that user-managed install; the project `pyproject.toml` intentionally does not install it automatically.
- Before distributing the model weights or runtime binaries, review their exact distribution package and any bundled dependencies separately. JARVIS currently excludes them from Git.
