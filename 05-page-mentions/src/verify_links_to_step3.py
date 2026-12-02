"""Is the graph of this step connected to the graph of step 3?

  python src/verify_links_to_step3.py --runs work/runs --level4 ../level4-json/level4-dataset-full
                                      [--step3 <output_json/per_unit of a step 3 run>]
                                      [--merged <output_json/knowledge_graph_json.nt of that run>]
                                      [--out output/LINKS_TO_STEP3.json]

1. Against the Level-4 JSON files (the input of step 3): every alignment row names a semantic unit that has a file,
   a text unit of that file, and an entity of that text unit, and the text of that entity is the text of the page
   mention. Step 3 creates http://digistrucmed.org/text-unit/{semantic_unit_id}/{text_unit_id} and
   http://digistrucmed.org/entity-mention/{semantic_unit_id}/{entity_id} for exactly these.
2. With --step3: for every semantic unit, the two IRIs of each alignment row are subjects in the unit's file of the
   step 3 run, typed ds:TextUnit and ds:ExtractedEntity, and the entity's label equals the mention text. Where the
   text has a quotation mark, a backslash or outer white space, SDM-RDFizer writes the label of step 3 differently
   (README, Literals); these rows are counted on their own and must be equal apart from those characters.
3. With --merged: the same against the merged graph of step 3 (after its normalize and connect passes), and the
   nodes the two steps share by IRI: how many pages and guideline documents of this step are a ds:Page and a
   ds:Guideline there, and whether ds:documentKey has the same value on both sides.
Needs pyoxigraph for 2 and 3. The files of step 3 are read leniently, so that a single IRI a strict parser would
reject does not stop the check.
"""
import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

csv.field_size_limit(1 << 30)
DS = 'http://digistrucmed.org/'
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--runs', type=Path, required=True)
ap.add_argument('--level4', type=Path, required=True)
ap.add_argument('--step3', type=Path)
ap.add_argument('--merged', type=Path)
ap.add_argument('--out', type=Path)
a = ap.parse_args()


def table(path):
    with open(path, encoding='utf-8', newline='') as f:
        yield from csv.DictReader(f)


rows, text, pages, guidelines = [], {}, set(), {}
for folder in sorted(p for p in a.runs.iterdir() if p.is_dir() and p.name != '_concepts'):
    mine = list(table(folder / 'data' / 'alignments.csv'))
    rows.extend(mine)
    need = {r['mention_id'] for r in mine}
    text.update({r['mention_id']: r['text'] for r in table(folder / 'data' / 'mentions.csv') if r['mention_id'] in need})
    pages.update(r['page_id'] for r in table(folder / 'data' / 'pages.csv'))
    guidelines.update({r['document_id']: r['document_key'] for r in table(folder / 'data' / 'guidelines.csv')})
c = Counter(alignment_rows=len(rows), semantic_units=len({r['semantic_unit_id'] for r in rows}))
units = {}
for r in rows:
    su = r['semantic_unit_id']
    if su not in units:
        path = a.level4 / f'{su}.json'
        units[su] = {tu['text_unit_id']: {e['entity_id']: e['surface_form'] for e in tu['entities']} for tu in json.loads(path.read_text(encoding='utf-8'))['text_units']} if path.exists() else None
    if units[su] is None:
        c['semantic unit without a JSON file'] += 1
    elif r['text_unit_id'] not in units[su]:
        c['text unit not in the JSON file'] += 1
    elif r['entity_id'] not in units[su][r['text_unit_id']]:
        c['entity not in the text unit'] += 1
    else:
        c['text unit and entity found in the JSON file'] += 1
        c['entity text equals mention text'] += units[su][r['text_unit_id']][r['entity_id']] == text[r['mention_id']]
rep = {'level4_json': dict(c)}
ok = c['text unit and entity found in the JSON file'] == c['entity text equals mention text'] == len(rows)


def read(path):
    """rdf:type, rdfs:label and ds:documentKey per subject of a step 3 file."""
    from pyoxigraph import RdfFormat, parse
    types, labels, keys = {}, {}, {}
    for t in parse(path=str(path), format=RdfFormat.N_TRIPLES, lenient=True):
        p = t.predicate.value
        if p.endswith('#type'):
            types.setdefault(t.subject.value, set()).add(t.object.value)
        elif p.endswith('#label'):
            labels.setdefault(t.subject.value, set()).add(t.object.value)
        elif p == DS + 'documentKey':
            keys.setdefault(t.subject.value, set()).add(t.object.value)
    return types, labels, keys


APART = 'entity label equals mention text apart from quotation marks, backslashes and white space'


def plain(x):
    """A text without what SDM-RDFizer changes in a literal (see README, Literals): quotation marks, backslashes, white space."""
    return ''.join(ch for ch in x if ch not in ('"', "'", '\\') and not ch.isspace())


def check(rs, types, labels, s):
    for r in rs:
        su = r['semantic_unit_id']
        s['alignment rows checked'] += 1
        s['text unit is a ds:TextUnit there'] += DS + 'TextUnit' in types.get(f'{DS}text-unit/{su}/{r["text_unit_id"]}', ())
        ent = f'{DS}entity-mention/{su}/{r["entity_id"]}'
        s['entity is a ds:ExtractedEntity there'] += DS + 'ExtractedEntity' in types.get(ent, ())
        mine, theirs = text[r['mention_id']], labels.get(ent, ())
        if mine in theirs:
            s['entity label equals mention text'] += 1
        elif plain(mine) in {plain(x) for x in theirs}:
            s[APART] += 1


def complete(s):
    return s['alignment rows checked'] == len(rows) == s['text unit is a ds:TextUnit there'] == s['entity is a ds:ExtractedEntity there'] == s['entity label equals mention text'] + s[APART]


if a.step3:
    s, by_unit = Counter(), {}
    for r in rows:
        by_unit.setdefault(r['semantic_unit_id'], []).append(r)
    for su, rs in by_unit.items():
        path = a.step3 / f'{su}.nt'
        if not path.exists():
            s['semantic units without a step 3 file'] += 1
            continue
        s['semantic units with a step 3 file'] += 1
        types, labels, _ = read(path)
        check(rs, types, labels, s)
    rep['step3_per_unit_files'] = dict(s)
    ok = ok and complete(s)
if a.merged:
    s = Counter()
    types, labels, keys = read(a.merged)
    check(rows, types, labels, s)
    s['pages of this step'] = len(pages)
    s['of them a ds:Page in step 3'] = sum(DS + 'Page' in types.get(f'{DS}page/{p}', ()) for p in pages)
    s['guideline documents of this step'] = len(guidelines)
    s['of them a ds:Guideline in step 3'] = sum(DS + 'Guideline' in types.get(f'{DS}guideline/{g}', ()) for g in guidelines)
    s['of them with ds:documentKey in step 3'] = sum(f'{DS}guideline/{g}' in keys for g in guidelines)
    s['of them with the same ds:documentKey'] = sum(keys.get(f'{DS}guideline/{g}') == {k} for g, k in guidelines.items())
    s['pages of step 3 that this step does not have'] = sum(1 for x, cs in types.items() if DS + 'Page' in cs and x[len(DS) + 5:] not in pages)
    s['guideline documents of step 3 that this step does not have'] = sum(1 for x, cs in types.items() if DS + 'Guideline' in cs and x[len(DS) + 10:] not in guidelines)
    rep['step3_merged_graph'] = dict(s)
    ok = ok and complete(s) and s['of them with ds:documentKey in step 3'] == s['of them with the same ds:documentKey']
rep['all_links_resolve'] = ok
if a.out:
    a.out.write_text(json.dumps(rep, indent=1), encoding='utf-8')
print(json.dumps(rep, indent=1))
if not ok:
    sys.exit('a link to step 3 does not resolve, see the report')
