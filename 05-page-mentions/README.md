# Step 5 — Pages, page mentions and their concepts — `05-page-mentions/`

Builds the "Page → mentions" part of the EER diagram as RDF under `http://digistrucmed.org/`, with an RML mapping and
SDM-RDFizer, in the same way as steps 1 to 3. `ds-ontology-tables.ttl` declares the terms for this part (`ds:Mention`,
`ds:UMLSConcept`, `ds:hasAcceptedUmlsConcept`, `ds:umlsCui`, `ds:umlsCanonicalName`, `ds:WikidataEntity`) and leaves the mapping out of
scope; this step fills it and adds what was missing.

<!-- SUMMARY -->
- The step states the result of the concept linking: a mention on a page and, per terminology, one edge to the concept it
  was linked to: `ds:hasAcceptedUmlsConcept` of `ds-ontology-tables.ttl` for UMLS, `ds:hasAcceptedConcept` for SNOMED CT, MeSH,
  RxNorm, LOINC and Wikidata. It has 2,421,690 statements (518 MB) and 6 new classes, 5 object properties and
  9 datatype properties.
- It keeps 339,211 of the 617,696 detected mentions: those with at least one selected concept or an alignment
  with an entity of step 3. 278,485 mentions have neither and are not in the graph.
<!-- /SUMMARY -->

The way to the result stays in our source records, the graph file of 28 October (see "What this step does not
model, and why").

Content:

- every guideline document with the facts about it (key, title, year, issuing body, type, languages, first author,
  DOI, topic, the document it updates);
- every page with its page number and its text;
- the mentions on a page that have a selected concept or an alignment with step 3, each with its text and its
  character offsets in the page text;
- per terminology one edge from a mention to the concept it was linked to, in UMLS, SNOMED CT, MeSH, RxNorm, LOINC and
  Wikidata;
- the concepts with their code and name, the UMLS concepts also with their semantic types;
- where a page mention is the same span as an entity of the Level-4 extraction, an edge to that entity and to its
  text unit (nodes of step 3).

No JSON literals. The alignment that the earlier export kept inside a JSON literal is two edges:

| in the JSON literal | here |
|---|---|
| `text_unit_id`, `semantic_unit_id` of an alignment | `ds:inTextUnit` → `http://digistrucmed.org/text-unit/{semantic_unit_id}/{text_unit_id}` |
| `entity_id` of an alignment | `ds:alignedEntity` → `http://digistrucmed.org/entity-mention/{semantic_unit_id}/{entity_id}` |

The other JSON literals of the source records (candidate lists, decisions, metadata evidence) describe the way to the
result and are not part of this step.

## Folder layout

| Folder | Contents |
|---|---|
| `ontology/` | `ds-ontology-page-mentions.ttl` — extension of `ds-ontology-tables.ttl`: 6 classes, 5 object properties, 9 datatype properties |
| `mappings/` | `mapping-page-mentions.rml.ttl` (guideline, pages, mentions, alignments, the concepts of a mention; run once per guideline document) and `mapping-concepts.rml.ttl` (the concepts and the semantic types of the UMLS concepts) |
| `config/` | `rdfizer-page-mentions.ini` — RDFizer configuration (rdfizer 4.7.5.14, same keys as step 3) |
| `src/` | `stage_from_graph.py` (writes the CSV sources), `stage_semantic_types.py` (adds the semantic types of the UMLS concepts), `run_batch.py` (runs RDFizer per document and merges), `verify_output.py` and `verify_links_to_step3.py` (checks), `run_queries.py` (example queries), `fill_readme.py` (writes the numbers into this README) |
| `output/` | `knowledge_graph_page_mentions.nt` (merged), `page_mention_alignments.nt` (its alignment statements, for step 4), `VALIDATION.json`, `LINKS_TO_STEP3.json`, `run_report.json`, `JENA.txt`; a run also writes `per_document/` (one `.nt` per guideline document) and `concepts.nt`, whose statements are all in the merged file |
| `eer/` | the EER diagram of this step in the notation of `GuidelineEER.png`: `step5_page_mentions_eer.drawio` (to copy into the main diagram), `.svg`, `.png`, and the script that draws them |
| `queries/` | eight SPARQL queries over step 3 and step 5 together, with their results in `queries/results/` |
| `work/runs/` | the CSV sources: one folder per guideline document and `_concepts` |

## The model

![EER diagram of step 5](eer/step5_page_mentions_eer.png)

```
ds:Guideline  ds:documentKey, ds:title, ds:date (the year), ds:issuingBody, ds:documentType, ds:documentLanguage,
  |           ds:firstAuthor, ds:doi, ds:topic, ds:updatesText
  ds:hasPage
  v
ds:Page       ds:pageId, ds:pageNumber, ds:pageText
  |
  ds:hasPageMention
  v
ds:PageMention   rdfs:label (the text), ds:charStart, ds:charEnd
  | ds:hasAcceptedUmlsConcept --> ds:UMLSConcept       ds:umlsCui, ds:umlsCanonicalName
  |                                 | ds:hasSemanticType --> ds:UMLSSemanticType   ds:semanticTypeId, rdfs:label (the name)
  | ds:hasAcceptedConcept     --> ds:SnomedConcept, ds:MeshConcept, ds:RxNormConcept, ds:LoincConcept
  |                                                    ds:conceptCode, rdfs:label (the name)
  | ds:hasAcceptedConcept     --> ds:WikidataEntity    ds:wikidataId, rdfs:label (the name)
  | ds:alignedEntity          --> ds:ExtractedEntity   (node of step 3)
  | ds:inTextUnit             --> ds:TextUnit          (node of step 3)
```

New in the extension ontology:

- six classes: `ds:PageMention` (subclass of `ds:Mention`), `ds:SnomedConcept`, `ds:MeshConcept`, `ds:RxNormConcept`,
  `ds:LoincConcept` and `ds:UMLSSemanticType`;
- five object properties: `ds:hasPageMention`, `ds:hasAcceptedConcept`, `ds:inTextUnit`, `ds:alignedEntity`,
  `ds:hasSemanticType`;
- nine datatype properties: `ds:pageText`, `ds:conceptCode`, `ds:semanticTypeId`, and six for the guideline document
  (`ds:issuingBody`, `ds:documentType`, `ds:documentLanguage`, `ds:firstAuthor`, `ds:topic`, `ds:updatesText`).

Everything else is a term of `ds-ontology-tables.ttl`, used without change. The extension makes no statement about a
term of the base ontology.

Mention → concept. One edge per terminology, where the concept linking selected exactly one concept of that
terminology for the mention (status `selected_top1` in the source records). A mention has at most one concept per
terminology. The UMLS concept is stated with `ds:hasAcceptedUmlsConcept` of `ds-ontology-tables.ttl`, which the base
ontology declares for exactly that; the concept of SNOMED CT, MeSH, RxNorm, LOINC or Wikidata with
`ds:hasAcceptedConcept`. Each edge is stated once, with one of the two properties; a query that wants every concept of
a mention reads `ds:hasAcceptedUmlsConcept|ds:hasAcceptedConcept` (`queries/02_…`, `queries/08_…`).

UMLS concept. Typed `ds:UMLSConcept`, with `ds:umlsCui`, `ds:umlsCanonicalName` (the name) and `ds:hasSemanticType`.
Its IRI is `http://digistrucmed.org/entity/{CUI}`, the IRI step 2 writes for a CUI.

SNOMED CT, MeSH, RxNorm, LOINC. Typed `ds:SnomedConcept`, `ds:MeshConcept`, `ds:RxNormConcept` or `ds:LoincConcept`,
with `ds:conceptCode` (the code in that terminology) and `rdfs:label` (the name). The IRI is
`http://digistrucmed.org/{snomed|mesh|rxnorm|loinc}/{code}`, because the codes are not unique across terminologies.

Wikidata. Typed `ds:WikidataEntity` of the base ontology, with `ds:wikidataId` and `rdfs:label`. Its IRI is
`http://digistrucmed.org/entity/{Wikidata id}`, the IRI step 2 writes for a Wikidata entity, so the two graphs join at
that node. Step 2 also links a Wikidata entity to `http://digistrucmed.org/entity/{CUI}` with `ds:umls_cui`, the IRI of
the UMLS concept here.

Which mentions. A mention is in the graph if it has a selected concept or is aligned with an entity of step 3. A span of
text without either connects nothing. The numbers are in the table of the staging checks below.

Alignment. `ds:alignedEntity` points to the entity of step 3 that is the same span of text, `ds:inTextUnit` to its
text unit. `ds:inTextUnit` can be derived from `ds:alignedEntity` and `ds:hasExtractedEntity` of step 3; it is kept
because it saves one hop in a query. Leave it out for rule mining or link prediction, where a derivable edge would be
learned as a trivial rule.

Mention text and page text. The mentions were detected on the page text with markup (HTML tags of tables, subscripts,
superscripts) replaced by blanks, character for character. `ds:charStart` and `ds:charEnd` (end exclusive) therefore
count characters of `ds:pageText`. `rdfs:label` of a mention is the text between the offsets, with blanks where the
page text has markup ("W     peak" for `W<sub>peak`); for all other mentions it equals `ds:pageText` between the
offsets (`queries/07_…`; the number is under Checks).

Guideline document. `ds:date` carries the publication year where the source records have one. `ds:documentLanguage`
is repeated for a document in more than one language.

How the EER attributes of "Entities" map: surface form → `rdfs:label`; predicted cui → `ds:hasAcceptedUmlsConcept`;
predicted name → `ds:umlsCanonicalName` of that concept; types → `ds:hasSemanticType` of that concept. The predicted
score and the candidates (cui, score, canonical name) are not in this step.

Semantic types: the concept linking (UMLS 2026AA) stored the CUI and the name of a concept, not its semantic types.
`stage_semantic_types.py` adds them by CUI from the licensed `MRSTY.RRF` of UMLS 2026AA, the release used for
linking, with the names of the types from the public list `umls_semantic_type_tree.tsv`.

<!-- TYPES_RESULT -->
15,700 of the 15,700 UMLS concepts have semantic types (16,963 `ds:hasSemanticType` statements, 120 different
types). Concepts by number of types: 14,579 with 1, 979 with 2, 142 with 3. By use: 201,071 of the 201,071
`ds:hasAcceptedUmlsConcept` edges lead to a concept with semantic types (100.0 %).

| source (newest first) | UMLS concepts typed from it |
|---|---:|
| UMLS 2026AA, MRSTY.RRF | 15,700 |

Every UMLS concept of this graph has its semantic types from this one release.
<!-- /TYPES_RESULT -->

IRIs follow the earlier steps: pages and guidelines as in `mapping-json.rml.ttl`; text units and entities as after
`rescope_json_ids.py` of step 3 (`{semantic_unit_id}/{id}`); CUIs and Wikidata ids as `http://digistrucmed.org/entity/{id}`
as in step 2. A page mention is `http://digistrucmed.org/page-mention/{page_id}_m{number of the mention on the page}`, a
semantic type `http://digistrucmed.org/semantic-type/{TUI}`.

Mentions and concepts per terminology:

<!-- BY_TERMINOLOGY -->
| terminology | class of the concepts | mentions with a concept | different concepts |
|---|---|---:|---:|
| UMLS | `ds:UMLSConcept` | 201,071 | 15,700 |
| SNOMED CT | `ds:SnomedConcept` | 166,692 | 11,218 |
| MeSH | `ds:MeshConcept` | 113,585 | 3,409 |
| Wikidata | `ds:WikidataEntity` | 14,267 | 2,618 |
| LOINC | `ds:LoincConcept` | 2,761 | 445 |
| RxNorm | `ds:RxNormConcept` | 489 | 164 |
<!-- /BY_TERMINOLOGY -->

## What this step does not model, and why

The graph states the result of the linking. The way to the result stays in our source records, the graph file of
28 October. The source records also hold, and this step does not model:

- the retrieved candidates of a mention, their ranks and their scores;
- the up to three unconfirmed concepts of a link where none was selected, and the links without a matching concept;
- the single decisions of the selector with outcome, probability, evidence quote and rationale;
- the detection score of a mention;
- the mentions without a selected concept and without an alignment;
- the evidence for the metadata of a guideline document (per field a status and a quote);
- the method fields (of a link, a decision, an alignment, the metadata);
- the flags and technical fields of a page (coverage flags, review status, coordinate space, OCR path);
- the masked page text (the mention text and the offsets are checked against it during the build, see Checks);
- the tree depth of a semantic type.

Why: the graph is asked which concepts a mention has, which pages and guideline documents share a concept, and which
entity of step 3 a mention is. One edge answers each of these. Who needs the record of the linking finds it in the source graph: the number in
the IRI of a page mention (`…_p0001_m0114`) is the number of the occurrence on that page there.

## Building the graph

```
# 1. CSV sources, from the graph file of 28 October
python src/stage_from_graph.py extract --nq guidelineKG_final_28_10.nq.gz --db work/stage.sqlite
python src/stage_from_graph.py csv --db work/stage.sqlite --out work/runs
python src/stage_semantic_types.py --runs work/runs --mrsty 2026AA=MRSTY.RRF --tree umls_semantic_type_tree.tsv

# 2. RDFizer per guideline document and for the concepts, then merge (in the environment of steps 1 to 3)
python src/run_batch.py --runs work/runs --out output

# 3. checks
python src/verify_output.py --runs work/runs --out output --base-ontology ../03-json-knowledge-graph/ontology/ds-ontology-tables.ttl --db work/stage.sqlite
riot --validate output/knowledge_graph_page_mentions.nt
python src/verify_links_to_step3.py --runs work/runs --level4 ../level4-json/level4-dataset-full --merged ../03-json-knowledge-graph/output_json/knowledge_graph_json.nt --out output/LINKS_TO_STEP3.json
python src/run_queries.py --step3 ../03-json-knowledge-graph/output_json/knowledge_graph_json.nt --step5 output --queries queries --out queries/results

# 4. the numbers in this README
python src/fill_readme.py --step3-output ../03-json-knowledge-graph/output_json/knowledge_graph_json.nt
```

What the steps need:

- `stage_from_graph.py`, `stage_semantic_types.py`, `fill_readme.py`: Python 3.11 or newer, no package.
- `stage_semantic_types.py`: `MRSTY.RRF` of UMLS 2026AA (licensed, not in this package) and the public list of the
  semantic types, `https://ai2-s2-scispacy.s3-us-west-2.amazonaws.com/data/umls_semantic_type_tree.tsv`.
- `run_batch.py`: the environment of steps 1 to 3 (rdfizer 4.7.5.14, rdflib).
- `verify_output.py`, `verify_links_to_step3.py`, `run_queries.py`: pyoxigraph.
- `riot` is Apache Jena 5.2.0. Its result as one line (errors, warnings, exit code) is `output/JENA.txt`; the
  function `jena` in `../cloud/run_pipeline.sh` writes it.
- `verify_links_to_step3.py` also takes `--step3 <output_json/per_unit>` and then checks the per-unit files of a
  step 3 run as well.
- `--workers` sets how many processes `extract`, `csv` and `verify_output.py` use and how many RDFizer runs
  `run_batch.py` starts at the same time. On Windows set `PYTHONUTF8=1`.

For one document by hand: `cd work/runs/<document id>` (it holds `data/*.csv`) and run
`PYTHONUTF8=1 python -m rdfizer -c ../../../config/rdfizer-page-mentions.ini`; the graph of that document is then in
`output/knowledge_graph_page_mentions.nt` of that folder. `run_batch.py` does this for every document and for the
concepts, corrects the literals (see Literals) and merges the results.

The whole build of this package ran on a laptop (Windows, Python 3.13, 16 threads): about 100 s for the extraction,
about 125 s for the CSV files and about 130 s for the 205 RDFizer runs. `../cloud/run_pipeline.sh` runs the same
stages on a Linux machine (`../cloud/README.md`).

### Where the CSV sources come from

The sources of steps 1 to 3 are the extraction JSON files. The sources of this step are CSV tables written by
`stage_from_graph.py` from our graph file of 28 October (`guidelineKG_final_28_10.nq.gz`, sha256 `2152f227…f982`): one
row per guideline document, document language, page, page mention, alignment, concept of a mention, and concept.
The script reads values out of that file and puts them into columns. It applies the two rules of the model and nothing
else: the link of a mention to a terminology is taken if it has the status `selected_top1`, and a mention is taken if
it has such a link or an alignment. The mentions were detected and linked by our pipeline before; this step does not
repeat that. While writing the tables the script checks them against each other and stops if a check fails:

<!-- STAGING_CHECKS -->
| check | rows that fail |
|---|---:|
| guideline metadata properties this step does not know | 0 |
| mentions whose text is not the masked page text between the offsets | 0 |
| mentions with two links of one terminology | 0 |
| pages of another or no guideline | 0 |
| pages whose masked text has another length than the text | 0 |
| pages without a text statement | 0 |
| selected concepts that are no catalogue entry | 0 |
| selected links with another number of concepts than one | 0 |

Counted in the same pass:

| what | number |
|---|---:|
| guideline documents | 204 |
| guideline documents without a title | 1 |
| pages | 2,780 |
| mentions detected on the pages | 617,696 |
| mentions kept: a selected concept or an alignment | 339,211 |
| … of them kept for their alignment only | 18,596 |
| mentions left out: no selected concept and no alignment | 278,485 |
| kept mentions whose text is also the page text between the offsets | 337,271 |
| concepts without a name | 50 |
<!-- /STAGING_CHECKS -->

RDFizer percent-encodes the values it puts into an IRI template, so no value that goes into an IRI contains a slash;
that is why a concept is two columns (`concept_ns`, `code`).

### Literals: what SDM-RDFizer changes, and how this step handles it

SDM-RDFizer 4.7.5.14 does not write every cell as it stands:

- a cell that is `nan`, `N/A`, `None` or `NULL` is read as empty and gets no statement ("None" is a table entry in
  guideline text and the name of a UMLS concept);
- `"` and `'` come out as `\'`: the text then carries a backslash and has lost its double quotes;
- a backslash followed by `t`, `n`, `r`, `b` or `f` is written as it is and so reads as a control character (LaTeX in
  page text: `\times`, `\frac`, `\beta`);
- leading and trailing white space is removed, and CR LF inside a cell becomes LF.

Page text, mention text, titles and concept names contain all of these. `run_batch.py` therefore compares every
literal statement of the RDFizer output with the cell it is mapped from (the mapping file says which column feeds
which property): a statement that equals its cell stays, one that differs is replaced by the cell's value, a missing
one is added. IRIs, types and edges are left as RDFizer wrote them. `run_report.json` gives the numbers per run.
SDM-RDFizer treats the JSON sources of step 3 in the same way; `../README.md` (Notes on step 3) has the numbers for
its output.

## Result

<!-- RESULT_TABLE -->
`output/knowledge_graph_page_mentions.nt`: 2,421,690 statements (518 MB), from 205 RDFizer runs
(204 guideline documents and the concepts).

| resource | number |
|---|---:|
| guideline documents (`ds:Guideline`) | 204 |
| pages (`ds:Page`) | 2,780 |
| page mentions (`ds:PageMention`) | 339,211 |
| … with at least one concept | 320,615 |
| … kept for their alignment only | 18,596 |
| concepts of the six terminologies | 33,554 |
| UMLS semantic types (`ds:UMLSSemanticType`) | 120 |

| statement | number |
|---|---:|
| `ds:hasPage` | 2,780 |
| `ds:pageText` | 2,766 |
| `ds:hasPageMention` | 339,211 |
| `ds:hasAcceptedUmlsConcept` (UMLS) | 201,071 |
| `ds:hasAcceptedConcept` (the other five terminologies) | 297,794 |
| `ds:umlsCui` | 15,700 |
| `ds:umlsCanonicalName` | 15,650 |
| `ds:conceptCode` (SNOMED CT, MeSH, RxNorm, LOINC) | 15,236 |
| `ds:wikidataId` | 2,618 |
| `ds:hasSemanticType` | 16,963 |
| `ds:alignedEntity` (page mention = entity of the Level-4 extraction) | 46,678 |
| `ds:inTextUnit` | 46,657 |

- 14 pages have no `ds:pageText`: their transcription is empty.
- 44,899 page mentions are aligned with 46,667 different entities in 20,739 text units of step 3. A page mention can
  be the same span as more than one extracted entity; `ds:inTextUnit` is stated once per mention and text unit, which
  is why the two alignment properties have different counts.
- 50 concepts have no name in the source records and so no `ds:umlsCanonicalName` or `rdfs:label`.
- Facts about the guideline documents, in statements: `ds:documentKey` 204, `ds:title` 203, `ds:documentLanguage` 202, `ds:topic` 201, `ds:documentType` 195, `ds:issuingBody` 162, `ds:firstAuthor` 134, `ds:date` 78, `ds:doi` 21, `ds:updatesText` 10.
<!-- /RESULT_TABLE -->

## Checks (`output/VALIDATION.json`)

`verify_output.py` checks every per-document file and the concepts file:

1. each file parses as N-Triples with a strict parser; no blank node; no rdf:JSON literal and no literal that is a
   JSON object or array; no statement twice;
2. every class and property that occurs is declared in `ds-ontology-tables.ttl` (version of 23 November 2026) or in
   `ds-ontology-page-mentions.ttl`;
3. the statements are exactly the statements the mapping defines for the rows of the CSV files: the script reads the
   mapping, builds every subject, type, edge and literal from the rows itself, and compares the two sets; a literal
   must equal its cell character by character;
4. every page mention and concept that is the object of a statement is described;
5. the domains and ranges of the extension ontology hold for every statement;
6. every page mention lies on exactly one page, has a text and two offsets, and its text is as long as the span
   between the offsets; it has at most one accepted concept per terminology, and it has an accepted concept or an
   alignment;
7. against the staging database: all pages are in the output; the page mentions are exactly the mentions with a
   selected concept or an alignment; every alignment and every selected concept is there; the text of every
   page mention is the masked text of its page between `ds:charStart` and `ds:charEnd`, and the masked text of a page
   is as long as its text.

The merged file must have the sum of the lines of the single files.

<!-- CHECK_RESULT -->
Result of the run of 2 December 2026: 205 files checked, no problem found.

- 2,421,690 statements were built from the CSV rows by the check itself; the output has exactly these
  2,421,690 statements.
- The merged file has 2,421,690 lines, the sum of the single files.
- The staging database holds 2,780 pages, 339,211 mentions with a selected concept or an alignment, 46,678
  alignments and 498,865 selected concepts of the six terminologies; the output has the same numbers.
- 339,211 of 339,211 page mentions have the text that stands in the masked text of their page between their
  offsets; for 337,271 of them it is also `ds:pageText` between the offsets (the others span markup).
- The alignment file has 93,335 lines, the alignment statements of the merged file.
- Literals: RDFizer wrote 1,094,418 literal statements; 1,089,445 equal their cell,
  4,973 differed and were replaced, and 249 cells had no statement and got one.
- Apache Jena RIOT 5.2.0 `--validate` on the merged file: 0 errors, 0 warnings (exit code 0).
<!-- /CHECK_RESULT -->

## Connecting to step 3

`ds:inTextUnit` and `ds:alignedEntity` point to the nodes that step 3 creates from the Level-4 extraction JSON:
`http://digistrucmed.org/text-unit/{semantic_unit_id}/{text_unit_id}` and
`http://digistrucmed.org/entity-mention/{semantic_unit_id}/{entity_id}`. Pages and guideline documents have the same
IRIs in both steps, so the two graphs also meet there.

Our Level-4 extraction covers 3,264 semantic units (2,736 whole pages `su_…` and 528 logical units `lu_…`). Its JSON
files, in the schema that `mapping-json.rml.ttl` reads, are in `../level4-json/level4-dataset-full/`. Step 3 was run
on all of them with its own code, `ds-ontology-tables.ttl` and `mapping-json.rml.ttl` of 23 November 2026; its output
is in `../03-json-knowledge-graph-output/`. Some files only pass after a repair of the RDFizer output; `../README.md`
(Notes on step 3) says which and why.

<!-- LINKS_RESULT -->
Checked (`output/LINKS_TO_STEP3.json`):

- Level-4 JSON: all 46,678 alignment rows name a semantic unit with a JSON file (2,101 units), a text unit of that
  file and an entity of that text unit (46,678 of 46,678), and the text of that entity equals the text of the page
  mention (46,678 of 46,678).
- Merged graph of step 3 (2,604,087 statements; step 3 was run on all 3,264 JSON files, 3,245 mapped as they are, the other
  19 after escaping the line breaks RDFizer leaves inside a literal, see `../README.md`):
  for 46,678 of 46,678 alignment rows the text unit is a `ds:TextUnit` there (46,678) and the entity a
  `ds:ExtractedEntity` (46,678).
- The label of the entity in step 3 equals the mention text for 46,564 rows; for the other 114 it differs only in
  quotation marks, backslashes or white space, which SDM-RDFizer changes in the output of step 3 (see Literals).
- Shared nodes: 2,777 of the 2,780 pages of this step are a `ds:Page` in step 3 (the pages with a Level-4 extraction),
  and 204 of the 204 guideline documents are a `ds:Guideline` there; `ds:documentKey` has the same value on both
  sides for 204 of 204.
<!-- /LINKS_RESULT -->

### With step 4

Step 4 renames the IRIs of the `lu_…` units (`humanize_mention_iris.py`: entity mentions get their label and the
document slug, text units the slug). It rewrites every IRI of the graph it loads, as subject and as object. The
alignment statements of this step are therefore also in a file of their own, `output/page_mention_alignments.nt`
(`ds:inTextUnit`, `ds:alignedEntity`; small enough for rdflib). Add it to `--sources` of `merge_graphs.py`, and step 4
renames its objects together with the rest. Load the large file without these two properties then
(`grep -v -e '/inTextUnit> ' -e '/alignedEntity> '`). The `su_…` units are not renamed by step 4.

## Example queries

`queries/*.rq`, eight queries run over step 3 and step 5 in one store (`run_queries.py`); the results are in
`queries/results/`.

- `01` the text unit and the entity of step 3 behind one page mention (the example of 23 November);
- `02` the concepts of one mention, one per terminology;
- `03` the mentions of a page with their UMLS concept and its semantic types;
- `04` the UMLS concepts that occur in the most guideline documents;
- `05` normative assertions of step 3 with the UMLS concept and the semantic type of the entities they are about;
- `06` the semantic types with the most mentions, with their concepts and guideline documents;
- `07` a guideline document with its metadata, and the page text between the offsets of its mentions;
- `08` per terminology the mentions with a concept and the number of different concepts.

<!-- QUERIES_RESULT -->
| query | rows |
|---|---:|
| `01_mention_to_text_unit_and_entity.rq` | 1 |
| `02_concepts_of_a_mention.rq` | 3 |
| `03_umls_concepts_and_types_on_a_page.rq` | 174 |
| `04_guidelines_that_share_a_concept.rq` | 20 |
| `05_assertions_with_umls_concepts.rq` | 33 |
| `06_semantic_types_of_the_corpus.rq` | 20 |
| `07_guideline_page_text.rq` | 15 |
| `08_mentions_and_concepts_per_terminology.rq` | 6 |

Loaded for the queries: 2,604,087 statements of step 3 and the 2,421,690 statements of step 5. 8,739 statements of step 5
are in the graph of step 3 as well (pages and guideline documents have the same IRIs in both steps), so the store
holds 5,017,038 statements.
<!-- /QUERIES_RESULT -->

## Not in this step

The passages and atomic recommendations of our 28 October layer; they are derived from the Level-4 extraction that
step 3 already maps.
