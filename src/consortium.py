"""A small research-infrastructure consortium over the public hackathon data.

The hub keeps the shared structure (plan, model, vocabulary, catalogue, funding, training) and knows
which Node to ask. Each Node owns its own record: what it lists on the portal and how it gives access.
Anyone may propose a change to an owner; only the owner (holding the owner key) approves or rejects it.
Pure Python, no network: consortium_service.py puts it on Hypha.
"""
import json
import re
import secrets
import time
from pathlib import Path

DEMO_NOTE = ("Hackathon demo on public data only (a European imaging infrastructure's access portal, website, funding page, "
             "EDAM-Bioimaging). Not official service information.")


def _norm(s):
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def _label(slug):
    return (slug or "").split(":", 1)[-1].replace("-", " ").strip().capitalize()


def _short(reason):
    """Short evidence for answers: the quote (trimmed) and the source link. The full text stays in the proposal."""
    q = re.search(r'Quote: "([^"]+)"', reason or "")
    u = re.search(r"(https?://[^\s)]+)", reason or "")
    text = q.group(1) if q else (reason or "")
    return {"quote": text if len(text) <= 160 else text[:157] + "...", "source": u.group(1) if u else ""}


def _definition(reason):
    m = re.search(r"Definition: (.+?)\.?$", reason or "")
    return m.group(1) if m else ""


class Data:
    def __init__(self, folder):
        folder = Path(folder)
        # One record per id: the same thing can come from several sources; keep every field, first value wins.
        merged = {}
        for r in json.loads((folder / "records.json").read_text()):
            m = merged.setdefault(r["id"], {**r, "fields": {}, "sources": []})
            for k, v in r["fields"].items():
                m["fields"].setdefault(k, v)
            if r["source"] not in m["sources"]:
                m["sources"].append(r["source"])
        self.records = list(merged.values())
        self.map = json.loads((folder / "map.json").read_text())
        self.model = json.loads((folder / "model.json").read_text())
        self.questions = json.loads((folder / "questions.json").read_text())
        self.by_id = {r["id"]: r for r in self.records}
        self.by_card = {}
        for r in self.records:
            self.by_card.setdefault(r["card"], []).append(r)

    def brief(self, r):
        return {"id": r["id"], "label": r["label"], "source": r["source"]}


class Owner:
    """Proposals to one owner. Approved changes become part of what the owner serves."""

    def __init__(self, name, state_dir):
        self.name = name
        self.key = secrets.token_urlsafe(12)
        self.file = Path(state_dir) / f"proposals-{re.sub(r'[^a-z0-9-]', '', name)}.json"
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.items = json.loads(self.file.read_text()) if self.file.exists() else []

    def _save(self):
        self.file.write_text(json.dumps(self.items, ensure_ascii=False, indent=1))

    def propose(self, record_id, field, proposed_value, reason, proposed_by):
        p = {"id": f"p{len(self.items) + 1}", "owner": self.name, "record": record_id, "field": field,
             "proposed_value": proposed_value, "reason": reason, "proposed_by": proposed_by or "an agent",
             "status": "waiting for the owner", "proposed_at": time.strftime("%Y-%m-%d %H:%M")}
        self.items.append(p)
        self._save()
        return p

    def list(self, status=""):
        return [p for p in self.items if not status or status in p["status"]]

    def decide(self, proposal_id, approve, owner_key, note=""):
        if not secrets.compare_digest(owner_key or "", self.key):
            return {"error": f"Only the owner ({self.name}) can decide. The key is not right."}
        for p in self.items:
            if p["id"] == proposal_id:
                if p["status"] != "waiting for the owner":
                    return {"error": f"{proposal_id} is already {p['status']}."}
                p["status"] = "approved" if approve else "rejected"
                p["decided_at"] = time.strftime("%Y-%m-%d %H:%M")
                p["note"] = note
                self._save()
                return p
        return {"error": f"No proposal {proposal_id}."}

    def approved_for(self, record_id):
        return [p for p in self.items if p["record"] == record_id and p["status"] == "approved"]


class Hub:
    """The consortium's shared part: structure, vocabulary, catalogue, and who to ask."""

    def __init__(self, data, served_nodes, state_dir):
        self.d = data
        self.served = served_nodes  # node record id -> service id
        self.owner = Owner("hub", state_dir)
        self.nodes = {}  # node record id -> Node, set by the service so answers can include Node-approved values

    def about(self):
        c = {k: len(v) for k, v in self.d.by_card.items()}
        return {"what": "The hub of a research-infrastructure consortium: shared structure, vocabulary, "
                        "technology catalogue, funding, training. It knows which Node to ask; the Nodes own "
                        "their own information.",
                "note": DEMO_NOTE, "records": c,
                "node_services": [{"node": n, "service": s, "label": self.d.by_id[n]["label"]}
                                  for n, s in self.served.items()],
                "how_to_answer": "Find the technology here, ask who_to_ask, then ask each Node's own service. "
                                 "Cite every fact's source. If something is missing or wrong, propose a change "
                                 "to its owner; never claim it as fact."}

    def find_technology(self, text, limit=8):
        q = _norm(text)
        words = q.split()
        hits = []
        for r in self.d.by_card.get("technology", []):
            if not r["id"].startswith("tech:"):
                continue
            f = r["fields"]
            name = _norm(r["label"] + " " + f.get("abbreviation", ""))
            cats = _norm(" ".join(f.get("in_category", []) + f.get("in_sub_category", [])))
            # Whole phrase or exact abbreviation first, then all words in the name, then single words.
            score = ((10 if q and q == _norm(f.get("abbreviation", "")) else 0) + (6 if q and q in name else 0)
                     + (4 if words and all(w in name for w in words) else 0)
                     + sum(1 for w in words if w in name.split()) + sum(0.5 for w in words if w in cats.split()))
            if score:
                hits.append((score, r))
        hits.sort(key=lambda x: (-x[0], x[1]["label"]))
        if hits:  # drop weak single-word matches when strong ones exist
            hits = [h for h in hits if h[0] >= hits[0][0] / 2]
        return [{**self.d.brief(r), "abbreviation": r["fields"].get("abbreviation", ""),
                 "category": [_label(c) for c in r["fields"].get("in_category", [])],
                 "sub_category": [_label(c) for c in r["fields"].get("in_sub_category", [])],
                 "ontology_term": r["fields"].get("ontology_term", "")} for _, r in hits[:limit]]

    def technologies_in(self, category):
        q = _norm(category)
        out = [r for r in self.d.by_card.get("technology", []) if r["id"].startswith("tech:") and any(
            q in _norm(c) for c in r["fields"].get("in_category", []) + r["fields"].get("in_sub_category", []))]
        return [self.d.brief(r) for r in sorted(out, key=lambda r: r["label"])]

    def who_to_ask(self, technology_id, country=""):
        tid = technology_id if technology_id.startswith("tech:") else f"tech:{technology_id}"
        if tid not in self.d.by_id:
            return {"error": f"No technology {technology_id}. Use find_technology first."}
        c = _norm(country)
        nodes = []
        for n in self.d.by_card.get("node", []):
            f = n["fields"]
            if tid in f.get("lists_on_the_portal", []) and (not c or any(c in _norm(x) for x in f.get("located_in", []))):
                entry = {"id": n["id"], "label": n["label"], "country": [_label(x) for x in f.get("located_in", [])],
                         "ask_service": self.served.get(n["id"], "not connected in this demo")}
                if n["id"] in self.nodes:
                    entry["approved_by_node"] = self.nodes[n["id"]].properties(tid)
                nodes.append(entry)
        src = self.d.by_card.get("node", [{}])[0].get("source", {})
        return {"technology": self.d.by_id[tid]["label"], "nodes": nodes, "source_of_node_lists": src.get("name", ""),
                "note": DEMO_NOTE}

    def nodes_in(self, country):
        c = _norm(country)
        return [{**self.d.brief(n), "ask_service": self.served.get(n["id"], "not connected in this demo")}
                for n in self.d.by_card.get("node", [])
                if any(c in _norm(x) for x in n["fields"].get("located_in", []))]

    def funding(self, open_to="", node_id=""):
        o = _norm(open_to)
        out = []
        for r in self.d.by_card.get("funding-scheme", []):
            f = r["fields"]
            if o and not any(o in _norm(x) for x in f.get("open_to", [])):
                continue
            if node_id and node_id not in f.get("can_pay_for_access_at", []):
                continue
            out.append(self.funding_entry(r))
        return out

    def funding_entry(self, r):
        """One funding scheme as served, with the status as its page wrote it and any owner-approved change."""
        f = r["fields"]
        return {**self.d.brief(r), "open_to": [_label(x) for x in f.get("open_to", [])],
                "who_can_apply": f.get("who_as_written", ""), "covers": f.get("covers", ""),
                "status_as_written": f.get("status_as_written", ""), "page": f.get("page", ""),
                "approved_changes": self.owner.approved_for(r["id"])}

    def training(self, text="", limit=10):
        q = _norm(text)
        out = [r for r in self.d.by_card.get("training-resource", []) if not q or q in _norm(r["label"])
               or any(q in _norm(self.d.by_id.get(t, {}).get("label", "")) for t in r["fields"].get("covers_technology", []))]
        out.sort(key=lambda r: r["fields"].get("start_date", ""), reverse=True)
        return [{**self.d.brief(r), "start": r["fields"].get("start_date", ""), "url": r["fields"].get("url", "")}
                for r in out[:limit]]

    def repositories(self):
        return [{**self.d.brief(r), "page": r["fields"].get("page", "")}
                for r in self.d.by_card.get("image-data-repository", [])]

    def structure(self):
        m = self.d.map
        return {"cards": [{"id": c["id"], "label": c["label"], "description": c.get("description", ""),
                           "terms": len(c.get("terms", []))} for c in m["cards"]],
                "routes": [{"from": r["source"], "label": r["label"], "to": r["target"]} for r in m["routes"]],
                "groups": [{"label": g["label"], "cards": g.get("cards", [])} for g in m.get("groups", [])]}

    def vocabulary(self, card):
        for c in self.d.map["cards"]:
            if c["id"] == card or _norm(c["label"]) == _norm(card):
                rid = f"card:{c['id']}"
                approved = [{"label": p["proposed_value"], "definition": _definition(p["reason"]),
                             "evidence": p["reason"], "approved_by": "hub owner",
                             "approved_at": p.get("decided_at", "")} for p in self.owner.approved_for(rid)]
                waiting = [p["proposed_value"] for p in self.owner.items
                           if p["record"] == rid and p["status"] == "waiting for the owner"]
                waiting_defs = [{"label": p["proposed_value"], "definition": _definition(p["reason"])}
                                for p in self.owner.items if p["record"] == rid and p["status"] == "waiting for the owner"]
                return {"card": c["label"], "record_id_for_proposals": rid, "waiting_terms_with_definitions": waiting_defs,
                        "terms": [{k: t[k] for k in ("label", "definition", "source") if k in t}
                                  for t in c.get("terms", [])] + approved,
                        "proposed_terms_waiting_for_owner": waiting}
        return {"error": f"No card {card}. See structure()."}

    def questions(self):
        return self.d.questions

    # ---- find(picks): Data Atlas-style picks across Technology -> Node -> Access -> Funding -> Eligibility ----
    VALUE_CARDS = {"sample_type": ("sample-type", "takes_sample_type"),
                   "live_compatibility": ("live-compatibility", "has_live_compatibility"),
                   "speed_class": ("speed-class", "has_speed")}

    def _terms(self, card):
        v = self.vocabulary(card)
        return ([(t["label"], "approved by the hub") for t in v["terms"]] +
                [(t["label"], "waiting for the hub") for t in v["waiting_terms_with_definitions"]])

    def _status_now(self, f, changes):
        last = [c for c in changes if c["field"] == "status_as_written"]
        if last:
            return {"status": last[-1]["proposed_value"], "by": f"approved by the hub owner {last[-1].get('decided_at', '')}"}
        m = re.search(r"(\d{1,2})\s+([A-Za-z]{3})[a-z]*\.?\s+(\d{4})", f.get("status_as_written", "") or "")
        if m:
            import datetime
            try:
                d = datetime.datetime.strptime(f"{m.group(1)} {m.group(2).title()} {m.group(3)}", "%d %b %Y").date()
                if d < datetime.date.today():
                    return {"status": f.get("status_as_written"), "by": f"the page; deadline {d.isoformat()} has passed"}
            except ValueError:
                pass
        return {"status": f.get("status_as_written", "") or "not stated", "by": "the page"}

    def find(self, sample_type="", live_compatibility="", speed_class="", country="", technology="", node="",
             applicant_type=""):
        picks = {k: v for k, v in dict(sample_type=sample_type, live_compatibility=live_compatibility,
                                       speed_class=speed_class, country=country, technology=technology, node=node,
                                       applicant_type=applicant_type).items() if v}
        shown = {}
        # value picks must be the structure's words
        for k, (card, _) in self.VALUE_CARDS.items():
            if k in picks:
                terms = dict(self._terms(card))
                if picks[k] not in terms:
                    return {"error": f"'{picks[k]}' is not a {card} word. Pick exactly one of these, or say none fits.",
                            "words": list(terms)}
                shown[k] = f"{picks[k]} ({terms[picks[k]]})"
        tech_id = ""
        if technology:
            tech_id = technology if technology in self.d.by_id else (self.find_technology(technology) or [{}])[0].get("id", "")
            if not tech_id:
                return {"error": f"No technology '{technology}'. Use find_technology or leave it out."}
            shown["technology"] = self.d.by_id[tech_id]["label"]
        applicants = sorted({_label(x) for r in self.d.by_card.get("funding-scheme", []) for x in r["fields"].get("open_to", [])})
        if applicant_type:
            match = [a for a in applicants if _norm(applicant_type) in _norm(a)]
            if not match:
                return {"error": f"'{applicant_type}' is not an applicant type here. Pick one of these.", "words": applicants}
            shown["applicant_type"] = ", ".join(match)
        if country: shown["country"] = country
        if node: shown["node"] = node
        prop_picks = {k: v for k, v in picks.items() if k in self.VALUE_CARDS}

        # lines of data: Node offers Technology (+ the Node's values for it)
        rows, unchecked = [], set()
        for n in self.d.by_card.get("node", []):
            f = n["fields"]
            if country and not any(_norm(country) in _norm(x) for x in f.get("located_in", [])):
                continue
            svc = self.served.get(n["id"], "")
            if node and node not in (n["id"], svc) and _norm(node) not in _norm(n["label"]):
                continue
            for tid in f.get("lists_on_the_portal", []):
                if tech_id and tid != tech_id:
                    continue
                if not tid.startswith("tech:"):
                    continue
                why, ok = [], True
                if prop_picks:
                    if n["id"] not in self.nodes:
                        unchecked.add(n["label"]); continue
                    pr = self.nodes[n["id"]].properties(tid, evidence=True)
                    for k, v in prop_picks.items():
                        field = self.VALUE_CARDS[k][1]
                        hit = ([("approved by the Node", x["evidence"]) for x in pr["approved"].get(field, []) if x["value"] == v] +
                               [("waiting for the Node", w["evidence"]) for w in pr["waiting_for_owner"]
                                if w["field"] == field and w["value"] == v])
                        if not hit:
                            ok = False; break
                        why.append({"pick": v, "status": hit[0][0], **hit[0][1]})
                if ok:
                    rows.append((n, tid, why))

        # answer per card
        techs, nodes = {}, {}
        for n, tid, why in rows:
            t = techs.setdefault(tid, {"technology": self.d.by_id[tid]["label"], "id": tid, "nodes": [], "why": why})
            t["nodes"].append(n["label"])
            nodes.setdefault(n["id"], {"node": n["label"], "country": [_label(x) for x in n["fields"].get("located_in", [])],
                                       "connected": n["id"] in self.served, "service": self.served.get(n["id"], "not connected in this demo"),
                                       "access_via": [_label(x) for x in n["fields"].get("gives_access_via", [])],
                                       "matching_technologies": 0})["matching_technologies"] += 1
        node_ids = set(nodes)
        funding = []
        for r in self.d.by_card.get("funding-scheme", []):
            f = r["fields"]
            at = f.get("can_pay_for_access_at", [])
            if at and not (node_ids & set(at)):
                continue
            if applicant_type and not any(_norm(applicant_type) in _norm(_label(x)) for x in f.get("open_to", [])):
                continue
            changes = self.owner.approved_for(r["id"])
            funding.append({"scheme": r["label"], "id": r["id"],
                            "pays_at": [self.d.by_id[x]["label"] for x in at if x in node_ids] or ["not tied to a Node"],
                            "open_to": [_label(x) for x in f.get("open_to", [])], "who_can_apply": f.get("who_as_written", ""),
                            "covers": f.get("covers", ""), "status_now": self._status_now(f, changes),
                            "page": f.get("page", ""), "source": r["source"].get("name", "")})
        # Schemes tied to the matching Nodes form the card; schemes not tied to any Node are listed by name only.
        other = [f"{x['scheme']} ({x['status_now']['status']})" for x in funding if x["pays_at"] == ["not tied to a Node"]]
        funding = [x for x in funding if x["pays_at"] != ["not tied to a Node"]] if node_ids else []
        funding.sort(key=lambda x: x["scheme"])

        # narrow down: values of picks not used yet, counted over the lines
        narrow = {}
        if not country:
            c = {}
            for n, _, _ in rows:
                for x in n["fields"].get("located_in", []):
                    c[_label(x)] = c.get(_label(x), 0) + 1
            narrow["country"] = dict(sorted(c.items(), key=lambda kv: -kv[1])[:12])
        for k, (card, field) in self.VALUE_CARDS.items():
            if k in picks:
                continue
            c = {}
            for n, tid, _ in rows:
                if n["id"] in self.nodes:
                    pr = self.nodes[n["id"]].properties(tid)
                    vals = [x["value"] for x in pr["approved"].get(field, [])] + \
                           [w["value"] for w in pr["waiting_for_owner"] if w["field"] == field]
                    for v in set(vals):
                        c[v] = c.get(v, 0) + 1
            if c:
                narrow[k] = c
        if not applicant_type:
            c = {}
            for fs in funding:
                for a in fs["open_to"]:
                    c[a] = c.get(a, 0) + 1
            narrow["applicant_type"] = c

        gaps = []
        if not techs:
            gaps.append("No technology for your picks in this version yet (a gap, not a no).")
        if node_ids and not funding:
            gaps.append("No funding scheme for your picks pays for access at these Nodes in this version yet "
                        "(a gap, not a no).")
        if prop_picks and unchecked:
            gaps.append(f"{len(unchecked)} Nodes that are not connected list some of these technologies, but their "
                        "sample type and live-imaging values can't be checked in this demo.")
        ask = []
        if not applicant_type and len(narrow.get("applicant_type", {})) > 1:
            ask.append("Who is applying (academic, early career, SME or start-up, industry...)? It decides the funding.")
        if not country and len(narrow.get("country", {})) > 1:
            ask.append("Any preferred country? It narrows the Nodes.")
        tl = sorted(techs.values(), key=lambda x: (-sum(w["status"].startswith("approved") for w in x["why"]), -len(x["nodes"]), x["technology"]))
        nl = sorted(nodes.values(), key=lambda x: (not x["connected"], -x["matching_technologies"], x["node"]))
        return {"your_picks": shown,
                "answer": f"{len(techs)} Technology · {len(nodes)} Node · {len(funding)} Funding scheme",
                "technology": tl[:10], "node": nl[:15], "funding": funding[:10],
                "other_funding_not_tied_to_a_node": other[:10] if node_ids else [],
                "narrow_down": narrow, "gaps": gaps, "ask_next": ask,
                "how_to_read": "Each card is narrowed by your picks. 'approved' values are facts; 'waiting' ones come from "
                               "a quoted public source and are not confirmed. A gap is missing data, not a no.",
                "note": DEMO_NOTE}

    def sample_types(self):
        """The pick-list: sample-type words with their definitions, approved by the hub or still waiting."""
        v = self.vocabulary("sample-type")
        return ([{"term": t["label"], "definition": t.get("definition", ""), "status": "approved by the hub"}
                 for t in v["terms"]] +
                [{"term": t["label"], "definition": t["definition"], "status": "waiting for the hub"}
                 for t in v["waiting_terms_with_definitions"]])

    def find_by_sample(self, sample_type, live=False):
        """Techniques the connected Nodes link to one approved sample-type word (and live imaging, if asked).
        Searches the structure's values, not technique names. Free words are refused."""
        terms = self.sample_types()
        if sample_type not in [t["term"] for t in terms]:
            return {"error": f"'{sample_type}' is not a sample-type word. Choose exactly one of the terms below. "
                             "If none fits, say so and propose a new term to the hub (record_id 'card:sample-type').",
                    "terms": terms}
        results = {}
        for nid, node in self.nodes.items():
            for tid in node.r["fields"].get("lists_on_the_portal", []):
                pr = node.properties(tid, evidence=True)
                def vals(field):
                    return ([{"value": v["value"], "status": "approved by the Node", "evidence": v["evidence"]}
                             for v in pr["approved"].get(field, [])] +
                            [{"value": w["value"], "status": "waiting for the Node", "evidence": w["evidence"]}
                             for w in pr["waiting_for_owner"] if w["field"] == field])
                st = next((v for v in vals("takes_sample_type") if v["value"] == sample_type), None)
                lv = next((v for v in vals("has_live_compatibility") if v["value"] == "Live imaging"), None)
                if not st or (live and not lv):
                    continue
                tech = self.d.by_id.get(tid, {"label": tid})
                r = results.setdefault(tid, {"technology": tech["label"], "id": tid, "evidence": {}, "nodes": []})
                r["evidence"].setdefault("sample_type", st["evidence"])
                if lv:
                    r["evidence"].setdefault("live_imaging", lv["evidence"])
                r["nodes"].append({"node": node.r["label"], "service": self.served.get(nid, ""),
                                   "sample_type": st["status"], "live_imaging": lv["status"] if lv else "no value",
                                   "speed": [v["value"] + " (" + v["status"] + ")" for v in vals("has_speed")]})
        out = sorted(results.values(), key=lambda r: (-sum(n["sample_type"].startswith("approved") for n in r["nodes"]),
                                                     -len(r["nodes"]), r["technology"]))
        return {"searched_for": {"sample_type": sample_type, "live_imaging_required": live,
                                 "definition": next(t["definition"] for t in terms if t["term"] == sample_type),
                                 "word_status": next(t["status"] for t in terms if t["term"] == sample_type)},
                "results": out,
                "how_to_read": "Only 'approved by the Node' values are facts. 'waiting for the Node' values come from a "
                               "quoted public source but are not confirmed. If word_status is 'waiting for the hub', the "
                               "word itself is not official yet. Only connected Nodes are searched.",
                "note": DEMO_NOTE}


class Node:
    """One Node's own service. It answers only for itself and decides on changes to itself."""

    def __init__(self, data, node_id, state_dir, hub=None):
        self.d = data
        self.hub = hub  # funding schemes are the hub's records; their approved changes come from the hub
        self.r = data.by_id[node_id]
        self.owner = Owner(node_id.split(":", 1)[-1], state_dir)

    def about(self):
        f = self.r["fields"]
        return {**self.d.brief(self.r), "country": [_label(x) for x in f.get("located_in", [])],
                "gives_access_via": [_label(x) for x in f.get("gives_access_via", [])],
                "technologies_listed": len(f.get("lists_on_the_portal", [])),
                "approved_changes": self.owner.approved_for(self.r["id"]), "note": DEMO_NOTE}

    def offers(self, text=""):
        q = _norm(text)
        out = []
        for t in self.r["fields"].get("lists_on_the_portal", []):
            tr = self.d.by_id.get(t)
            if tr and (not q or q in _norm(tr["label"] + " " + tr["fields"].get("abbreviation", ""))):
                item = {"id": t, "label": tr["label"]}
                props = self.properties(t)
                if props["approved"] or props["waiting_for_owner"]:
                    item["properties"] = props
                out.append(item)
        return {"node": self.r["label"], "offers": out, "source": self.r["source"],
                "approved_changes": self.owner.approved_for(self.r["id"])}

    def properties(self, technology_id, evidence=False):
        """What this Node says about one technology it offers (sample types, live imaging, speed...).
        Only owner-approved values count as fact; waiting ones are listed separately. Evidence is short and
        only included on request; the full text stays in the proposal."""
        ev = (lambda p: {"evidence": _short(p["reason"])}) if evidence else (lambda p: {})
        approved = {}
        for p in self.owner.approved_for(technology_id):
            approved.setdefault(p["field"], []).append({"value": p["proposed_value"],
                                                        "approved_at": p.get("decided_at", ""), **ev(p)})
        waiting = [{"field": p["field"], "value": p["proposed_value"], "proposal": p["id"], **ev(p)}
                   for p in self.owner.items
                   if p["record"] == technology_id and p["status"] == "waiting for the owner"]
        return {"approved": approved, "waiting_for_owner": waiting}

    def funding_for_access(self):
        return [self.hub.funding_entry(r) if self.hub else {**self.d.brief(r), "covers": r["fields"].get("covers", "")}
                for r in self.d.by_card.get("funding-scheme", [])
                if self.r["id"] in r["fields"].get("can_pay_for_access_at", [])]
