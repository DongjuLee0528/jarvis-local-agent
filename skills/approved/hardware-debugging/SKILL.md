---
name: hardware-debugging
description: Collect source-visible evidence for an observed robot, sensor, motor, device, electrical, communication, or mechanical failure.
---

# Hardware Debugging

Use when the user reports an observed hardware-connected symptom, such as a motor not moving, a missing sensor reading, communication timeout, unexpected reset, overheating, or unstable device behavior. Keep the user's expected behavior separate from the observed symptom; neither is a confirmed root cause.

This JARVIS route collects preliminary evidence from the approved workspace. Read relevant existing logs, source, configuration, and documentation. Consider software, power, wiring, communication, device, and mechanical explanations as separate hypotheses. A log or code line can establish what was recorded or implemented, but not actual voltage, wiring, physical motion, or component health. Do not claim that passing software tests proves the hardware is healthy.

The host provides workspace list/read tools and literal file search when explicitly requested. Do not run code, builds, tests, shell commands, device or bus probes, firmware uploads, physical tests, or file edits. Do not recommend bypassing protection systems or exceeding manufacturer limits. Any future physical action or device access that may change state needs its own explicit user approval; this skill cannot grant it.

Do not use this route for a requested fix, pre-execution control-code safety review, or embedded cybersecurity review. Those require separate requests and routes.

Inspect the workspace even if the user provides only a symptom. The host presents exact source excerpts for later diagnosis. In the final assistant content, return ONLY a JSON object with one key, `evidence`, containing an array of objects with exactly `path` and `quote`. Each quote must be an exact substring of a `read_file` result, at most 500 characters, and relevant to the reported symptom. Return an empty array when no relevant readable file exists. Do not add Markdown fences, a root-cause claim, hypothesis status, or a physical-safety verdict. The host will label the result as preliminary evidence collection, not a completed diagnosis.
