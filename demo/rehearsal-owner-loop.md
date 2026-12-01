# Rehearsal, 2026-12-01: the structure notices it is out of date, the owner approves

Claude Code 2.1.332 as the Research Navigator (agent/navigator.md), connected only to the public hackathon services on hypha.aicell.io. Public data only.

## 1. The question, first time

One Node in Sweden offers lattice light-sheet microscopy: the Swedish National Microscopy Infrastructure (NMI). Its only listed funding scheme, the IMAGINE Open Call, closed on 15 Nov 2026, so I found no funding that's open now.

This demo uses public data only. It is not official service information.

## Node in Sweden that offers lattice light-sheet (LLS)

| Node | Country | Access route | Source |
|---|---|---|---|
| Swedish National Microscopy Infrastructure (NMI) | Sweden | Euro-BioImaging | NMI's own service (`node-sweden`), which confirms it lists "Lattice light-sheet (LLS)" among its 64 technologies. It cites the [EuBI access portal, snapshot 2026-10-14](https://www.eurobioimaging-access.eu/nodes/swedish-national-microscopy-infrastructure-nmi). |

- **How I found it:** the hub's catalogue lists this technique as [`tech:lattice-light-sheet-lls`](https://www.eurobioimaging-access.eu/service/lattice-light-sheet-lls). When I asked the hub which Nodes in Sweden list it, NMI was the only one.
- **Connection:** NMI is connected in this demo, so the details above come from the Node itself. No Node in Sweden that lists LLS is missing from the demo.

## Funding for your access visit

**IMAGINE Open Call (`fund:imagine`)**, listed by both NMI's service and the hub:
- **Who can apply:** academic researchers and early career scientists.
- **What it covers:** up to €10,000 for access, plus up to €500 for travel or shipping.
- **Status:** the data says "Open until 15 Nov 2026". **That deadline has passed** (today is 1 Dec 2026), so you probably can't apply to this round. Check the [call page](https://www.embl.org/about/info/imagine/blog/2026/10/imagine-open-call-imaging-across-scales/) for a next round.
- **Source:** Euro-BioImaging funding page, read 2026-10-22. Neither NMI nor the hub has approved any newer information about this scheme.

Neither the hub nor NMI lists any other scheme that pays for access at NMI.

## Training
The hub lists no training events or resources for lattice light-sheet.

## Proposal waiting for the owner
I asked the hub, which owns the funding catalogue, to mark the IMAGINE call as closed, with the passed deadline as evidence (proposal `p1`). The change isn't made yet: it is waiting for the hub to approve or reject it.

**Next step:** contact NMI about planning your visit. Check the IMAGINE call page, or ask NMI, about the next funding round.

## 2. The owner approves

```
python3 scripts/owner.py eric-hub approve p1 "Checked on the call page: round closed."
p1 approved by the owner of eric-hub
```

## 3. The same question again

In Sweden, one Node offers lattice light-sheet microscopy: the Swedish National Microscopy Infrastructure (NMI). The only funding scheme listed for access there is the IMAGINE Open Call, and it has closed. This is a demo built on public data only, not official Euro-BioImaging service information.

**Technology**
- **Lattice light-sheet (LLS)** is in the hub's catalogue under Light microscopy › Fluorescence microscopy. *Source: EuBI access portal (snapshot 2026-10-14), https://www.eurobioimaging-access.eu/service/lattice-light-sheet-lls*

**Nodes in Sweden**
- **Swedish National Microscopy Infrastructure (NMI)**, Sweden, is the only Swedish Node the hub lists for LLS. *Source: hub `who_to_ask`, from the EuBI access portal (snapshot 2026-10-14).*
- NMI's own service also lists LLS among its 64 technologies. *Source: node-sweden `offers` / `about`, https://www.eurobioimaging-access.eu/nodes/swedish-national-microscopy-infrastructure-nmi*
- **How to get access:** through Euro-BioImaging, using the access portal link above. *Source: node-sweden `about`.*
- NMI is connected in this demo, so every fact about NMI comes from its own service. No other Swedish Node lists LLS, so no Node here is "not connected".

**Funding for an access visit**
- **IMAGINE Open Call:** open to academic researchers and early career scientists. It covers up to €10,000 of access plus up to €500 for travel or shipping. *Source: Euro-BioImaging funding page, read 2026-10-22, https://www.embl.org/about/info/imagine/blog/2026/10/imagine-open-call-imaging-across-scales/*
- ⚠️ **It is now closed.** The original listing said "Open until 15 Nov 2026", and that date has passed (today is 2026-12-01). The hub, which owns the funding records, has already approved a status change to "Closed (deadline 15 Nov 2026 has passed)". It was decided on 2026-12-01 at 08:38 with the note "Checked on the call page: round closed." Because the owner had already updated the record, I didn't send another proposal.
- Neither NMI's service nor the hub lists any other funding scheme that can pay for access at NMI. There is currently no open funding for this visit in the data. Watch the IMAGINE page above for a future round, or ask NMI directly about other options.

**Training**
- The hub's training catalogue has nothing for "light sheet" or "lattice".
