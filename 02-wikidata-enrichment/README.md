# Wikidata enrichment pipeline

This folder enriches clinical entities extracted from guideline documents with
structured facts from Wikidata and converts those facts into an RDF knowledge
graph.

The central design decision is:

> Wikidata QIDs are kept for provenance, but readable labels are used to build
> the local graph nodes and relationships.

For example, Wikidata item `Q241549` has the English label
`antiarrhythmic agent`. The local node is therefore:

```text
http://digistrucmed.org/entity/antiarrhythmic%20agent
```

and not a QID-based local node such as:

```text
http://digistrucmed.org/entity/Q241549
```

This makes the Wikidata graph connect naturally to the guideline graph, which
also identifies concepts using normalized surface text. The QID remains in the
data so the source can still be checked.

## Pipeline at a glance

```mermaid
flowchart LR
    A[Guideline extraction JSON] --> B[1. Prepare search candidates]
    Z[Abbreviation dictionary] --> B
    B -->|wikidata_search_input.json| C[2. Find Wikidata items]
    C -->|wikidata_matches.json| D[3. Fetch facts and linked labels]
    D -->|wikidata_entities.json| E[4. Map JSON to RDF]
    E -->|knowledge_graph_wikidata_entities.nt| F[Merge with local KG]

    C -. exact label or alias search .-> W[Wikidata Query Service]
    D -. property queries .-> W
```

The stages are deliberately separate. Each intermediate JSON file can be
opened, explained, reviewed, corrected, or reused before the next stage runs.

## What “searching Wikidata” means

Wikidata contains items. An item has:

- a stable identifier, or QID, such as `Q12136`;
- labels in one or more languages, such as `disease`;
- aliases, which are alternative names;
- a description; and
- statements expressed with properties such as `P31` (`instance of`).

There are three common ways to find or retrieve these items:

1. **Wikidata website** — useful for manual inspection and validation.
2. **MediaWiki/Wikibase Action API** — useful for text search, especially
   `wbsearchentities`, and for retrieving a small number of items.
3. **Wikidata Query Service (WDQS)** — accepts SPARQL and is useful for
   structured queries over labels, aliases, and properties.

This pipeline primarily uses **WDQS with SPARQL** because many candidate texts
can be checked in one request. The older one-pass script
`enrich_wikidata.py` also demonstrates the Action API as a fuzzy-search
fallback.

Official references:

- [Wikidata data access](https://www.wikidata.org/wiki/Help:Data_access)
- [Wikibase Action API](https://www.mediawiki.org/wiki/Wikibase/API)
- [Wikidata Query Service](https://query.wikidata.org/)

### Example: search with the Action API

The following request searches English labels and aliases for `heart failure`:

```text
GET https://www.wikidata.org/w/api.php
    ?action=wbsearchentities
    &search=heart%20failure
    &language=en
    &type=item
    &limit=10
    &format=json
```

Equivalent Python:

```python
import requests

response = requests.get(
    "https://www.wikidata.org/w/api.php",
    params={
        "action": "wbsearchentities",
        "search": "heart failure",
        "language": "en",
        "type": "item",
        "limit": 10,
        "format": "json",
    },
    headers={"User-Agent": "MyResearchProject/1.0 contact@example.org"},
    timeout=30,
)
response.raise_for_status()
results = response.json()["search"]
```

This is easy to use but returns ranked lexical search results. A high-ranked
result is not automatically the medically correct concept; its description and
types still need to be checked.

### Example: exact label/alias search with SPARQL

The active pipeline sends a query with this structure to
`https://query.wikidata.org/sparql`:

```sparql
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX schema: <http://schema.org/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>

SELECT ?text ?item ?itemLabel ?itemDescription ?instanceOf WHERE {
  VALUES ?text { "heart failure"@en "cardiac failure"@en }
  { ?item rdfs:label ?text }
  UNION
  { ?item skos:altLabel ?text }

  OPTIONAL {
    ?item rdfs:label ?itemLabel .
    FILTER(LANG(?itemLabel) = "en")
  }
  OPTIONAL {
    ?item schema:description ?itemDescription .
    FILTER(LANG(?itemDescription) = "en")
  }
  OPTIONAL { ?item wdt:P31 ?instanceOf }
}
```

The real query also retrieves `P921` (`main subject`) and checks about 50
candidate texts per request. It uses exact English labels and aliases, not a
regular-expression scan over all of Wikidata.

## Inputs

The default project inputs are:

| Input | Purpose |
|---|---|
| `../03-json-knowledge-graph/data/level4-dataset/` | Extracted guideline entities |
| `../01-abbreviation-extraction/output/merged_abbreviations.json` | Expands abbreviations before searching |

An extraction file must contain this basic shape:

```json
{
  "text_units": [
    {
      "entities": [
        {
          "surface_form": "patients with HF",
          "entity_type": "CONDITION_OR_FINDING"
        }
      ]
    }
  ]
}
```

The abbreviation file is a JSON object whose values contain at least
`abbreviation` and `expansion`:

```json
{
  "HF": {
    "abbreviation": "HF",
    "expansion": "heart failure",
    "plural_forms_seen": []
  }
}
```

## Installation

From `GuideLineKG/02-wikidata-enrichment/`:

```powershell
py -3.12 -m pip install -r ..\kg_build\requirements.txt
```

The important dependencies are `requests`, `rdflib`, and `rdfizer`. Internet
access is required for stages 2 and 3 because they query live Wikidata
services.

## Run the complete pipeline

The dedicated runner executes all four stages and stops immediately if one
fails:

```powershell
py -3.12 run_pipeline.py
```

Use the full project dataset:

```powershell
py -3.12 run_pipeline.py `
  --dataset-dir ..\03-json-knowledge-graph\data\level4-dataset-full
```

Inspect the planned commands without running them:

```powershell
py -3.12 run_pipeline.py --dry-run
```

Resume after a failed expansion stage:

```powershell
py -3.12 run_pipeline.py --from-stage expand
```

Available resume points are `prepare`, `search`, `expand`, and `rdf`. Search
and expansion also save batch checkpoints automatically. Use `--no-resume`
only when intentionally starting those network operations again.

## Stage 1 — prepare search candidates

Run directly:

```powershell
py -3.12 src\prepare_wikidata_search.py `
  ..\03-json-knowledge-graph\data\level4-dataset `
  --abbreviations ..\01-abbreviation-extraction\output\merged_abbreviations.json
```

Output: `wikidata_search/wikidata_search_input.json`

For each distinct extracted `surface_form`, this stage:

1. collects all observed entity types;
2. skips values that are only measurements (`VALUE`, `DOSE`, `STRENGTH`);
3. skips extraction errors longer than 150 characters;
4. expands known abbreviations;
5. splits compound phrases on `with`, `and`, and `or`;
6. adds a lowercase fallback; and
7. stores candidates in priority order.

Example:

```json
{
  "surface_form": "patients with HF",
  "entity_types": ["CONDITION_OR_FINDING"],
  "search_candidates": [
    {
      "text": "patients with heart failure",
      "derivation": "abbreviation_expanded"
    },
    {
      "text": "patients with HF",
      "derivation": "surface_form"
    },
    {
      "text": "heart failure",
      "derivation": "connector_split_abbreviation_expanded",
      "connector": "with",
      "split_index": 1
    }
  ]
}
```

Why this stage is needed: a guideline mention may be a long contextual phrase,
while Wikidata normally represents the atomic concept. Wikidata may contain
`heart failure`, but not an item labelled `patients with HF`.

## Stage 2 — find the best Wikidata item

Run directly:

```powershell
py -3.12 src\search_wikidata_candidates.py `
  wikidata_search\wikidata_search_input.json
```

Output: `wikidata_search/wikidata_matches.json`

The script sends batches of candidate strings to WDQS. It compares each string
with English `rdfs:label` and `skos:altLabel` values. For each extraction row,
it tries candidates in the order prepared during stage 1.

When one text matches multiple QIDs, the selection logic:

1. removes Wikimedia disambiguation, list, category, and scientific-article
   results;
2. prefers an item whose `P31`, `P921`, or description agrees with the
   extracted entity type;
3. prefers a result with a description; and
4. uses the numeric QID only as a deterministic final tie-breaker.

An uncertain choice is not hidden. It is stored as
`"match_ambiguous": true` so it can be reviewed.

Example output:

```json
{
  "surface_form": "patients with HF",
  "entity_types": ["CONDITION_OR_FINDING"],
  "matched_text": "heart failure",
  "matched_derivation": "connector_split_abbreviation_expanded",
  "wikidata_id": "Q181754",
  "wikidata_label": "heart failure",
  "instance_of": ["Q12136: disease"],
  "main_subject": [],
  "match_ambiguous": false
}
```

No match is also a valid result. In that case, `wikidata_id` and
`wikidata_label` are `null`; the pipeline does not invent a concept.

## Stage 3 — extract facts and resolve IDs to labels

Run directly:

```powershell
py -3.12 src\expand_wikidata_entities.py `
  wikidata_search\wikidata_matches.json
```

Output: `wikidata_search/wikidata_entities.json`

For every matched QID, the script queries the following properties:

| JSON field | Wikidata property | Meaning |
|---|---|---|
| `instance_of` | `P31` | instance of |
| `subclass_of` | `P279` | subclass of |
| `main_subject` | `P921` | main subject |
| `health_specialty` | `P1995` | health specialty |
| `symptoms` | `P780` | symptoms/signs |
| `drug_or_therapy` | `P2176` | drug or therapy used for treatment |
| `umls_cuis` | `P2892` | UMLS concept identifier |
| `drugbank_ids` | `P715` | DrugBank identifier |
| `also_known_as` | `skos:altLabel` | English or German aliases |

The expansion is bounded:

- **hop 0:** the item matched in stage 2, with full selected properties;
- **hop 1:** items referenced by hop-0 properties, also with properties;
- **hop 2:** labels, aliases, and descriptions only; no further traversal.

For entities typed `MEDICATION`, a reverse lookup can also find individual
members of a drug class. This is useful because a class such as `beta blocker`
may not have a DrugBank ID, while its member drugs do.

### How QIDs become labels

Suppose Wikidata returns:

```text
Q241549 --P279--> Q12140
```

The expansion stage retrieves both English labels and produces a local record
like:

```json
{
  "label": "antiarrhythmic agent",
  "wikidata_ids": ["Q241549"],
  "subclass_of": ["medication"]
}
```

The relationship target is `medication`, not `Q12140`. During RDF mapping it
becomes:

```turtle
<http://digistrucmed.org/entity/antiarrhythmic%20agent>
    <http://digistrucmed.org/ontology/subclass_of>
    <http://digistrucmed.org/entity/medication> .
```

This is what “using labels instead of IDs” means in this project. The QID is
still recorded as provenance; it is simply not the primary identity of the
local concept node.

### Connecting a Wikidata label to the original text

The original mention may differ from the selected label. The pipeline records
this explicitly:

```turtle
<http://digistrucmed.org/entity/heart%20failure>
    <http://digistrucmed.org/ontology/matchedSurfaceForm>
    <http://digistrucmed.org/entity/patients%20with%20hf> .
```

Aliases and matched surface forms are case-folded and whitespace-normalized so
they use the same convention as the guideline knowledge graph.

## Stage 4 — convert enriched JSON to RDF

Run directly:

```powershell
$env:PYTHONUTF8 = "1"
py -3.12 -m rdfizer -c config\rdfizer-wikidata-entities.ini
```

Inputs:

- `wikidata_search/wikidata_entities.json`
- `mappings/mapping-wikidata-entities.rml.ttl`
- `config/rdfizer-wikidata-entities.ini`

Output:

```text
wikidata_search/knowledge_graph_wikidata_entities.nt
```

The RML mapping creates:

- one `ds:WikidataEntity` and `ds:SurfaceForm` node per canonical label;
- human-readable labels and descriptions;
- links to aliases and matched source forms;
- links to label-based related entities; and
- QID, UMLS, and DrugBank provenance links.

This output is not automatically merged with the main guideline graph. Use
the project’s `../04-merge-knowledge-graphs/` step, or load both N-Triples
files into the same RDF store.

## Why labels are used for local node identity

Benefits:

- graph IRIs are understandable to a human reader;
- relations are readable without a separate QID lookup;
- identical normalized text from the extraction graph and Wikidata graph
  becomes the same RDF node after merging; and
- the result is a self-contained local graph rather than only a collection of
  pointers to an external service.

Trade-off:

- Wikidata labels are not globally unique. Two different QIDs can share the
  same English label.

The current implementation intentionally merges such items into one local
label node and preserves all corresponding QIDs in `wikidata_ids`. Review any
record with multiple QIDs before using it for high-stakes reasoning. A project
that requires strict identity should instead use QID-based subject IRIs and
attach labels only with `rdfs:label`.

## Reusing the approach in another project

1. **Adapt the input reader.** Change `collect_entities()` in
   `src/prepare_wikidata_search.py` to read the other project’s entity text and
   types. Keep the output contract: `surface_form`, `entity_types`, and ordered
   `search_candidates`.
2. **Provide a domain dictionary.** Replace the abbreviation file or make the
   expansion optional if the new domain does not use abbreviations.
3. **Define candidate rewrites.** Connector splitting works for clinical
   phrases, but another domain may need different rules.
4. **Define type validation.** Update `TYPE_KEYWORDS` in
   `src/search_wikidata_candidates.py` so ambiguity resolution uses the new
   project’s entity types.
5. **Choose properties.** Update `ITEM_PROPERTIES` and `STRING_PROPERTIES` in
   `src/expand_wikidata_entities.py` with relevant Wikidata property IDs.
6. **Choose an identity policy.** Decide between readable label-based IRIs and
   collision-safe QID-based IRIs before mapping data.
7. **Update the namespace and ontology.** Change `ENTITY_PREFIX` and the RML
   mapping from `http://digistrucmed.org/...` to the new project’s namespace.
8. **Run on a small sample first.** Inspect every ambiguous and obviously wrong
   match before processing the full dataset.
9. **Record provenance.** Keep QIDs even when labels are used locally, so every
   enrichment can be traced to its source.

The reusable contract between stages is:

```text
domain extraction
  -> ordered candidate texts
  -> selected QID + match evidence
  -> properties with QID targets
  -> targets resolved to labels
  -> RML/RDF mapping
```

## Quality checks

Run unit tests:

```powershell
py -3.12 -m pytest tests -q
```

Inspect match statistics:

```powershell
@'
import json
from pathlib import Path

rows = json.loads(Path("wikidata_search/wikidata_matches.json").read_text(encoding="utf-8"))
matched = [row for row in rows if row["wikidata_id"]]
ambiguous = [row for row in matched if row["match_ambiguous"]]
print(f"rows: {len(rows)}")
print(f"matched: {len(matched)} ({len(matched) / len(rows):.1%})")
print(f"ambiguous: {len(ambiguous)}")
'@ | py -3.12 -
```

Recommended manual review:

- all `match_ambiguous: true` rows;
- abbreviations that matched an unrelated organization or product;
- labels shared by multiple QIDs;
- concepts found only after connector splitting;
- records with an unexpected `instance_of`; and
- unmatched high-priority domain concepts.

## Reliability and responsible API use

- The scripts send a descriptive `User-Agent` through
  `enrich_wikidata.create_session()`.
- Requests are paced and transient `429`/`5xx`/connection failures are retried
  with backoff.
- Search and expansion checkpoint after successful batches and resume on the
  next run.
- Batched SPARQL is sent with POST, avoiding overly long query-string headers.
- The pipeline stops after an unrecoverable error instead of running later
  stages against stale data.
- For very large datasets, use a Wikidata dump or another suitable bulk access
  method rather than sending an excessive number of public WDQS requests.

## Files in this folder

| Path | Role |
|---|---|
| `run_pipeline.py` | Safe one-command runner for this sub-pipeline |
| `src/prepare_wikidata_search.py` | Generates ordered search candidates |
| `src/search_wikidata_candidates.py` | Finds and disambiguates Wikidata items |
| `src/expand_wikidata_entities.py` | Retrieves facts and resolves QIDs to labels |
| `mappings/mapping-wikidata-entities.rml.ttl` | Maps enriched JSON to RDF |
| `config/rdfizer-wikidata-entities.ini` | Configures RDFizer |
| `wikidata_search/` | Intermediate JSON, checkpoints, and final `.nt` graph |
| `enrich_wikidata.py` | Older one-pass alternative retained for compatibility |

## Legacy one-pass alternative

`enrich_wikidata.py` can search and write Wikidata information directly into a
copy of the core graph:

```powershell
py -3.12 enrich_wikidata.py
```

It is useful as a reference for the Action API fallback, but the staged
pipeline is preferred for research because its decisions and intermediate
outputs are easier to inspect and reproduce.
