"""
Check that the MCP server in examples/mcp.json answers discovery without a key.

    uv run --no-project python tools/check_mcp_example.py

Reads the server URL from mcpServers.appstorespy.url, sends initialize and
tools/list over MCP streamable HTTP with no API key, and exits non-zero unless
both return a JSON-RPC result and tools/list names at least one tool.
Stdlib only, so it needs no install.
"""
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

CONFIG = Path(__file__).resolve().parent.parent / "examples" / "mcp.json"
PROTOCOL_VERSION = "2025-06-18"
TIMEOUT = 30


class CheckFailed(Exception):
    pass


def server_url(config: dict) -> str:
    try:
        url = config["mcpServers"]["appstorespy"]["url"]
    except (KeyError, TypeError) as exc:
        raise CheckFailed(f"{CONFIG.name}: missing mcpServers.appstorespy.url ({exc!r})") from exc
    if not isinstance(url, str) or not url.startswith("https://"):
        raise CheckFailed(f"{CONFIG.name}: mcpServers.appstorespy.url is not an https URL: {url!r}")
    return url


def post(url: str, payload: dict, headers: dict[str, str]) -> tuple[int, dict[str, str], str]:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "User-Agent": "appstorespy-api-docs-ci",
            **headers,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            body = response.read().decode("utf-8")
            return response.status, {k.lower(): v for k, v in response.headers.items()}, body
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise CheckFailed(f"{payload['method']}: HTTP {exc.code}: {body[:500]}") from exc


def parse_message(method: str, content_type: str, body: str) -> dict:
    media_type = content_type.split(";")[0].strip().lower()
    if media_type == "application/json":
        text = body
    elif media_type == "text/event-stream":
        data = [line[len("data:"):].strip() for line in body.splitlines() if line.startswith("data:")]
        if not data:
            raise CheckFailed(f"{method}: event stream holds no data line: {body[:500]!r}")
        # The response to our request is the last message on the stream.
        text = data[-1]
    else:
        raise CheckFailed(f"{method}: unexpected Content-Type {content_type!r}")
    try:
        message = json.loads(text)
    except json.JSONDecodeError as exc:
        raise CheckFailed(f"{method}: response is not JSON: {text[:500]!r}") from exc
    if not isinstance(message, dict):
        raise CheckFailed(f"{method}: response is not a JSON-RPC object: {text[:500]!r}")
    return message


def call(url: str, request_id: int, method: str, params: dict, headers: dict[str, str]) -> tuple[dict, dict[str, str]]:
    payload = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
    status, response_headers, body = post(url, payload, headers)
    if status != 200:
        raise CheckFailed(f"{method}: HTTP {status}, expected 200: {body[:500]}")
    content_type = response_headers.get("content-type", "")
    message = parse_message(method, content_type, body)
    if "error" in message:
        raise CheckFailed(f"{method}: JSON-RPC error: {message['error']!r}")
    if message.get("id") != request_id:
        raise CheckFailed(f"{method}: response id {message.get('id')!r}, expected {request_id}")
    result = message.get("result")
    if not isinstance(result, dict):
        raise CheckFailed(f"{method}: no result object in the response: {message!r}")
    print(f"{method}: HTTP {status}, Content-Type {content_type}")
    return result, response_headers


def check() -> None:
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    url = server_url(config)
    print(f"server: {url} (no API key sent)")

    init, init_headers = call(
        url,
        1,
        "initialize",
        {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": "appstorespy-api-docs-ci", "version": "1"},
        },
        {},
    )
    version = init.get("protocolVersion")
    if not isinstance(version, str) or not version:
        raise CheckFailed(f"initialize: result has no protocolVersion: {init!r}")
    headers = {"MCP-Protocol-Version": version}
    session = init_headers.get("mcp-session-id")
    if session:
        headers["Mcp-Session-Id"] = session
    print(f"initialize: protocolVersion {version}, Mcp-Session-Id {'returned' if session else 'not returned'}")

    status, _, body = post(url, {"jsonrpc": "2.0", "method": "notifications/initialized"}, headers)
    if status not in (200, 202, 204):
        raise CheckFailed(f"notifications/initialized: HTTP {status}: {body[:500]}")
    print(f"notifications/initialized: HTTP {status}")

    tools_result, _ = call(url, 2, "tools/list", {}, headers)
    tools = tools_result.get("tools")
    if not isinstance(tools, list) or not tools:
        raise CheckFailed(f"tools/list: no tools in the result: {tools_result!r}")
    names = [tool.get("name") for tool in tools if isinstance(tool, dict)]
    if not all(isinstance(name, str) and name for name in names) or len(names) != len(tools):
        raise CheckFailed(f"tools/list: a tool has no name: {tools!r}")
    print(f"tools/list: {len(names)} tools: {', '.join(names)}")


def main() -> int:
    try:
        check()
    except CheckFailed as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
