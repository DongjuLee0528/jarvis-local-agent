import unittest
import json
import os
import signal
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch
from jarvis import output_limits, review_evidence_report, run, selected_skill, selected_review_skill
from jarvis_files import execute_create_tool, execute_directory_tool, execute_edit_tool, execute_read_range_tool, execute_search_tool, execute_tool
from jarvis_graphify import execute_graphify_query, graph_available
from jarvis_registry import REGISTRY_PATH, load_approved_skill, load_registry
from jarvis_tests import copy_test_workspace, execute_python_tests, run_sandboxed_unittest


class JarvisTest(unittest.TestCase):
    def test_read_only_workspace_boundary(self):
        with tempfile.TemporaryDirectory() as root:
            workspace = Path(root) / "workspace"
            workspace.mkdir()
            (workspace / "note.txt").write_text("실제 내용", encoding="utf-8")
            (workspace / ".env").write_text("secret", encoding="utf-8")
            (workspace / "private.pem").write_text("secret", encoding="utf-8")
            (workspace / "large.txt").write_text("x" * 16385, encoding="utf-8")
            (workspace / "outside").symlink_to(Path(root))
            listing = json.loads(execute_tool(workspace, {"type": "function", "function": {"name": "list_files", "arguments": '{"path":"."}'}}))
            self.assertEqual(listing, [{"name": "large.txt", "type": "file"}, {"name": "note.txt", "type": "file"}])
            self.assertEqual(execute_tool(workspace, {"type": "function", "function": {"name": "read_file", "arguments": '{"path":"note.txt"}'}}), "실제 내용")
            for path in ("../outside", "/etc/passwd", ".env", "private.pem", "large.txt", "outside/note.txt"):
                with self.subTest(path=path), self.assertRaises((ValueError, OSError)):
                    execute_tool(workspace, {"type": "function", "function": {"name": "read_file", "arguments": json.dumps({"path": path})}})
            with self.assertRaises(ValueError):
                execute_tool(workspace, {"type": "function", "function": {"name": "read_file", "arguments": '{"path":"note.txt","extra":1}'}})
            with self.assertRaises(ValueError):
                execute_tool(workspace, {"type": "function", "function": {"name": "delete_file", "arguments": '{"path":"note.txt"}'}})

    def test_search_respects_workspace_boundary_and_reports_skips(self):
        with tempfile.TemporaryDirectory() as root:
            workspace = Path(root) / "workspace"
            (workspace / "src").mkdir(parents=True)
            (workspace / "src/main.py").write_text("first\nneedle here\nNeedle differs\n", encoding="utf-8")
            (workspace / ".hidden.py").write_text("needle", encoding="utf-8")
            (workspace / "src/large.py").write_text("needle" * 4000, encoding="utf-8")
            (workspace / "src/binary.py").write_bytes(b"\xffneedle")
            (workspace / "linked").symlink_to(Path(root))
            call = {"type": "function", "function": {"name": "search_files", "arguments": '{"path":".","query":"needle"}'}}
            result = json.loads(execute_search_tool(workspace, call))
            self.assertEqual(result["matches"], [{"path": "src/main.py", "line": 2, "text": "needle here"}])
            self.assertEqual(result["scanned_files"], 1)
            self.assertEqual(result["skipped_files"], 2)
            self.assertFalse(result["truncated"])
            for path in ("../", "/tmp", "linked"):
                with self.subTest(path=path), self.assertRaises((ValueError, OSError)):
                    execute_search_tool(workspace, {"type": "function", "function": {"name": "search_files", "arguments": json.dumps({"path": path, "query": "needle"})}})
            with self.assertRaises(ValueError):
                execute_search_tool(workspace, {"type": "function", "function": {"name": "search_files", "arguments": '{"path":".","query":""}'}})

    def test_search_bounds_results_and_routes_to_model(self):
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the user request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            (workspace / "many.txt").write_text("needle\n" * 25, encoding="utf-8")
            call = {"id": "search", "type": "function", "function": {"name": "search_files", "arguments": '{"path":".","query":"needle"}'}}
            result = json.loads(execute_search_tool(workspace, call))
            self.assertEqual(len(result["matches"]), 20)
            self.assertTrue(result["truncated"])
            turns = []
            def send(_, body):
                turns.append(body)
                self.assertEqual([tool["function"]["name"] for tool in body["tools"]], ["list_files", "read_file", "search_files"])
                if len(turns) == 1:
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [call]}}]}
                self.assertTrue(json.loads(body["messages"][-1]["content"])["truncated"])
                return {"choices": [{"finish_reason": "stop", "message": {"content": "many.txt에서 찾았으며 결과가 잘렸습니다."}}]}
            self.assertIn("many.txt", run("작업 폴더에서 needle을 검색해 줘", send))
            with self.assertRaisesRegex(RuntimeError, "No workspace files were inspected"):
                run("needle을 검색해 줘", lambda *_: {"choices": [{"finish_reason": "stop", "message": {"content": "없습니다."}}]})

    def test_tool_result_reaches_model(self):
        calls = []
        def send(_, body):
            calls.append(body)
            if len(calls) == 1:
                return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                    {"id": "one", "type": "function", "function": {"name": "list_files", "arguments": '{"path":"."}'}}
                ]}}]}
            self.assertEqual(body["messages"][-1]["role"], "tool")
            self.assertIsInstance(json.loads(body["messages"][-1]["content"]), list)
            return {"choices": [{"finish_reason": "stop", "message": {"content": "비어 있습니다."}}]}
        self.assertEqual(run("작업 폴더 목록 확인", send), "비어 있습니다.")

    def test_list_read_answer_keeps_evidence_across_retry(self):
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the user request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            (workspace / "a.txt").write_text("measured: 42", encoding="utf-8")
            turns = []
            def send(_, body):
                turns.append(body)
                if len(turns) == 1:
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "list", "type": "function", "function": {"name": "list_files", "arguments": '{"path":"."}'}}
                    ]}}]}
                if len(turns) == 2:
                    self.assertIn("a.txt", body["messages"][-1]["content"])
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "read", "type": "function", "function": {"name": "read_file", "arguments": '{"path":"a.txt"}'}}
                    ]}}]}
                self.assertEqual(body["messages"][-1]["content"], "measured: 42")
                if len(turns) == 3:
                    return {"choices": [{"finish_reason": "length", "message": {"content": "partial"}}]}
                return {"choices": [{"finish_reason": "stop", "message": {"content": "a.txt: 42"}}]}
            self.assertEqual(run("작업 폴더에서 값을 확인해 줘", send), "a.txt: 42")
            self.assertEqual([turn["max_tokens"] for turn in turns], [2048, 2048, 2048, 4096])

    def test_read_only_failure_reports_step(self):
        bad_call = {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
            {"id": "bad", "type": "function", "function": {"name": "read_file", "arguments": '{"path":"../secret"}'}}
        ]}}]}
        with self.assertRaisesRegex(RuntimeError, "Read-only step 1 failed"):
            run("작업 폴더 내용 확인", lambda *_: bad_call)
        with self.assertRaisesRegex(RuntimeError, "No workspace files were inspected"):
            run("작업 폴더 내용 확인", lambda *_: {"choices": [
                {"finish_reason": "stop", "message": {"content": "확인했습니다."}}
            ]})

    def test_tool_call_limit_is_for_entire_request(self):
        calls = []
        def send(_, body):
            calls.append(body)
            number = len(calls)
            return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                {"id": str(number), "type": "function", "function": {"name": "list_files", "arguments": '{"path":"."}'}}
            ]}}]}
        with self.assertRaisesRegex(RuntimeError, "Read-only step 5 failed"):
            run("작업 폴더 목록 확인", send)
        self.assertEqual(calls[-1]["tool_choice"], "none")

    def test_combined_file_data_limit(self):
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the user request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            for name in ("a.txt", "b.txt"):
                (workspace / name).write_text("x" * 9000, encoding="utf-8")
            calls = []
            def send(_, body):
                calls.append(body)
                name = "a.txt" if len(calls) == 1 else "b.txt"
                return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                    {"id": name, "type": "function", "function": {"name": "read_file", "arguments": json.dumps({"path": name})}}
                ]}}]}
            with self.assertRaisesRegex(RuntimeError, "Read-only step 2 failed: tool result budget exceeded"):
                run("작업 폴더의 두 파일을 읽어 줘", send)

    def test_budget_selection(self):
        self.assertEqual(output_limits("파이썬 함수를 작성해 줘"), (4096, 6144))
        self.assertEqual(output_limits("안녕하세요"), (2048, 4096))

    def test_python_tests_require_explicit_request_and_report_host_result(self):
        request = "작업 폴더의 Python 테스트를 실행해 줘"
        self.assertEqual(selected_skill(request), "ponytail")
        self.assertEqual(selected_skill("run tests"), "ponytail")
        turns = []
        def send(_, body):
            turns.append(body)
            self.assertEqual([tool["function"]["name"] for tool in body["tools"]],
                             ["list_files", "read_file", "run_python_tests"])
            if len(turns) == 1:
                return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                    {"id": "test", "type": "function", "function": {"name": "run_python_tests", "arguments": '{"path":"."}'}}
                ]}}]}
            return {"choices": [{"finish_reason": "stop", "message": {"content": "모델이 다른 결과를 주장합니다."}}]}
        result = json.dumps({"status": "failed", "path": ".", "files": 2,
                             "output": "Ran 1 test: FAILED", "truncated": False})
        with patch("jarvis.execute_python_tests", return_value=result):
            answer = run(request, send)
            self.assertIn("격리된 Python 테스트 실패", answer)
            self.assertNotIn("모델이 다른 결과", answer)
        review_request = "API 보안 검토하고 테스트 실행해 줘"
        self.assertEqual(selected_review_skill(review_request), "security-review")
        def review_send(_, body):
            self.assertEqual([tool["function"]["name"] for tool in body["tools"]], ["list_files", "read_file"])
            return {"choices": [{"finish_reason": "stop", "message": {"content": "완료"}}]}
        with self.assertRaisesRegex(RuntimeError, "No workspace files were inspected"):
            run(review_request, review_send)

    def test_python_test_copy_stays_inside_visible_workspace(self):
        with tempfile.TemporaryDirectory() as root:
            workspace = Path(root) / "workspace"
            workspace.mkdir()
            (workspace / "tests").mkdir()
            (workspace / "tests" / "test_sample.py").write_text("import unittest\n", encoding="utf-8")
            (workspace / ".env").write_text("hidden", encoding="utf-8")
            (workspace / "linked.py").symlink_to(Path(root) / "outside.py")
            target = Path(root) / "copy"
            target.mkdir()
            self.assertEqual(copy_test_workspace(workspace, ".", target), 1)
            self.assertFalse((target / ".env").exists())
            self.assertFalse((target / "linked.py").exists())
            with self.assertRaisesRegex(ValueError, "visible workspace"):
                copy_test_workspace(workspace, "../", target)
            call = {"type": "function", "function": {"name": "run_python_tests", "arguments": '{"path":"."}'}}
            self.assertEqual(json.loads(execute_python_tests(target, call, lambda _: False))["status"], "declined")
            tests_call = {"type": "function", "function": {"name": "run_python_tests", "arguments": '{"path":"tests"}'}}
            self.assertEqual(json.loads(execute_python_tests(target, tests_call, lambda _: False))["path"], ".")
            with patch("jarvis_tests.run_sandboxed_unittest", return_value=(0, "startup only", False, False)):
                with self.assertRaisesRegex(RuntimeError, "did not complete"):
                    execute_python_tests(target, call, lambda _: True)

    def test_python_test_timeout_after_output_closes(self):
        read_fd, write_fd = os.pipe()
        os.close(write_fd)
        class ClosingProcess:
            pid = 12345
            returncode = None
            stdout = os.fdopen(read_fd, "rb")
            def wait(self, timeout=None):
                if timeout is not None:
                    raise subprocess.TimeoutExpired("test", timeout)
                self.returncode = -9
                return -9
            def poll(self):
                return self.returncode
        process = ClosingProcess()
        with patch("jarvis_tests.subprocess.Popen", return_value=process), \
             patch("jarvis_tests.os.killpg") as kill:
            _, _, _, timed_out = run_sandboxed_unittest(Path("/private/tmp"))
        self.assertTrue(timed_out)
        kill.assert_called_once_with(process.pid, signal.SIGKILL)

    def test_skill_selection_and_fail_closed(self):
        self.assertEqual(selected_skill("포니테일 쓰지 말고 코드 작성해 줘"), "ponytail")
        self.assertEqual(selected_skill("작업 폴더 목록 확인"), "none")
        with patch("jarvis_registry.REGISTRY_PATH", Path("/missing/registry.json")):
            with self.assertRaisesRegex(RuntimeError, "Skill registry unavailable"):
                run("함수를 고쳐 줘", lambda *_: self.fail("Model must not be called"))
            with self.assertRaisesRegex(RuntimeError, "Skill registry unavailable"):
                run("안녕하세요", lambda *_: self.fail("Model must not be called"))
        with tempfile.TemporaryDirectory() as root:
            registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
            next(entry for entry in registry["skills"] if entry["name"] == "ponytail")["sha256"] = "0" * 64
            manifest = Path(root) / "registry.json"
            manifest.write_text(json.dumps(registry), encoding="utf-8")
            with patch("jarvis_registry.REGISTRY_PATH", manifest), self.assertRaisesRegex(RuntimeError, "ponytail skill verification failed"):
                run("코드 리뷰", lambda *_: self.fail("Model must not be called"))
        def send(_, body):
            self.assertIn("# Ponytail", body["messages"][0]["content"])
            self.assertIn("even if this preliminary route says none", body["messages"][0]["content"])
            return {"choices": [{"finish_reason": "stop", "message": {"content": "완료"}}]}
        self.assertEqual(run("이거 해 줘", send), "완료")

    def test_api_review_skill_is_read_only_and_verified(self):
        request = "작업 폴더의 REST API 계약 호환성을 검토해 줘"
        self.assertEqual(selected_review_skill(request), "api-contract-review")
        self.assertEqual(selected_skill(request), "ponytail")
        self.assertEqual(selected_review_skill("REST API 계약을 수정해 줘"), "none")
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the user request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            (workspace / "api.txt").write_text("GET /items -> 200", encoding="utf-8")
            turns = []
            def send(_, body):
                turns.append(body)
                self.assertIn("# API Contract Review", body["messages"][0]["content"])
                self.assertIn("# Ponytail", body["messages"][0]["content"])
                self.assertEqual([tool["function"]["name"] for tool in body["tools"]], ["list_files", "read_file"])
                if len(turns) == 1:
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "read", "type": "function", "function": {"name": "read_file", "arguments": '{"path":"api.txt"}'}}
                    ]}}]}
                self.assertEqual(body["messages"][-1]["content"], "GET /items -> 200")
                return {"choices": [{"finish_reason": "stop", "message": {"content": "api.txt: GET /items -> 200"}}]}
            self.assertEqual(run(request, send), "api.txt: GET /items -> 200")
        registry = load_registry()
        missing_license = {**registry, "api-contract-review": {**registry["api-contract-review"], "license": "licenses/missing-LICENSE"}}
        with patch("jarvis.load_registry", return_value=missing_license), self.assertRaisesRegex(RuntimeError, "api-contract-review skill verification failed"):
            run(request, lambda *_: self.fail("Model must not be called"))

    def test_software_debugging_skill_routes_only_diagnosis(self):
        request = "작업 폴더의 로그를 읽고 런타임 오류 원인을 진단해 줘"
        self.assertEqual(selected_review_skill(request), "software-debugging")
        self.assertEqual(selected_skill(request), "ponytail")
        self.assertEqual(selected_review_skill("런타임 오류를 고쳐 줘"), "none")
        self.assertEqual(selected_review_skill("하드웨어 센서 오류 원인을 진단해 줘"), "hardware-debugging")
        self.assertEqual(selected_review_skill("보안 취약점 오류 원인을 분석해 줘"), "none")
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the user request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            (workspace / "error.log").write_text("ValueError: invalid id", encoding="utf-8")
            turns = []
            def send(_, body):
                turns.append(body)
                self.assertIn("# Software Debugging", body["messages"][0]["content"])
                self.assertIn("do not choose a replacement default value", body["messages"][0]["content"])
                self.assertNotIn("# API Contract Review", body["messages"][0]["content"])
                self.assertEqual([tool["function"]["name"] for tool in body["tools"]], ["list_files", "read_file"])
                if len(turns) == 1:
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "read", "type": "function", "function": {"name": "read_file", "arguments": '{"path":"error.log"}'}}
                    ]}}]}
                self.assertEqual(body["messages"][-1]["content"], "ValueError: invalid id")
                return {"choices": [{"finish_reason": "stop", "message": {"content": "error.log: ValueError"}}]}
            self.assertEqual(run(request, send), "error.log: ValueError")
        registry = load_registry()
        missing_debug = {**registry, "software-debugging": {**registry["software-debugging"], "path": "skills/approved/software-debugging/missing.md"}}
        with patch("jarvis.load_registry", return_value=missing_debug):
            with self.assertRaisesRegex(RuntimeError, "software-debugging skill unavailable"):
                run(request, lambda *_: self.fail("Model must not be called"))

    def test_registry_blocks_inactive_or_unauthorized_skills(self):
        registry = load_registry()
        self.assertEqual({name for name, entry in registry.items() if entry["status"] == "approved"},
                         {"ponytail", "api-contract-review", "software-debugging", "graphify", "security-review", "unslop", "hardware-control-review", "hardware-debugging", "embedded-security-review", "ml-data-model-review", "frontend-design", "ponytail-review", "ponytail-help", "ponytail-debt", "hwp-hwpx-documents", "agent-security-audit", "video-planning", "motion-design-craft", "ffmpeg-essentials", "pdf-documents", "office-documents", "owasp-secrets-scan", "external-skill-scan", "owasp-mcp-server-review", "owasp-agentic-ai-risk-assess", "owasp-code-review-security", "owasp-iac-security-review", "agents-video-thumbnails", "agents-video-vertical-shorts", "owasp-web-security-review", "owasp-api-security-review", "owasp-mobile-code-review"})
        for name in ("claudex-loop", "ponytail-gain"):
            with self.subTest(name=name), self.assertRaisesRegex(RuntimeError, "not approved"):
                load_approved_skill(registry, name)
        graphify = {**registry["graphify"], "allowed_tools": ["graphify_query", "run_shell"]}
        with self.assertRaisesRegex(RuntimeError, "tool grant mismatch"):
            load_approved_skill({**registry, "graphify": graphify}, "graphify")
        quarantined = {**registry["graphify"], "path": "skills/quarantine/source-ai-agent-config/skills/graphify/SKILL.md"}
        with self.assertRaisesRegex(RuntimeError, "outside approved directories"):
            load_approved_skill({**registry, "graphify": quarantined}, "graphify")

    def test_external_skill_routes_are_bounded(self):
        self.assertEqual(selected_review_skill("에이전트 권한 보안 점검해 줘"), "agent-security-audit")
        self.assertEqual(selected_review_skill("MCP 서버 보안 검토해 줘"), "agent-security-audit")
        self.assertEqual(selected_review_skill("에이전트 보안 설정을 수정해 줘"), "none")
        self.assertEqual(selected_review_skill("제품 소개 영상 기획해 줘"), "video-planning")
        self.assertEqual(selected_skill("제품 소개 영상 기획해 줘"), "none")
        self.assertEqual(selected_review_skill("영상을 편집해 줘"), "none")
        registry = load_registry()
        for name in ("agent-security-audit", "video-planning"):
            self.assertTrue(load_approved_skill(registry, name))
            altered = {**registry, name: {**registry[name], "allowed_tools": ["run_shell"]}}
            with self.assertRaisesRegex(RuntimeError, "tool grant mismatch"):
                load_approved_skill(altered, name)
        for name in ("trailofbits-audit-context", "video-editing-skill", "ffmpeg-skill"):
            with self.assertRaisesRegex(RuntimeError, "not approved"):
                load_approved_skill(registry, name)

    def test_external_specialists_load_only_with_matching_review(self):
        registry = load_registry()
        for name in ("owasp-web-security-review", "owasp-api-security-review", "owasp-mobile-code-review", "motion-design-craft"):
            self.assertTrue(load_approved_skill(registry, name))
            changed = {**registry, name: {**registry[name], "allowed_tools": ["run_shell"]}}
            with self.assertRaisesRegex(RuntimeError, "tool grant mismatch"):
                load_approved_skill(changed, name)

        def check(request, expected, absent=()):
            def send(_, body):
                system = body["messages"][0]["content"]
                for phrase in expected:
                    self.assertIn(phrase, system)
                for phrase in absent:
                    self.assertNotIn(phrase, system)
                self.assertNotIn("run_shell", [tool["function"]["name"] for tool in body["tools"]])
                return {"choices": [{"finish_reason": "stop", "message": {"content": "제안입니다."}}]}
            return run(request, send)

        self.assertEqual(selected_review_skill("모션 디자인 타이밍을 제안해 줘"), "motion-design-craft")
        self.assertEqual(selected_skill("모션 디자인 타이밍을 제안해 줘"), "none")
        self.assertEqual(check("모션 디자인 타이밍을 제안해 줘", ("# Motion Design Craft for JARVIS",)), "제안입니다.")
        self.assertEqual(check("제품 영상 기획과 모션 디자인 제안해 줘", ("# Video Planning for JARVIS", "# Motion Design Craft for JARVIS")), "제안입니다.")

        request = "작업 폴더의 Spring API 웹 보안 검토해 줘"
        self.assertEqual(selected_review_skill(request), "security-review")
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            (workspace / "api.py").write_text("def get_item():\n    return 1\n", encoding="utf-8")
            turns = []
            def send(_, body):
                turns.append(body)
                system = body["messages"][0]["content"]
                self.assertIn("# Security Review", system)
                self.assertIn("# Web Security Evidence for JARVIS", system)
                self.assertIn("# API Security Evidence for JARVIS", system)
                self.assertNotIn("# Mobile Code Security Evidence for JARVIS", system)
                if len(turns) == 1:
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "read", "type": "function", "function": {"name": "read_file", "arguments": '{"path":"api.py"}'}}
                    ]}}]}
                return {"choices": [{"finish_reason": "stop", "message": {"content": '{"evidence":[{"path":"api.py","quote":"return 1"}]}'}}]}
            self.assertIn("return 1", run(request, send))

        altered = {**registry, "owasp-web-security-review": {**registry["owasp-web-security-review"], "sha256": "0" * 64}}
        with patch("jarvis.load_registry", return_value=altered), self.assertRaisesRegex(RuntimeError, "owasp-web-security-review skill verification failed"):
            run(request, lambda *_: self.fail("Model must not be called"))

    def test_additional_security_specialists_follow_matching_review(self):
        cases = (
            ("작업 폴더의 MCP 서버 보안 검토", "agent-security-audit", "owasp-mcp-server-review", "# MCP Server Security Evidence for JARVIS"),
            ("작업 폴더의 자율 에이전트 보안 검토", "agent-security-audit", "owasp-agentic-ai-risk-assess", "# Agentic AI Risk Evidence for JARVIS"),
            ("작업 폴더의 코드 보안 검토", "security-review", "owasp-code-review-security", "# Security Code Review Evidence for JARVIS"),
            ("작업 폴더의 Terraform 보안 검토", "security-review", "owasp-iac-security-review", "# IaC Security Evidence for JARVIS"),
        )
        registry = load_registry()
        for request, route, specialist, heading in cases:
            with self.subTest(request=request), tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
                self.assertEqual(selected_review_skill(request), route)
                self.assertIn(heading, load_approved_skill(registry, specialist))
                base = Path(root)
                (base / "AGENTS.md").write_text("Follow the request.", encoding="utf-8")
                workspace = base / "workspace"
                workspace.mkdir()
                (workspace / "config.txt").write_text("allow: read only\n", encoding="utf-8")
                calls = []

                def send(_, body):
                    calls.append(body)
                    self.assertIn(heading, body["messages"][0]["content"])
                    if len(calls) == 1:
                        return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                            {"id": "read", "type": "function", "function": {"name": "read_file",
                             "arguments": '{"path":"config.txt"}'}}
                        ]}}]}
                    return {"choices": [{"finish_reason": "stop", "message": {"content":
                            '{"evidence":[{"path":"config.txt","quote":"allow: read only"}]}'}}]}

                self.assertIn("allow: read only", run(request, send))

    def test_agent_audit_requires_read_evidence(self):
        request = "작업 폴더의 에이전트 권한 보안을 점검해 줘"
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            (workspace / "agent.txt").write_text("tool_grant: read_file only\n", encoding="utf-8")
            calls = []
            def send(_, body):
                calls.append(body)
                self.assertIn("# Agent Security Audit for JARVIS", body["messages"][0]["content"])
                self.assertEqual([tool["function"]["name"] for tool in body["tools"]], ["list_files", "read_file"])
                if len(calls) == 1:
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "read", "type": "function", "function": {"name": "read_file", "arguments": '{"path":"agent.txt"}'}}
                    ]}}]}
                return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps({
                    "evidence": [{"path": "agent.txt", "quote": "tool_grant: read_file only"}],
                })}}]}
            result = run(request, send)
            self.assertIn("agent.txt", result)
            self.assertIn("안전성 판정 전", result)
        fenced = '```json\n{"evidence":[{"path":"agent.txt","quote":"tool_grant"}]}\n```'
        self.assertIn("tool_grant", review_evidence_report(fenced, {"agent.txt": "tool_grant: read_file only"}, "agent-security-audit"))
        with self.assertRaisesRegex(RuntimeError, "invalid evidence report"):
            review_evidence_report('```json\n{"evidence":[]}\n``` trailing', {"agent.txt": "tool_grant"}, "agent-security-audit")

    def test_video_plan_uses_brief_without_media_tools(self):
        request = "물병 소개 영상 기획해 줘"
        def send(_, body):
            self.assertIn("# Video Planning for JARVIS", body["messages"][0]["content"])
            self.assertNotIn("run_shell", [tool["function"]["name"] for tool in body["tools"]])
            return {"choices": [{"finish_reason": "stop", "message": {"content": "30초 영상 기획안"}}]}
        self.assertEqual(run(request, send), "30초 영상 기획안")

    def test_ponytail_help_and_debt_routes(self):
        help_request = "포니테일 도움말 알려줘"
        self.assertEqual(selected_review_skill(help_request), "ponytail-help")
        def help_send(_, body):
            self.assertIn("# Ponytail Help for JARVIS", body["messages"][0]["content"])
            return {"choices": [{"finish_reason": "stop", "message": {"content": "Ponytail Review는 작업 폴더 파일을 검토합니다."}}]}
        self.assertIn("Ponytail Review", run(help_request, help_send))
        debt_request = "작업 폴더의 포니테일 부채 목록 찾아줘"
        self.assertEqual(selected_review_skill(debt_request), "ponytail-debt")
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            (workspace / "app.py").write_text("# shortcut: 100 items, replace when larger\n", encoding="utf-8")
            calls = []
            def debt_send(_, body):
                calls.append(body)
                if len(calls) == 1:
                    self.assertIn("search_files", [tool["function"]["name"] for tool in body["tools"]])
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "search", "type": "function", "function": {"name": "search_files", "arguments": '{"path":".","query":"shortcut:"}'}}
                    ]}}]}
                return {"choices": [{"finish_reason": "stop", "message": {"content": "app.py:1에 shortcut 표시가 있습니다."}}]}
            self.assertIn("app.py", run(debt_request, debt_send))

    def test_large_file_range_is_bounded_and_opt_in(self):
        with tempfile.TemporaryDirectory() as root:
            workspace = Path(root)
            (workspace / "big.py").write_text("".join(f"line {i}\n" for i in range(4000)), encoding="utf-8")
            call = {"type": "function", "function": {"name": "read_file_range", "arguments": '{"path":"big.py","start_line":25,"max_lines":3}'}}
            result = json.loads(execute_read_range_tool(workspace, call))
            self.assertEqual((result["start_line"], result["end_line"], result["total_lines"]), (25, 27, 4000))
            self.assertEqual(result["text"], "line 24\nline 25\nline 26\n")
            self.assertTrue(result["truncated"])
            (workspace / "link.py").symlink_to(workspace / "big.py")
            for arguments in ('{"path":"link.py","start_line":1,"max_lines":2}',
                              '{"path":"big.py","start_line":0,"max_lines":2}',
                              '{"path":"big.py","start_line":1,"max_lines":101}'):
                with self.subTest(arguments=arguments), self.assertRaises((ValueError, OSError)):
                    execute_read_range_tool(workspace, {"type": "function", "function": {"name": "read_file_range", "arguments": arguments}})
        request = "작업 폴더의 큰 파일 big.py에서 25-27줄 읽어 줘"
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            (workspace / "big.py").write_text("".join(f"line {i}\n" for i in range(4000)), encoding="utf-8")
            calls = []
            def send(_, body):
                calls.append(body)
                if len(calls) == 1:
                    self.assertIn("read_file_range", [tool["function"]["name"] for tool in body["tools"]])
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "range", "type": "function", "function": {"name": "read_file_range", "arguments": '{"path":"big.py","start_line":25,"max_lines":3}'}}
                    ]}}]}
                return {"choices": [{"finish_reason": "stop", "message": {"content": "big.py 25-27줄을 확인했습니다."}}]}
            self.assertIn("25-27", run(request, send))

    def test_ponytail_review_reads_named_workspace_code_only(self):
        request = "포니테일 리뷰로 작업 폴더의 app.py 코드를 검토해 줘"
        self.assertEqual(selected_review_skill(request), "ponytail-review")
        self.assertEqual(selected_skill(request), "ponytail")
        self.assertEqual(selected_review_skill("작업 폴더의 app.py 코드를 검토해 줘"), "none")
        self.assertEqual(selected_review_skill("포니테일 리뷰 후 app.py 코드를 수정해 줘"), "none")
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the user request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            (workspace / "app.py").write_text("def answer():\n    return 42\n", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "No workspace files were inspected"):
                run(request, lambda *_: {"choices": [{"finish_reason": "stop", "message": {"content": "Looks good."}}]})
            list_calls = []
            def list_only(_, body):
                list_calls.append(body)
                if len(list_calls) == 1:
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "list", "type": "function", "function": {"name": "list_files", "arguments": '{"path":"."}'}}
                    ]}}]}
                return {"choices": [{"finish_reason": "stop", "message": {"content": "Looks good."}}]}
            with self.assertRaisesRegex(RuntimeError, "No workspace code file was read"):
                run(request, list_only)
            calls = []
            def send(_, body):
                calls.append(body)
                if len(calls) == 1:
                    self.assertIn("# Ponytail Review for JARVIS", body["messages"][0]["content"])
                    self.assertEqual([tool["function"]["name"] for tool in body["tools"]], ["list_files", "read_file"])
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "read", "type": "function", "function": {"name": "read_file", "arguments": '{"path":"app.py"}'}}
                    ]}}]}
                self.assertEqual(body["messages"][-1]["content"], "def answer():\n    return 42\n")
                return {"choices": [{"finish_reason": "stop", "message": {"content": "app.py의 answer 함수만 확인했습니다. Not checked: tests, Git diff."}}]}
            self.assertIn("app.py", run(request, send))
        registry = load_registry()
        tampered = {**registry, "ponytail-review": {**registry["ponytail-review"], "sha256": "0" * 64}}
        with patch("jarvis.load_registry", return_value=tampered), self.assertRaisesRegex(RuntimeError, "ponytail-review skill verification failed"):
            run(request, lambda *_: self.fail("Model must not be called"))

    def test_frontend_design_brief_and_existing_ui_boundaries(self):
        brief = "JARVIS 앱 대화 화면 UI 디자인 방향을 제안해 줘"
        self.assertEqual(selected_review_skill(brief), "frontend-design")
        self.assertEqual(selected_review_skill("UI 코드를 수정해 줘"), "none")
        self.assertEqual(selected_review_skill("로그인 화면 보안 디자인 검토해 줘"), "security-review")
        self.assertEqual(selected_review_skill("화면 오류 원인 분석해 줘"), "software-debugging")
        def brief_send(_, body):
            self.assertIn("# Frontend Design", body["messages"][0]["content"])
            self.assertEqual([tool["function"]["name"] for tool in body["tools"]], ["list_files", "read_file"])
            return {"choices": [{"finish_reason": "stop", "message": {"content": "대화 흐름에 집중한 화면 구성을 제안합니다."}}]}
        self.assertIn("대화 흐름", run(brief, brief_send))
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the user request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            (workspace / "app.html").write_text("<main>Chat</main>\n", encoding="utf-8")
            existing = "작업 폴더의 app.html UI 디자인을 검토해 줘"
            self.assertEqual(selected_review_skill(existing), "frontend-design")
            with self.assertRaisesRegex(RuntimeError, "No workspace files were inspected"):
                run(existing, lambda *_: {"choices": [{"finish_reason": "stop", "message": {"content": "좋습니다."}}]})
            turns = []
            def existing_send(_, body):
                turns.append(body)
                if len(turns) == 1:
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "read", "type": "function", "function": {"name": "read_file", "arguments": '{"path":"app.html"}'}}
                    ]}}]}
                return {"choices": [{"finish_reason": "stop", "message": {"content": "app.html은 Chat 제목만 확인됩니다."}}]}
            self.assertIn("app.html", run(existing, existing_send))
            generic = "AI가 만든 UI가 뻔한데 디자인 검토해 줘"
            self.assertEqual(selected_review_skill(generic), "frontend-design")
            def generic_send(_, body):
                self.assertIn("# Unslop", body["messages"][0]["content"])
                self.assertIn("# Frontend Design", body["messages"][0]["content"])
                return {"choices": [{"finish_reason": "stop", "message": {"content": "제안된 디자인의 특성을 검토하겠습니다."}}]}
            self.assertIn("디자인", run(generic, generic_send))
        registry = load_registry()
        tampered = {**registry, "frontend-design": {**registry["frontend-design"], "sha256": "0" * 64}}
        with patch("jarvis.load_registry", return_value=tampered), self.assertRaisesRegex(RuntimeError, "frontend-design skill verification failed"):
            run(brief, lambda *_: self.fail("Model must not be called"))

    def test_unslop_review_reads_workspace_without_change_tools(self):
        request = "작업 폴더의 AI가 작성한 문서가 뻔한지 검토해 줘"
        self.assertEqual(selected_review_skill(request), "unslop")
        self.assertEqual(selected_review_skill("언슬롭으로 검토해 줘"), "unslop")
        self.assertEqual(selected_review_skill("AI가 작성한 문서가 뻔하니 수정해 줘"), "none")
        self.assertEqual(selected_review_skill("작업 폴더의 일반 문서를 검토해 줘"), "none")
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the user request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            (workspace / "draft.md").write_text("혁신적인 솔루션을 제공합니다.\n", encoding="utf-8")
            turns = []
            def send(_, body):
                turns.append(body)
                self.assertIn("# Unslop", body["messages"][0]["content"])
                self.assertEqual([tool["function"]["name"] for tool in body["tools"]], ["list_files", "read_file"])
                if len(turns) == 1:
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "read", "type": "function", "function": {"name": "read_file", "arguments": '{"path":"draft.md"}'}}
                    ]}}]}
                return {"choices": [{"finish_reason": "stop", "message": {"content": "draft.md의 '혁신적인 솔루션'은 구체성이 부족합니다."}}]}
            self.assertIn("draft.md", run(request, send))
        registry = load_registry()
        tampered = {**registry, "unslop": {**registry["unslop"], "sha256": "0" * 64}}
        with patch("jarvis.load_registry", return_value=tampered), self.assertRaisesRegex(RuntimeError, "unslop skill verification failed"):
            run(request, lambda *_: self.fail("Model must not be called"))

    def test_hardware_debugging_collects_verified_logs_or_reports_missing_evidence(self):
        request = "작업 폴더의 모터가 안 움직이는 원인을 진단해 줘"
        self.assertEqual(selected_review_skill(request), "hardware-debugging")
        self.assertEqual(selected_skill(request), "ponytail")
        self.assertEqual(selected_review_skill("모터 오류 원인 분석해 줘"), "hardware-debugging")
        self.assertEqual(selected_review_skill("장치가 응답없어 원인 알려줘"), "hardware-debugging")
        self.assertEqual(selected_review_skill("모터를 고쳐 줘"), "none")
        self.assertEqual(selected_review_skill("센서 보안 취약점 진단해 줘"), "embedded-security-review")
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the user request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            (workspace / "motor.log").write_text("motor timeout after 5s\n", encoding="utf-8")
            turns = []
            def send(_, body):
                turns.append(body)
                self.assertIn("# Hardware Debugging", body["messages"][0]["content"])
                self.assertEqual([tool["function"]["name"] for tool in body["tools"]], ["list_files", "read_file"])
                if len(turns) == 1:
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "read", "type": "function", "function": {"name": "read_file", "arguments": '{"path":"motor.log"}'}}
                    ]}}]}
                return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps({
                    "evidence": [{"path": "motor.log", "quote": "motor timeout after 5s"}],
                })}}]}
            answer = run(request, send)
            self.assertIn("motor timeout after 5s", answer)
            self.assertIn("원인 판정 전", answer)
            self.assertIn("별도 승인이 필요", answer)
            turns.clear()
            def fabricated(_, body):
                turns.append(body)
                if len(turns) == 1:
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "read", "type": "function", "function": {"name": "read_file", "arguments": '{"path":"motor.log"}'}}
                    ]}}]}
                return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps({
                    "evidence": [{"path": "motor.log", "quote": "motor current is 0A"}],
                })}}]}
            with self.assertRaisesRegex(RuntimeError, "Hardware debugging cited evidence that was not read"):
                run(request, fabricated)
            (workspace / "motor.log").unlink()
            turns.clear()
            def no_files(_, body):
                turns.append(body)
                if len(turns) == 1:
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "list", "type": "function", "function": {"name": "list_files", "arguments": '{"path":"."}'}}
                    ]}}]}
                return {"choices": [{"finish_reason": "stop", "message": {"content": '{"evidence":[]}'}}]}
            self.assertIn("제시된 파일 근거 없음", run(request, no_files))
        registry = load_registry()
        tampered = {**registry, "hardware-debugging": {**registry["hardware-debugging"], "sha256": "0" * 64}}
        with patch("jarvis.load_registry", return_value=tampered), self.assertRaisesRegex(RuntimeError, "hardware-debugging skill verification failed"):
            run(request, lambda *_: self.fail("Model must not be called"))

    def test_hardware_review_verifies_evidence_without_device_tools(self):
        request = "작업 폴더의 로봇 모터 제어 코드 안전성을 검토해 줘"
        self.assertEqual(selected_review_skill(request), "hardware-control-review")
        self.assertEqual(selected_skill(request), "ponytail")
        for other in ("로봇 모터 제어 코드를 수정해 줘",):
            with self.subTest(request=other):
                self.assertEqual(selected_review_skill(other), "none")
        for security_request in ("로봇 제어 코드 보안을 검토해 줘", "모터 보안 검토해 줘"):
            with self.subTest(request=security_request):
                self.assertEqual(selected_review_skill(security_request), "embedded-security-review")
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the user request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            (workspace / "motor.py").write_text("motor.set_speed(command)\n", encoding="utf-8")
            turns = []
            def send(_, body):
                turns.append(body)
                self.assertIn("# Hardware Control Review", body["messages"][0]["content"])
                self.assertEqual([tool["function"]["name"] for tool in body["tools"]], ["list_files", "read_file"])
                if len(turns) == 1:
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "read", "type": "function", "function": {"name": "read_file", "arguments": '{"path":"motor.py"}'}}
                    ]}}]}
                return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps({
                    "evidence": [{"path": "motor.py", "quote": "motor.set_speed(command)"}],
                })}}]}
            answer = run(request, send)
            self.assertIn("motor.py", answer)
            self.assertIn("안전성 판정 전", answer)
            self.assertIn("실제 배선", answer)
            turns.clear()
            def fabricated(_, body):
                turns.append(body)
                if len(turns) == 1:
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "read", "type": "function", "function": {"name": "read_file", "arguments": '{"path":"motor.py"}'}}
                    ]}}]}
                return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps({
                    "evidence": [{"path": "motor.py", "quote": "motor.set_speed(999)"}],
                })}}]}
            with self.assertRaisesRegex(RuntimeError, "Hardware control review cited evidence that was not read"):
                run(request, fabricated)
        registry = load_registry()
        tampered = {**registry, "hardware-control-review": {**registry["hardware-control-review"], "sha256": "0" * 64}}
        with patch("jarvis.load_registry", return_value=tampered), self.assertRaisesRegex(RuntimeError, "hardware-control-review skill verification failed"):
            run(request, lambda *_: self.fail("Model must not be called"))

    def test_embedded_security_review_rejects_unread_claims(self):
        request = "작업 폴더의 펌웨어 코드를 읽고 임베디드 보안을 검토해 줘"
        self.assertEqual(selected_review_skill(request), "embedded-security-review")
        self.assertEqual(selected_review_skill("IoT device security review"), "embedded-security-review")
        self.assertEqual(selected_review_skill("펌웨어 보안 코드를 수정해 줘"), "none")
        self.assertEqual(selected_review_skill("모터가 안 움직이는 원인 진단해 줘"), "hardware-debugging")
        self.assertEqual(selected_review_skill("API 보안 검토해 줘"), "security-review")
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the user request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            (workspace / "firmware.c").write_text("if (authorized) motor_run();\n", encoding="utf-8")
            turns = []
            def send(_, body):
                turns.append(body)
                self.assertIn("# Embedded Security Review", body["messages"][0]["content"])
                self.assertEqual([tool["function"]["name"] for tool in body["tools"]], ["list_files", "read_file"])
                if len(turns) == 1:
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "read", "type": "function", "function": {"name": "read_file", "arguments": '{"path":"firmware.c"}'}}
                    ]}}]}
                return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps({
                    "evidence": [{"path": "firmware.c", "quote": "if (authorized) motor_run();"}],
                })}}]}
            answer = run(request, send)
            self.assertIn("firmware.c", answer)
            self.assertIn("취약점 판정 전", answer)
            turns.clear()
            def fabricated(_, body):
                turns.append(body)
                if len(turns) == 1:
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "read", "type": "function", "function": {"name": "read_file", "arguments": '{"path":"firmware.c"}'}}
                    ]}}]}
                return {"choices": [{"finish_reason": "stop", "message": {"content": '{"evidence":[{"path":"firmware.c","quote":"no authentication"}]}'}}]}
            with self.assertRaisesRegex(RuntimeError, "Embedded security review cited evidence that was not read"):
                run(request, fabricated)
        registry = load_registry()
        tampered = {**registry, "embedded-security-review": {**registry["embedded-security-review"], "sha256": "0" * 64}}
        with patch("jarvis.load_registry", return_value=tampered), self.assertRaisesRegex(RuntimeError, "embedded-security-review skill verification failed"):
            run(request, lambda *_: self.fail("Model must not be called"))

    def test_ml_review_collects_metrics_without_running_training(self):
        request = "작업 폴더의 데이터셋 분할과 모델 평가 지표를 검토해 줘"
        self.assertEqual(selected_review_skill(request), "ml-data-model-review")
        self.assertEqual(selected_review_skill("ONNX inference pipeline review"), "ml-data-model-review")
        self.assertEqual(selected_review_skill("데이터셋을 재학습해 줘"), "none")
        self.assertEqual(selected_review_skill("API 모델 계약 검토해 줘"), "api-contract-review")
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the user request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            (workspace / "metrics.txt").write_text("validation_accuracy=0.81\n", encoding="utf-8")
            turns = []
            def send(_, body):
                turns.append(body)
                self.assertIn("# ML Data Model Review", body["messages"][0]["content"])
                self.assertEqual([tool["function"]["name"] for tool in body["tools"]], ["list_files", "read_file"])
                if len(turns) == 1:
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "read", "type": "function", "function": {"name": "read_file", "arguments": '{"path":"metrics.txt"}'}}
                    ]}}]}
                return {"choices": [{"finish_reason": "stop", "message": {"content": '{"evidence":[{"path":"metrics.txt","quote":"validation_accuracy=0.81"}]}'}}]}
            answer = run(request, send)
            self.assertIn("validation_accuracy=0.81", answer)
            self.assertIn("성능 판정 전", answer)
        registry = load_registry()
        tampered = {**registry, "ml-data-model-review": {**registry["ml-data-model-review"], "sha256": "0" * 64}}
        with patch("jarvis.load_registry", return_value=tampered), self.assertRaisesRegex(RuntimeError, "ml-data-model-review skill verification failed"):
            run(request, lambda *_: self.fail("Model must not be called"))

    def test_security_review_routes_to_static_workspace_inspection(self):
        request = "작업 폴더의 API 코드를 보안 검토해 줘"
        self.assertEqual(selected_review_skill(request), "security-review")
        self.assertEqual(selected_skill(request), "ponytail")
        self.assertEqual(selected_review_skill("API 보안 문제를 수정해 줘"), "none")
        self.assertEqual(selected_review_skill("펌웨어 보안 검토해 줘"), "embedded-security-review")
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the user request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            (workspace / "api.py").write_text("def get_item(item_id):\n    return item_id\n", encoding="utf-8")
            turns = []
            def send(_, body):
                turns.append(body)
                self.assertIn("# Security Review", body["messages"][0]["content"])
                self.assertIn("does not activate Strix", body["messages"][0]["content"])
                self.assertIn("final assistant content must be ONLY a JSON object", body["messages"][0]["content"])
                self.assertIn("not a vulnerability verdict", body["messages"][0]["content"])
                self.assertEqual([tool["function"]["name"] for tool in body["tools"]], ["list_files", "read_file"])
                if len(turns) == 1:
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "read", "type": "function", "function": {"name": "read_file", "arguments": '{"path":"api.py"}'}}
                    ]}}]}
                self.assertIn("get_item", body["messages"][-1]["content"])
                return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps({
                    "evidence": [{"path": "api.py", "quote": "return item_id"}],
                })}}]}
            answer = run(request, send)
            self.assertIn("api.py", answer)
            self.assertIn("취약점 판정 전", answer)
            self.assertIn("상위 인증 제어", answer)
        registry = load_registry()
        tampered = {**registry, "security-review": {**registry["security-review"], "sha256": "0" * 64}}
        with patch("jarvis.load_registry", return_value=tampered), self.assertRaisesRegex(RuntimeError, "security-review skill verification failed"):
            run(request, lambda *_: self.fail("Model must not be called"))

    def test_security_review_rejects_unread_or_fabricated_evidence(self):
        request = "API 코드 보안 검토해 줘"
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the user request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            (workspace / "api.py").write_text("return item_id\n", encoding="utf-8")
            for path, quote in (("api.py", "public endpoint"), ("other.py", "return item_id")):
                with self.subTest(path=path, quote=quote):
                    turns = []
                    def send(_, body):
                        turns.append(body)
                        if len(turns) == 1:
                            return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                                {"id": "read", "type": "function", "function": {"name": "read_file", "arguments": '{"path":"api.py"}'}}
                            ]}}]}
                        return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps({
                            "evidence": [{"path": path, "quote": quote}],
                        })}}]}
                    with self.assertRaisesRegex(RuntimeError, "evidence that was not read"):
                        run(request, send)

    def test_retries_only_incomplete_output(self):
        limits = []
        def send(_, body):
            limits.append(body["max_tokens"])
            self.assertIn("Ponytail", body["messages"][0]["content"])
            return {"choices": [{"finish_reason": "length" if len(limits) == 1 else "stop",
                                 "message": {"content": "" if len(limits) == 1 else "완료"}}]}
        self.assertEqual(run("코드 작성", send), "완료")
        self.assertEqual(limits, [4096, 6144])

    def test_rejects_empty_and_reasoning_leak(self):
        for content in ("", "thought </think> answer"):
            with self.subTest(content=content), self.assertRaises(RuntimeError):
                run("안녕", lambda *_: {"choices": [{"finish_reason": "stop", "message": {"content": content}}]})

    def test_rejects_exhausted_retry(self):
        with self.assertRaisesRegex(RuntimeError, "exhausted"):
            run("안녕", lambda *_: {"choices": [{"finish_reason": "length", "message": {"content": "partial"}}]})

    def test_edit_requires_read_and_explicit_approval(self):
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the user request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            target = workspace / "note.txt"
            target.write_text("old value\n", encoding="utf-8")
            turns = []
            previews = []
            def send(_, body):
                turns.append(body)
                self.assertEqual([tool["function"]["name"] for tool in body["tools"]], ["list_files", "read_file", "replace_in_file"])
                if len(turns) == 1:
                    call = {"id": "read", "type": "function", "function": {"name": "read_file", "arguments": '{"path":"note.txt"}'}}
                elif len(turns) == 2:
                    call = {"id": "edit", "type": "function", "function": {"name": "replace_in_file", "arguments": '{"path":"note.txt","old":"old","new":"new"}'}}
                else:
                    self.assertEqual(json.loads(body["messages"][-1]["content"])["status"], "applied")
                    return {"choices": [{"finish_reason": "stop", "message": {"content": "note.txt 수정 완료"}}]}
                return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [call]}}]}
            self.assertEqual(run("작업 폴더의 note.txt를 수정해 줘", send, lambda diff: previews.append(diff) or True), "적용·검증된 작업 폴더 변경: note.txt")
            self.assertIn("-old value", previews[0])
            self.assertIn("+new value", previews[0])
            self.assertEqual(target.read_text(encoding="utf-8"), "new value\n")

            target.write_text("old value\n", encoding="utf-8")
            edit = {"type": "function", "function": {"name": "replace_in_file", "arguments": '{"path":"note.txt","old":"old","new":"new"}'}}
            self.assertEqual(json.loads(execute_edit_tool(workspace, edit, lambda _: False))["status"], "declined")
            self.assertEqual(target.read_text(encoding="utf-8"), "old value\n")
            def changed_during_preview(_):
                target.write_text("someone else changed it\n", encoding="utf-8")
                return True
            with self.assertRaisesRegex(RuntimeError, "changed after preview"):
                execute_edit_tool(workspace, edit, changed_during_preview)
            self.assertEqual(target.read_text(encoding="utf-8"), "someone else changed it\n")

    def test_edit_rejects_unsafe_or_ambiguous_targets(self):
        with tempfile.TemporaryDirectory() as root:
            workspace = Path(root) / "workspace"
            workspace.mkdir()
            (workspace / "repeat.txt").write_text("old old", encoding="utf-8")
            (workspace / "linked.txt").symlink_to(workspace / "repeat.txt")
            for path in ("../repeat.txt", "linked.txt", "repeat.txt"):
                call = {"type": "function", "function": {"name": "replace_in_file", "arguments": json.dumps({"path": path, "old": "old", "new": "new"})}}
                with self.subTest(path=path), self.assertRaises((ValueError, OSError)):
                    execute_edit_tool(workspace, call, lambda _: self.fail("Unsafe edit reached approval"))
            self.assertEqual((workspace / "repeat.txt").read_text(encoding="utf-8"), "old old")

        edit = {"id": "edit", "type": "function", "function": {"name": "replace_in_file", "arguments": '{"path":"note.txt","old":"old","new":"new"}'}}
        with self.assertRaisesRegex(RuntimeError, "Read the target file"):
            run("작업 폴더의 note.txt를 수정해 줘", lambda *_: {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [edit]}}]}, lambda _: self.fail("Edit reached approval"))
        self.assertEqual(run("문서를 검토해 줘", lambda _, body: (
            self.assertEqual([tool["function"]["name"] for tool in body["tools"]], ["list_files", "read_file"])
            or {"choices": [{"finish_reason": "stop", "message": {"content": "확인했습니다."}}]}
        )), "확인했습니다.")

    def test_two_file_edit_reports_only_verified_changes(self):
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the user request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            for name in ("a.py", "b.py"):
                (workspace / name).write_text('value = "old"\n', encoding="utf-8")
            calls = [
                ("read_file", {"path": "a.py"}), ("read_file", {"path": "b.py"}),
                ("replace_in_file", {"path": "a.py", "old": "old", "new": "new"}),
                ("replace_in_file", {"path": "b.py", "old": "old", "new": "new"}),
            ]
            for approvals, expected in (([True, True], "적용·검증된 작업 폴더 변경: a.py, b.py; Python 문법 통과: a.py, b.py"),
                                        ([True, False], "사용자가 b.py 변경을 거절했습니다. 이미 적용·검증된 변경: a.py; Python 문법 통과: a.py")):
                with self.subTest(approvals=approvals):
                    for name in ("a.py", "b.py"):
                        (workspace / name).write_text('value = "old"\n', encoding="utf-8")
                    turns = []
                    previews = []
                    def send(_, body):
                        turns.append(body)
                        self.assertEqual(body["tool_choice"], "auto")
                        if len(turns) <= len(calls):
                            name, arguments = calls[len(turns) - 1]
                            return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                                {"id": str(len(turns)), "type": "function", "function": {"name": name, "arguments": json.dumps(arguments)}}
                            ]}}]}
                        return {"choices": [{"finish_reason": "stop", "message": {"content": "근거 없이 완료했다고 주장"}}]}
                    def approve(diff):
                        previews.append(diff)
                        return approvals[len(previews) - 1]
                    self.assertEqual(run("작업 폴더의 a.py와 b.py를 수정해 줘", send, approve), expected)
                    self.assertEqual((workspace / "a.py").read_text(encoding="utf-8"), 'value = "new"\n')
                    self.assertEqual((workspace / "b.py").read_text(encoding="utf-8"), 'value = "new"\n' if approvals[1] else 'value = "old"\n')
                    self.assertEqual(len(previews), 2)

    def test_edit_checks_saved_bytes_before_reporting_success(self):
        with tempfile.TemporaryDirectory() as root:
            workspace = Path(root) / "workspace"
            workspace.mkdir()
            target = workspace / "a.txt"
            target.write_text("old\n", encoding="utf-8")
            call = {"type": "function", "function": {"name": "replace_in_file", "arguments":
                    json.dumps({"path": "a.txt", "old": "old", "new": "new"})}}
            replace = os.replace
            def corrupt_after_save(*args, **kwargs):
                replace(*args, **kwargs)
                target.write_text("other\n", encoding="utf-8")
            with patch("jarvis_files.os.replace", side_effect=corrupt_after_save), self.assertRaisesRegex(RuntimeError, "did not match"):
                execute_edit_tool(workspace, call, lambda _: True)

    def test_invalid_python_is_rejected_before_approval(self):
        with tempfile.TemporaryDirectory() as root:
            workspace = Path(root) / "workspace"
            workspace.mkdir()
            existing = workspace / "existing.py"
            existing.write_text("value = 1\n", encoding="utf-8")
            edit = {"type": "function", "function": {"name": "replace_in_file", "arguments":
                    json.dumps({"path": "existing.py", "old": "1", "new": "("})}}
            create = {"type": "function", "function": {"name": "create_file", "arguments":
                      json.dumps({"path": "new.py", "content": "def broken(:\n"})}}
            invalid_semantics = {"type": "function", "function": {"name": "create_file", "arguments":
                                 json.dumps({"path": "outside.py", "content": "return 1\n"})}}
            for call, path in ((edit, existing), (create, workspace / "new.py"),
                               (invalid_semantics, workspace / "outside.py")):
                with self.subTest(path=path), self.assertRaisesRegex(ValueError, "Invalid Python syntax.*line 1"):
                    if call["function"]["name"] == "replace_in_file":
                        execute_edit_tool(workspace, call, lambda _: self.fail("Invalid Python edit reached approval"))
                    else:
                        execute_create_tool(workspace, call, lambda _: self.fail("Invalid Python file reached approval"))
            self.assertEqual(existing.read_text(encoding="utf-8"), "value = 1\n")
            self.assertFalse((workspace / "new.py").exists())
            self.assertFalse((workspace / "outside.py").exists())

    def test_python_validation_does_not_execute_file(self):
        with tempfile.TemporaryDirectory() as root:
            workspace = Path(root) / "workspace"
            workspace.mkdir()
            marker = workspace / "executed.txt"
            content = f"from pathlib import Path\nPath({str(marker)!r}).write_text('ran')\n"
            call = {"type": "function", "function": {"name": "create_file", "arguments":
                    json.dumps({"path": "safe.py", "content": content})}}
            result = json.loads(execute_create_tool(workspace, call, lambda _: True))
            self.assertTrue(result["python_syntax_checked"])
            self.assertFalse(marker.exists())

    def test_later_edit_failure_reports_earlier_applied_file(self):
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the user request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            for name in ("a.py", "b.py"):
                (workspace / name).write_text('value = "old"\n', encoding="utf-8")
            calls = [
                ("read_file", {"path": "a.py"}), ("read_file", {"path": "b.py"}),
                ("replace_in_file", {"path": "a.py", "old": "old", "new": "new"}),
                ("replace_in_file", {"path": "b.py", "old": "missing", "new": "new"}),
            ]
            turns = []
            def send(_, body):
                turns.append(body)
                name, arguments = calls[len(turns) - 1]
                return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                    {"id": str(len(turns)), "type": "function", "function": {"name": name, "arguments": json.dumps(arguments)}}
                ]}}]}
            with self.assertRaisesRegex(RuntimeError, "already applied and verified: a.py"):
                run("작업 폴더의 a.py와 b.py를 수정해 줘", send, lambda _: True)
            self.assertEqual((workspace / "a.py").read_text(encoding="utf-8"), 'value = "new"\n')
            self.assertEqual((workspace / "b.py").read_text(encoding="utf-8"), 'value = "old"\n')

    def test_create_requires_approval_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the user request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            target = workspace / "hello.py"
            previews = []
            calls = []
            def send(_, body):
                calls.append(body)
                self.assertEqual([tool["function"]["name"] for tool in body["tools"]], ["list_files", "read_file", "create_file"])
                if len(calls) == 1:
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "create", "type": "function", "function": {"name": "create_file", "arguments": json.dumps({"path": "hello.py", "content": "print('hello')\n"})}}
                    ]}}]}
                self.assertEqual(json.loads(body["messages"][-1]["content"])["status"], "applied")
                return {"choices": [{"finish_reason": "stop", "message": {"content": "hello.py 생성 완료"}}]}
            self.assertEqual(run("작업 폴더에 새 hello.py 파일을 만들어 줘", send, lambda diff: previews.append(diff) or True), "적용·검증된 작업 폴더 변경: hello.py; Python 문법 통과: hello.py")
            self.assertIn("+print('hello')", previews[0])
            self.assertEqual(target.read_text(encoding="utf-8"), "print('hello')\n")
            create = {"type": "function", "function": {"name": "create_file", "arguments": json.dumps({"path": "hello.py", "content": "different\n"})}}
            with self.assertRaises(FileExistsError):
                execute_create_tool(workspace, create, lambda _: self.fail("Existing file reached approval"))
            self.assertEqual(target.read_text(encoding="utf-8"), "print('hello')\n")
            other = {"type": "function", "function": {"name": "create_file", "arguments": json.dumps({"path": "other.txt", "content": "draft\n"})}}
            self.assertEqual(json.loads(execute_create_tool(workspace, other, lambda _: False))["status"], "declined")
            self.assertFalse((workspace / "other.txt").exists())
            empty = {"type": "function", "function": {"name": "create_file", "arguments": json.dumps({"path": "empty.txt", "content": ""})}}
            self.assertEqual(json.loads(execute_create_tool(workspace, empty, lambda diff: previews.append(diff) or False))["status"], "declined")
            self.assertIn("proposed empty file", previews[-1])

    def test_create_rejects_unsafe_paths_and_concurrent_target(self):
        with tempfile.TemporaryDirectory() as root:
            workspace = Path(root) / "workspace"
            workspace.mkdir()
            (workspace / "linked").symlink_to(Path(root))
            for path in ("../outside.txt", "/tmp/outside.txt", ".env", "linked/outside.txt"):
                call = {"type": "function", "function": {"name": "create_file", "arguments": json.dumps({"path": path, "content": "data"})}}
                with self.subTest(path=path), self.assertRaises((ValueError, OSError)):
                    execute_create_tool(workspace, call, lambda _: self.fail("Unsafe path reached approval"))
            race = {"type": "function", "function": {"name": "create_file", "arguments": json.dumps({"path": "race.txt", "content": "model"})}}
            def create_during_preview(_):
                (workspace / "race.txt").write_text("user", encoding="utf-8")
                return True
            with self.assertRaises(FileExistsError):
                execute_create_tool(workspace, race, create_during_preview)
            self.assertEqual((workspace / "race.txt").read_text(encoding="utf-8"), "user")

    def test_directory_creation_requires_approval_and_existing_parent(self):
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the user request.", encoding="utf-8")
            workspace = base / "workspace"
            workspace.mkdir()
            previews = []
            turns = []
            def send(_, body):
                turns.append(body)
                self.assertEqual([tool["function"]["name"] for tool in body["tools"]], ["list_files", "read_file", "create_directory"])
                if len(turns) == 1:
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "mkdir", "type": "function", "function": {"name": "create_directory", "arguments": '{"path":"src"}'}}
                    ]}}]}
                self.assertEqual(json.loads(body["messages"][-1]["content"])["status"], "applied")
                return {"choices": [{"finish_reason": "stop", "message": {"content": "src 폴더를 만들었습니다."}}]}
            self.assertEqual(run("작업 폴더에 새 폴더 src를 만들어 줘", send, lambda preview: previews.append(preview) or True), "적용·검증된 작업 폴더 변경: src")
            self.assertEqual(previews, ["Create directory: src/\n"])
            self.assertTrue((workspace / "src").is_dir())
            call = {"type": "function", "function": {"name": "create_directory", "arguments": '{"path":"src/nested"}'}}
            self.assertEqual(json.loads(execute_directory_tool(workspace, call, lambda _: False))["status"], "declined")
            self.assertFalse((workspace / "src/nested").exists())
            self.assertEqual(json.loads(execute_directory_tool(workspace, call, lambda _: True))["status"], "applied")
            self.assertTrue((workspace / "src/nested").is_dir())
            with self.assertRaises(FileExistsError):
                execute_directory_tool(workspace, call, lambda _: self.fail("Existing directory reached approval"))

    def test_directory_rejects_unsafe_and_concurrent_paths(self):
        with tempfile.TemporaryDirectory() as root:
            workspace = Path(root) / "workspace"
            workspace.mkdir()
            (workspace / "linked").symlink_to(Path(root))
            for path in (".", "../outside", "/tmp/outside", ".hidden", "linked/outside", "missing/child"):
                call = {"type": "function", "function": {"name": "create_directory", "arguments": json.dumps({"path": path})}}
                with self.subTest(path=path), self.assertRaises((ValueError, OSError)):
                    execute_directory_tool(workspace, call, lambda _: self.fail("Unsafe path reached approval"))
            race = {"type": "function", "function": {"name": "create_directory", "arguments": '{"path":"race"}'}}
            def create_during_preview(_):
                (workspace / "race").mkdir()
                return True
            with self.assertRaises(FileExistsError):
                execute_directory_tool(workspace, race, create_during_preview)

    def test_graphify_routes_only_existing_analysis_data(self):
        request = "작업 폴더의 기존 Graphify 그래프로 의존성을 분석해 줘"
        self.assertEqual(selected_review_skill(request), "graphify")
        self.assertEqual(selected_skill(request), "ponytail")
        self.assertEqual(selected_review_skill("Graphify 그래프를 새로 만들어 줘"), "none")
        with tempfile.TemporaryDirectory() as root, patch("jarvis.ROOT", Path(root)):
            base = Path(root)
            (base / "AGENTS.md").write_text("Follow the user request.", encoding="utf-8")
            self.assertIn("그래프", run(request, lambda *_: self.fail("No graph must skip the model")))
            graph = base / "workspace/graphify-out/graph.json"
            graph.parent.mkdir()
            graph.write_text('{"nodes":[],"links":[]}', encoding="utf-8")
            turns = []
            def send(_, body):
                turns.append(body)
                self.assertIn("# Graphify", body["messages"][0]["content"])
                self.assertEqual([item["function"]["name"] for item in body["tools"]], ["list_files", "read_file", "graphify_query"])
                if len(turns) == 1:
                    return {"choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [
                        {"id": "graph", "type": "function", "function": {"name": "graphify_query", "arguments": '{"question":"dependencies"}'}}
                    ]}}]}
                self.assertIn("graphify-out/graph.json", body["messages"][-1]["content"])
                return {"choices": [{"finish_reason": "stop", "message": {"content": "그래프 결과를 확인했습니다."}}]}
            with patch("jarvis.execute_graphify_query", return_value='{"graph":"graphify-out/graph.json","result":"found"}'):
                self.assertEqual(run(request, send), "그래프 결과를 확인했습니다.")

    def test_graphify_query_uses_temporary_copy(self):
        with tempfile.TemporaryDirectory() as root:
            workspace = Path(root)
            graph = workspace / "graphify-out/graph.json"
            graph.parent.mkdir()
            graph.write_text('{"nodes":[],"links":[]}', encoding="utf-8")
            original = graph.read_bytes()
            call = {"type": "function", "function": {"name": "graphify_query", "arguments": '{"question":"dependencies"}'}}
            copied = []
            def fake_run(argv, **kwargs):
                copied.append(Path(argv[4]))
                self.assertEqual(copied[-1].read_bytes(), original)
                self.assertEqual(kwargs["env"]["GRAPHIFY_QUERY_LOG_DISABLE"], "1")
                self.assertEqual(kwargs["cwd"], str(copied[-1].parent))
                return subprocess.CompletedProcess(argv, 0, "alpha -> beta", "")
            with patch("jarvis_graphify.shutil.which", return_value="/bin/graphify"), patch("jarvis_graphify.subprocess.run", side_effect=fake_run):
                result = json.loads(execute_graphify_query(workspace, call))
            self.assertEqual(result["result"], "alpha -> beta")
            self.assertEqual(graph.read_bytes(), original)
            self.assertFalse(copied[0].exists())
            graph.unlink()
            graph.symlink_to(workspace / "outside.json")
            self.assertFalse(graph_available(workspace))


if __name__ == "__main__":
    unittest.main()
