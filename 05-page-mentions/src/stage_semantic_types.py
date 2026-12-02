"""CSV sources for the UMLS semantic types of the concepts (the "types" of a candidate in the EER diagram).

  python src/stage_semantic_types.py --runs work/runs --tree umls_semantic_type_tree.tsv
         [--mrsty 2026AA=<META/MRSTY.RRF>] [--kb 2022AB=umls_2022_ab_cat0129.jsonl] [--mrsty 2017AA=<MRSTY.RRF>]

Our linking (UMLS 2026AA) stored the CUI and the name of a concept, not its semantic types. They are added here by
CUI, for the UMLS concepts in <runs>/_concepts/data/concepts_umls.csv, from one or more UMLS sources:

--mrsty RELEASE=FILE   MRSTY.RRF of a licensed UMLS release (CUI|TUI|STN|STY|ATUI|CVF|)
--kb RELEASE=FILE      the knowledge base of the scispaCy entity linker (one JSON object per line with concept_id and
                       types); public: https://ai2-s2-scispacy.s3-us-west-2.amazonaws.com/data/kbs/2023-04-23/umls_2022_ab_cat0129.jsonl
                       (UMLS 2022AB restricted to the source categories 0, 1, 2 and 9)
--tree FILE            the list of the semantic types (name, TUI, depth), for the names; public:
                       https://ai2-s2-scispacy.s3-us-west-2.amazonaws.com/data/umls_semantic_type_tree.tsv

A concept takes its types from the newest release that has it (releases compare as year and AA/AB), and nothing is
mixed: all types of a concept come from one source. The release of our linking, 2026AA, covers every concept; older
releases do not have the CUIs created after them.

Writes into <runs>/_concepts/data: concept_types.csv (concept_ns, code, tui) and semantic_types.csv (tui, name); and
<runs>/_concepts/semantic_types_counts.json, which says which source each concept took its types from, how many of the
selected UMLS concepts of the mentions have a type, and how far the sources agree where they overlap.
Needs Python 3.11+. No other package.
"""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

csv.field_size_limit(1 << 30)
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--runs', type=Path, required=True)
ap.add_argument('--tree', type=Path, required=True)
ap.add_argument('--mrsty', action='append', default=[], metavar='RELEASE=FILE')
ap.add_argument('--kb', action='append', default=[], metavar='RELEASE=FILE')
a = ap.parse_args()
specs = [('mrsty', *s.split('=', 1)) for s in a.mrsty] + [('kb', *s.split('=', 1)) for s in a.kb]
if not specs:
    ap.error('give at least one --mrsty or --kb')
specs.sort(key=lambda s: s[1], reverse=True)                               # newest release first

data = a.runs / '_concepts' / 'data'
with open(data / 'concepts_umls.csv', encoding='utf-8', newline='') as f:
    ours = {r['code']: r['concept_ns'] for r in csv.DictReader(f)}
names = {}
for line in a.tree.read_text(encoding='utf-8').splitlines():
    name, tui, level = line.split('\t')
    if tui.strip().startswith('T'):
        names[tui.strip()] = name.strip()

per_source = []                                                            # (label, {cui: set of TUIs})
for kind, release, path in specs:
    found = {}
    with open(path, encoding='utf-8') as f:
        if kind == 'kb':
            label = f'UMLS {release}, scispaCy knowledge base {Path(path).stem}'
            for line in f:
                line = line.strip().rstrip(',')
                if line.startswith('{'):
                    j = json.loads(line)
                    if j['concept_id'] in ours:
                        found[j['concept_id']] = set(j['types'])
        else:
            label = f'UMLS {release}, MRSTY.RRF'
            for line in f:
                cui, tui = line.split('|')[:2]
                if cui in ours:
                    found.setdefault(cui, set()).add(tui)
    per_source.append((label, found))

types, source = {}, {}
for label, found in per_source:
    for cui, tuis in found.items():
        if cui not in types:
            types[cui], source[cui] = sorted(tuis), label
agreement = {}
for i, (l1, f1) in enumerate(per_source):
    for l2, f2 in per_source[i + 1:]:
        both = set(f1) & set(f2)
        agreement[f'{l1} | {l2}'] = {'concepts_in_both': len(both), 'same_types': sum(f1[c] == f2[c] for c in both)}

used = sorted({t for ts in types.values() for t in ts})
unknown = [t for t in used if t not in names]
if unknown:
    raise SystemExit(f'semantic types without a name in the type list: {unknown}')
rows = Counter()
with open(data / 'concept_types.csv', 'w', encoding='utf-8', newline='') as f1, open(data / 'semantic_types.csv', 'w', encoding='utf-8', newline='') as f3:
    w1, w3 = (csv.writer(f, lineterminator='\n') for f in (f1, f3))
    w1.writerow(['concept_ns', 'code', 'tui'])
    w3.writerow(['tui', 'name'])
    for cui in sorted(types):
        for tui in types[cui]:
            w1.writerow([ours[cui], cui, tui])
            rows['concept_types'] += 1
    for tui in used:
        w3.writerow([tui, names[tui]])
        rows['semantic_types'] += 1

use = Counter()                                                           # how much of the linking the typed concepts cover
for folder in sorted(p for p in a.runs.iterdir() if p.is_dir() and p.name != '_concepts'):
    with open(folder / 'data' / 'accepted_umls.csv', encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f):
            use['selected UMLS concepts of mentions'] += 1
            use['selected UMLS concepts of mentions with semantic type'] += r['code'] in types
rep = {'sources_in_order': [l for l, _ in per_source], 'use': dict(use), 'umls_concepts': len(ours), 'umls_concepts_with_semantic_type': len(types),
       'umls_concepts_without_semantic_type': len(ours) - len(types), 'concepts_per_source': dict(Counter(source.values())),
       'agreement_where_sources_overlap': agreement, 'semantic_types_used': len(used), 'rows': dict(rows),
       'types_per_concept': dict(sorted(Counter(len(t) for t in types.values()).items()))}
(a.runs / '_concepts' / 'semantic_types_counts.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
counts = a.runs / '_concepts' / 'staging_counts.json'
if counts.exists():
    merged = json.loads(counts.read_text(encoding='utf-8'))
    merged.update(rows)
    counts.write_text(json.dumps(merged, indent=1), encoding='utf-8')
print(json.dumps(rep, indent=1))
