# JARVIS Local Agent

JARVIS is a local AI agent project designed to understand natural-language requests in Korean and carry out tasks on the user's computer.

## Initial goals

- Connect a Python CLI to llama.cpp's `llama-server`.
- Automatically select approved skills, read files in the authorized workspace, and report results in Korean.
- Treat the existing `~/ai-agent-config` directory as read-only. Copy any required files into JARVIS before adapting them.

The project is in its initial setup phase. Model execution and skill integration are pending validation.

## Development setup

Run these commands in a macOS terminal with Python 3.12 installed:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python --version
```

## License

JARVIS source code is licensed under the [MIT License](LICENSE). Third-party models, tools, and skills are subject to their own licenses.
