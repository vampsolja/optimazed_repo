"""JSON-RPC messages used by the local MCP server."""

import json

ERROR_CODES = {"parse": -32700, "invalid_request": -32600, "method": -32601, "params": -32602,
               "internal": -32603}


def parse_message(data: bytes) -> dict:
    message = json.loads(data)
    if not isinstance(message, dict):
        raise TypeError("message must be an object")
    return message


def serialize(message: dict) -> bytes:
    return (json.dumps(message, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
