"""A local JSON-RPC server over standard input and output."""

import json
import sys

from sdlc.cli import __version__
from sdlc.mcp.protocol import ERROR_CODES, parse_message, serialize


def serve(read, write, tools: dict) -> None:
    for line in read:
        request_id = None
        try:
            request = parse_message(line)
        except (json.JSONDecodeError, UnicodeDecodeError):
            response = {"jsonrpc": "2.0", "id": None, "error": {"code": ERROR_CODES["parse"],
                                                                  "message": "Parse error"}}
        except TypeError:
            response = {"jsonrpc": "2.0", "id": None, "error": {"code": ERROR_CODES["invalid_request"],
                                                                  "message": "Invalid Request"}}
        else:
            request_id = request.get("id")
            method = request.get("method")
            if (request.get("jsonrpc") != "2.0" or not isinstance(method, str)
                    or ("id" in request and (type(request_id) not in (str, int)))):
                response = {"jsonrpc": "2.0", "id": None, "error": {"code": ERROR_CODES["invalid_request"],
                                                                      "message": "Invalid Request"}}
            elif "id" not in request:
                continue
            elif method == "initialize":
                params = request.get("params") or {}
                version = params.get("protocolVersion", "2025-03-26") if isinstance(params, dict) else "2025-03-26"
                response = {"jsonrpc": "2.0", "id": request_id, "result": {
                    "protocolVersion": version, "capabilities": {"tools": {}},
                    "serverInfo": {"name": "sdlc", "version": __version__},
                }}
            elif method == "tools/list":
                response = {"jsonrpc": "2.0", "id": request_id, "result": {"tools": list(tools.values())}}
            elif method == "tools/call":
                from sdlc.mcp.tools import call_tool

                params = request.get("params")
                try:
                    if not isinstance(params, dict) or params.get("name") not in tools:
                        raise ValueError("unknown tool")
                    value = call_tool(params["name"], params.get("arguments", {}))
                    result = {"content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False)}],
                              "structuredContent": value}
                except (OSError, TypeError, ValueError, TimeoutError) as error:
                    result = {"content": [{"type": "text", "text": str(error)}], "isError": True}
                response = {"jsonrpc": "2.0", "id": request_id, "result": result}
            elif method == "ping":
                response = {"jsonrpc": "2.0", "id": request_id, "result": {}}
            else:
                response = {"jsonrpc": "2.0", "id": request_id, "error": {"code": ERROR_CODES["method"],
                                                                            "message": "Method not found"}}
        write.write(serialize(response))
        write.flush()


def main(argv=None) -> int:
    from sdlc.mcp.tools import tool_definitions

    serve(sys.stdin.buffer, sys.stdout.buffer, tool_definitions())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
