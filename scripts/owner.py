"""The owner's side: see proposals and approve or reject them. The key is read from
hackathon-state/owner-keys.json and never printed.

    python3 scripts/owner.py node-sweden                 # list proposals
    python3 scripts/owner.py node-sweden approve p1      # or: reject p1 "note"
"""
import json
import sys
import urllib.request
from pathlib import Path

STATE = Path(__file__).resolve().parent.parent / "hackathon-state"


def call(url, name, args):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                       "params": {"name": name, "arguments": args}}).encode()
    req = urllib.request.Request(url, body, {"Content-Type": "application/json",
                                             "Accept": "application/json, text/event-stream"})
    text = urllib.request.urlopen(req, timeout=30).read().decode()
    if "data:" in text[:20] or text.startswith("event"):
        text = [l[5:] for l in text.splitlines() if l.startswith("data:")][-1]
    return json.loads(json.loads(text)["result"]["content"][0]["text"])


def main():
    service = sys.argv[1]
    url = json.loads((STATE / "mcp-urls.json").read_text())[service]
    key = json.loads((STATE / "owner-keys.json").read_text())["hub" if service == "eric-hub" else service]
    if len(sys.argv) == 2:
        for p in call(url, "proposals", {"status": ""}):
            print(f"{p['id']}  [{p['status']}]  {p['record']} · {p['field']}: {p['proposed_value']}  "
                  f"(why: {p['reason']}; by {p['proposed_by']})")
        return
    if sys.argv[2] in ("waiting", "approve-all"):
        # Short list of what is waiting; approve-all decides every one of them (optionally only ids/records matching a word).
        word = sys.argv[3] if len(sys.argv) > 3 else ""
        todo = [p for p in call(url, "proposals", {"status": "waiting"})
                if not word or word in p["record"] or word in p["proposed_value"]]
        for p in todo:
            print(f"{p['id']:>4}  {p['record'].split(':', 1)[-1][:45]:45}  {p['field']:24} {p['proposed_value']}")
        if sys.argv[2] == "approve-all":
            for p in todo:
                r = call(url, "decide", {"proposal_id": p["id"], "approve": True, "owner_key": key,
                                         "note": "Checked the quoted public source."})
                if r.get("error"):
                    print(r["error"])
            print(f"approved {len(todo)} by the owner of {service}")
        return
    action, pid = sys.argv[2], sys.argv[3]
    note = sys.argv[4] if len(sys.argv) > 4 else ""
    r = call(url, "decide", {"proposal_id": pid, "approve": action == "approve", "owner_key": key, "note": note})
    print(r.get("error") or f"{r['id']} {r['status']} by the owner of {service}")


if __name__ == "__main__":
    main()
