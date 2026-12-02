# GuideLineKG — Full Pipeline (Steps 00–05) & Verified Step 5 Handover

Complete clinical-guideline Knowledge Graph pipeline under the `http://digistrucmed.org/` (`ds:`) namespace — combining the upstream **Steps 00–04** from [`SDM-TIB/MahsaThesis-DigiStrucMed`](https://github.com/SDM-TIB/MahsaThesis-DigiStrucMed) (`GuideLineKG/`, commit `8bd24db`, preserved untouched in the base commit) with **Step 5 (`05-page-mentions/`)**: the guideline pages, the mentions on them, the concept of each mention in UMLS, SNOMED CT, MeSH, RxNorm, LOINC and Wikidata, and the UMLS 2026AA semantic types of the UMLS concepts. Also here: the full-corpus **Level-4 JSON** export (`level4-json/`) and the full-corpus **Step 3** run with strict validation (`step3-run/`).

> **Data:**
> The generated N-Triples (`knowledge_graph_page_mentions.nt`, 518 MB, and `knowledge_graph_json.nt`), the per-document CSV files and all 3,264 Level-4 JSON files are not stored in this repository. They are delivered as one archive, built by [`package.py`](package.py):
> - Archive: `GuideLineKG_step5.zip` (`123,461,339` bytes, `4,962` files, listed in [`SHA256SUMS.txt`](SHA256SUMS.txt))
> - SHA-256: `3b627a2d2a01cfa304705300be0b6426582aead364acb18c3053110499e6042e`
> - Licensed raw source files (`MRSTY.RRF`, raw guideline PDFs, source `.nq.gz`) are in neither the repository nor the archive.

---

## Pipeline Overview (Steps 00–05)

| Step | Folder | Source / Role | What it produces |
|---|---|---|---|
| **00** | [`00-eer-and-ontology/`](00-eer-and-ontology/README.md) | Upstream reference EER + Step 5 EER & ontology links | Visual alignment between `GuidelineEER.png` and Step 5 extension |
| **01** | [`01-abbreviation-extraction/`](01-abbreviation-extraction/README.md) | Upstream (`8bd24db`, untouched) | Abbreviation glossary as RDF |
| **02** | [`02-wikidata-enrichment/`](02-wikidata-enrichment/README.md) | Upstream (`8bd24db`, untouched) | Structured Wikidata facts as RDF |
| **03** | [`03-json-knowledge-graph/`](03-json-knowledge-graph/README.md) | Upstream (`8bd24db`, untouched) | Core Level-4 extraction KG (`ds:Guideline`, `ds:Page`, `ds:TextUnit`, `ds:ExtractedEntity`, assertions & grades) |
| **04** | [`04-merge-knowledge-graphs/`](04-merge-knowledge-graphs/README.md) | Upstream (`8bd24db`, untouched) | Combined, deduplicated graph (`merge_graphs.py` + `page_mention_alignments.nt` support) |
| **05** | [`05-page-mentions/`](05-page-mentions/README.md) | **New Step 5 (this handover)** | The branch **Page → PageMention → concept (UMLS, SNOMED CT, MeSH, RxNorm, LOINC, Wikidata) → UMLS semantic type**, and the alignment of page mentions with the entities of step 3, via RML + SDM-RDFizer |
| — | [`level4-json/`](level4-json/README.md) | Exporter for Step 3 | 3,264 Level-4 JSON semantic units (2,736 `su_…` + 528 `lu_…`, with `source.document_key`) |
| — | [`step3-run/`](step3-run/README.md) | Full-corpus Step 3 run + proofs | Unmodified Step 3 (`process_one` + `merge_all`) on all 3,264 units using the 23 Nov ontology/mapping → **2,604,087 triples, 0 Jena errors** |
| — | [`cloud/`](cloud/README.md) | Build scripts for one Linux machine | VM setup and stage-by-stage build (`rdfizer 4.7.5.14`, Apache Jena 5.2.0). Step 5 itself was built on a laptop with the commands in its README. |

For the original upstream Steps 1–4 guide verbatim, see [`README_UPSTREAM_STEPS_1_TO_4.md`](README_UPSTREAM_STEPS_1_TO_4.md).

---

## Step 5 in Brief

- A page mention is linked to at most one concept per terminology, the concept the linking selected: its UMLS concept with the existing property `ds:hasAcceptedUmlsConcept`, which the base ontology declares for exactly that, and its concept of SNOMED CT, MeSH, RxNorm, LOINC or Wikidata with `ds:hasAcceptedConcept`.
- A UMLS concept is typed `ds:UMLSConcept` and carries `ds:umlsCui`, `ds:umlsCanonicalName` (all three of the base ontology) and `ds:hasSemanticType`. A Wikidata entity is typed `ds:WikidataEntity` with `ds:wikidataId` (both of the base ontology). Their IRIs are `http://digistrucmed.org/entity/{id}`, the IRIs Step 2 writes, so the graphs of Step 2 and Step 5 join there. A concept of SNOMED CT, MeSH, RxNorm or LOINC is typed `ds:SnomedConcept`, `ds:MeshConcept`, `ds:RxNormConcept` or `ds:LoincConcept` and carries `ds:conceptCode` and `rdfs:label`.
- A mention is in the graph if it has a selected concept or is the same span as an entity of Step 3: 339,211 of the 617,696 detected mentions.
- `ds:alignedEntity` and `ds:inTextUnit` connect a page mention to the entity and the text unit of Step 3. `ds:inTextUnit` can be derived from `ds:alignedEntity` and `ds:hasExtractedEntity`; it saves one hop in a query and should be left out for rule mining or link prediction.
- The extension ontology adds 6 classes, 5 object properties and 9 datatype properties and makes no statement about a term of the base ontology.
- Not in the graph: candidates, ranks, scores, single decisions and metadata evidence. They stay in the source records. [`05-page-mentions/README.md`](05-page-mentions/README.md) has the full list and the reasons.

---

## Verification Summary

Every number below comes from a report file in this repository:

| Check | Result | Report file |
|---|---|---|
| **Step 5 statements** | **2,421,690** statements (518 MB N-Triples, 205 SDM-RDFizer runs: 204 guideline documents and the concepts) | [`05-page-mentions/output/VALIDATION.json`](05-page-mentions/output/VALIDATION.json), [`run_report.json`](05-page-mentions/output/run_report.json) |
| **Output = mapping applied to the CSV rows** | **2,421,690 / 2,421,690** statements rebuilt by the check from the CSV rows and the RML mapping are exactly the statements of the output (`"problems": {}`) | [`05-page-mentions/output/VALIDATION.json`](05-page-mentions/output/VALIDATION.json) |
| **JSON literals (`rdf:JSON` or JSON strings)** | none: the same check rejects them, and it reports no problem | [`05-page-mentions/output/VALIDATION.json`](05-page-mentions/output/VALIDATION.json) |
| **Apache Jena RIOT 5.2.0 `--validate` (Step 5)** | **`0 errors, 0 warnings (exit code 0)`** on the merged file | [`05-page-mentions/output/JENA.txt`](05-page-mentions/output/JENA.txt) |
| **Page mentions and concepts** | **339,211** page mentions · **320,615** with at least one concept · 18,596 kept for their alignment only · mentions with a concept / different concepts: UMLS **201,071** / 15,700 (`ds:hasAcceptedUmlsConcept`), SNOMED CT **166,692** / 11,218, MeSH **113,585** / 3,409, Wikidata **14,267** / 2,618, LOINC **2,761** / 445, RxNorm **489** / 164 (`ds:hasAcceptedConcept`) | [`05-page-mentions/output/VALIDATION.json`](05-page-mentions/output/VALIDATION.json), [`work/runs/staging_counts.json`](05-page-mentions/work/runs/staging_counts.json) |
| **UMLS 2026AA semantic types (`MRSTY.RRF`)** | **15,700 / 15,700** UMLS concepts typed (0 untyped) · **16,963** `ds:hasSemanticType` edges · **120** types · **201,071 / 201,071** `ds:hasAcceptedUmlsConcept` edges lead to a typed concept | [`05-page-mentions/output/semantic_types_counts.json`](05-page-mentions/output/semantic_types_counts.json) |
| **Step 3 Full-Corpus Run (3,264 Units)** | **3,264 / 3,264** mapped → **2,604,087** merged triples · Apache Jena RIOT: **`0 errors, 0 warnings`** | [`step3-run/step3_repair_report.json`](step3-run/step3_repair_report.json), [`step3-run/JENA_STEP3.txt`](step3-run/JENA_STEP3.txt) |
| **Step 5 ↔ Step 3 Graph Connectivity** | **`all_links_resolve: true`** — **46,678 / 46,678** alignments resolve to `ds:TextUnit` + `ds:ExtractedEntity` in Step 3; **204 / 204** guidelines & **2,777 / 2,780** pages share identical IRIs | [`05-page-mentions/output/LINKS_TO_STEP3.json`](05-page-mentions/output/LINKS_TO_STEP3.json) |
| **Cross-Graph SPARQL Queries (Step 3 + Step 5)** | **8 / 8** queries return rows over Step 3 + Step 5 loaded together (including the exact `tu_0015` / `e_0065` example) | [`05-page-mentions/queries/results/`](05-page-mentions/queries/results/) |

---

## Addressing Both Points of 23 November 2026

### 1. *"JSON as literal doesn't make sense, and it lost information like `tu_0015`"*

In Step 5 there are **zero JSON literals**. The exact example quoted on 23 November (`occurrence 114` on page 1 of document `001e8c5a…`, referencing `tu_0015` and `e_0065`) is represented as two RDF edges pointing directly to the nodes created by Step 3:

```turtle
<http://digistrucmed.org/page-mention/001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001_m0114>
    ds:inTextUnit     <http://digistrucmed.org/text-unit/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/tu_0015> ;
    ds:alignedEntity  <http://digistrucmed.org/entity-mention/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/e_0065> .
```

Running [`05-page-mentions/queries/01_mention_to_text_unit_and_entity.rq`](05-page-mentions/queries/01_mention_to_text_unit_and_entity.rq) across Step 3 + Step 5 directly returns `tu_0015` (*"Diese schwerwiegende Erkrankung erfordert eine sofortige medizinische Behandlung."*) and `e_0065` (`ds:entity-type/PROCEDURE_OR_INTERVENTION`) — see [`01_mention_to_text_unit_and_entity.md`](05-page-mentions/queries/results/01_mention_to_text_unit_and_entity.md). [`05-page-mentions/README.md`](05-page-mentions/README.md) shows what the alignment JSON became and lists what the step leaves out.

### 2. *"These are not connected to the graph"*

Every `ds:PageMention` hangs on its `ds:Page` (`ds:hasPageMention`), every `ds:Page` hangs on its `ds:Guideline` (`ds:hasPage`) using the exact IRIs of `mapping-json.rml.ttl`, and all **46,678 / 46,678** alignments of page mentions connect directly to Step 3's `ds:TextUnit` and `ds:ExtractedEntity` nodes (`all_links_resolve: true` in [`LINKS_TO_STEP3.json`](05-page-mentions/output/LINKS_TO_STEP3.json)).

---

## EER Diagram & Ontology Extension

`ds-ontology-tables.ttl` (Step 3) models `Guideline → Page → Table → TextUnit → Entities / Assertions / GradeRecords`. The second branch of `GuidelineEER.png` (`Page → Mentions → Entities → Candidates → Semantic Types`) had classes declared in the ontology (`ds:Mention`, `ds:UMLSConcept`, `ds:hasUmlsCandidate`, `ds:hasAcceptedUmlsConcept`, `ds:linkerScore`) but no RML mapping.

Step 5 implements this branch without the candidates:
- **Reused unchanged from `ds-ontology-tables.ttl`:** `ds:Guideline`, `ds:Page`, `ds:hasPage`, `ds:pageId`, `ds:pageNumber`, `ds:Mention`, `ds:TextUnit`, `ds:ExtractedEntity`, `ds:UMLSConcept`, `ds:WikidataEntity`, `ds:charStart`, `ds:charEnd`, `ds:hasAcceptedUmlsConcept`, `ds:umlsCui`, `ds:umlsCanonicalName`, `ds:wikidataId`, `ds:documentKey`, `ds:title`, `ds:date`, `ds:doi`.
- **Added in [`05-page-mentions/ontology/ds-ontology-page-mentions.ttl`](05-page-mentions/ontology/ds-ontology-page-mentions.ttl):** 6 classes (`ds:PageMention`, `ds:SnomedConcept`, `ds:MeshConcept`, `ds:RxNormConcept`, `ds:LoincConcept`, `ds:UMLSSemanticType`), 5 object properties (`ds:hasPageMention`, `ds:hasAcceptedConcept`, `ds:inTextUnit`, `ds:alignedEntity`, `ds:hasSemanticType`) and 9 datatype properties (`ds:pageText`, `ds:conceptCode`, `ds:semanticTypeId`, and six facts about the guideline document). The extension makes no statement about a term of the base ontology.
- **Not used:** `ds:hasUmlsCandidate` and `ds:linkerScore`. Candidates and scores are not in the graph.
- **Unified Color-Coded EER Diagram (Base Steps 1–4 in yellow/green/grey vs. Step 5 additions in red):** [`00-eer-and-ontology/unified_guideline_eer_with_step5.drawio`](00-eer-and-ontology/unified_guideline_eer_with_step5.drawio) · [`.svg`](00-eer-and-ontology/unified_guideline_eer_with_step5.svg) · [`.png`](00-eer-and-ontology/unified_guideline_eer_with_step5.png)
- **Standalone Step 5 Branch EER:** [`05-page-mentions/eer/step5_page_mentions_eer.drawio`](05-page-mentions/eer/step5_page_mentions_eer.drawio) · [`.svg`](05-page-mentions/eer/step5_page_mentions_eer.svg) · [`.png`](05-page-mentions/eer/step5_page_mentions_eer.png)

![Unified GuideLineKG EER with Step 5 Extensions](00-eer-and-ontology/unified_guideline_eer_with_step5.png)

---

## Notes on Step 3 Execution (Full 3,264-Unit Corpus)

- Step 3 (`03-json-knowledge-graph/src/run_json_batch.py`) as-is maps **3,245 / 3,264** JSON files. The remaining **19** files fail in `process_one()` with `rdflib` `ParserError` because a source string contains a CR LF line break that SDM-RDFizer emits unescaped into an N-Triples literal ([`step3-run/step3_report.json`](step3-run/step3_report.json)).
- Running `step3-run/run_step3_parallel.py --join-broken-lines` escapes those 177 raw CR LF breaks after RDFizer without modifying any Step 3 source file: all **3,264 / 3,264** files map cleanly (**0 failed**, **2,604,087** merged triples, Apache Jena RIOT **0 errors / 0 warnings** — [`step3-run/JENA_STEP3.txt`](step3-run/JENA_STEP3.txt)).
- `source.document_key` was added to every Level-4 JSON file because `mapping-json.rml.ttl` (23 Nov 2026) reads it for `ds:documentKey` and guideline labels.
- **SDM-RDFizer Literal Handling:** SDM-RDFizer 4.7.5.14 escapes quotes as `\'`, drops cells equal to `None`/`nan`/`N/A`/`NULL`, interprets `\t`/`\n`/`\r`/`\b`/`\f` in LaTeX strings, and trims whitespace. Step 5 restores exact cell literals after RDFizer (`run_batch.py: correct_literals()`) — verified character-for-character on all 2,421,690 statements of Step 5.
