# Graphify skill source

- Skill author: Dongju Lee.
- Local source: `ai-agent-config` commit `792e252a4971f63aaa1a73bb121235434ba0c653`, `skills/graphify/SKILL.md`.
- Skill license: Personal and Research Use License; see `licenses/ai-agent-config-LICENSE` at the JARVIS root.
- Provenance: `SKILL.md` is copied unchanged from the quarantined source.
- External tool: Graphify by Safi Shamsi and contributors, https://github.com/Graphify-Labs/graphify; PyPI package `graphifyy`, Apache-2.0 with legacy MIT portions. See `licenses/graphify-LICENSE`, `licenses/graphify-LICENSE-MIT`, and `licenses/graphify-NOTICE`.
- Reviewed installed CLI version: 0.9.69. JARVIS does not redistribute the Graphify program or create a graph during skill activation.
- Runtime scope: analysis-only queries of an existing graph in the approved workspace. The host queries a temporary copy because the installed CLI writes a query stamp beside its input graph. The original graph is not modified.
