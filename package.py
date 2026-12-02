"""Pack step 5, the Level-4 JSON files and the output of the step 3 run for handover.

  python package.py --step3 <03-json-knowledge-graph of the step 3 run> --out GuideLineKG_step5.zip

Step 5 states the result of the concept linking: the pages, the mentions on them and, per terminology, one edge from
a mention to the concept it was linked to. The package therefore holds the tables and the graph of that result and
nothing about candidates, decisions or evidence.

Packed: README.md, 05-page-mentions (README, ontology, mappings, config, src, eer, queries with results, the CSV sources
in work/runs with their row counts, work/extract_counts.json, and of output/ the merged graph
knowledge_graph_page_mentions.nt, the alignment file page_mention_alignments.nt and the reports VALIDATION.json,
LINKS_TO_STEP3.json, run_report.json, semantic_types_counts.json and JENA.txt), level4-json (README, script, counts,
the JSON files), step3-run (README, script and reports of the step 3 run, and in mahsa-2026-11-23 the ontology and
mapping of step 3 in the version that run used), 03-json-knowledge-graph-output (the merged graph
that step 3 wrote for the JSON files, taken from <--step3>/output_json) and cloud (README and the scripts for a build
on one Linux machine).

Left out: the staging database and the logs in 05-page-mentions/work; of 05-page-mentions/output the per-document
files and concepts.nt (the merged file holds the same statements).

The finished ZIP is read back: every file must have the size and CRC it was written with. SHA256SUMS.txt in the ZIP
lists every file.
"""
import argparse
import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
ROOT = 'GuideLineKG_step5'


def files(step3):
    yield HERE / 'README.md', 'README.md'
    step = HERE / '05-page-mentions'
    rel = lambda p: p.relative_to(HERE).as_posix()
    yield step / 'README.md', rel(step / 'README.md')
    for sub in ('ontology', 'mappings', 'config', 'src', 'eer', 'queries'):
        for p in sorted(p for p in (step / sub).rglob('*') if p.is_file() and '__pycache__' not in p.parts):
            yield p, rel(p)
    for name in ('knowledge_graph_page_mentions.nt', 'page_mention_alignments.nt', 'VALIDATION.json', 'LINKS_TO_STEP3.json', 'run_report.json',
                 'semantic_types_counts.json', 'JENA.txt'):
        yield step / 'output' / name, rel(step / 'output' / name)
    for folder in sorted(p for p in (step / 'work' / 'runs').iterdir() if p.is_dir()):
        yield folder / 'staging_counts.json', rel(folder / 'staging_counts.json')
        for p in sorted((folder / 'data').glob('*.csv')):
            yield p, rel(p)
    for p in (step / 'work' / 'runs' / 'staging_counts.json', step / 'work' / 'extract_counts.json'):
        yield p, rel(p)
    for p in (HERE / 'level4-json' / 'README.md', HERE / 'level4-json' / 'export_level4_json.py', HERE / 'level4-json' / 'export_counts.json'):
        yield p, rel(p)
    for p in sorted((HERE / 'level4-json' / 'level4-dataset-full').glob('*.json')):
        yield p, rel(p)
    for p in sorted(p for p in (HERE / 'step3-run').rglob('*') if p.is_file() and '__pycache__' not in p.parts):
        yield p, rel(p)
    yield step3 / 'output_json' / 'knowledge_graph_json.nt', '03-json-knowledge-graph-output/knowledge_graph_json.nt'
    for p in sorted(p for p in (HERE / 'cloud').iterdir() if p.is_file()):
        yield p, rel(p)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--step3', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--level', type=int, default=6)
    a = ap.parse_args()
    tmp = a.out.with_suffix('.building.zip')
    sums, sizes = {}, {}
    with ZipFile(tmp, 'w', ZIP_DEFLATED, compresslevel=a.level, allowZip64=True) as z:
        for p, inside in files(a.step3.resolve()):
            name = f'{ROOT}/{inside}'
            h, size = hashlib.sha256(), 0
            with open(p, 'rb') as src, z.open(name, 'w', force_zip64=True) as dst:
                while data := src.read(1 << 24):
                    dst.write(data)
                    h.update(data)
                    size += len(data)
            sums[name], sizes[name] = h.hexdigest(), size
        z.writestr(f'{ROOT}/SHA256SUMS.txt', ''.join(f'{h}  {n[len(ROOT) + 1:]}\n' for n, h in sorted(sums.items())))
    with ZipFile(tmp) as z:
        bad = z.testzip()
        if bad or {i.filename: i.file_size for i in z.infolist() if not i.filename.endswith('SHA256SUMS.txt')} != sizes:
            raise SystemExit(f'the ZIP does not read back as written: {bad}')
    if a.out.exists():
        a.out.unlink()
    tmp.rename(a.out)
    print(f'{a.out}: {len(sums) + 1} files, {a.out.stat().st_size:,} bytes, {sum(sizes.values()):,} bytes unpacked')


if __name__ == '__main__':
    main()
