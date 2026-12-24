# Ponytail source

- Upstream: https://github.com/DietrichGebert/ponytail
- Current upstream tag: v5.4.0.
- Current local source: the installed official `ponytail@ponytail` plugin cache, package version 5.4.0, `skills/ponytail/SKILL.md`.
- Previous JARVIS source: `ai-agent-config` commit `792e252a4971f63aaa1a73bb121235434ba0c653`, `skills/ponytail/skills/ponytail/SKILL.md`, a locally modified copy of upstream v4.9.0 (commit `0a4dd63ad4541f4f655c4108a295916f3c1d8fda`).
- License: MIT; see LICENSE in this directory.
- Provenance: the current `SKILL.md` and the five auxiliary skills under `skills/` are byte-for-byte copies of the installed v5.4.0 plugin skills. The core skill, audit, debt, and gain texts are unchanged from the prior v5.3.3 copies; help and review were updated. JARVIS does not vendor the plugin runtime or hooks. The auxiliary skills are reference copies and are not registered with the host.
- Exclusion: v5.4.0 adds `ponytail-task-to-pr`, which pushes branches and posts on GitHub. It is not copied or registered because the user forbids JARVIS Git commit and push actions.
- Runtime status: the JARVIS host verifies this copy's SHA-256 and license before every request; code tasks must apply it.
