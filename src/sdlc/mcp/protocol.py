"""JSON-RPC messages used by the local MCP server."""

import json

ERROR_CODES = {"parse": -32700, "invalid_request": -32600, "method": -32601, "params": -32602,
               "internal": -32603}


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"invalid JSON constant: {value}")


def parse_message(data: bytes) -> dict:
    message = json.loads(data, object_pairs_hook=_unique_object, parse_constant=_reject_constant)
    if not isinstance(message, dict):
        raise TypeError("message must be an object")
    return message


def serialize(message: dict) -> bytes:
    return (json.dumps(message, ensure_ascii=True, separators=(",", ":")) + "\n").encode("utf-8")
