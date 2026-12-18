---
name: embedded-security-review
description: Collect file-grounded security evidence for firmware, IoT devices, robotics, and cyber-physical control paths.
---

# Embedded Security Review

Use for a requested security review of firmware, embedded systems, IoT devices, robots, device communication, or cyber-physical control. This JARVIS route is static evidence collection from the approved workspace. It does not perform exploitation, active testing, firmware upload, interface probing, device reset, actuation, or remediation.

Read the relevant source, configuration, architecture notes, and existing logs. When evidence permits, trace attacker-controlled input through authorization and parsing to device commands. Look for source-visible concerns in device identity, credentials, command authenticity, firmware update trust, debug interfaces, storage, network or bus messages, and safety interlocks. Separate a security path from a merely mechanical or electrical fault. Never infer exposed network access, actual wiring, secure-boot support, physical motion, or exploitability from a single source excerpt.

Do not use this route for a requested fix, a non-security device malfunction, or an application-only security review. The host grants only workspace read tools and literal search when explicitly requested. It cannot verify current external standards or manufacturer documentation unless copies are available in the workspace. Physical or device-state-changing tests need separate explicit approval and are not available through this route.

In the final assistant content, return ONLY a JSON object with one key, `evidence`, containing a nonempty array of objects with exactly `path` and `quote`. Every quote must be an exact substring of a `read_file` result, at most 500 characters, and relevant to the requested security scope. Do not add Markdown fences, severity, root-cause or exploitability claims, or a PASS/FAIL verdict. The host presents these excerpts as preliminary evidence for later human review.
