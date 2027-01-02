# Skill compatibility decisions

The approved registry contains JARVIS adaptations. Original copies under `skills/third_party/` remain unchanged. The following registered references are intentionally inactive:

| Reference | Decision | Reason |
| --- | --- | --- |
| `claudex-loop` | Keep as reference | It runs separate Claude and Codex CLIs and coordinates external review/build workflows. JARVIS has no approved provider-runner or Git tool. |
| `codex-build` | Keep as reference | It depends on `claudex-loop` and an external Codex builder. |
| `codex-review` | Keep as reference | It depends on `claudex-loop` and an external Codex reviewer. |
| `ponytail-audit` | Keep as reference | The original requires a whole-repository audit. JARVIS can inspect only a bounded approved workspace and cannot justify a complete-repository verdict. |
| `ponytail-gain` | Keep as reference | Its published benchmark is not a measurement of JARVIS or this repository; the benchmark source is not part of the local JARVIS runtime. |
| `trailofbits-audit-context` | Keep as reference | The original CC BY-SA 4.0 workflow dispatches subagents and writes a dossier. JARVIS has no approved subagent route or equivalent output contract. |
| `video-editing-skill` | Keep as reference | The original invokes a separately installed FFmpeg skill package. JARVIS has only a bounded FFmpeg Essentials adaptation, not this package's complete workflow. |
| `ffmpeg-skill` | Keep as reference | The original runs its own scripts and FFmpeg. JARVIS approves only fixed operations through its independent media host tool. |

The adapted `ponytail-review`, `ponytail-help`, and `ponytail-debt` skills are approved for their stated JARVIS scope. The original `ponytail-audit`, `ponytail-gain`, and Claudex skills must not be presented as active routes. Other material under Git-ignored `skills/quarantine/` is source material only and is not loadable.

The five user-provided upstream checkouts now have durable, Git-ignored local source snapshots under `skills/third_party/source_snapshots/`. The tracked `skills/EXTERNAL_SOURCE_MANIFEST.json` records 50 original skills with revisions, license locations, and file hashes. The registry has 32 approved skills and 43 inactive references; the two counts describe JARVIS entries, not distinct upstream originals. Fourteen of these original skills have independently approved JARVIS adaptations: OWASP Agent Security Audit, Web Security Review, API Security Review, Mobile Code Review, Video Planning, Motion Design Craft, FFmpeg Essentials, Secrets Scan, MCP Server Review, Agentic AI Risk Assessment, Security Code Review, IaC Security Review, Video Thumbnail Extraction, and Vertical Video Crop. PDF Documents, Office Documents, and External Skill Scan are original JARVIS skills. The remaining originals are only source references. `skills/EXTERNAL_CANDIDATES.md` lists the per-skill initial compatibility decisions and the deeper review required before activating scripts or external tools.
