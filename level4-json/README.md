# Level-4 Extraction JSON Export (`level4-json/`)

Exports all **3,264 semantic units** (2,736 whole pages `su_…` + 528 logical units `lu_…`) into the exact Level-4 JSON schema consumed by Step 3 (`03-json-knowledge-graph/mappings/mapping-json.rml.ttl`, including `source.document_key` as expected by the 23 November 2026 mapping).

- `export_level4_json.py` — deterministic exporter from the source graph
- `export_counts.json` — verified export statistics
- **Full 3,264 JSON files (`level4-dataset-full/`):** part of the archive `GuideLineKG_step5.zip` (not stored in the repository because of their size).
