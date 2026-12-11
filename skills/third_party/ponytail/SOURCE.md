# Ponytail source

- Upstream: https://github.com/DietrichGebert/ponytail
- Current upstream tag: v5.3.3.
- Current local source: the installed official `ponytail@ponytail` plugin cache, package version 5.3.3, `skills/ponytail/SKILL.md`.
- Previous JARVIS source: `ai-agent-config` commit `792e252a4971f63aaa1a73bb121235434ba0c653`, `skills/ponytail/skills/ponytail/SKILL.md`, a locally modified copy of upstream v4.9.0 (commit `0a4dd63ad4541f4f655c4108a295916f3c1d8fda`).
- License: MIT; see LICENSE in this directory.
- Provenance: the current `SKILL.md` and the five auxiliary skills under `skills/` are byte-for-byte copies of the installed v5.3.3 plugin skills. JARVIS does not vendor the plugin runtime or hooks. The auxiliary skills are reference copies and are not registered with the host.
- Runtime status: the JARVIS host verifies this copy's SHA-256 and license before every request; code tasks must apply it.
