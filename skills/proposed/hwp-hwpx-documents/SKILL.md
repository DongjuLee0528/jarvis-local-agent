---
name: hwp-hwpx-documents
description: Read and edit Korean HWPX or HWP documents while preserving the original and checking the saved copy. Activate only after the approved document tool and format-specific round-trip checks are available.
---

# HWP and HWPX Documents

## Activation gate

This file is the historical proposal. The bounded active adaptation is at `skills/approved/hwp-hwpx-documents/SKILL.md`. Its host route inspects approved workspace documents and permits one exact replacement in a new file after user approval. HWP changes must keep the same UTF-16 length. Saved text is reopened and compared, but visual fidelity is not verified. Skill text alone grants no file permissions.

The initial library candidate is `jakal-hwpx==1.0` (MIT, Python 3.11+), by Ahnd6474. Its documented APIs cover HWPX and HWP reading, editing, and saving. Treat those claims as library capabilities to verify on actual files, not as proof of format fidelity. HWPX is the first activation target; enable binary HWP only after separate tests with representative documents. See [provenance](SOURCE.md), the [local license](../../../licenses/jakal-hwpx-LICENSE), and the [distribution notices](../../../licenses/jakal-hwpx-THIRD_PARTY_NOTICES.md).

Sources: [project](https://github.com/Ahnd6474/jakal-hwpx), [version 1.0 package](https://pypi.org/project/jakal-hwpx/1.0/), [official license](https://github.com/Ahnd6474/jakal-hwpx/blob/main/LICENSE), [HWP object API](https://github.com/Ahnd6474/jakal-hwpx/blob/main/docs/hwp-document.md), [Hancom format guidance](https://www.hancom.com/news/notice/detail/10924?type=notice).

## Document workflow

1. Confirm whether the input is HWPX or HWP and whether it is protected or unsupported. Work only on files the user approved inside the workspace.
2. Read the document and identify the exact text, table cells, or other elements to change. If a requested element cannot be located reliably, stop and explain what is missing.
3. Save to a new file in the approved workspace. Never overwrite the input or silently convert its format. Keep changes limited to the request.
4. Reopen the saved file with the same library and compare the requested content and key document structure. For real documents, also inspect the saved copy in Hancom Office or another compatible viewer when available; report any unverified layout or feature fidelity.
5. Report the output path, changes made, checks performed, and any unsupported or unverified features. Do not claim a round trip succeeded when only in-memory operations were checked.

Do not install packages, run shell commands, fetch files, or bypass host tool limits through this skill. HWPX and HWP may require separate implementation paths. Keep binary HWP editing disabled until its own round-trip and visual checks pass.
