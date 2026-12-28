# External skill source and activation inventory

The user provided five local Git checkouts. JARVIS preserves their relevant source files locally under Git-ignored `skills/third_party/source_snapshots/` without links to the temporary checkout. `skills/EXTERNAL_SOURCE_MANIFEST.json` records each original skill path, SHA-256, checkout commit, and root license. The 50 original `SKILL.md` files were byte-compared with the checkouts. Copying source files and adding inactive registry references does not enable execution. Inactive reference paths are unavailable in a fresh public checkout until the user supplies reviewed source copies.

This is a direct-dependency and host-capability triage, not a full review of every bundled script or transitive dependency. Only independent adaptations explicitly marked approved below are active. All original source snapshots remain inert.

| Checkout | Revision | License file | Original skills |
| --- | --- | --- | ---: |
| `owasp-secure-agent-playbook` | `65d4efd2cd0b081d52101e9708792b944e4ddebb` | `skills/third_party/source_snapshots/owasp-secure-agent-playbook/LICENSE.md` (CC BY 4.0) | 18 |
| `trailofbits-skills` | `c8b882174a4a67ef0ff56ea9eb1f02fd62e764e5` | `skills/third_party/source_snapshots/trailofbits-skills/LICENSE` (CC BY-SA 4.0) | 4 |
| `agents-video-editing-skills` | `263d96de152fb725e8e01b4c7d44ee4f02a0b8a7` | `skills/third_party/source_snapshots/agents-video-editing-skills/LICENSE` (MIT) | 26 |
| `video-editing-skill` | `4512dbf5c904402354ef396b39233f12cdb8678a` | `skills/third_party/source_snapshots/video-editing-skill/LICENSE` (MIT) | 1 |
| `ffmpeg-skill` | `1613a319640d3c7795ead88772e50317bb980723` | `skills/third_party/source_snapshots/ffmpeg-skill/LICENSE` (MIT) | 1 |

## Per-skill JARVIS decision

| Original skill | Source | Status | Remaining capability or limit |
| --- | --- | --- | --- |
| `agent-security-audit` | `owasp-secure-agent-playbook` | Approved adaptation | Approved read-only agent evidence route |
| `agentic-ai-risk-assess` | `owasp-secure-agent-playbook` | Approved adaptation | Bounded agent-specific evidence alongside Agent Security Audit; a complete risk matrix remains unavailable. |
| `ai-security-verification` | `owasp-secure-agent-playbook` | Inactive reference | Full verification requires broader evidence and controls than four workspace reads. |
| `llm-risk-assess` | `owasp-secure-agent-playbook` | Inactive reference | Requests Bash, WebFetch, and agent capabilities not granted to JARVIS. |
| `mcp-server-review` | `owasp-secure-agent-playbook` | Approved adaptation | Bounded MCP source and configuration evidence alongside Agent Security Audit. |
| `multi-agentic-threat-model` | `owasp-secure-agent-playbook` | Inactive reference | Needs architecture inputs and a bounded threat-model output contract. |
| `prompt-injection-test` | `owasp-secure-agent-playbook` | Inactive reference | Active tests require an approved target and a dedicated test executor. |
| `api-security-review` | `owasp-secure-agent-playbook` | Approved adaptation | Approved read-only specialist with Security Review |
| `code-review-security` | `owasp-secure-agent-playbook` | Approved adaptation | Bounded source evidence alongside Security Review; full repository or PR review remains unavailable. |
| `iac-security-review` | `owasp-secure-agent-playbook` | Approved adaptation | Bounded Terraform, Kubernetes, CloudFormation, and Helm source evidence alongside Security Review. |
| `mobile-code-review` | `owasp-secure-agent-playbook` | Approved adaptation | Approved read-only specialist with Security Review |
| `prd-securability-enhancement` | `owasp-secure-agent-playbook` | Inactive reference | Document rewriting exceeds the current exact-replacement edit route. |
| `sca-audit` | `owasp-secure-agent-playbook` | Inactive reference | Needs an advisory database or approved dependency scanner. |
| `secrets-scan` | `owasp-secure-agent-playbook` | Approved adaptation | Local Gitleaks scans one visible workspace file and returns only redacted rule IDs and line numbers; Gitleaks 8.30.1 is installed and a local synthetic finding was detected. |
| `securability-engineering` | `owasp-secure-agent-playbook` | Inactive reference | Generation/refactoring exceeds current bounded edit and test tools. |
| `securability-engineering-review` | `owasp-secure-agent-playbook` | Inactive reference | Whole-codebase scoring cannot be justified from bounded reads. |
| `security-guidance` | `owasp-secure-agent-playbook` | Inactive reference | Potential text guidance; needs routing and conflict review with existing rules. |
| `web-security-review` | `owasp-secure-agent-playbook` | Approved adaptation | Approved read-only specialist with Security Review |
| `audit-context-building` | `trailofbits-skills` | Inactive reference | Requires subagents, workflow output files, and a full call graph. |
| `c-review` | `trailofbits-skills` | Inactive reference | Requires a multi-agent Workflow, Bash, and uv. |
| `differential-review` | `trailofbits-skills` | Inactive reference | Requires Git history, Bash, and report writing. |
| `supply-chain-risk-auditor` | `trailofbits-skills` | Inactive reference | Requires uv, GitHub/advisory access, and report writing. The local scanner also flagged undeclared outbound network primitives; review data flow before any host route. |
| `audio-mixing` | `agents-video-editing-skills` | Inactive reference | Requires approved FFmpeg media execution. |
| `audiocraft-audio-generation` | `agents-video-editing-skills` | Inactive reference | Requires model installation and an approved local audio generator. |
| `blender-video-production` | `agents-video-editing-skills` | Inactive reference | Requires Blender execution and a media workspace policy. |
| `captions-subtitles` | `agents-video-editing-skills` | Inactive reference | Requires transcription and approved FFmpeg execution. |
| `comfyui-ai-video` | `agents-video-editing-skills` | Inactive reference | Requires ComfyUI, models, and media execution policy. |
| `demucs-stem-separation` | `agents-video-editing-skills` | Inactive reference | Requires Demucs and media execution policy. |
| `desktop-video-editing` | `agents-video-editing-skills` | Inactive reference | Requires a desktop editor and UI or programmatic control. |
| `ffmpeg-essentials` | `agents-video-editing-skills` | Approved adaptation | Approved probe and fixed trim/compress/frame route; the full original recipe set remains unavailable. |
| `hyperframes-html-video` | `agents-video-editing-skills` | Inactive reference | Requires the HyperFrames runtime and render execution. |
| `manim-technical-animation` | `agents-video-editing-skills` | Inactive reference | Requires Manim installation and render execution. |
| `motion-canvas-video` | `agents-video-editing-skills` | Inactive reference | Requires Node/Motion Canvas and render execution. |
| `motion-design-craft` | `agents-video-editing-skills` | Approved adaptation | Approved text-only motion guidance route |
| `moviepy-python-video` | `agents-video-editing-skills` | Inactive reference | Requires MoviePy and an isolated render executor. |
| `platform-export` | `agents-video-editing-skills` | Inactive reference | Requires FFmpeg export execution and output checks. |
| `rembg-background-cutouts` | `agents-video-editing-skills` | Inactive reference | Requires rembg and image execution policy. |
| `remotion-programmatic-video` | `agents-video-editing-skills` | Inactive reference | Requires Node/Remotion and render execution. |
| `screen-recording-demos` | `agents-video-editing-skills` | Inactive reference | Requires Playwright/browser recording and UI capture permissions. |
| `threejs-video-scenes` | `agents-video-editing-skills` | Inactive reference | Requires a Three.js renderer and capture pipeline. |
| `thumbnails` | `agents-video-editing-skills` | Approved adaptation | Fixed one-frame JPEG extraction through the FFmpeg host route; designed covers and visual QA remain unavailable. |
| `tonejs-programmatic-audio` | `agents-video-editing-skills` | Inactive reference | Requires Node/Tone.js rendering and audio output policy. |
| `vertical-shorts` | `agents-video-editing-skills` | Approved adaptation | Fixed 720x1280 center crop through the FFmpeg host route; smart reframing and captions remain unavailable. |
| `video-editing-router` | `agents-video-editing-skills` | Inactive reference | Companion media routes and host capability checks must exist first. |
| `video-footage-sourcing` | `agents-video-editing-skills` | Inactive reference | Requires source authorization and an approved acquisition/network route. |
| `video-planning` | `agents-video-editing-skills` | Approved adaptation | Approved text-only planning route |
| `video-qa` | `agents-video-editing-skills` | Inactive reference | Requires FFprobe/FFmpeg and visual review capability. |
| `voiceover-tts` | `agents-video-editing-skills` | Inactive reference | Requires an approved local or external TTS provider and audio policy. |
| `video-editing-skill` | `video-editing-skill` | Inactive reference | Requires its FFmpeg Skill engine and a typed host media contract. |
| `ffmpeg-skill` | `ffmpeg-skill` | Inactive reference | Requires reviewed script execution and FFmpeg host grants. The local scanner flagged 13 possible issues, including subprocess command construction; these are triage findings, not confirmed vulnerabilities. |

## Local scanner triage

On 2026-12-26, Cisco AI Skill Scanner 2.3.4 scanned all 50 source directories with the local `low-noise` policy, CEL off, and no optional network or LLM analyzers. All scans returned valid JSON. The scanner marked 49 `is_safe: true` and one `is_safe: false`; 36 directories had at least one finding, including informational findings. The original `ffmpeg-skill` had 13 findings with a maximum CRITICAL severity, mostly subprocess construction patterns. Trail of Bits `supply-chain-risk-auditor` had four findings with a maximum MEDIUM severity, including outbound network primitives. These automated results do not establish exploitability, safety, license completeness, or permission to execute. The affected originals remain inactive.

## Remaining gates

- For any inactive skill, review its scripts, bundled assets, file-level license exceptions, data flow, and transitive dependencies before execution approval. The root licenses and exact original skill hashes are recorded, but this is not a blanket redistribution or runtime approval.
- Additional media, scanner, browser, external service, and multi-agent workflows need explicit host tool implementations and tests. The new External Skill Scan route only triages one registered source snapshot per request and does not activate it. The JARVIS model still has no arbitrary shell, Git, network, or media grant.
- The user performs any required downloads or installs. No additional skill clone is needed for these 50 original skills.
