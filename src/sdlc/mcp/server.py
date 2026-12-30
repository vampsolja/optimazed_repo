"""A local JSON-RPC server over standard input and output."""

import argparse
import json
import sys

from sdlc.cli import __version__
from sdlc.mcp.protocol import ERROR_CODES, parse_message, serialize

MAX_FRAME_BYTES = 1024 * 1024  # Includes the terminating newline.


def serve(read, write, tools: dict, routes: dict | None = None) -> None:
    while line := read.readline(MAX_FRAME_BYTES + 1):
        if len(line) > MAX_FRAME_BYTES:
            response = {"jsonrpc": "2.0", "id": None, "error": {
                "code": ERROR_CODES["parse"], "message": "MCP input frame exceeds size limit",
            }}
            write.write(serialize(response))
            write.flush()
            # Resynchronize once, without draining an unbounded stream. If the
            # delimiter is still absent after another bounded read, end the session.
            if not line.endswith(b"\n") and not read.readline(MAX_FRAME_BYTES).endswith(b"\n"):
                return
            continue
        if not line.endswith(b"\n"):
            # EOF is not a frame delimiter; never dispatch an incomplete request.
            return
        request_id = None
        try:
            request = parse_message(line)
        except (ValueError, RecursionError):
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
                response = {"jsonrpc": "2.0", "id": request_id, "result": {
                    "protocolVersion": "2025-03-26", "capabilities": {"tools": {}},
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
                    value = call_tool(params["name"], params.get("arguments", {}), routes=routes)
                    result = {"content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False)}],
                              "structuredContent": value}
                except (OSError, TypeError, ValueError, TimeoutError, RecursionError, OverflowError) as error:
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
    from pathlib import Path

    from sdlc.core.scheduler import load_routes
    from sdlc.mcp.tools import tool_definitions

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--routes", help="trusted owner-supplied routes file enabling worker tools")
    args = parser.parse_args(argv)
    routes = load_routes(Path(args.routes).expanduser()) if args.routes else None
    serve(sys.stdin.buffer, sys.stdout.buffer, tool_definitions(worker_enabled=routes is not None), routes=routes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
