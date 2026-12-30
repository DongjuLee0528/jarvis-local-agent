import json
import re
from itertools import combinations

from jarvis_registry import HOST_GRANTS, load_approved_skill

SUPPORT_PARENTS = {
    "owasp-web-security-review": "security-review",
    "owasp-api-security-review": "security-review",
    "owasp-mobile-code-review": "security-review",
    "owasp-code-review-security": "security-review",
    "owasp-iac-security-review": "security-review",
    "owasp-mcp-server-review": "agent-security-audit",
    "owasp-agentic-ai-risk-assess": "agent-security-audit",
    "agents-video-thumbnails": "ffmpeg-essentials",
    "agents-video-vertical-shorts": "ffmpeg-essentials",
}
SUPPORT_SKILLS = set(SUPPORT_PARENTS)
PRIMARY_SKILLS = set(HOST_GRANTS) - {"ponytail", *SUPPORT_SKILLS}
ALLOWED_PAIRS = {
    frozenset(("frontend-design", "unslop")),
    frozenset(("video-planning", "motion-design-craft")),
    frozenset(("security-review", "owasp-web-security-review")),
    frozenset(("security-review", "owasp-api-security-review")),
    frozenset(("security-review", "owasp-mobile-code-review")),
    frozenset(("owasp-web-security-review", "owasp-api-security-review")),
    frozenset(("owasp-web-security-review", "owasp-mobile-code-review")),
    frozenset(("owasp-api-security-review", "owasp-mobile-code-review")),
    frozenset(("security-review", "owasp-code-review-security")),
    frozenset(("security-review", "owasp-iac-security-review")),
    frozenset(("agent-security-audit", "owasp-mcp-server-review")),
    frozenset(("agent-security-audit", "owasp-agentic-ai-risk-assess")),
    frozenset(("ffmpeg-essentials", "agents-video-thumbnails")),
    frozenset(("ffmpeg-essentials", "agents-video-vertical-shorts")),
}


def explicit_skills(request: str, registry: dict[str, dict]) -> set[str]:
    named = {name for name in registry if name.lower() in request.lower() and name != "ponytail"}
    inactive = {name for name in named if registry[name]["status"] != "approved"}
    if inactive:
        raise RuntimeError("Requested skill is inactive: " + ", ".join(sorted(inactive)))
    if len(named) > 1 and not all(frozenset(pair) in ALLOWED_PAIRS for pair in combinations(named, 2)):
        raise RuntimeError("Requested skills have no approved combination")
    return named


def select_route(request: str, registry: dict[str, dict], send, preliminary: str, model: str) -> str:
    named = explicit_skills(request, registry)
    primary = named - SUPPORT_SKILLS
    if primary:
        chosen = next(iter(primary))
        if preliminary != "none" and chosen != preliminary:
            raise RuntimeError("Requested skill conflicts with the task route")
        return chosen
    if named:
        parents = {SUPPORT_PARENTS[name] for name in named}
        if len(parents) != 1 or (preliminary != "none" and preliminary not in parents):
            raise RuntimeError("Specialist skill conflicts with the task route")
        return next(iter(parents))
    if preliminary != "none":
        return preliminary
    if re.search(r"고쳐|수정해|바꿔|편집해|교체해|만들|생성|작성|실행|돌려|돌리|\b(?:fix|edit|replace|modify|create|run|write)\b", request, re.IGNORECASE):
        return "none"
    candidates = {}
    for name in sorted(PRIMARY_SKILLS):
        if registry.get(name, {}).get("status") != "approved":
            continue
        skill = load_approved_skill(registry, name)
        match = re.search(r"^description:\s*(.+)$", skill, re.MULTILINE)
        if match:
            candidates[name] = match.group(1).strip()
    prompt = (
        "Choose at most one approved skill for this user request using the descriptions. "
        "Choose none for ordinary conversation or file operations without a relevant specialist. "
        "Do not choose an analysis skill for an edit or test request. "
        "Return only JSON with one key, skill, whose value is one listed name or none.\n"
        + json.dumps(candidates, ensure_ascii=False)
    )
    result = send("/v1/chat/completions", {
        "model": model,
        "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": request}],
        "tools": [], "tool_choice": "none", "max_tokens": 1024, "stream": False,
    })
    try:
        choice = result["choices"][0]
        answer = json.loads(choice["message"]["content"])
        selected = answer["skill"]
        if choice["finish_reason"] != "stop" or set(answer) != {"skill"} or selected not in {"none", *candidates}:
            raise ValueError("Invalid skill selection")
        return selected
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise RuntimeError("Model did not return a valid approved skill selection") from exc
