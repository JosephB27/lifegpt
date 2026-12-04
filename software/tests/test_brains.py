"""AnswerModel against a local stand-in for llama-server (real sockets, no model)."""
import http.server
import json
import threading
import time
import unittest

import helpers  # noqa: F401  (puts software/ on sys.path)

from lifegpt.brains import SYSTEM_PROMPT, AnswerModel, Library, plain

PASSAGES = [{"title": "Water purification", "section": "Boiling", "warnings": ["Boil 1 minute."],
             "text": "Bring water to a rolling boil."},
            {"title": "Giardia", "section": "", "warnings": [], "text": "A parasite in surface water."}]


def sse(obj):
    return b"data: " + json.dumps(obj).encode() + b"\n\n"


def token(text):
    return sse({"choices": [{"delta": {"content": text}}]})


class Handler(http.server.BaseHTTPRequestHandler):
    """HTTP/1.0: the answer ends when the server hangs up."""

    def log_message(self, *a):
        pass

    def plain(self, status, body):
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.plain(200, b'{"status":"ok"}')

    def frame(self, chunk):
        return chunk

    def do_POST(self):
        s = self.server
        s.bodies.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        s.stall.wait(5)                                  # "reading the prompt": nothing sent, not even headers
        if s.status != 200:
            return self.plain(s.status, b"model not loaded")
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        if self.frame(b"x") != b"x":
            self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        try:
            for chunk in s.chunks:
                self.wfile.write(self.frame(chunk))
                self.wfile.flush()
                time.sleep(s.gap)
            if s.die:
                self.close_connection = True             # hang up without the closing chunk
                return
            self.wfile.write(self.frame(b""))
        except (BrokenPipeError, ConnectionResetError):
            s.dropped.set()


class ChunkedHandler(Handler):
    """HTTP/1.1 keep-alive with chunked encoding, which is what llama-server sends."""
    protocol_version = "HTTP/1.1"

    def frame(self, chunk):
        return b"%x\r\n%s\r\n" % (len(chunk), chunk)


class BrainsCase(unittest.TestCase):
    handler = Handler

    def setUp(self):
        s = self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), self.handler)
        s.daemon_threads = True
        s.handle_error = lambda *a: None                 # a client hanging up is the point, not a traceback
        s.bodies, s.status, s.gap, s.chunks = [], 200, 0, [token("Boil "), token("it [1]."), b"data: [DONE]\n\n"]
        s.stall, s.dropped, s.die = threading.Event(), threading.Event(), False
        s.stall.set()
        threading.Thread(target=s.serve_forever, args=(0.01,), daemon=True).start()   # default poll = 0.5 s per test
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        self.llm = AnswerModel(f"http://127.0.0.1:{s.server_port}", max_tokens=160, temperature=0.2)

    def consume(self):
        """Run stream() on a thread, like the app does. Returns (thread, tokens, errors)."""
        tokens, errors = [], []

        def run():
            try:
                for tok in self.llm.stream("how do I purify creek water", PASSAGES):
                    tokens.append(tok)
            except Exception as e:
                errors.append(e)
        t = threading.Thread(target=run, daemon=True)
        t.start()
        return t, tokens, errors

    def test_streams_tokens_and_skips_everything_else(self):
        self.srv.chunks = [b": keep-alive\n\n", sse({"choices": [{"delta": {"role": "assistant"}}]}),
                           token("Boil "), sse({"choices": [{"delta": {"content": ""}}]}), token("it [1]. "),
                           token("• 3 min above 2000 m"), sse({"choices": [{"delta": {}, "finish_reason": "stop"}]}),
                           b"data: [DONE]\n\n", token("never shown")]
        got = list(self.llm.stream("how do I purify creek water", PASSAGES))
        self.assertEqual("".join(got), "Boil it [1]. • 3 min above 2000 m")

    def test_request_keeps_the_grounding_rules(self):
        list(self.llm.stream("how do I purify creek water", PASSAGES))
        body = self.srv.bodies[0]
        system, user = body["messages"][0]["content"], body["messages"][1]["content"]
        self.assertEqual(system, SYSTEM_PROMPT)
        self.assertIn("Not in the library.", system)     # ground rule 6: never drop this
        self.assertIn("ONLY the numbered sources", system)
        self.assertIn("[1] Water purification > Boiling: WARNINGS: Boil 1 minute.", user)
        self.assertIn("[2] Giardia", user)
        self.assertTrue(user.endswith("Question: how do I purify creek water"))
        self.assertEqual((body["stream"], body["max_tokens"], body["temperature"]), (True, 160, 0.2))

    def test_server_error_raises(self):
        self.srv.status = 503
        with self.assertRaises(RuntimeError) as e:
            list(self.llm.stream("q", PASSAGES))
        self.assertIn("503", str(e.exception))

    def test_cancel_while_the_server_is_still_reading_the_prompt(self):
        self.srv.stall.clear()
        t, tokens, errors = self.consume()
        self.assertTrue(helpers.wait_for(lambda: self.srv.bodies))
        time.sleep(0.1)                                  # the client is now blocked waiting for headers
        start = time.monotonic()
        self.llm.cancel()
        t.join(2)
        self.assertFalse(t.is_alive())
        self.assertLess(time.monotonic() - start, 1)
        self.assertEqual((tokens, len(errors)), ([], 1))
        self.srv.stall.set()

    def test_cancel_mid_answer_hangs_up_on_the_server(self):
        self.srv.chunks, self.srv.gap = [token("word ")] * 200, 0.02
        t, tokens, errors = self.consume()
        self.assertTrue(helpers.wait_for(lambda: len(tokens) >= 3))
        self.llm.cancel()
        t.join(2)
        self.assertFalse(t.is_alive())
        self.assertLess(len(tokens), 200)
        self.assertEqual(len(errors), 1)
        self.assertTrue(self.srv.dropped.wait(2))        # the server noticed, so it can stop generating

    def test_cancel_with_nothing_running(self):
        self.llm.cancel()
        list(self.llm.stream("q", PASSAGES))
        self.llm.cancel()
        self.assertEqual("".join(self.llm.stream("q", PASSAGES)), "Boil it [1].")

    def test_available(self):
        self.assertTrue(self.llm.available())
        self.assertFalse(AnswerModel("http://127.0.0.1:9").available())


class ChunkedBrainsCase(BrainsCase):
    handler = ChunkedHandler

    def test_server_dying_mid_answer_raises(self):
        self.srv.chunks, self.srv.die = [token("Boil "), token("it")], True
        got = []
        with self.assertRaises(ConnectionError):         # the app marks the partial answer as cut off
            for tok in self.llm.stream("q", PASSAGES):
                got.append(tok)
        self.assertEqual(got, ["Boil ", "it"])


class Passages(unittest.TestCase):
    def test_markdown_becomes_plain_lines(self):
        md = ("Stop the *bleeding* first.\n\n### Treatment\n\n- **Rest:** keep still\n* Elevate the limb\n"
              "1. Press `hard` for 10\u202fmin\n#### Notes:\nArea is 2 * 3 * 4 m.")
        self.assertEqual(plain(md).split("\n"), [
            "Stop the bleeding first.", "Treatment:", "• Rest: keep still", "• Elevate the limb",
            "1. Press hard for 10 min", "Notes:", "Area is 2 * 3 * 4 m."])
        self.assertEqual(plain("Boil it for 1 minute."), "Boil it for 1 minute.")

    def test_library_hands_out_plain_passages(self):
        import sqlite3
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            helpers.make_library(tmp)
            con = sqlite3.connect(tmp + "/field_archive.db")
            con.execute("UPDATE chunks SET text = '### Boiling\n- **Boil** creek water'")
            con.commit()
            con.close()
            lib = Library(tmp)
            self.addCleanup(lib.fa.con.close)
            hits = lib.search("purify creek water")
            self.assertEqual([h["text"] for h in hits], ["Boiling:\n• Boil creek water"] * 3)


if __name__ == "__main__":
    unittest.main()
