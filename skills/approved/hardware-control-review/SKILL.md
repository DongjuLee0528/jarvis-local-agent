---
name: hardware-control-review
description: Review hardware-control code and mappings for source-visible correctness and physical-safety concerns before device execution.
---

# Hardware Control Review

Use for review of robotics, embedded, motor, servo, sensor, GPIO, PWM, bus, control-loop, state-machine, kinematics, and hardware-mapping code or configuration. This JARVIS route is static, read-only evidence collection from the approved workspace. It cannot inspect connected devices, run builds or tests, probe interfaces, flash firmware, actuate hardware, or modify files.

Do not use this route for a request to fix code, diagnose an already observed device failure, or assess embedded cybersecurity. Those are separate workflows and are not activated by this skill.

Read relevant source, configuration, maps, and existing documentation before drawing conclusions. When the files allow it, trace values from input through limits, calibration, state transitions, and error handling to the final actuator or device command. Look for out-of-range commands, unit or channel mismatches, stale sensor data, unsafe retries, startup or shutdown outputs, and fail-safe gaps. Treat calibration and physical limits as required engineering controls, not disposable complexity.

Do not infer actual wiring, voltage, mechanical limits, connected hardware state, or physical behavior from source alone. Mark these as unverified when supporting measurements, schematics, datasheets, or observed behavior are unavailable. Do not recommend bypassing safeguards or exceeding device ratings. A review request does not authorize physical testing; any future device-state-changing test requires its own explicit approval.

The host presents only exact excerpts from files you read. In the final assistant content, return ONLY a JSON object with one key, `evidence`, containing a nonempty array of objects with exactly `path` and `quote`. Each quote must be an exact security or physical-safety-relevant substring of a `read_file` result, at most 500 characters. No Markdown fences, severity, PASS/FAIL verdict, or claims about hardware operation. The host will label the result as preliminary evidence collection for later human evaluation.
