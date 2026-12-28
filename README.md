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

The existing skills are preserved in Git-ignored `skills/quarantine/` for review. Ponytail v5.4.0 is included under `skills/third_party/ponytail/` with its MIT license and attribution. Its five auxiliary skills are copied there as original references; selected JARVIS adaptations are approved separately. The official Frontend Design source is preserved under `skills/third_party/`; a JARVIS-specific planning adaptation is approved under `skills/approved/`. Claudex Loop remains an inactive registered reference. The host verifies the core Ponytail skill before every request and keeps it available for code tasks, including requests whose wording is ambiguous. The approved analysis skills are `api-contract-review`, `software-debugging`, `graphify`, `security-review`, `unslop`, `hardware-control-review`, `hardware-debugging`, `embedded-security-review`, and `ml-data-model-review`, kept under the source's Personal and Research Use License. `frontend-design` retains the official source's Apache-2.0 license. Graphify activates for explicit Graphify analysis requests and can query only an existing graph in the approved workspace. Security Review activates for application, web, API, service, and deployment security reviews, using only read-only workspace inspection. Unslop activates for explicit Unslop requests or review requests about generic AI-generated material; its current route is read-only. Hardware Control Review activates for hardware-control safety review requests and presents only verified excerpts from workspace files. Hardware Debugging activates for observed device symptoms and collects verified excerpts from existing logs and code. Embedded Security Review and ML Data Model Review also collect only verified workspace excerpts for their matching requests. Frontend Design proposes a visual direction from a brief or inspects existing workspace UI files; it does not build or edit UI. Remaining incompatible imported skills stay inactive.

`skills/registry.json` records 32 approved skills and 43 inactive third-party reference entries. Their individual compatibility decisions are in `skills/REFERENCE_STATUS.md` and `skills/EXTERNAL_CANDIDATES.md`. Before a selected skill is loaded, the host checks its approved status, SHA-256, source record, license file, location, and host-allowed tool grants. Approval here authorizes the bounded host route; it does not certify the model's conclusions. Entries in `skills/quarantine/` are never loadable. Editing the registry alone cannot add a route or grant a new tool; JARVIS host code must explicitly support those capabilities.

The approved Ponytail Review adaptation handles explicit Ponytail Review requests for named code in the approved workspace. It reads files without editing them or running tests. It cannot review Git changes, branches, or pull requests, so its verdict covers only inspected current files. The original v5.4.0 skill remains an unchanged reference under `skills/third_party/ponytail/`.

The HWP/HWPX skill is approved for bounded workspace inspection and one exact replacement into a new same-format file after user approval. For HWPX, it also reads paragraph IDs, edits up to five inspected blocks in a new copy, and creates a new HWPX from short Markdown after approval. Binary HWP replacements must keep the same UTF-16 length. The host reopens edited output and compares the changed text; it does not verify visual layout or Hancom Office rendering. The user's example HWP and HWPX files passed temporary-copy text round trips and preserved their package entry names. The original files under `test/` were not changed. The earlier draft remains under `skills/proposed/hwp-hwpx-documents/` as a historical reference. The user installed `jakal-hwpx==1.0`, `python-hwpx-automation==8.3.3`, and `python-hwpx==7.4.0` in Git-ignored `.venv/`; sources and licenses are recorded in the approved skill's `SOURCE.md` and `THIRD_PARTY_NOTICES.md`.

## Newly connected external workflows

The OWASP Agent Security Audit adaptation collects verified excerpts from workspace agent configuration and code. It cannot perform active tests or certify the deployed agent. The Video Planning adaptation creates a text brief, script outline, scene plan, and asset checklist; it does not inspect or edit media. Motion Design Craft adds text-only timing and transition guidance to a matching video plan or a standalone motion brief. The Web, API, Mobile Code, Security Code Review, and IaC Security Review adaptations add read-only specialist guidance to the existing Security Review route when the request names those surfaces. MCP Server Review and Agentic AI Risk Assessment similarly add bounded guidance to Agent Security Audit. They do not add scanners or expand workspace access. Their original source copies, commit IDs, license texts, and adaptation records are under `skills/third_party/` and `skills/approved/`.

Both routes passed local Qwen CLI smoke checks. Video Planning returned a short Korean scene proposal, although its wording mixed in one Chinese term. Agent Security Audit called the workspace listing and file read tools and returned two excerpts that the host checked against the inspected file. These checks do not measure general output quality or coverage across other inputs.

Trail of Bits Audit Context Building, kajisho5 Video Editing Skill, and kajisho5 FFmpeg Skill are registered as inactive references. Their original workflows require subagents, executable programs, or host capabilities that JARVIS does not currently grant. A separate FFmpeg Essentials adaptation now probes approved workspace videos and, with user approval, creates a trimmed or compressed MP4 or one JPEG frame using fixed arguments. It also supports one fixed 720x1280 vertical center crop and one JPEG thumbnail frame under separate bounded specialist skills. It does not provide arbitrary FFmpeg commands, designed covers, smart reframing, captions, or complete visual and audio QA. The original PDF Documents route uses locally installed Poppler `pdftotext` to extract bounded text from at most the first five pages of an approved workspace PDF. It cannot edit PDFs or verify page layout. The Office Documents route can inspect DOCX, PPTX, and XLSX text and, after approval, save one exact text-fragment replacement in a new same-format copy; Word and PowerPoint were tested using existing local libraries, and the JARVIS environment now has the required libraries; DOCX, PPTX, and XLSX tests passed. The OWASP Secrets Scan adaptation uses local Gitleaks on one visible workspace file and returns no secret values; Gitleaks 8.30.1 is installed and detected synthetic findings without returning their values. External Skill Scan runs the installed Cisco AI Skill Scanner on one registered local source snapshot after verifying the original SKILL.md hash and license path. It returns bounded finding metadata and does not execute or approve the source skill. A local Qwen request selected this route and scanned the registered `secrets-scan` source successfully; the full 74-test suite passed in the JARVIS environment. Five user-provided checkouts have durable Git-ignored local source snapshots under `skills/third_party/source_snapshots/`, while `skills/EXTERNAL_SOURCE_MANIFEST.json` tracks the 50-skill checksum inventory. See `skills/REFERENCE_STATUS.md` for the review scope and `skills/EXTERNAL_CANDIDATES.md` for the per-skill decisions. No further skill clone is needed for this inventory; future runtime dependencies are separate user-managed installs.

## Shared coding rules and harness

`AGENTS.md` preserves the original `ai-agent-config` coding rules, with JARVIS-specific additions at the end. The copied shared rules and harness templates remain under the source's [Personal and Research Use License](licenses/ai-agent-config-LICENSE); the JARVIS MIT license does not relicense them. The unchanged Codex and Claude Code templates are stored under `harness/` as references. They are not installed and do not enforce JARVIS runtime behavior. Host-side policy checks are part of the Agent Core implementation.

## Minimal chat CLI

The CLI records one task ID and state transitions (`RECEIVED`, `SELECTING`, `PLANNING`, `EXECUTING`, `VERIFYING`, `COMPLETED`, `FAILED`, or `CANCELLED`) in Git-ignored `logs/tasks.jsonl`. It records skill names, tool names, outcomes, and timing, not prompts, tool arguments, file contents, or model reasoning. Ctrl+C cancels the current task before the next model or tool call and reports any earlier verified file changes. A task makes at most 12 model calls in addition to the existing tool and output budgets.

The CLI checks approved skill metadata for requests without a clear route, asks the local model to choose one approved primary skill or none, then validates that choice in the host. Explicitly named inactive skills and unsupported combinations fail closed. Existing read-only review routes and bounded specialist combinations remain host-controlled; the model cannot grant a tool or activate a snapshot. Direct `run()` callers retain the deterministic route unless they request `auto_select=True`.

The server address and model ID can be changed with `JARVIS_URL` and `JARVIS_MODEL`. The URL must remain a local HTTP address, and the model ID must match `/v1/models`. See `MODEL_PROVENANCE.md` for the installed model and runtime revisions and `PUBLICATION_REVIEW.md` for current Git publication boundaries.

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
python3.12 jarvis.py '작업 폴더의 큰 파일 app.py에서 25-50줄 읽어 주세요.'
python3.12 jarvis.py '작업 폴더의 sample.hwpx 내용을 확인해 주세요.'
python3.12 jarvis.py '작업 폴더의 sample.hwpx에서 정확히 한 곳의 "수정"을 "완료"로 바꾸고 edited.hwpx로 저장해 주세요.'
python3.12 jarvis.py '포니테일 도움말 알려줘.'
python3.12 jarvis.py '작업 폴더의 포니테일 부채 목록 찾아줘.'
```

The CLI loads the original `AGENTS.md` rules and keeps the approved Ponytail skill in context for every request. The host checks its SHA-256 and license before sending the request; the model must apply Ponytail to code tasks and ignore it for non-code tasks. A preliminary keyword route chooses an initial output limit of 2048 tokens for ordinary requests or 4096 for obvious code-related requests. If the model reaches that limit, it retries once with 4096 or 6144 tokens. It reports empty, truncated, malformed, or think-tagged answers as failures. The 16K server context accommodates the shared rules, skill text, and response. The user does not need to choose token limits.

The host guarantees that the approved skill text is present; it cannot prove that the model followed every instruction. Keeping the full rules and skill in context also adds roughly 30 seconds of prompt processing on this machine when the server cannot reuse its cache.

For approved API contract reviews and software diagnostics, the host verifies the selected skill's SHA-256 and source license, requires at least one read-only workspace inspection, and keeps the skill analysis-only. Software debugging is not selected for fix requests or hardware and security problems. These skills may reference other workflows, but they are not activated or installed by this CLI. A review can inspect at most four files or directories per request under the existing tool limits.

The adapted Security Review skill also requires at least one workspace inspection. It is not selected for fix requests or firmware, device, and hardware reviews. It cannot run Strix, shell commands, network requests, builds, or active tests; the original security skill remains unchanged in quarantine. The host labels the output as preliminary evidence collection because inaccessible files and tool limits prevent a full audit.

The adapted Hardware Control Review skill uses the same verified-excerpt boundary. It is not selected for fixes, observed device failures, or embedded cybersecurity reviews. It cannot run builds, tests, interface probes, firmware uploads, or physical actions. Source excerpts alone cannot establish wiring, electrical limits, mechanical behavior, or a safety verdict; those require separate evidence and explicit approval for any physical test.

The adapted Hardware Debugging skill is selected for observed device symptoms, not pre-execution safety review or fixes. It can collect exact excerpts from existing workspace logs, configuration, and source files; an empty evidence list reports that no relevant file evidence was supplied. It cannot measure or probe devices, run hardware tests, or establish a root cause from file excerpts alone. Physical tests and uncertain device access require separate explicit approval.

Embedded Security Review and ML Data Model Review are adapted as read-only, source-grounded evidence collection. The embedded route cannot run active security tests or inspect live devices, and the ML route cannot train, convert, benchmark, or inspect a full dataset through the current bounded file tools. Their outputs are preliminary excerpts, not a vulnerability, performance, or deployment verdict.

The adapted Frontend Design route gives a text design direction from a brief without requiring workspace files. Existing UI reviews require workspace inspection. It cannot create or edit code, run a build, or inspect rendered screenshots; a separate approved edit request is needed for implementation. Generic AI-style visual critique also loads the approved Unslop guidance. The local official source copy is plugin version 1.1.1 with attribution and Apache-2.0 license in `skills/third_party/frontend-design/`.

The adapted Ponytail Help route describes only JARVIS capabilities. Ponytail Debt uses bounded, read-only workspace search and must disclose skipped files or truncated results. Full-repository Ponytail Audit and published Ponytail Gain figures remain inactive references, as do the external-provider Claudex workflows.

Live Qwen checks confirmed read-only routing and detection of a direct user-input-to-shell code path in a temporary file. They also showed that free-form model analysis could invent runtime details or assert uninspected deployment facts. Security Review now returns only exact source excerpts cited from files the host actually read; invented citations and malformed reports fail closed. The output is preliminary evidence collection, not a vulnerability verdict or a full security audit. A human must verify code paths, authentication, deployment, impact, and remediation before acting on it.

The model can use `list_files` and `read_file` only inside Git-ignored `workspace/`. Put files there before asking JARVIS to inspect them. The host rejects absolute paths, parent traversal, hidden names, common secret file names (`id_*`, `*.env`, `*.pem`, `*.key`), and symlinks. It lists at most 100 entries and reads UTF-8 regular files up to 16 KiB. Read-only requests allow four tool calls; explicit change requests allow eight, within the same 16 KiB combined tool-result budget. For an explicit edit request, `replace_in_file` can change one unique text occurrence in each existing UTF-8 workspace file. The model must read each target first. For an explicit new-file request, `create_file` can propose a UTF-8 file up to 16 KiB in an existing workspace directory; it refuses any existing path. For an explicit new-directory request, `create_directory` can propose a directory under an existing workspace parent and refuses any existing path. Before preview or save, Python `.py` files must compile without syntax errors; this does not execute the code or test runtime behavior. The host shows each proposed file change as a diff or the proposed directory path and waits for `y` before applying it. It reads back each saved file before reporting success. Multiple changes are sequential, not atomic: if a later change is declined or fails, earlier approved changes remain and are listed in the result or error. Shell, network, and Git tools remain unavailable to the model. Larger computer tasks still require more Agent Core work.

For an explicit large-file or line-range request, `read_file_range` reads up to 100 numbered lines from a visible UTF-8 workspace file no larger than 256 KiB, returning at most 8 KiB of text and whether more lines remain. It does not remove the 16 KiB limit on whole-file reads or edits. HWP/HWPX inspection reads at most 8 KiB of extracted text from a document no larger than 20 MiB. An HWPX outline reads at most 1,500 characters per page; block edits require a separate full-text read for each selected ID, capped at 2 KiB per block. An explicit edit request offers exact replacement or up to five fully read HWPX block edits; an explicit creation request offers new HWPX generation from at most 8 KiB of Markdown. The host asks approval, saves a new file in the workspace root, and reopens edited output for text verification. The original remains untouched. The tools require the user's installed document libraries noted above.

For an explicit search request, `search_files` searches visible UTF-8 workspace files for a literal, case-sensitive string and returns paths, line numbers, and short matching snippets. It accepts a search string up to 128 UTF-8 bytes, traverses at most four directory levels and 200 visible entries, and returns at most 20 matches within an 8 KiB result budget. It reports skipped large or non-UTF-8 files and whether the search was truncated. A directory with more than 100 visible entries causes an error rather than an incomplete result. Search does not follow symlinks or run shell commands.

For a workspace question, JARVIS can list directories, read relevant files, and answer in one request. The host keeps earlier tool results when it retries a truncated model response, limits combined tool results to 16 KiB, and reports which read-only step failed. If the model answers a clear workspace request without inspecting files, the host rejects the unverified answer. The model is instructed to name the paths used; the host does not validate every claim in the final prose.

For an explicit Python test request, `run_python_tests` accepts a workspace project directory containing `tests/test*.py`, or that `tests/` directory itself. The host copies visible UTF-8 project files into a temporary directory, with limits of four directory levels, 128 entries, 16 KiB per file, and 512 KiB total. Hidden files, blocked secret names, and symlinks are not copied. After showing the fixed `unittest` action and receiving approval, the host runs it with the current Python interpreter in a macOS `sandbox-exec` deny-by-default profile. The profile allows only the copied files and Python/system runtime reads, temporary-copy writes, and the interpreter process; network and child processes remain blocked. A 20-second wall limit and 10-second CPU limit apply. Test output is capped at 8 KiB, and the host reports pass, fail, timeout, or a sandbox error without trusting the model's summary. This first runner uses Python's standard library, not packages from JARVIS's virtual environment, and it does not run arbitrary commands. It fails closed if `sandbox-exec` is unavailable. Tests that require external packages, network, subprocesses, or files outside the copy will fail or require a later isolated runner design.

Graphify requires an existing `workspace/graphify-out/graph.json` no larger than 20 MiB. JARVIS does not install Graphify, build or refresh graphs, or install hooks. When a graph is present, the host runs the installed Graphify CLI against a temporary copy with query logging disabled, then removes the copy. It never passes an arbitrary shell command or graph path from the model. Put only graphs of source material you authorize JARVIS to inspect in the workspace. Graph freshness is reported as unverified, and any important claim should be checked against readable source files. The integration was reviewed with the installed Graphify 0.9.129 CLI.
