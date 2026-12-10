# JARVIS Local Agent

JARVIS is a local AI agent project designed to understand natural-language requests in Korean and carry out tasks on the user's computer.

## Initial goals

- Connect a Python CLI to llama.cpp's `llama-server`.
- Automatically select approved skills, read files in the authorized workspace, and report results in Korean.
- Treat the existing `~/ai-agent-config` directory as read-only. Copy any required files into JARVIS before adapting them.

The local model has passed server and tool-call smoke checks. JARVIS Agent Core and runtime skill enforcement are not implemented yet.

## Development setup

Run these commands in a macOS terminal with Python 3.12 installed:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python --version
```

## License

JARVIS source code is licensed under the [MIT License](LICENSE). Third-party models, tools, and skills are subject to their own licenses.

## Skill migration status

The existing skills are preserved in Git-ignored `skills/quarantine/` for review. Ponytail is included under `skills/third_party/ponytail/` with its MIT license and attribution. JARVIS must use Ponytail for every code task; runtime enforcement will be connected when the Agent Core skill router is implemented. No other imported skill is active yet.

## Shared coding rules and harness

`AGENTS.md` preserves the original `ai-agent-config` coding rules, with JARVIS-specific additions at the end. The copied shared rules and harness templates remain under the source's [Personal and Research Use License](licenses/ai-agent-config-LICENSE); the JARVIS MIT license does not relicense them. The unchanged Codex and Claude Code templates are stored under `harness/` as references. They are not installed and do not enforce JARVIS runtime behavior. Host-side policy checks are part of the Agent Core implementation.
