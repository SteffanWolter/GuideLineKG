# Build scripts for one Linux machine (`cloud/`)

Step 5 was built on a laptop without these scripts (2 December 2026); the commands are in
`05-page-mentions/README.md` (Building the graph). The scripts are for a build on a Linux machine; the run of step 3
over all JSON files used them (27 November 2026; Debian 12, 8 vCPU, 64 GB RAM, local NVMe SSD).

- `vm_setup.sh` — prepares the machine: work disk, Python environment (`rdfizer==4.7.5.14`, `rdflib>=7.0`,
  `pyoxigraph`), Apache Jena 5.2.0, the source graph and the list of the UMLS semantic types. It reads `GCS_BUCKET`
  and `SOURCE_GRAPH_URI` from the environment; no bucket path and no licensed file is in this repository. The licensed
  `MRSTY_2026AA.RRF` is expected under `$GCS_BUCKET/umls/`.
- `run_pipeline.sh` — runs the stages `extract`, `csv`, `types`, `rdfizer`, `verify`, `jena`, `level4`, `step3`,
  `step3_repair`, `step3_strict`, `links`, `queries`, `package`. A finished stage is skipped on the next start.
  `GCS_BUCKET` is optional here: if it is set, the logs and the package are copied there.
- `pip_freeze.txt` — the Python package versions of that machine.
