# JARVIS Local Agent

JARVIS is a local AI agent project designed to understand natural-language requests in Korean and carry out tasks on the user's computer.

## Initial goals

- Connect a Python CLI to llama.cpp's `llama-server`.
- Automatically select approved skills, read files in the authorized workspace, and report results in Korean.
- Treat the existing `~/ai-agent-config` directory as read-only. Copy any required files into JARVIS before adapting them.

The local model has passed server and tool-call smoke checks. A minimal chat CLI is available; tool execution and the full Agent Core are not implemented yet.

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

## Minimal chat CLI

Start the existing local server in one terminal:

```sh
cd /Users/dongjulee/JARVIS
runtime/llama.cpp/build/bin/llama-server \
  -m models/Qwen3.6-27B-UD-Q8_K_XL.gguf \
  --host 127.0.0.1 --port 8080 -c 16384 -ngl 99 --no-context-shift
```

In a second terminal, send a natural-language request:

```sh
cd /Users/dongjulee/JARVIS
python3.12 jarvis.py '대한민국의 수도를 한국어 한 문장으로 알려 주세요.'
```

The CLI loads the original `AGENTS.md` rules and Ponytail skill text, and instructs the model to apply Ponytail to code tasks. It chooses an initial output limit of 2048 tokens for ordinary requests or 4096 for requests with clear code terms. If the model reaches that limit, it retries once with 4096 or 6144 tokens. It reports empty, truncated, malformed, or think-tagged answers as failures. The 16K server context accommodates the shared rules, skill text, and response. The user does not need to choose token limits.

This CLI has no file, shell, or network tools for the model. It can answer questions and suggest code, but it cannot perform computer tasks or split and execute long work yet. That requires the Agent Core tool loop and host policy checks.
