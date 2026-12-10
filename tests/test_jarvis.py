import unittest
import json
import tempfile
from pathlib import Path
from unittest.mock import patch
from jarvis import output_limits, run, selected_skill
from jarvis_files import execute_tool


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

    def test_budget_selection(self):
        self.assertEqual(output_limits("파이썬 함수를 작성해 줘"), (4096, 6144))
        self.assertEqual(output_limits("안녕하세요"), (2048, 4096))

    def test_skill_selection_and_fail_closed(self):
        self.assertEqual(selected_skill("포니테일 쓰지 말고 코드 작성해 줘"), "ponytail")
        self.assertEqual(selected_skill("작업 폴더 목록 확인"), "none")
        with patch("jarvis.PONYTAIL_PATH", Path("/missing/ponytail/SKILL.md")):
            with self.assertRaisesRegex(RuntimeError, "Ponytail skill unavailable"):
                run("함수를 고쳐 줘", lambda *_: self.fail("Model must not be called"))
            with self.assertRaisesRegex(RuntimeError, "Ponytail skill unavailable"):
                run("안녕하세요", lambda *_: self.fail("Model must not be called"))
        with tempfile.TemporaryDirectory() as root:
            skill = Path(root) / "SKILL.md"
            skill.write_text("tampered", encoding="utf-8")
            skill.with_name("LICENSE").write_text("MIT", encoding="utf-8")
            with patch("jarvis.PONYTAIL_PATH", skill), self.assertRaisesRegex(RuntimeError, "verification failed"):
                run("코드 리뷰", lambda *_: self.fail("Model must not be called"))
        def send(_, body):
            self.assertIn("# Ponytail", body["messages"][0]["content"])
            self.assertIn("even if this preliminary route says none", body["messages"][0]["content"])
            return {"choices": [{"finish_reason": "stop", "message": {"content": "완료"}}]}
        self.assertEqual(run("이거 해 줘", send), "완료")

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


if __name__ == "__main__":
    unittest.main()
