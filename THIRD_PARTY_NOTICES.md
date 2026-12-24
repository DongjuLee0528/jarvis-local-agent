# Third-party notices

## Ponytail

- Copyright (c) 2026 DietrichGebert
- Upstream: https://github.com/DietrichGebert/ponytail
- License: MIT; see `skills/third_party/ponytail/LICENSE`.
- Source and modification history: `skills/third_party/ponytail/SOURCE.md`.
- The active JARVIS `SKILL.md` and five unregistered auxiliary skill copies are copied unchanged from the installed official Ponytail v5.4.0 plugin. The earlier JARVIS copy came from the locally modified `ai-agent-config` v4.9.0 snapshot; see `SOURCE.md` for history. The upstream `ponytail-task-to-pr` workflow is excluded because it pushes branches and posts on GitHub.
- `skills/approved/ponytail-review/` is a JARVIS-specific, read-only adaptation of the official Ponytail Review skill. Its changes and original source are recorded in its `SOURCE.md`; the original reference copy remains unchanged.

## jakal-hwpx (proposed document dependency)

- Author and copyright: Copyright (c) 2026 Ahnd6474.
- Official repository: https://github.com/Ahnd6474/jakal-hwpx
- Package and pinned evaluation version: https://pypi.org/project/jakal-hwpx/1.0/ (`jakal-hwpx==1.0`).
- License: MIT; unchanged text from the user's installed package is preserved at `licenses/jakal-hwpx-LICENSE`.
- Distribution notices: `licenses/jakal-hwpx-THIRD_PARTY_NOTICES.md`.
- JARVIS does not vendor the library or its sample documents. The proposed workflow and provenance are under `skills/proposed/hwp-hwpx-documents/`; it is not registered as an active skill.

## Graphify (external analysis tool)

- Author and copyright: Copyright 2026 Safi Shamsi and the Graphify contributors.
- Official repository: https://github.com/Graphify-Labs/graphify
- Package: https://pypi.org/project/graphifyy/ (`graphifyy`); the installed CLI reviewed for JARVIS is 0.9.129.
- License: Apache-2.0 with legacy MIT portions; reference texts and NOTICE are preserved at `licenses/graphify-LICENSE`, `licenses/graphify-LICENSE-MIT`, and `licenses/graphify-NOTICE`.
- The independently authored JARVIS skill wrapper is copied unchanged from `ai-agent-config` under its Personal and Research Use License; see `skills/approved/graphify/SOURCE.md`.
- JARVIS does not vendor the Graphify program, create an index automatically, or install hooks.

## Frontend Design (reference source and approved JARVIS adaptation)

- Original author: Anthropic.
- Official repository: https://github.com/anthropics/claude-plugins-official
- Copied source: `plugins/frontend-design` at commit `2129cb698e2d84db817eeb381d24d0c770a4d7fd`, plugin version 1.1.1.
- License: Apache-2.0; unchanged texts at `skills/third_party/frontend-design/LICENSE.txt` and `skills/third_party/frontend-design/LICENSE`.
- Provenance and runtime status: `skills/third_party/frontend-design/SOURCE.md` for the unchanged reference copy and `skills/approved/frontend-design/SOURCE.md` for the approved read-only planning adaptation.

## Claudex Loop (unregistered reference skills)

- Original author: Chase AI; adapted format files also credit Matt Pocock.
- Official repository: https://github.com/chaseai-yt/claudex-loop
- Copied source: commit `53cddc42e39346fb8c6d5d612281a3b1add14e66` on `main`.
- License: MIT; unchanged upstream text at `skills/third_party/claudex-loop/LICENSE`, with adapted-format attribution at `skills/third_party/claudex-loop/MATT-POCOCK-NOTICE.md`.
- Provenance and runtime status: `skills/third_party/claudex-loop/SOURCE.md`.
