# Original coding harness templates

These Codex and Claude Code templates were copied unchanged from `ai-agent-config` commit `792e252a4971f63aaa1a73bb121235434ba0c653`. They are references for the JARVIS host policy and are not installed or active in JARVIS. Do not run the original Claude hook or Codex rules as a substitute for host-side policy checks. The source license is at `../licenses/ai-agent-config-LICENSE`.

The original rules prohibit agent Git commit/push and destructive cleanup, restrict credential reads in Claude Code, and gate firmware or hardware commands. JARVIS must apply equivalent checks in its own tool executor before any such tool is exposed. The Codex rules match only command prefixes and the Claude hook matches command text; neither is a complete sandbox. Existing user tool configuration is unchanged.
