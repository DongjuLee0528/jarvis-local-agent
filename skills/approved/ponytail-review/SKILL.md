---
name: ponytail-review
description: Review named workspace code with Ponytail's correctness, safety, scale, testing, speed, and simplicity priorities.
---

# Ponytail Review for JARVIS

Use this route when the user explicitly requests Ponytail Review of code in the approved workspace. Apply the approved core Ponytail skill as well.

Inspect the named files with read-only workspace tools. Follow the connected code path when the available files and tool budget permit: callers, called functions, tests, and project guidance. Judge correctness first, then safety, expected load, tests, speed, and unnecessary code. A finding needs a concrete input or situation that leads to the stated result, a path and exact excerpt from an inspected file, its impact, and the smallest useful fix. Do not report style preferences or speculative risks as findings.

State what code was inspected and what behavior it implements. Group supported findings as Must fix, Should fix, and Nice to have, omitting empty groups. Number findings across groups. End with a verdict and a `Not checked` line describing relevant files, runtime behavior, diff history, or tests that were unavailable. If no issue is supported, say no issue was found in the inspected files and give a bounded verdict. Answer in the user's language.

This route reviews only files that the JARVIS host can read under `workspace/`, with its existing file and tool limits. It cannot inspect Git changes, branches, pull requests, external repositories, or files outside the approved workspace. It does not run tests or edit code. Never claim that these unavailable checks were performed. If the request names a change but its before-and-after contents are unavailable, review only the current files and say that the change itself could not be assessed.
