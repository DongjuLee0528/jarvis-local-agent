---
name: external-skill-scan
description: Run the installed local Cisco AI Skill Scanner on one registered external skill source snapshot and report bounded automated findings.
---

# External Skill Scan for JARVIS

Use `scan_external_skill` only when the user asks to check one registered external source skill by its exact original name. The host checks the registered source file hash and license location before scanning. It runs local static triage without executing the source skill, invoking an LLM analyzer, or enabling external advisory services. Report the exact skill name, scanner flag, rule IDs, and source file paths returned by the host. A scanner flag is not a confirmed vulnerability, and an unflagged result is not permission to activate the original skill. Do not claim that all 50 originals were checked from a single tool result.
