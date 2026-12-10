import json
import re
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
MODEL = "models/Qwen3.6-27B-UD-Q8_K_XL.gguf"
URL = "http://127.0.0.1:8080"
CODE_HINT = re.compile(
    r"코드|코딩|버그|함수|리팩터|구현|개발|파이썬|프로그래밍|"
    r"\b(?:code|coding|bug|function|refactor|implement|python|javascript|typescript)\b",
    re.IGNORECASE,
)


def output_limits(request: str) -> tuple[int, int]:
    return (4096, 6144) if CODE_HINT.search(request) else (2048, 4096)


def post_json(path: str, payload: dict | None = None) -> dict:
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = Request(URL + path, data=data, headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=600 if data else 5) as response:
            return json.load(response)
    except (HTTPError, URLError, TimeoutError, ValueError) as exc:
        raise RuntimeError(f"Local model server request failed: {exc}") from exc


def run(request: str, send=post_json) -> str:
    rules = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    ponytail = (ROOT / "skills/third_party/ponytail/SKILL.md").read_text(encoding="utf-8")
    system = (
        "Follow the project rules below. Apply Ponytail to every code task; "
        "do not apply it to non-code tasks. Do not claim to have run tools or "
        "changed files: this CLI has no tools. Reply to the user in Korean.\n\n"
        + rules + "\n\n" + ponytail
    )
    for limit in output_limits(request):
        result = send("/v1/chat/completions", {
            "model": MODEL,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": request}],
            "max_tokens": limit,
            "stream": False,
        })
        try:
            choice = result["choices"][0]
            content = choice["message"]["content"]
            reason = choice["finish_reason"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError("Invalid model response") from exc
        if reason == "length":
            continue
        if reason != "stop" or not isinstance(content, str) or not content.strip():
            raise RuntimeError(f"Model returned no complete answer (finish_reason={reason})")
        if "<think>" in content or "</think>" in content:
            raise RuntimeError("Reasoning text leaked into the final answer")
        return content.strip()
    raise RuntimeError("Model exhausted both output limits without a complete answer")


def main() -> int:
    if len(sys.argv) < 2:
        print('Usage: python3.12 jarvis.py "your request"', file=sys.stderr)
        return 2
    request = " ".join(sys.argv[1:]).strip()
    if not request:
        print("JARVIS: Request cannot be empty", file=sys.stderr)
        return 2
    try:
        models = post_json("/v1/models")["data"]
        current = next(item for item in models if item["id"] == MODEL)
        context = current["meta"]["n_ctx"]
        if context < 16384:
            raise RuntimeError("Restart llama-server with -c 16384 before running JARVIS")
        print(run(request))
        return 0
    except (KeyError, StopIteration, TypeError, RuntimeError, OSError) as exc:
        print(f"JARVIS: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
