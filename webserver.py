import logging
import os
import socket
import threading

from aiohttp import web

import config
import harvest
import keys
import proxy
import storage

log = logging.getLogger("web")
PORT = int(os.getenv("PORT", str(config.PORT)) or config.PORT)

TOOLS = [
    {"name": "pool_status", "description": "key + proxy pool counts",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "balance", "description": "credit balance of a telegram id",
     "inputSchema": {"type": "object", "properties": {"uid": {"type": "string"}},
                     "required": ["uid"]}},
]


async def idx(_):
    return web.json_response({
        "bot": config.BOT_NAME, "build": config.BUILD,
        "keys": keys.count(), "proxy": len(proxy.POOL),
        "harvest": harvest.RUN, "mcp": "/mcp",
    })


async def health(_):
    return web.json_response({"ok": True, "build": config.BUILD})


def _ok(i, result):
    return {"jsonrpc": "2.0", "id": i, "result": result}


async def mcp(req: web.Request):
    if config.MCP_TOKEN and req.headers.get("X-Api-Key") != config.MCP_TOKEN:
        return web.json_response({"error": "unauthorized"}, status=401)
    try:
        body = await req.json()
    except Exception:
        return web.json_response({"error": "bad json"}, status=400)
    i = body.get("id")
    m = body.get("method")

    if m == "initialize":
        return web.json_response(_ok(i, {
            "protocolVersion": "2024-11-05",
            "serverInfo": {"name": config.BOT_NAME, "version": config.BUILD},
            "capabilities": {"tools": {}},
        }))
    if m == "tools/list":
        return web.json_response(_ok(i, {"tools": TOOLS}))
    if m == "tools/call":
        p = body.get("params") or {}
        name = p.get("name")
        args = p.get("arguments") or {}
        if name == "pool_status":
            txt = f"tier1={keys.count(1)} tier2={keys.count(2)} proxy={len(proxy.POOL)}"
        elif name == "balance":
            txt = f"balance={storage.balance(args.get('uid', 0))}"
        else:
            return web.json_response({"jsonrpc": "2.0", "id": i,
                                      "error": {"code": -32601, "message": "unknown tool"}})
        return web.json_response(_ok(i, {"content": [{"type": "text", "text": txt}]}))

    return web.json_response({"jsonrpc": "2.0", "id": i,
                              "error": {"code": -32601, "message": "unknown method"}})


def _app() -> web.Application:
    a = web.Application()
    a.router.add_get("/", idx)
    a.router.add_get("/health", health)
    a.router.add_post("/mcp", mcp)
    return a


def _run(port: int) -> None:
    try:
        web.run_app(_app(), host="0.0.0.0", port=port, print=None)
    except Exception as e:
        log.error("bind %s failed: %s", port, e)


def start() -> None:
    port = PORT
    for off in range(0, 20):
        try:
            s = socket.socket()
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(("0.0.0.0", PORT + off))
            s.close()
            port = PORT + off
            break
        except OSError:
            continue
    log.info("webserver on %d", port)
    threading.Thread(target=_run, args=(port,), daemon=True).start()