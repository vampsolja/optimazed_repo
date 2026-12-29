import io
import json
import sys
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sdlc.mcp.protocol import serialize
from sdlc.mcp.server import serve
from sdlc.mcp.tools import tool_definitions

FRAME_LIMIT = 1024 * 1024
PING = {"jsonrpc": "2.0", "id": 2, "method": "ping"}
CREATE = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
    "name": "sdlc_task_create", "arguments": {"work_dir": "work", "id": "frame",
                                             "title": "Framing", "owner": "fixture", "risk": "low"}}}


class McpFramingTests(unittest.TestCase):
    def test_unterminated_eof_does_not_dispatch_task_creation(self):
        with tempfile.TemporaryDirectory() as directory, chdir(directory):
            output = io.BytesIO()
            serve(io.BytesIO(serialize(PING) + serialize(CREATE).removesuffix(b"\n")),
                  output, tool_definitions())
            self.assertFalse(Path("work/frame").exists())
        self.assertEqual(json.loads(output.getvalue()), {"jsonrpc": "2.0", "id": 2, "result": {}})

    def test_oversized_frame_does_not_dispatch_and_next_frame_is_read(self):
        request = serialize(CREATE).removesuffix(b"\n")
        for extra in (1, 18):
            with self.subTest(extra=extra), tempfile.TemporaryDirectory() as directory, chdir(directory):
                frame = request + b" " * (FRAME_LIMIT - len(request) - 1 + extra) + b"\n"
                self.assertEqual(len(frame), FRAME_LIMIT + extra)
                output = io.BytesIO()
                serve(io.BytesIO(frame + serialize(PING)), output, tool_definitions())
                self.assertFalse(Path("work/frame").exists())
                responses = [json.loads(line) for line in output.getvalue().splitlines()]
                self.assertEqual(len(responses), 2)
                self.assertIsNone(responses[0]["id"])
                self.assertEqual(responses[0]["error"]["code"], -32700)
                self.assertEqual(responses[1], {"jsonrpc": "2.0", "id": 2, "result": {}})

    def test_frame_exactly_at_limit_is_accepted(self):
        request = serialize(PING).removesuffix(b"\n")
        frame = request + b" " * (FRAME_LIMIT - len(request) - 1) + b"\n"
        self.assertEqual(len(frame), FRAME_LIMIT)
        output = io.BytesIO()
        serve(io.BytesIO(frame), output, {})
        self.assertEqual(json.loads(output.getvalue()), {"jsonrpc": "2.0", "id": 2, "result": {}})

    def test_unterminated_oversized_frame_has_bounded_discard(self):
        stream = io.BytesIO(b" " * (3 * FRAME_LIMIT) + serialize(PING))
        output = io.BytesIO()
        serve(stream, output, {})
        self.assertLessEqual(stream.tell(), 2 * FRAME_LIMIT + 1)
        response = json.loads(output.getvalue())
        self.assertIsNone(response["id"])
        self.assertEqual(response["error"]["code"], -32700)

    def test_endless_input_is_not_drained_indefinitely(self):
        class EndlessInput:
            def __init__(self):
                self.read_sizes = []

            def readline(self, size=-1):
                if size <= 0 or len(self.read_sizes) >= 2:
                    raise AssertionError("unbounded framing read")
                self.read_sizes.append(size)
                return b" " * size

        stream = EndlessInput()
        output = io.BytesIO()
        serve(stream, output, {})
        self.assertEqual(stream.read_sizes, [FRAME_LIMIT + 1, FRAME_LIMIT])
        self.assertEqual(json.loads(output.getvalue())["error"]["code"], -32700)
