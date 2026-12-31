# Third-party notices

## Recently reviewed external skills

The five user-provided checkouts also have Git-ignored local source snapshots under `skills/third_party/source_snapshots/`. The tracked `skills/EXTERNAL_SOURCE_MANIFEST.json` identifies 50 original skill texts by path, checkout revision, SHA-256, and repository license. The snapshots are reference material, not installed programs or execution grants. The OWASP Web Security Review, API Security Review, Mobile Code Review, Secrets Scan, MCP Server Review, Agentic AI Risk Assessment, Security Code Review, IaC Security Review, and agents-video-editing-skills Motion Design Craft, FFmpeg Essentials, Video Thumbnail Extraction, and Vertical Video Crop now have separate bounded JARVIS adaptations under `skills/approved/`, each with a `SOURCE.md` modification record. Their license texts are copied under `licenses/` so a fresh public checkout can verify the approved routes without the local snapshots. See `skills/EXTERNAL_CANDIDATES.md` for individual activation decisions. This initial inventory does not replace a review of bundled scripts, assets, and transitive dependencies before execution.

- OWASP Secure Agent Playbook, https://github.com/OWASP/secure-agent-playbook, commit `65d4efd2cd0b081d52101e9708792b944e4ddebb`. Agent Security Audit skill and play copied unchanged under `skills/third_party/owasp-agent-security-audit/`; CC BY 4.0 license there. The independent JARVIS read-only adaptation and modification record are under `skills/approved/agent-security-audit/`.
- Trail of Bits skills, https://github.com/trailofbits/skills, commit `c8b882174a4a67ef0ff56ea9eb1f02fd62e764e5`. Audit Context Building original copied unchanged under `skills/third_party/trailofbits-audit-context/`; CC BY-SA 4.0 license there. It remains inactive.
- agents-video-editing-skills contributors, https://github.com/iamaanahmad/agents-video-editing-skills, commit `263d96de152fb725e8e01b4c7d44ee4f02a0b8a7`. Video Planning original copied unchanged under `skills/third_party/video-planning/`; MIT license there. The independent JARVIS text-only adaptation is under `skills/approved/video-planning/`.
- kajisho5 Video Editing Skill, https://github.com/kajisho5/video-editing-skill, commit `4512dbf5c904402354ef396b39233f12cdb8678a`, and FFmpeg Skill, https://github.com/kajisho5/ffmpeg-skill, commit `1613a319640d3c7795ead88772e50317bb980723`. Original skill texts and MIT licenses are under their matching `skills/third_party/` directories. Neither execution workflow is active or installed through JARVIS.

## Ponytail

- Copyright (c) 2026 DietrichGebert
- Upstream: https://github.com/DietrichGebert/ponytail
- License: MIT; see `skills/third_party/ponytail/LICENSE`.
- Source and modification history: `skills/third_party/ponytail/SOURCE.md`.
- The active JARVIS `SKILL.md` and five unregistered auxiliary skill copies are copied unchanged from the installed official Ponytail v5.4.0 plugin. The earlier JARVIS copy came from the locally modified `ai-agent-config` v4.9.0 snapshot; see `SOURCE.md` for history. The upstream `ponytail-task-to-pr` workflow is excluded because it pushes branches and posts on GitHub.
- `skills/approved/ponytail-review/` is a JARVIS-specific, read-only adaptation of the official Ponytail Review skill. Its changes and original source are recorded in its `SOURCE.md`; the original reference copy remains unchanged.
- `skills/approved/ponytail-help/` and `skills/approved/ponytail-debt/` are bounded JARVIS adaptations of official Ponytail skills. Their original reference copies remain unchanged.

## jakal-hwpx (document dependency)

- Author and copyright: Copyright (c) 2026 Ahnd6474.
- Official repository: https://github.com/Ahnd6474/jakal-hwpx
- Package and pinned evaluation version: https://pypi.org/project/jakal-hwpx/1.0/ (`jakal-hwpx==1.0`).
- License: MIT; unchanged text from the user's installed package is preserved at `licenses/jakal-hwpx-LICENSE`.
- Distribution notices: `licenses/jakal-hwpx-THIRD_PARTY_NOTICES.md`.
- JARVIS does not vendor the library or its sample documents. The approved workflow and provenance are under `skills/approved/hwp-hwpx-documents/`; the earlier draft remains under `skills/proposed/hwp-hwpx-documents/`.

## python-hwpx-automation and python-hwpx (document dependencies)

- Author: Kohkyuhyun (airmang).
- Official repositories: https://github.com/airmang/python-hwpx-automation and https://github.com/airmang/python-hwpx.
- Evaluated local versions: `python-hwpx-automation==8.3.3`, `python-hwpx==7.4.0`.
- License: Apache-2.0. Unchanged license and notice texts from the user's local checkout and installed distribution are preserved at `licenses/python-hwpx-automation-LICENSE`, `licenses/python-hwpx-automation-NOTICE`, `licenses/python-hwpx-LICENSE`, and `licenses/python-hwpx-NOTICE`.
- JARVIS uses installed Python libraries for bounded HWPX reading, block editing, and Markdown creation. It does not vendor either library or run the upstream MCP server.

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
