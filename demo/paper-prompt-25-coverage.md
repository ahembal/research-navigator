Coverage check for "What is cell painting, and where can I run it on 3D spheroids? (academic)":

| Needed field | Values held? | What the services hold |
|---|---|---|
| **Technology (cell painting)** | **none** | `find_technology("cell painting")` returns no match. The only result is live-cell CLEM, which is a false hit. Cell painting reaches HTM/HCS only through an evidence quote ("High-content morphological profiling by Cell Painting in 3D spheroids.", PMC13686983). There is no technology record and no link between the technique and HTM/HCS. |
| **What it is (definition)** | **none** | No field holds a description of the technique. HTM/HCS has only its category (Light microscopy) and EDAM term "High-content analysis". |
| **Sample type: 3D spheroid → "Thick or 3D sample"** | **waiting** | The word itself is waiting for the hub. HTM/HCS → Thick or 3D sample is waiting for the Node at SE, FR and CZ. |
| **Live / fixed** | **waiting (live only); fixed: none** | HTM/HCS has only "Live imaging" (waiting, from Wikipedia). Cell painting works on fixed cells, and `find` with "Fixed samples" returns 0 results. |
| **Speed** | **waiting** | "High throughput (many samples)" is waiting for the Node at SE, FR and CZ. |
| **Node** | **approved** (portal listing) | The NMI (Sweden), France-BioImaging and Prague CZ Nodes list HTM/HCS. 18 Nodes that aren't connected also list it, but their values can't be checked. |
| **Access route** | **approved** (portal) | Euro-BioImaging, for all 3 Nodes. |
| **Funding** | **approved / as written** | There's no single approval status for funding. IMAGINE is approved as Closed (hub, 2026-12-01). France-BioImaging (Continuous) and Czech BioImaging (Open) come from the funding page as written and have no approvals. Nothing pays for access at NMI Sweden. |
| **Eligibility (academic)** | **approved / as written** | All 3 schemes list "Academic researcher" under `open_to`. |

COVERAGE: partial. Missing: cell painting as a technology (no record or link to HTM/HCS), the technique's definition, and the "Fixed samples" value for HTM/HCS. Sample type, live imaging and speed values are all waiting, none approved.