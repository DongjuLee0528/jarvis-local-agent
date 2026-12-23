# JARVIS Local Agent

JARVIS is a local AI agent project designed to understand natural-language requests in Korean and carry out tasks on the user's computer.

## Initial goals

- Connect a Python CLI to llama.cpp's `llama-server`.
- Automatically select approved skills, read files in the authorized workspace, and report results in Korean.
- Treat the existing `~/ai-agent-config` directory as read-only. Copy any required files into JARVIS before adapting them.

The local model has passed server and tool-call smoke checks. The CLI can list, read, search, propose approved text replacements in small workspace files, and propose a new file or directory. The full Agent Core is still in progress.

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

The existing skills are preserved in Git-ignored `skills/quarantine/` for review. Ponytail v5.3.3 is included under `skills/third_party/ponytail/` with its MIT license and attribution. Its five auxiliary skills are copied there as unregistered references. The official Frontend Design source is preserved under `skills/third_party/`; a JARVIS-specific planning adaptation is approved under `skills/approved/`. Claudex Loop remains an unregistered reference. The host verifies the core Ponytail skill before every request and keeps it available for code tasks, including requests whose wording is ambiguous. The approved analysis skills are `api-contract-review`, `software-debugging`, `graphify`, `security-review`, `unslop`, `hardware-control-review`, `hardware-debugging`, `embedded-security-review`, and `ml-data-model-review`, kept under the source's Personal and Research Use License. `frontend-design` is the eleventh approved skill and retains the official source's Apache-2.0 license. Graphify activates for explicit Graphify analysis requests and can query only an existing graph in the approved workspace. Security Review activates for application, web, API, service, and deployment security reviews, using only read-only workspace inspection. Unslop activates for explicit Unslop requests or review requests about generic AI-generated material; its current route is read-only. Hardware Control Review activates for hardware-control safety review requests and presents only verified excerpts from workspace files. Hardware Debugging activates for observed device symptoms and collects verified excerpts from existing logs and code. Embedded Security Review and ML Data Model Review also collect only verified workspace excerpts for their matching requests. Frontend Design proposes a visual direction from a brief or inspects existing workspace UI files; it does not build or edit UI. All other imported skills remain inactive.

`skills/registry.json` records the eleven approved skills, eight unregistered third-party reference skills, and the proposed HWP/HWPX skill. Before a selected skill is loaded, the host checks its approved status, SHA-256, source record, license file, location, and host-allowed tool grants. Approval here authorizes the bounded host route; it does not certify the model's conclusions. Entries in `skills/quarantine/` are never loadable. Editing the registry alone cannot add a route or grant a new tool; JARVIS host code must explicitly support those capabilities.

An HWP/HWPX document skill draft is in `skills/proposed/hwp-hwpx-documents/`. A restricted HWPX text replacement helper is in `jarvis_hwpx.py`, but it is not exposed to the model and the skill remains inactive pending tests and a representative document check. The user installed the first candidate, `jakal-hwpx==1.0`, in Git-ignored `.venv/`. The original author, repository, MIT license, and distribution notices are recorded in the skill's `SOURCE.md` and `THIRD_PARTY_NOTICES.md`; the license texts are under `licenses/`. HWPX editing is the first validation target, and binary HWP requires separate real-file checks.

## Shared coding rules and harness

`AGENTS.md` preserves the original `ai-agent-config` coding rules, with JARVIS-specific additions at the end. The copied shared rules and harness templates remain under the source's [Personal and Research Use License](licenses/ai-agent-config-LICENSE); the JARVIS MIT license does not relicense them. The unchanged Codex and Claude Code templates are stored under `harness/` as references. They are not installed and do not enforce JARVIS runtime behavior. Host-side policy checks are part of the Agent Core implementation.

## Minimal chat CLI

Start the existing local server in one terminal:

```sh
cd ~/JARVIS
runtime/llama.cpp/build/bin/llama-server \
  -m models/Qwen3.6-27B-UD-Q8_K_XL.gguf \
  --host 127.0.0.1 --port 8080 -c 16384 -ngl 99 --no-context-shift
```

In a second terminal, send a natural-language request:

```sh
cd ~/JARVIS
python3.12 jarvis.py '대한민국의 수도를 한국어 한 문장으로 알려 주세요.'
python3.12 jarvis.py '작업 폴더의 파일 목록을 확인해 주세요.'
python3.12 jarvis.py '작업 폴더에서 TODO를 검색해 주세요.'
python3.12 jarvis.py '작업 폴더의 API 계약과 클라이언트 응답 형식을 검토해 주세요.'
python3.12 jarvis.py '작업 폴더의 API 코드와 설정을 읽고 보안 취약점을 검토해 주세요.'
python3.12 jarvis.py '작업 폴더의 로봇 모터 제어 코드 안전성을 검토해 주세요.'
python3.12 jarvis.py '작업 폴더의 로그를 읽고 모터가 안 움직이는 원인의 근거를 찾아주세요.'
python3.12 jarvis.py '작업 폴더의 펌웨어 코드를 읽고 임베디드 보안을 검토해 주세요.'
python3.12 jarvis.py '작업 폴더의 데이터셋 분할과 모델 평가 지표를 검토해 주세요.'
python3.12 jarvis.py 'JARVIS 앱의 대화 화면 UI 디자인 방향을 제안해 주세요.'
python3.12 jarvis.py '작업 폴더의 로그와 코드를 읽고 오류 원인을 진단해 주세요.'
python3.12 jarvis.py '작업 폴더의 note.txt에서 정확히 한 곳의 old를 new로 바꿔 주세요.'
python3.12 jarvis.py '작업 폴더의 a.py와 b.py를 읽고 각각의 old를 new로 바꿔 주세요.'
python3.12 jarvis.py '작업 폴더에 새 폴더 src를 만들어 주세요.'
python3.12 jarvis.py '작업 폴더에 새 hello.py 파일을 만들어 주세요. 내용은 print("hello") 한 줄입니다.'
python3.12 jarvis.py '작업 폴더의 기존 Graphify 그래프로 모듈 의존성을 분석해 주세요.'
python3.12 jarvis.py '작업 폴더의 Python 단위 테스트를 실행해 주세요.'
```

The CLI loads the original `AGENTS.md` rules and keeps the approved Ponytail skill in context for every request. The host checks its SHA-256 and license before sending the request; the model must apply Ponytail to code tasks and ignore it for non-code tasks. A preliminary keyword route chooses an initial output limit of 2048 tokens for ordinary requests or 4096 for obvious code-related requests. If the model reaches that limit, it retries once with 4096 or 6144 tokens. It reports empty, truncated, malformed, or think-tagged answers as failures. The 16K server context accommodates the shared rules, skill text, and response. The user does not need to choose token limits.

The host guarantees that the approved skill text is present; it cannot prove that the model followed every instruction. Keeping the full rules and skill in context also adds roughly 30 seconds of prompt processing on this machine when the server cannot reuse its cache.

For approved API contract reviews and software diagnostics, the host verifies the selected skill's SHA-256 and source license, requires at least one read-only workspace inspection, and keeps the skill analysis-only. Software debugging is not selected for fix requests or hardware and security problems. These skills may reference other workflows, but they are not activated or installed by this CLI. A review can inspect at most four files or directories per request under the existing tool limits.

The adapted Security Review skill also requires at least one workspace inspection. It is not selected for fix requests or firmware, device, and hardware reviews. It cannot run Strix, shell commands, network requests, builds, or active tests; the original security skill remains unchanged in quarantine. The host labels the output as preliminary evidence collection because inaccessible files and tool limits prevent a full audit.

The adapted Hardware Control Review skill uses the same verified-excerpt boundary. It is not selected for fixes, observed device failures, or embedded cybersecurity reviews. It cannot run builds, tests, interface probes, firmware uploads, or physical actions. Source excerpts alone cannot establish wiring, electrical limits, mechanical behavior, or a safety verdict; those require separate evidence and explicit approval for any physical test.

The adapted Hardware Debugging skill is selected for observed device symptoms, not pre-execution safety review or fixes. It can collect exact excerpts from existing workspace logs, configuration, and source files; an empty evidence list reports that no relevant file evidence was supplied. It cannot measure or probe devices, run hardware tests, or establish a root cause from file excerpts alone. Physical tests and uncertain device access require separate explicit approval.

Embedded Security Review and ML Data Model Review are adapted as read-only, source-grounded evidence collection. The embedded route cannot run active security tests or inspect live devices, and the ML route cannot train, convert, benchmark, or inspect a full dataset through the current bounded file tools. Their outputs are preliminary excerpts, not a vulnerability, performance, or deployment verdict.

The adapted Frontend Design route gives a text design direction from a brief without requiring workspace files. Existing UI reviews require workspace inspection. It cannot create or edit code, run a build, or inspect rendered screenshots; a separate approved edit request is needed for implementation. Generic AI-style visual critique also loads the approved Unslop guidance. The local official source copy is plugin version 1.1.1 with attribution and Apache-2.0 license in `skills/third_party/frontend-design/`.

Live Qwen checks confirmed read-only routing and detection of a direct user-input-to-shell code path in a temporary file. They also showed that free-form model analysis could invent runtime details or assert uninspected deployment facts. Security Review now returns only exact source excerpts cited from files the host actually read; invented citations and malformed reports fail closed. The output is preliminary evidence collection, not a vulnerability verdict or a full security audit. A human must verify code paths, authentication, deployment, impact, and remediation before acting on it.

The model can use `list_files` and `read_file` only inside Git-ignored `workspace/`. Put files there before asking JARVIS to inspect them. The host rejects absolute paths, parent traversal, hidden names, common secret file names (`id_*`, `*.env`, `*.pem`, `*.key`), and symlinks. It lists at most 100 entries and reads UTF-8 regular files up to 16 KiB. Read-only requests allow four tool calls; explicit change requests allow eight, within the same 16 KiB combined tool-result budget. For an explicit edit request, `replace_in_file` can change one unique text occurrence in each existing UTF-8 workspace file. The model must read each target first. For an explicit new-file request, `create_file` can propose a UTF-8 file up to 16 KiB in an existing workspace directory; it refuses any existing path. For an explicit new-directory request, `create_directory` can propose a directory under an existing workspace parent and refuses any existing path. Before preview or save, Python `.py` files must compile without syntax errors; this does not execute the code or test runtime behavior. The host shows each proposed file change as a diff or the proposed directory path and waits for `y` before applying it. It reads back each saved file before reporting success. Multiple changes are sequential, not atomic: if a later change is declined or fails, earlier approved changes remain and are listed in the result or error. Shell, network, and Git tools remain unavailable to the model. Larger computer tasks still require more Agent Core work.

For an explicit search request, `search_files` searches visible UTF-8 workspace files for a literal, case-sensitive string and returns paths, line numbers, and short matching snippets. It accepts a search string up to 128 UTF-8 bytes, traverses at most four directory levels and 200 visible entries, and returns at most 20 matches within an 8 KiB result budget. It reports skipped large or non-UTF-8 files and whether the search was truncated. A directory with more than 100 visible entries causes an error rather than an incomplete result. Search does not follow symlinks or run shell commands.

For a workspace question, JARVIS can list directories, read relevant files, and answer in one request. The host keeps earlier tool results when it retries a truncated model response, limits combined tool results to 16 KiB, and reports which read-only step failed. If the model answers a clear workspace request without inspecting files, the host rejects the unverified answer. The model is instructed to name the paths used; the host does not validate every claim in the final prose.

For an explicit Python test request, `run_python_tests` accepts a workspace project directory containing `tests/test*.py`, or that `tests/` directory itself. The host copies visible UTF-8 project files into a temporary directory, with limits of four directory levels, 128 entries, 16 KiB per file, and 512 KiB total. Hidden files, blocked secret names, and symlinks are not copied. After showing the fixed `unittest` action and receiving approval, the host runs it with the current Python interpreter in a macOS `sandbox-exec` deny-by-default profile. The profile allows only the copied files and Python/system runtime reads, temporary-copy writes, and the interpreter process; network and child processes remain blocked. A 20-second wall limit and 10-second CPU limit apply. Test output is capped at 8 KiB, and the host reports pass, fail, timeout, or a sandbox error without trusting the model's summary. This first runner uses Python's standard library, not packages from JARVIS's virtual environment, and it does not run arbitrary commands. It fails closed if `sandbox-exec` is unavailable. Tests that require external packages, network, subprocesses, or files outside the copy will fail or require a later isolated runner design.

Graphify requires an existing `workspace/graphify-out/graph.json` no larger than 20 MiB. JARVIS does not install Graphify, build or refresh graphs, or install hooks. When a graph is present, the host runs the installed Graphify CLI against a temporary copy with query logging disabled, then removes the copy. It never passes an arbitrary shell command or graph path from the model. Put only graphs of source material you authorize JARVIS to inspect in the workspace. Graph freshness is reported as unverified, and any important claim should be checked against readable source files. The integration was reviewed with the installed Graphify 0.9.129 CLI.
