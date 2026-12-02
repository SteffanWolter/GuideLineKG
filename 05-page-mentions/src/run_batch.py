"""Run SDM-RDFizer over every document folder that src/stage_from_graph.py wrote, then merge the outputs.

  python src/run_batch.py --runs work/runs --out output [--workers 3] [--only <document id> ...]

Each folder <runs>/<document id>/data holds the CSV files of one guideline document; <runs>/_concepts/data holds the
concepts. For each folder RDFizer runs with that folder as its working directory, so the relative sources of the
mappings ("data/...") resolve to the folder's own files. mappings/mapping-page-mentions.rml.ttl is used for the
documents, mappings/mapping-concepts.rml.ttl for the concepts; the configuration is written per run from the same keys
as config/rdfizer-page-mentions.ini (only the paths differ).

Output: <out>/per_document/<document id>.nt, <out>/concepts.nt and the merged <out>/knowledge_graph_page_mentions.nt.
Every subject of a document's file carries the document id, and the concepts are a file of their own, so the merged
file has no statement twice without a further pass. <out>/page_mention_alignments.nt repeats the alignment statements
of the merged file (ds:inTextUnit, ds:alignedEntity) as a small file for step 4.

Literals after the RDFizer run. SDM-RDFizer 4.7.5.14 does not write every cell as it stands:
  - a cell that is "nan", "N/A", "None" or "NULL" is read as empty and gets no statement ("None" is a table entry in
    guideline text and the name of a UMLS concept);
  - " and ' come out as \\' (the text then carries a backslash and loses its double quotes);
  - a backslash followed by t, n, r, b or f is written as it is and so reads as a control character (LaTeX in page
    text: \\times, \\frac, \\beta);
  - leading and trailing white space is removed, and CR LF inside a cell becomes LF.
correct_literals() therefore compares every literal statement of the RDFizer output with the cell it is mapped from
(the mapping file says which column feeds which property): a statement that equals its cell stays, one that differs
is replaced by the cell's value, a missing one is added. IRIs are left as RDFizer wrote them. The numbers are in
run_report.json; src/verify_output.py checks the result statement by statement against the CSV files.

Needs the environment of steps 1 to 3 (rdfizer 4.7.5.14, rdflib).
"""
import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

csv.field_size_limit(1 << 30)
STEP = Path(__file__).resolve().parent.parent
INI = """[datasets]
number_of_datasets: 1
all_in_one_file: yes
name: {name}
remove_duplicate: yes
enrichment: no
output_folder: {out}
output_format: n-triples
ordered: yes

[dataset1]
name: {name}
mapping: {mapping}
"""
RR, RML = 'http://www.w3.org/ns/r2rml#', 'http://semweb.mmlab.be/ns/rml#'
LINE = re.compile(r'^<([^>]*)> <([^>]*)> (.*?)\s*\.$')
LIT = re.compile(r'^"((?:[^"\\]|\\.)*)"(?:\^\^<([^>]*)>)?$')
ESC = re.compile(r'\\(u[0-9A-Fa-f]{4}|U[0-9A-Fa-f]{8}|[tbnrf"\'\\])')
ESC_MAP = {'t': '\t', 'b': '\b', 'n': '\n', 'r': '\r', 'f': '\f', '"': '"', "'": "'", '\\': '\\'}
OUT = str.maketrans({'\\': '\\\\', '"': '\\"', '\n': '\\n', '\r': '\\r'})
TEMPLATE = re.compile(r'\{([^{}]*)\}')
ALIGNMENT = (b'http://digistrucmed.org/inTextUnit> ', b'http://digistrucmed.org/alignedEntity> ')
_specs = {}


def literal_maps(mapping):
    """What the mapping says about literals: [(csv file, subject template, predicate, column, datatype or None)]."""
    if mapping not in _specs:
        from rdflib import Graph, Namespace
        rr, rml = Namespace(RR), Namespace(RML)
        g, out = Graph().parse(mapping, format='turtle'), []
        for tm in g.subjects(rml.logicalSource, None):
            source = str(g.value(g.value(tm, rml.logicalSource), rml.source))
            subject = str(g.value(g.value(tm, rr.subjectMap), rr.template))
            for pom in g.objects(tm, rr.predicateObjectMap):
                om = g.value(pom, rr.objectMap)
                column = g.value(om, rml.reference)
                if column is not None:
                    datatype = g.value(om, rr.datatype)
                    out.append((source, subject, str(g.value(pom, rr.predicate)), str(column), str(datatype) if datatype else None))
        _specs[mapping] = out
    return _specs[mapping]


def nt_literal(value, datatype):
    return '"' + value.translate(OUT) + '"' + (f'^^<{datatype}>' if datatype else '')


def correct_literals(folder, nt, mapping):
    """Make every literal statement of the RDFizer output equal to the cell it is mapped from. Returns the counts."""
    from rdfizer.functions import encode_char
    expected = {}                                                   # (subject, predicate) -> set of (value, datatype)
    for source, subject, predicate, column, datatype in literal_maps(mapping):
        keys = TEMPLATE.findall(subject)
        with open(folder / source, encoding='utf-8', newline='') as f:
            for row in csv.DictReader(f):
                if row[column] != '' and all(row[k] != '' for k in keys):
                    s = TEMPLATE.sub(lambda m: encode_char(row[m.group(1)]), subject)
                    expected.setdefault((s, predicate), set()).add((row[column], datatype))
    predicates = {p for _, p in expected} | {spec[2] for spec in literal_maps(mapping)}
    c, found, fixed = Counter(), set(), nt.with_suffix('.corrected.nt')
    with open(nt, encoding='utf-8', newline='') as src, open(fixed, 'w', encoding='utf-8', newline='') as dst:
        for line in src:
            m = LINE.match(line.rstrip('\r\n'))
            if not m:
                raise RuntimeError(f'a line of the RDFizer output is not a statement: {line[:200]!r}')
            s, p, o = m.groups()
            if p not in predicates or not o.startswith('"'):
                dst.write(f'<{s}> <{p}> {o} .\n')
                continue
            c['literal statements of RDFizer'] += 1
            lit = LIT.match(o)
            value = (ESC.sub(lambda e: ESC_MAP.get(e.group(1)) or chr(int(e.group(1)[1:], 16)), lit.group(1)), lit.group(2)) if lit else None
            if value in expected.get((s, p), ()) and (s, p, value) not in found:
                found.add((s, p, value))
                c['equal to the cell'] += 1
                dst.write(f'<{s}> <{p}> {nt_literal(*value)} .\n')
            else:
                c['differing from the cell, replaced'] += 1
        for (s, p), values in expected.items():
            for value in sorted(values, key=str):
                if (s, p, value) not in found:
                    c['written from the cell'] += 1
                    dst.write(f'<{s}> <{p}> {nt_literal(*value)} .\n')
    c['cells RDFizer left without a statement'] = c['written from the cell'] - c['differing from the cell, replaced']
    os.replace(fixed, nt)
    return dict(c)


def run(folder, mapping, target, python):
    """One RDFizer run in `folder`; the result is moved to `target`. Returns (name, seconds, bytes, literal counts) or raises."""
    t0 = time.time()
    out = folder / 'output'
    shutil.rmtree(out, ignore_errors=True)
    mapping = (STEP / 'mappings' / mapping).as_posix()
    (folder / 'rdfizer.ini').write_text(INI.format(name='kg', out=out.as_posix(), mapping=mapping), encoding='utf-8')
    env = {**os.environ, 'PYTHONUTF8': '1'}
    r = subprocess.run([python, '-m', 'rdfizer', '-c', 'rdfizer.ini'], cwd=folder, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    (folder / 'rdfizer.log').write_text(r.stdout + r.stderr, encoding='utf-8')
    nt = out / 'kg.nt'
    if r.returncode != 0 or 'Successfully semantified all datasets' not in r.stdout + r.stderr or not nt.exists():
        raise RuntimeError(f'RDFizer failed in {folder} (see rdfizer.log)')
    literals = correct_literals(folder, nt, mapping)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(nt, target)
    shutil.rmtree(out, ignore_errors=True)
    return folder.name, round(time.time() - t0, 1), target.stat().st_size, literals


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--runs', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--workers', type=int, default=3)
    ap.add_argument('--only', action='append', help='document id; repeat for several (default: all)')
    ap.add_argument('--python', default=sys.executable, help='the Python that has rdfizer installed')
    a = ap.parse_args()
    runs, out = a.runs.resolve(), a.out.resolve()
    docs = sorted(p for p in runs.iterdir() if p.is_dir() and p.name != '_concepts' and (not a.only or p.name in a.only))
    jobs = [(d, 'mapping-page-mentions.rml.ttl', out / 'per_document' / f'{d.name}.nt') for d in docs]
    jobs.append((runs / '_concepts', 'mapping-concepts.rml.ttl', out / 'concepts.nt'))
    for mapping in {j[1] for j in jobs}:
        literal_maps((STEP / 'mappings' / mapping).as_posix())             # parsed once, before the threads start
    t0, log, failed = time.time(), [], []
    with ThreadPoolExecutor(a.workers) as pool:
        futures = [(j, pool.submit(run, *j, a.python)) for j in jobs]
        for k, (j, f) in enumerate(futures, 1):
            try:
                log.append(f.result())
            except Exception as e:
                failed.append(f'{j[0].name}: {e}')
            if k % 20 == 0 or k == len(futures):
                print(f'{k} of {len(futures)} runs, {time.time() - t0:.0f} s', flush=True)
    if failed:
        raise SystemExit('\n'.join(failed))
    merged, alignments = out / 'knowledge_graph_page_mentions.nt', out / 'page_mention_alignments.nt'
    lines, aligned = 0, 0
    with open(merged, 'wb') as m, open(alignments, 'wb') as al:
        for _, _, target in jobs:
            with open(target, 'rb') as f:
                for line in f:
                    m.write(line)
                    lines += 1
                    if any(b'> <' + p in line for p in ALIGNMENT):
                        al.write(line)
                        aligned += 1
    literals = Counter()
    for _, _, _, c in log:
        literals.update(c)
    rep = {'runs': len(jobs), 'documents': len(docs), 'statements': lines, 'bytes': merged.stat().st_size, 'alignment_statements': aligned,
           'seconds': round(time.time() - t0),
           'literals': dict(literals), 'per_run': [{'name': n, 'seconds': s, 'bytes': b, 'literals': c} for n, s, b, c in log]}
    (out / 'run_report.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in rep.items() if k != 'per_run'}))


if __name__ == '__main__':
    main()
