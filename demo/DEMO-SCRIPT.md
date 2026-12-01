# Demo script: two agents, one structure, a human in the loop (about 5 minutes)

Run everything from the repository root. Open the viewer in the browser first (`src/viewer_service.py` prints its address).

Each agent run takes 2–3 minutes, so steps 1–2 are shown from the rehearsal (already on Hypha); steps 3–4 are live.

## Before you go on stage (5 min)
1. Laptop awake, on power, online. Services running: `pgrep -af consortium_service` shows one line.
2. Approve the hub's words (so "Thick or 3D sample" is official):
   `python3 scripts/owner.py eric-hub approve-all card:`
3. Start step 4 in a second terminal **just before** your slot, so its answer is ready when you get there:
   `scripts/agent.sh research "I work at a small biotech company (SME). I want to image drug response in live 3D tumour spheroids over 48 hours, across many compounds. Which technique fits, where can I get it, and who pays?" > /tmp/step4.md`
   (Start it right AFTER step 3's approval if you rehearse the full order.)

## On stage

**0 · The problem (30 s).** A pharma/biotech scientist wants to image drug response in live 3D spheroids
over 48 h, across many compounds. Where do they go, and who pays? Today: dozens of websites, weeks of email.

**1 · Research agent (60 s)** — show `demo/two-agents-1-research-agent.md`.
- It turns the brief into **picks** (sample type *Thick or 3D sample*, *Live imaging*, *High throughput*, *SME*),
  answers per card: Technology → Node → access → funding.
- Light sheet, two-photon, confocal at Sweden, France, Prague — all "waiting for the Node".
- SME funding: none open now (a gap, not a no).
- **It reports a gap to the hub**: high throughput + 3D + live: no technology. (Viewer → *Live consortium* →
  *Proposals to owners*: the gap report from the Research agent.)

**2 · Infrastructure agent (60 s)** — show `demo/two-agents-2-infrastructure-agent.md`.
- It picks up the gap, finds an open-access paper ("High-content morphological profiling by Cell Painting in
  3D spheroids", Europe PMC), and **proposes "HCS takes Thick or 3D sample" to each Node**, with the quote.
- It says what is still unproven: no source shows *live* 3D screening over 48 h. It proposes nothing it can't quote.

**3 · Human in the loop (30 s) — live.** You, as the Swedish Node:
```bash
python3 scripts/owner.py node-sweden waiting high-throughput
python3 scripts/owner.py node-sweden approve-all high-throughput
```
Viewer → *Live consortium* → "Which technology fits my sample" → *Thick or 3D sample* + live → **Find**:
HCS at Sweden turns **green (approved)**; France and Prague stay **orange (waiting)**. Each Node decides for itself.

**4 · Research agent again (60 s)** — show `/tmp/step4.md` (started before, see above).
HCS now appears at Sweden, approved by the Node, next to the others still waiting.

**5 · Close (30 s).**
"Two agents with different jobs, one shared structure, Hypha only as the channel. Agents read, answer and
propose; a human in the loop, the owner, decides every change. Every fact has a source."

## If something breaks
- Services down: `scripts/restart_demo.sh` **clears all proposals** — don't. Instead restart only the service:
  `HYPHA_VISIBILITY=public nohup <python> src/consortium_service.py > hackathon-state.log 2>&1 &` (proposals stay).
  The viewer follows the new address by itself.
- Agent too slow: show the rehearsal files; they are real runs.
- Wi-Fi down: show the two demo files and the slides; say the live services run on this laptop via Hypha.
