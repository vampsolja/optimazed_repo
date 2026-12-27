import io
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sdlc.mcp.protocol import parse_message, serialize
from sdlc.mcp.server import serve


class McpProtocolTests(unittest.TestCase):
    def test_round_trip_and_invalid_json(self):
        message = {"jsonrpc": "2.0", "id": 1, "method": "ping"}
        self.assertEqual(parse_message(serialize(message)), message)
        output = io.BytesIO()
        serve(io.BytesIO(b'{broken\n'), output, {})
        self.assertEqual(json.loads(output.getvalue())["error"]["code"], -32700)

    def test_initialize_list_ping_unknown_and_batch(self):
        messages = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "ping"},
            {"jsonrpc": "2.0", "id": 4, "method": "does/not/exist"},
            [{"jsonrpc": "2.0", "id": 5, "method": "ping"}],
        ]
        stream = io.BytesIO(b"".join(json.dumps(message).encode() + b"\n" for message in messages))
        output = io.BytesIO()
        serve(stream, output, {})
        responses = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual([item["id"] for item in responses], [1, 2, 3, 4, None])
        self.assertEqual(responses[1]["result"], {"tools": []})
        self.assertEqual(responses[2]["result"], {})
        self.assertEqual(responses[3]["error"]["code"], -32601)
        self.assertEqual(responses[4]["error"]["code"], -32600)

    def test_extreme_json_inputs_do_not_stop_server(self):
        invalid = [b'{"jsonrpc":"2.0","id":' + b'1' * 5000 + b',"method":"ping"}',
                   b'{"jsonrpc":"2.0","id":1,"method":"ping","params":' + b'[' * 10000
                   + b'0' + b']' * 10000 + b'}']
        for message in invalid:
            with self.subTest(prefix=message[:50]):
                output = io.BytesIO()
                serve(io.BytesIO(message + b'\n{"jsonrpc":"2.0","id":2,"method":"ping"}\n'), output, {})
                responses = [json.loads(line) for line in output.getvalue().splitlines()]
                self.assertEqual(responses[0]["error"]["code"], -32700)
                self.assertEqual(responses[1]["id"], 2)
                self.assertEqual(responses[1]["result"], {})

    def test_surrogate_identifier_does_not_stop_server(self):
        stream = io.BytesIO(b'{"jsonrpc":"2.0","id":"\\ud800","method":"ping"}\n'
                            b'{"jsonrpc":"2.0","id":2,"method":"ping"}\n')
        output = io.BytesIO()
        serve(stream, output, {})
        responses = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertEqual([response["id"] for response in responses], ["\ud800", 2])
        self.assertEqual(responses[1]["result"], {})

    def test_invalid_identifier_is_rejected(self):
        output = io.BytesIO()
        serve(io.BytesIO(b'{"jsonrpc":"2.0","id":{},"method":"ping"}\n'), output, {})
        result = json.loads(output.getvalue())
        self.assertIsNone(result["id"])
        self.assertEqual(result["error"]["code"], -32600)

    def test_unsupported_version_is_not_echoed(self):
        output = io.BytesIO()
        request = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                   "params": {"protocolVersion": "0000-00-00"}}
        serve(io.BytesIO(serialize(request)), output, {})
        self.assertEqual(json.loads(output.getvalue())["result"]["protocolVersion"], "2025-03-26")
