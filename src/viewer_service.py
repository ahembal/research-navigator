"""Serve the consortium viewer, a readable live page over the hub and Node services, from Hypha.

    python src/viewer_service.py        # prints the page address

The page calls the services that consortium_service.py registered (their addresses come from
hackathon-state/mcp-urls.json, read on every request, so a restart of the consortium is picked up).
It only reads, and approved changes appear as soon as an owner decides.
"""
import asyncio
import json
import os
from pathlib import Path

from hypha_rpc import connect_to_server

HERE = Path(__file__).resolve().parent
STATE = Path(os.environ.get("CONSORTIUM_STATE", HERE.parent / "hackathon-state"))
PAGE = HERE.parent / "viewer" / "index.html"


def page():
    urls = json.loads((STATE / "mcp-urls.json").read_text())
    base = urls["eric-hub"].split("/mcp/")[0]  # https://hypha.aicell.io/<workspace>
    nodes = [s for s in urls if s != "eric-hub"]
    return (PAGE.read_text()
            .replace("__CONSORTIUM__", base)
            .replace("__NODES__", json.dumps(nodes)))


async def index(event):
    return {"status": 200, "headers": {"Content-Type": "text/html; charset=utf-8"}, "body": page()}


async def main():
    server_url = os.environ.get("HYPHA_SERVER", "https://hypha.aicell.io")
    api = await connect_to_server({"server_url": server_url})
    await api.register_service({"id": "research-navigator", "name": "Research Navigator viewer",
                                "type": "functions", "config": {"visibility": "public", "require_context": False},
                                "index": index})
    url = f"{server_url.rstrip('/')}/{api.config.workspace}/apps/research-navigator/"
    (STATE / "viewer-url.txt").write_text(url + "\n")
    print("viewer", url, flush=True)
    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
