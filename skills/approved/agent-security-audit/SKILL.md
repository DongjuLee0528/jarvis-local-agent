---
name: agent-security-audit
description: Collect verified workspace evidence about an AI agent's permissions, tool boundaries, prompt injection surfaces, and data exposure paths.
---

# Agent Security Audit for JARVIS

Use for an explicit read-only security review of an AI agent, its tool definitions, or its configuration. Inspect relevant files in the approved workspace. Look for permission scope, approval gates, treatment of untrusted content, path validation, credential access, logging, and external data paths. Quote only exact excerpts that the host read. Separate observed controls and possible gaps from conclusions that require deployment configuration or runtime checks.

This route collects evidence only. It cannot perform active prompt injection tests, run code, inspect credentials, access the network, or certify that an agent is secure. If the required files are absent or the workspace tool limit is reached, say that coverage is incomplete. The host validates quoted evidence and presents a preliminary report.
