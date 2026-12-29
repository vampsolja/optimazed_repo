import io
import json
import sys
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sdlc.mcp.protocol import parse_message, serialize
from sdlc.mcp.server import serve
from sdlc.mcp.tools import tool_definitions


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

    def test_notifications_do_not_dispatch_or_receive_responses(self):
        notifications = [
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "method": "tools/call", "params": {"name": "sdlc_task_create", "arguments": {
                "work_dir": "work", "id": "notification", "title": "Task", "owner": "owner", "risk": "low"}}},
            {"jsonrpc": "2.0", "method": "tools/call", "params": []},
        ]
        ping = {"jsonrpc": "2.0", "id": 2, "method": "ping"}
        with tempfile.TemporaryDirectory() as directory, chdir(directory):
            output = io.BytesIO()
            serve(io.BytesIO(b"".join(serialize(message) for message in [*notifications, ping])),
                  output, tool_definitions())
            self.assertFalse(Path("work/notification").exists())
        self.assertEqual(json.loads(output.getvalue()), {"jsonrpc": "2.0", "id": 2, "result": {}})

    def test_duplicate_risk_argument_does_not_create_task(self):
        request = (b'{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{'
                   b'"name":"sdlc_task_create","arguments":{"work_dir":"work","id":"ambiguous",'
                   b'"title":"Risk","owner":"owner","risk":"high","risk":"low"}}}\n')
        ping = b'{"jsonrpc":"2.0","id":2,"method":"ping"}\n'
        with tempfile.TemporaryDirectory() as directory, chdir(directory):
            output = io.BytesIO()
            serve(io.BytesIO(request + ping), output, tool_definitions())
            self.assertFalse(Path("work/ambiguous").exists())
        responses = [json.loads(line) for line in output.getvalue().splitlines()]
        self.assertIsNone(responses[0]["id"])
        self.assertEqual(responses[0]["error"]["code"], -32700)
        self.assertEqual(responses[1], {"jsonrpc": "2.0", "id": 2, "result": {}})

    def test_duplicate_request_id_is_rejected(self):
        output = io.BytesIO()
        serve(io.BytesIO(b'{"jsonrpc":"2.0","id":1,"id":2,"method":"ping"}\n'), output, {})
        response = json.loads(output.getvalue())
        self.assertIsNone(response["id"])
        self.assertEqual(response["error"]["code"], -32700)

    def test_non_json_numbers_are_rejected_in_ids_and_params(self):
        for constant in (b"NaN", b"Infinity", b"-Infinity"):
            for request in (
                b'{"jsonrpc":"2.0","id":' + constant + b',"method":"ping"}',
                b'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"number":' + constant + b'}}',
            ):
                with self.subTest(request=request):
                    output = io.BytesIO()
                    serve(io.BytesIO(request + b'\n{"jsonrpc":"2.0","id":2,"method":"ping"}\n'), output, {})
                    responses = [json.loads(line) for line in output.getvalue().splitlines()]
                    self.assertIsNone(responses[0]["id"])
                    self.assertEqual(responses[0]["error"]["code"], -32700)
                    self.assertEqual(responses[1], {"jsonrpc": "2.0", "id": 2, "result": {}})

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
