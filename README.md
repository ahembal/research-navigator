# Research Navigator: no guesses

Hackathon project for the AI Hackathon on 2026-12-01: https://www.scilifelab.se/event/hackathon-ai-agents-transforming-life-sciences-medicine-and-healthcare/

> A navigator doesn't own the map. It reads it, and reports back what is missing.

## Team

**Team name:** Research Navigator

| Name | Affiliation | GitHub |
|------|-------------|--------|
| Emre Balsever | Euro-BioImaging Bio-Hub (EMBL) | ahembal |
| Devarajan Gurusamy | Independent hackathon participant | devangsa |

## Project description

Researchers know their biological question, not which imaging technique, facility or funding fits it, and a European research infrastructure spreads that knowledge over dozens of Nodes, websites and funding calls. We built two AI agents on one shared, structured knowledge base served over Hypha: a **Research agent** turns a researcher's question into picks (sample type, live imaging, applicant type) and answers with the technology, the Node, the access route and the funding, citing every fact; a **Infrastructure agent** takes the gaps the Research agent reports, finds public evidence and proposes values to their owners. A **human in the loop**, the hub or the Node that owns the information, approves every change before it becomes fact, so the agents never guess.

## Results / demo

**Live, on public data** (runs from the team laptop through Hypha; addresses change when the services restart):
- Viewer: how it works, the live consortium, how to connect, and an **Owner** page where a Node approves with a click.
- Ask a question: the Research agent queries the hub and three Node services and answers with sources; every value is marked *waiting for the Node* or *approved by the Node*.

**Real runs, saved in [`demo/`](demo/):**

| Question | What happened |
|---|---|
| Live 3D tumour spheroids, 48 h, many compounds, SME | Light sheet, two-photon, confocal at 3 Nodes, with quotes; no SME funding open; gap *high throughput + 3D + live* reported ([research agent](demo/two-agents-1-research-agent.md)) and closed by the second agent from an open-access paper ([Infrastructure agent](demo/two-agents-2-infrastructure-agent.md)) |
| Live zebrafish embryos, 28.5 °C chamber | Light sheet and lattice light sheet at 3 Nodes; a **structure gap** found: no field for environmental control ([run](demo/zebrafish-research-agent.md)) |
| Two prompts from a published core-facility assistant (Weizman et al., J Biomol Tech 2026, CC BY 4.0), adapted | Answers and field coverage: [#10](demo/paper-prompt-10-research-agent.md) ([coverage](demo/paper-prompt-10-coverage.md)), [#25](demo/paper-prompt-25-research-agent.md) ([coverage](demo/paper-prompt-25-coverage.md)) |
| Human in the loop, live | Same question asked twice; between the two, the Swedish Node approved its values: the answer changed from *waiting* to *approved by the Node* for Sweden only |

What we found for the data model: the structure needs a field for **environmental control** (temperature, aquatic or CO₂ chamber) and for **access fees**; values belong to **each Node's offer**, with source, quote and approval status.

## Presentation

Slides: [`presentation/slides.pdf`](presentation/slides.pdf) (4 slides: one question, from “no idea” in the morning to a pathway at night).

## Data: public only

`hackathon/` holds a demo version built only from public sources: a European imaging research infrastructure’s access portal, website and funding page, and EDAM-Bioimaging (each record names its exact source). Values added during the day come from Wikipedia (CC BY-SA) and Europe PMC open-access papers, each with its quote, link and SHA-256, and stay *waiting* until the owner approves. **This is not official service information.**

## How to run the code in this repository

```bash
# install uv: https://docs.astral.sh/uv/getting-started/installation/
uv sync                          # create .venv and install dependencies
scripts/restart_demo.sh          # start the hub + 3 Node services on hypha.aicell.io (public); prints their addresses
.venv/bin/python src/viewer_service.py &   # the viewer page; prints its address
```

**Ask the Research agent**, either with Claude Code:

```bash
scripts/agent.sh research "Live zebrafish embryos for 24 h at 28.5 °C: where, and who pays? I'm an academic."
scripts/agent.sh infrastructure # the Infrastructure agent: handles the gap reports waiting on the hub
```

or with the organisers' **SciLifeLab Open LLM** (any OpenAI-compatible model with tool calls):

```bash
cp .env.example .env             # add the API key from the organizers
uv run check_keys.py             # verify the key works
uv run agent/local_navigator.py "Live zebrafish embryos for 24 h at 28.5 °C: where, and who pays?"
```

**Be the owner** (the human in the loop): open the viewer's **Owner** tab, choose the hub or a Node, paste that owner's key from `hackathon-state/owner-keys.json` (git-ignored; give each key only to its owner), and approve or reject. Or on the command line:

```bash
.venv/bin/python scripts/owner.py node-sweden waiting
.venv/bin/python scripts/owner.py node-sweden approve-all light-sheet
```

### Code

| File | What it does |
|------|--------------|
| `src/consortium.py` | The hub, the Nodes, the owner-approval loop, `find` (picks across technology, Node, funding) |
| `src/consortium_service.py` | Puts the hub and each Node on Hypha as MCP and HTTP services |
| `src/viewer_service.py`, `viewer/index.html` | The viewer page, served from Hypha |
| `agent/navigator.md` | The Research agent's instructions |
| `agent/infrastructure_agent.md` | The Infrastructure agent's instructions |
| `agent/local_navigator.py` | The Research agent on any OpenAI-compatible model |
| `scripts/agent.sh` | Runs either agent with Claude Code |
| `scripts/owner.py` | The owner approves or rejects proposals |

### API key

| Variable | What it is |
|----------|------------|
| `OPENLLM_API_KEY` | Your Open LLM API key |
| `OPENLLM_BASE_URL` | Open LLM API address. Keep the default |
| `OPENLLM_MODEL` | Optional. A model that supports tool calls. If empty, the first available model |
