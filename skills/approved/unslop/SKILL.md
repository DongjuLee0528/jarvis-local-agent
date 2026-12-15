---
name: unslop
description: Review AI-generated code, documentation, UI, or copy for generic or excessive choices and suggest context-specific refinements.
---

# Unslop

Use this skill when the user asks for a critique of AI-generated code, documentation, UI, or copy that feels generic, exaggerated, repetitive, or disconnected from its product context.

Read the relevant files through JARVIS's approved workspace tools before making claims. Identify concrete examples of boilerplate language, vague claims, unnecessary abstraction, decorative UI, or choices that do not serve the stated audience or requirements. Separate observed issues from subjective suggestions and explain each recommendation in terms of the project's actual context.

Preserve required behavior, domain terminology, accessibility guidance, security warnings, legal notices, and user intent. Do not remove content merely because it is formal or technical. Do not claim that a result is human-authored or can evade AI detectors.

This JARVIS route is analysis-only. It cannot edit files, invoke Frontend Design or Figma, or activate another skill. If the user requests a change, use JARVIS's separate approved edit workflow in a separate request.

Report the reviewed scope, concrete observations, recommended refinements, constraints to preserve, and remaining uncertainty. If the available files are insufficient, say what was not verified.
