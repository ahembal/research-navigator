"""Put the hackathon consortium on Hypha: one hub service and one service per Node, each an MCP endpoint.

    python src/consortium_service.py                       # hub + 3 Nodes on HYPHA_SERVER

Environment:
    HYPHA_SERVER       default https://hypha.aicell.io (a local server: http://127.0.0.1:9527)
    HYPHA_TOKEN, HYPHA_WORKSPACE   optional, for a stable address
    HYPHA_VISIBILITY   "public" so others can call the tools; default "protected" (workspace only)
    HACKATHON_DATA     default ../hackathon (public data only; built by scripts/build_hackathon.py)
    CONSORTIUM_NODES   comma-separated Node record ids (default: Sweden, France, Prague)
    CONSORTIUM_STATE   where proposals and owner keys are kept (default ../hackathon-state, not committed)

Writes hackathon-state/mcp-urls.json (the address of each service) and hackathon-state/owner-keys.json
(each owner's key to approve or reject proposals; give a key only to that owner).
"""
import asyncio
import json
import os
import sys
from pathlib import Path

from pydantic import Field  # required: without pydantic, schema_function writes invalid tool schemas
from hypha_rpc import connect_to_server
from hypha_rpc.utils.schema import schema_function

sys.path.insert(0, str(Path(__file__).parent))
from consortium import Data, Hub, Node  # noqa: E402

HERE = Path(__file__).resolve().parent
DATA = Data(os.environ.get("HACKATHON_DATA", HERE.parent / "hackathon"))
STATE = Path(os.environ.get("CONSORTIUM_STATE", HERE.parent / "hackathon-state"))
NODE_IDS = [n.strip() for n in os.environ.get(
    "CONSORTIUM_NODES",
    "node:swedish-national-microscopy-infrastructure-nmi,node:french-bioimaging-node,"
    "node:advanced-light-and-electron-microscopy-node-prague-cz").split(",") if n.strip()]


def _out(x) -> str:
    return json.dumps(x, ensure_ascii=False)


def _service_id(node_id):
    """Short id by country (node-sweden); the record slug when the country is taken or missing."""
    country = (DATA.by_id[node_id]["fields"].get("located_in") or [""])[0]
    taken = [DATA.by_id[n]["fields"].get("located_in", [""])[0] for n in NODE_IDS if n != node_id]
    return "node-" + (country if country and country not in taken else node_id.split(":", 1)[-1][:30].rstrip("-"))


def owner_tools(owner):
    @schema_function
    def propose_change(
        record_id: str = Field(..., description="What the change is about. To a Node: the technology it offers, e.g. "
                               "'tech:light-sheet-mesoscopic-imaging-spim-dslsm', or the Node id. To the hub: a word list, "
                               "e.g. 'card:sample-type', or a funding scheme id."),
        field: str = Field(..., description="Which field. For a Node's technology: 'takes_sample_type', "
                           "'has_live_compatibility', 'has_speed'. For a word list: 'terms'."),
        proposed_value: str = Field(..., description="One value, e.g. 'Spheroid / organoid' (one proposal per value)"),
        reason: str = Field(..., description="Why, with evidence: a short quote, the public source URL, read date, "
                            "and a SHA-256 of the page if you have it"),
        proposed_by: str = Field("", description="Who proposes it (an agent name or a team), optional"),
    ) -> str:
        """Propose a correction to the owner of this information. It is NOT applied: it waits until the owner
        approves it. Use it when an answer showed something missing or wrong."""
        return _out(owner.propose(record_id, field, proposed_value, reason, proposed_by))

    @schema_function
    def proposals(status: str = Field("", description="'waiting', 'approved' or 'rejected'; empty for all")) -> str:
        """The proposals sent to this owner and what the owner decided."""
        return _out(owner.list(status))

    @schema_function
    def decide(
        proposal_id: str = Field(..., description="e.g. 'p1'"),
        approve: bool = Field(..., description="true to approve, false to reject"),
        owner_key: str = Field(..., description="The owner's key. Only the owner has it."),
        note: str = Field("", description="Optional note from the owner"),
    ) -> str:
        """For the owner only: approve or reject a proposal. Approved changes show in this owner's answers."""
        return _out(owner.decide(proposal_id, approve, owner_key, note))

    return [propose_change, proposals, decide]


def hub_tools(hub):
    @schema_function
    def about() -> str:
        """Start here. What the consortium hub holds, which Node services exist, and how to answer."""
        return _out(hub.about())

    @schema_function
    def find_technology(text: str = Field(..., description="Technique name or abbreviation, e.g. 'cryo-ET', 'light sheet'")) -> str:
        """Find technologies in the consortium's catalogue, with category and ontology term."""
        return _out(hub.find_technology(text))

    @schema_function
    def technologies_in(category: str = Field(..., description="A category or sub-category, e.g. 'fluorescence nanoscopy'")) -> str:
        """All technologies in a category or sub-category."""
        return _out(hub.technologies_in(category))

    @schema_function
    def who_to_ask(
        technology_id: str = Field(..., description="From find_technology, e.g. 'tech:light-sheet-fluorescence-microscopy-lsfm'"),
        country: str = Field("", description="Optional country, e.g. 'sweden'"),
    ) -> str:
        """Which Nodes list this technology on the portal, and which Node service to ask for details."""
        return _out(hub.who_to_ask(technology_id, country))

    @schema_function
    def nodes_in(country: str = Field(..., description="e.g. 'france'")) -> str:
        """The Nodes in a country, and their services."""
        return _out(hub.nodes_in(country))

    @schema_function
    def funding(
        open_to: str = Field("", description="Applicant type, e.g. 'early career', 'sme'"),
        node_id: str = Field("", description="Optional Node record id: schemes that can pay for access there"),
    ) -> str:
        """Funding schemes, filtered by who can apply or by Node."""
        return _out(hub.funding(open_to, node_id))

    @schema_function
    def training(text: str = Field("", description="Words in the title or a technology name")) -> str:
        """Training events and resources, newest first."""
        return _out(hub.training(text))

    @schema_function
    def repositories() -> str:
        """Image data repositories."""
        return _out(hub.repositories())

    @schema_function
    def structure() -> str:
        """The shared structure every partner follows: cards (kinds of things), routes (relations), groups."""
        return _out(hub.structure())

    @schema_function
    def vocabulary(card: str = Field(..., description="A card id or label from structure(), e.g. 'funding-type'")) -> str:
        """The shared terms of one word list."""
        return _out(hub.vocabulary(card))

    @schema_function
    def sample_types() -> str:
        """The pick-list of sample-type words, with definitions and status (approved by the hub, or waiting).
        Use one of these exact words in find_by_sample. Map the researcher's words (e.g. 'spheroid') by definition."""
        return _out(hub.sample_types())

    @schema_function
    def find_by_sample(
        sample_type: str = Field(..., description="Exactly one word from sample_types(), e.g. 'Thick or 3D sample'. "
                                 "Free words are refused."),
        live: bool = Field(False, description="true if the researcher needs live imaging"),
    ) -> str:
        """Which technique fits this sample, and which connected Node offers it. Searches the values each Node holds
        (sample type, live imaging, speed), not technique names. Say in your answer which word you used."""
        return _out(hub.find_by_sample(sample_type, live))

    @schema_function
    def find(
        sample_type: str = Field("", description="A word from sample_types(), e.g. 'Thick or 3D sample'"),
        live_compatibility: str = Field("", description="'Live imaging' or 'Fixed samples'"),
        speed_class: str = Field("", description="A speed word, e.g. 'Very fast (video rate or faster)'"),
        country: str = Field("", description="e.g. 'sweden'"),
        technology: str = Field("", description="A technology id or name, if the researcher already knows it"),
        node: str = Field("", description="A Node id, service or name"),
        applicant_type: str = Field("", description="Who applies, e.g. 'academic', 'early career', 'sme', 'industry'"),
    ) -> str:
        """Picks, as in Data Atlas: each pick narrows every card. Returns the answer per card (Technology, Node with
        access route, Funding with eligibility and current status), 'narrow down' options with counts, gaps (missing
        data, not a no) and the questions worth asking next. Show the picks you used in your answer."""
        return _out(hub.find(sample_type, live_compatibility, speed_class, country, technology, node, applicant_type))

    @schema_function
    def questions() -> str:
        """Example questions researchers ask, and why they matter."""
        return _out(hub.questions())

    return [about, find_technology, technologies_in, who_to_ask, nodes_in, funding, training, repositories,
            structure, vocabulary, sample_types, find_by_sample, find, questions] + owner_tools(hub.owner)


def node_tools(node):
    @schema_function
    def about() -> str:
        """This Node: country, access routes, how many technologies it lists, approved changes."""
        return _out(node.about())

    @schema_function
    def offers(text: str = Field("", description="Optional words to filter, e.g. 'confocal'")) -> str:
        """The technologies this Node lists on the portal, with what the Node has approved about each
        (sample types, live imaging, speed) and what is still waiting for its approval."""
        return _out(node.offers(text))

    @schema_function
    def funding_for_access() -> str:
        """Funding schemes that can pay for access at this Node."""
        return _out(node.funding_for_access())

    return [about, offers, funding_for_access] + owner_tools(node.owner)


async def main():
    server_url = os.environ.get("HYPHA_SERVER", "https://hypha.aicell.io")
    visibility = os.environ.get("HYPHA_VISIBILITY", "protected")
    cfg = {"server_url": server_url}
    if os.environ.get("HYPHA_TOKEN"):
        cfg.update(token=os.environ["HYPHA_TOKEN"], workspace=os.environ.get("HYPHA_WORKSPACE"))
    api = await connect_to_server(cfg)

    served = {n: _service_id(n) for n in NODE_IDS}
    hub = Hub(DATA, served, STATE)
    nodes = {n: Node(DATA, n, STATE, hub) for n in NODE_IDS}
    hub.nodes = nodes

    specs = [("eric-hub", "Consortium hub", "Shared structure, catalogue, funding, training; who to ask.",
              hub_tools(hub))]
    specs += [(served[n], f"Node: {DATA.by_id[n]['label']}", "This Node's own information and its proposals.",
               node_tools(node)) for n, node in nodes.items()]

    urls, keys = {}, {"hub": hub.owner.key}
    for sid, name, desc, tools in specs:
        await api.register_service({"id": sid, "name": name, "description": desc + " Hackathon demo, public data.",
                                    "config": {"visibility": visibility},
                                    **{f.__name__: f for f in tools}})
        urls[sid] = f"{server_url.rstrip('/')}/{api.config.workspace}/mcp/{sid}/mcp"
    for n, node in nodes.items():
        keys[served[n]] = node.owner.key

    STATE.mkdir(parents=True, exist_ok=True)
    (STATE / "mcp-urls.json").write_text(json.dumps(urls, indent=1))
    (STATE / "owner-keys.json").write_text(json.dumps(keys, indent=1))
    os.chmod(STATE / "owner-keys.json", 0o600)
    print(f"registered {len(urls)} services, visibility={visibility}, workspace={api.config.workspace}", flush=True)
    for sid, u in urls.items():
        print(sid, u, flush=True)
    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
