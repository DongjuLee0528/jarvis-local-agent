import unittest
import json
import tempfile
from pathlib import Path
from jarvis import output_limits, run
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
