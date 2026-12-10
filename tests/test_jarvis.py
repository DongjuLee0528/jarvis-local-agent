import unittest
from jarvis import output_limits, run


class JarvisTest(unittest.TestCase):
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
