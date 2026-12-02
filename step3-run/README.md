# Step 3 Full-Corpus Execution & Verification (`step3-run/`)

Executes Step 3 (`03-json-knowledge-graph/src/run_json_batch.py`, `process_one()` + `merge_all()`, **unchanged**) across all **3,264 Level-4 JSON semantic units**, using the exact `ds-ontology-tables.ttl` and `mapping-json.rml.ttl` sent on 23 November 2026 (archived verbatim under [`mahsa-2026-11-23/`](mahsa-2026-11-23/)).

The run is of 27 November 2026. The link check of step 5 against its graph is `05-page-mentions/output/LINKS_TO_STEP3.json`.

## Files

- `run_step3_parallel.py` — parallel runner invoking Step 3's unmodified `process_one()` and `merge_all()`
- `step3_report.json` — first pass as-is: **3,245 / 3,264** mapped directly; 19 files hit a raw CR LF inside an RDFizer literal
- `step3_repair_report.json` — second pass escaping the 177 raw CR LF line breaks in those 19 files (`--join-broken-lines`, zero edits to Step 3 code): **3,264 / 3,264 mapped (0 failed)** → **2,604,087 merged triples**
- `JENA_STEP3.txt` — **Apache Jena RIOT 5.2.0 `--validate`** on the merged `knowledge_graph_json.nt`: **0 errors, 0 warnings (exit code 0)**
- **Merged Step 3 graph (`03-json-knowledge-graph-output/knowledge_graph_json.nt`):** part of the archive `GuideLineKG_step5.zip`.
