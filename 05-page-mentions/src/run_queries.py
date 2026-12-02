"""Run the example queries of queries/ over step 3 and step 5 together.

  python src/run_queries.py --step3 <knowledge_graph_json.nt of step 3> --step5 output --queries queries
                            --out queries/results

Loads into one in-memory store: the merged graph of step 3 and the merged graph of step 5
(output/knowledge_graph_page_mentions.nt). Writes one Markdown file per query with the query, the number of rows
and the first rows, and results.json with all rows. Needs pyoxigraph.
"""
import argparse
import json
import time
from pathlib import Path

from pyoxigraph import RdfFormat, Store

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--step3', type=Path, required=True)
ap.add_argument('--step5', type=Path, required=True)
ap.add_argument('--queries', type=Path, required=True)
ap.add_argument('--out', type=Path, required=True)
ap.add_argument('--rows', type=int, default=20, help='rows shown in the Markdown files')
a = ap.parse_args()

files = sorted(a.queries.glob('*.rq'))
store, t0, loaded = Store(), time.time(), {}
for name, path, lenient in [('step 3', a.step3, True), ('step 5', a.step5 / 'knowledge_graph_page_mentions.nt', False)]:
    before = len(store)
    store.bulk_load(path=str(path), format=RdfFormat.N_TRIPLES, lenient=lenient)       # step 3 is read leniently, step 5 strictly
    loaded[name] = len(store) - before
print(json.dumps(loaded), f'{time.time() - t0:.0f} s', flush=True)


def cell(term):
    if term is None:
        return ''
    v = term.value
    v = v.replace('http://digistrucmed.org/', 'ds:') if not hasattr(term, 'datatype') else v
    v = ' '.join(v.split())
    return (v[:117] + '…' if len(v) > 118 else v).replace('|', '\\|')


a.out.mkdir(parents=True, exist_ok=True)
results = {}
for f in files:
    query = f.read_text(encoding='utf-8')
    t1 = time.time()
    solutions = store.query(query)
    names = [v.value for v in solutions.variables]
    rows = [[cell(s[n]) for n in names] for s in solutions]
    results[f.name] = {'variables': names, 'rows': rows, 'seconds': round(time.time() - t1, 2)}
    lines = [f'# {f.name}', '', '```sparql', query.rstrip(), '```', '', f'{len(rows)} rows' + (f', the first {a.rows}:' if len(rows) > a.rows else ':'), '',
             '| ' + ' | '.join(names) + ' |', '|' + '---|' * len(names)] + ['| ' + ' | '.join(r) + ' |' for r in rows[:a.rows]]
    (a.out / f'{f.stem}.md').write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
    print(f.name, len(rows), 'rows', flush=True)
(a.out / 'results.json').write_text(json.dumps({'loaded_statements': loaded, 'queries': results}, indent=1, ensure_ascii=False), encoding='utf-8', newline='\n')
empty = [k for k, v in results.items() if not v['rows']]
if empty:
    raise SystemExit(f'queries without a row: {empty}')
