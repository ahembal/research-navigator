"""Local Research Navigator: any OpenAI-compatible model (e.g. SciLifeLab Open LLM) with the consortium's tools.

    python agent/local_navigator.py "I want to image live 3D spheroids for 48 h. Which technique, which Node?"
    python agent/local_navigator.py            # ask questions one after another

Settings in .env next to this repo's README (never committed):
    OPENLLM_API_KEY    the key
    OPENLLM_BASE_URL   default https://openllm.scilifelab.se/api  (any OpenAI-compatible address works)
    OPENLLM_MODEL      optional; default the first model the server lists (pick one that supports tool calls)
The services' address is read from hackathon-state/mcp-urls.json (or CONSORTIUM_BASE).
The agent only reads and proposes; it cannot approve anything.
"""
import datetime
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
URLS = json.loads((ROOT / "hackathon-state" / "mcp-urls.json").read_text())
BASE = os.environ.get("CONSORTIUM_BASE") or URLS["eric-hub"].split("/mcp/")[0]
NODES = [s for s in URLS if s != "eric-hub"]


def call(service, tool, args):
    """One tool call over Hypha's plain web interface."""
    args = {k: (str(v).lower() if isinstance(v, bool) else v) for k, v in args.items() if v not in (None, "")}
    url = f"{BASE}/services/{service}/{tool}" + ("?" + urllib.parse.urlencode(args) if args else "")
    try:
        out = json.loads(urllib.request.urlopen(url, timeout=60).read())
        return json.loads(out) if isinstance(out, str) else out
    except Exception as e:  # report to the model instead of crashing
        return {"error": f"{service}.{tool} failed: {e}"}


def fn(name, description, props=None, required=()):
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": props or {}, "required": list(required)}}}


S = {"type": "string"}
NODE = {"type": "string", "enum": NODES, "description": "The Node's own service"}
TOOLS = [
    fn("sample_types", "The pick-list of sample-type words with definitions and status. Call first."),
    fn("find_by_sample", "Which techniques fit one sample-type word, and which connected Node offers them. "
       "sample_type must be exactly a word from sample_types.",
       {"sample_type": S, "live": {"type": "boolean", "description": "true if live imaging is needed"}}, ["sample_type"]),
    fn("find", "Picks, as in Data Atlas: each pick narrows every card. Returns Technology, Node (with access), Funding "
       "(with eligibility and status), narrow-down options, gaps and what to ask next. Value picks must be the "
       "structure's words.", {"sample_type": S, "live_compatibility": S, "speed_class": S, "country": S,
                              "technology": S, "node": S, "applicant_type": S}),
    fn("find_technology", "Find a technique in the catalogue by name or abbreviation.", {"text": S}, ["text"]),
    fn("who_to_ask", "Which Nodes list a technology (all Nodes, connected or not).",
       {"technology_id": S, "country": S}, ["technology_id"]),
    fn("nodes_in", "The Nodes in a country.", {"country": S}, ["country"]),
    fn("node_about", "One Node's own service: country, access routes.", {"node": NODE}, ["node"]),
    fn("node_offers", "One Node's own list of technologies, with approved and waiting values.",
       {"node": NODE, "text": S}, ["node"]),
    fn("propose_change", "Send a proposal to an owner (the hub for words, a Node for its values). It waits for approval.",
       {"owner": {"type": "string", "enum": ["eric-hub"] + NODES}, "record_id": S, "field": S,
        "proposed_value": S, "reason": S}, ["owner", "record_id", "field", "proposed_value", "reason"]),
]


def run_tool(name, a):
    if name in ("node_about", "node_offers"):
        return call(a.pop("node"), name.split("_", 1)[1], a)
    if name == "propose_change":
        return call(a.pop("owner"), "propose_change", {**a, "proposed_by": "local Navigator agent"})
    return call("eric-hub", name, a)


def ask(client, model, question, history):
    history.append({"role": "user", "content": question})
    for _ in range(15):
        r = client.chat.completions.create(model=model, messages=history, tools=TOOLS)
        m = r.choices[0].message
        history.append(m.model_dump(exclude_none=True))
        if not m.tool_calls:
            return m.content
        for tc in m.tool_calls:
            a = json.loads(tc.function.arguments or "{}")
            print(f"  · {tc.function.name}({json.dumps(a, ensure_ascii=False)[:120]})", flush=True)
            result = run_tool(tc.function.name, dict(a))
            history.append({"role": "tool", "tool_call_id": tc.id, "content": json.dumps(result, ensure_ascii=False)[:20000]})
    return "(stopped after 15 steps)"


def main():
    key = os.environ.get("OPENLLM_API_KEY")
    if not key:
        sys.exit("Set OPENLLM_API_KEY in .env (see the top of this file).")
    client = OpenAI(api_key=key, base_url=os.environ.get("OPENLLM_BASE_URL", "https://openllm.scilifelab.se/api"))
    model = os.environ.get("OPENLLM_MODEL") or client.models.list().data[0].id
    system = (ROOT / "agent" / "navigator.md").read_text() + f"\nToday is {datetime.date.today().isoformat()}."
    history = [{"role": "system", "content": system}]
    print(f"model: {model} · services: {BASE}\n")
    questions = [" ".join(sys.argv[1:])] if len(sys.argv) > 1 else None
    while True:
        q = questions.pop(0) if questions else (None if questions is not None else input("question> ").strip())
        if not q:
            break
        print("\n" + ask(client, model, q, history) + "\n")


if __name__ == "__main__":
    main()
