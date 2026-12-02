"""Checks of the output of this step, document by document.

  python src/verify_output.py --runs work/runs --out output --base-ontology <ds-ontology-tables.ttl> [--db work/stage.sqlite]

For every <out>/per_document/<document id>.nt, against the CSV files in <runs>/<document id>/data and the mapping:
1. the file parses as N-Triples (strict parser); no blank node, no rdf:JSON literal, no literal that is a JSON object
   or array; no statement twice; every subject except the guideline carries the document id (so the merged file has
   no statement twice either)
2. every class and property that occurs is declared in ds-ontology-tables.ttl or in ontology/ds-ontology-page-mentions.ttl
3. the statements are exactly the statements the mapping defines for the rows of the CSV files: this script reads
   the mapping file, builds every subject, type, edge and literal from the rows itself, and compares the two sets.
   A literal must equal its cell character by character.
4. every object node is described: page mentions in the same file, concepts in <out>/concepts.nt. Text units and
   extracted entities are nodes of step 3 and are counted, not checked.
5. the domains and ranges of the extension ontology hold for every statement
6. every page mention lies on exactly one page, has a text and two offsets, and its text is as long as the span
   between the offsets; it has at most one accepted concept per terminology, and it has an accepted concept or an
   alignment
7. with --db, against the staging database: all pages of the document are there; the page mentions are exactly the
   mentions with a selected concept or an alignment; every alignment and every selected concept is there; the text
   of every page mention is the masked text of its page between the offsets (the page text with markup replaced
   by blanks)
The same (1 to 3) for <out>/concepts.nt against <runs>/_concepts/data, and the merged file must have the sum of all
lines. Writes <out>/VALIDATION.json. Needs pyoxigraph.
"""
import argparse
import csv
import json
import re
import sqlite3
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from urllib.parse import quote

from pyoxigraph import BlankNode, Literal, NamedNode, RdfFormat, parse

csv.field_size_limit(1 << 30)
STEP = Path(__file__).resolve().parent.parent
DS = 'http://digistrucmed.org/'
RDF_TYPE = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#type'
RDFS = 'http://www.w3.org/2000/01/rdf-schema#'
OWL = 'http://www.w3.org/2002/07/owl#'
XSD = 'http://www.w3.org/2001/XMLSchema#'
RR, RML = 'http://www.w3.org/ns/r2rml#', 'http://semweb.mmlab.be/ns/rml#'
STEP3 = {DS + 'inTextUnit', DS + 'alignedEntity'}                      # objects are nodes of step 3
LEXICAL = {XSD + 'integer': re.compile(r'[+-]?[0-9]+'), XSD + 'decimal': re.compile(r'[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)'), XSD + 'boolean': re.compile(r'true|false|0|1')}
CONCEPT_PROPS = {DS + 'hasAcceptedConcept', DS + 'hasAcceptedUmlsConcept'}
TEMPLATE = re.compile(r'\{([^{}]*)\}')
MAPPINGS = {'document': STEP / 'mappings' / 'mapping-page-mentions.rml.ttl', 'concepts': STEP / 'mappings' / 'mapping-concepts.rml.ttl'}


def ontology(base, extension):
    classes, props, domain, rng, sub = set(), set(), {}, {}, defaultdict(set)
    for path in (base, extension):
        for t in parse(path=str(path), format=RdfFormat.TURTLE):
            s, p, o = t.subject.value, t.predicate.value, t.object
            if p == RDF_TYPE and o.value == OWL + 'Class':
                classes.add(s)
            elif p == RDF_TYPE and o.value in (OWL + 'ObjectProperty', OWL + 'DatatypeProperty'):
                props.add(s)
            elif p == RDFS + 'subClassOf':
                sub[s].add(o.value)
            elif path == extension and p == RDFS + 'domain':
                domain[s] = o.value
            elif path == extension and p == RDFS + 'range':
                rng[s] = o.value
    closure = {}
    for c in classes | set(sub):
        out, todo = {c}, [c]
        while todo:
            for x in sub[todo.pop()]:
                if x not in out:
                    out.add(x)
                    todo.append(x)
        closure[c] = out
    return classes, props, domain, rng, closure


def mapping_rules(path):
    """The mapping as rules: [(csv file, subject template, [class], [(predicate, 'iri'|'literal', template or column, datatype)])]."""
    g = defaultdict(lambda: defaultdict(list))
    for t in parse(path=str(path), format=RdfFormat.TURTLE, base_iri='http://example.org/mapping'):
        g[t.subject][t.predicate.value].append(t.object)
    one = lambda node, p: g[node][p][0] if g[node].get(p) else None
    rules = []
    for tm in [s for s in g if g[s].get(RML + 'logicalSource')]:
        source = one(one(tm, RML + 'logicalSource'), RML + 'source').value
        sm = one(tm, RR + 'subjectMap')
        poms = []
        for pom in g[tm].get(RR + 'predicateObjectMap', []):
            om, predicate = one(pom, RR + 'objectMap'), one(pom, RR + 'predicate').value
            if one(om, RML + 'reference') is not None:
                datatype = one(om, RR + 'datatype')
                poms.append((predicate, 'literal', one(om, RML + 'reference').value, datatype.value if datatype else XSD + 'string'))
            else:
                poms.append((predicate, 'iri', one(om, RR + 'template').value, None))
        rules.append((source, one(sm, RR + 'template').value, [c.value for c in g[sm].get(RR + 'class', [])], poms))
    return rules


def fill(template, row):
    """The IRI of a template for a row, values percent-encoded as SDM-RDFizer encodes them; None if a value is empty."""
    keys = TEMPLATE.findall(template)
    if any(row[k] == '' for k in keys):
        return None
    return TEMPLATE.sub(lambda m: quote(row[m.group(1)], safe='_-.~:@=+%', encoding='utf-8'), template)


def expected_statements(folder, rules):
    out = set()
    for source, subject, classes, poms in rules:
        with open(folder / source, encoding='utf-8', newline='') as f:
            for row in csv.DictReader(f):
                s = fill(subject, row)
                if s is None:
                    continue
                for c in classes:
                    out.add((s, RDF_TYPE, c, None))
                for predicate, kind, spec, datatype in poms:
                    if kind == 'iri':
                        o = fill(spec, row)
                        if o is not None:
                            out.add((s, predicate, o, None))
                    elif row[spec] != '':
                        out.add((s, predicate, row[spec], datatype))
    return out


def table(path):
    with open(path, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def verify(job):
    nt, folder, name, base, concepts_csv, db_path = job
    classes, props, domain, rng, closure = ontology(base, STEP / 'ontology' / 'ds-ontology-page-mentions.ttl')
    problems = Counter()

    def need(ok, text, n=1):
        if not ok:
            problems[text] += n

    concept_class = {}
    if concepts_csv:
        for r in table(concepts_csv):
            concept_class[f"{DS}{r['concept_ns']}/{quote(r['code'], safe='_-.~:@=+%')}"] = DS + r['concept_class']
    per_pred, types, subjects, obj_nodes, actual = Counter(), defaultdict(set), set(), defaultdict(set), set()
    n = 0
    for t in parse(path=str(nt), format=RdfFormat.N_TRIPLES):
        n += 1
        s, p, o = t.subject, t.predicate.value, t.object
        need(isinstance(s, NamedNode), 'a blank node subject')
        if name != '_concepts' and not s.value.startswith(DS + 'guideline/'):
            need(name in s.value, 'a subject without the document id')
        subjects.add(s.value)
        per_pred[p] += 1
        if isinstance(o, NamedNode):
            key = (s.value, p, o.value, None)
            if p == RDF_TYPE:
                types[s.value].add(o.value)
            else:
                obj_nodes[p].add(o.value)
        else:
            need(isinstance(o, Literal) and not isinstance(o, BlankNode), 'a blank node object')
            key = (s.value, p, o.value, o.datatype.value)
            need(o.language is None, f'a language tag under {p}')
            need(o.datatype.value != 'http://www.w3.org/1999/02/22-rdf-syntax-ns#JSON', f'rdf:JSON literal under {p}')
            rx = LEXICAL.get(o.datatype.value)
            need(rx is None or rx.fullmatch(o.value) is not None, f'a literal with an invalid lexical form under {p}')
            v = o.value.strip()
            if v[:1] in '{[' and v[-1:] in '}]':
                try:
                    json.loads(v)
                    need(False, f'a literal that is JSON under {p}')
                except ValueError:
                    pass
        need(key not in actual, 'a statement twice')
        actual.add(key)
    used_classes = {c for cs in types.values() for c in cs}
    undeclared = sorted((set(per_pred) - props - {RDF_TYPE, RDFS + 'label'}) | (used_classes - classes))
    need(not undeclared, f'terms not declared in the ontology files: {undeclared}')

    # 3. the output is the mapping applied to the CSV rows
    expected = expected_statements(folder, mapping_rules(MAPPINGS['concepts' if name == '_concepts' else 'document']))
    missing, unexpected = expected - actual, actual - expected
    need(not missing, 'statements the mapping defines that are not in the output', len(missing))
    need(not unexpected, 'statements in the output that the mapping does not define', len(unexpected))
    examples = {'missing': [list(x) for x in sorted(missing, key=str)[:3]], 'unexpected': [list(x) for x in sorted(unexpected, key=str)[:3]]}

    undescribed = Counter()
    for p, nodes in obj_nodes.items():
        if p in STEP3:
            continue
        known = set(concept_class) if p in CONCEPT_PROPS else subjects
        undescribed[p.replace(DS, 'ds:')] += len(nodes - known)
    need(not +undescribed, f'object nodes without description: {dict(+undescribed)}')
    violations = Counter()
    label, start, end, text, pages_of, accepted, aligned = {}, {}, {}, {}, defaultdict(set), defaultdict(list), set()
    for s, p, o, datatype in actual:
        if p in domain and not any(domain[p] in closure.get(c, ()) for c in types.get(s, ())):
            violations[p.replace(DS, 'ds:') + ' domain'] += 1
        if p in rng and p not in STEP3:
            if rng[p].startswith(DS):
                cs = {concept_class[o]} if o in concept_class else types.get(o, ())
                if datatype is not None or not any(rng[p] in closure.get(c, ()) for c in cs):
                    violations[p.replace(DS, 'ds:') + ' range'] += 1
            elif datatype != rng[p]:
                violations[p.replace(DS, 'ds:') + ' range'] += 1
        if p == RDFS + 'label':
            label[s] = o
        elif p == DS + 'charStart':
            start[s] = int(o)
        elif p == DS + 'charEnd':
            end[s] = int(o)
        elif p == DS + 'pageText':
            text[s] = o
        elif p == DS + 'hasPageMention':
            pages_of[o].add(s)
        elif p in CONCEPT_PROPS:
            accepted[s].append(concept_class.get(o))
        elif p == DS + 'alignedEntity':
            aligned.add(s)
    need(not violations, f'domain or range violations: {dict(violations)}')
    rep = {'name': name, 'statements': n, 'per_property': dict(per_pred), 'classes': {c: sum(1 for cs in types.values() if c in cs) for c in used_classes},
           'text_units_linked': len(obj_nodes.get(DS + 'inTextUnit', ())), 'entities_linked': len(obj_nodes.get(DS + 'alignedEntity', ())),
           'statements_compared_with_the_mapping': len(expected)}
    if name != '_concepts':
        # 6. the page mentions
        mentions = [s for s, cs in types.items() if DS + 'PageMention' in cs]
        page_of = {m: next(iter(ps)) for m, ps in pages_of.items() if len(ps) == 1}
        need(all(m in page_of for m in mentions), 'a page mention that is not on exactly one page')
        need(all(m in label and m in start and m in end for m in mentions), 'a page mention without text or offsets')
        need(all(len(label.get(m, '')) == end.get(m, 0) - start.get(m, 0) for m in mentions), 'a page mention whose text is not as long as its span')
        need(all(len(cs) == len(set(cs)) for cs in accepted.values()), 'a page mention with two accepted concepts of one terminology')
        need(all(m in accepted or m in aligned for m in mentions), 'a page mention without accepted concept and without alignment')
        span = lambda m: text.get(page_of.get(m), '')[start.get(m, 0):end.get(m, 0)]
        rep['mentions_whose_text_is_the_page_text_between_the_offsets'] = sum(1 for m in mentions if label.get(m) == span(m))
        rep['mentions_with_accepted_concept'] = sum(1 for m in mentions if m in accepted)
        rep['mentions_with_alignment'] = sum(1 for m in mentions if m in aligned)
        # 7. against the staging database
        if db_path:
            db = sqlite3.connect(f'file:{Path(db_path).as_posix()}?mode=ro', uri=True)
            lo, hi = name + '_p', name + '_q'
            pg = db.execute('SELECT count(DISTINCT page) FROM page_no WHERE page >= ? AND page < ?', (lo, hi)).fetchone()[0]
            al = db.execute('SELECT count(*) FROM align WHERE page >= ? AND page < ?', (lo, hi)).fetchone()[0]
            sel = db.execute("SELECT count(*) FROM occ_query o JOIN ls_status l ON l.query = o.v WHERE l.v = 'selected_top1' AND o.page >= ? AND o.page < ?", (lo, hi)).fetchone()[0]
            m = db.execute("""SELECT count(*) FROM occ_query o WHERE o.page >= ? AND o.page < ? AND
                              (EXISTS (SELECT 1 FROM ls_status l WHERE l.query = o.v AND l.v = 'selected_top1')
                               OR EXISTS (SELECT 1 FROM align a WHERE a.page = o.page AND a.n = o.n))""", (lo, hi)).fetchone()[0]
            rep['database'] = {'pages': pg, 'page mentions': m, 'alignments': al, 'selected concepts': sel}
            got = (per_pred[DS + 'pageId'], per_pred[DS + 'hasPageMention'], per_pred[DS + 'alignedEntity'],
                   per_pred[DS + 'hasAcceptedConcept'] + per_pred[DS + 'hasAcceptedUmlsConcept'])
            need((pg, m, al, sel) == got, f'the output differs from the staging database: {(pg, m, al, sel)} against {got}')
            masked = dict(db.execute('SELECT page, v FROM page_masked WHERE page >= ? AND page < ?', (lo, hi)))
            ok = sum(1 for x in mentions if label.get(x) == masked.get(page_of.get(x, '')[len(DS + 'page/'):], '')[start.get(x, 0):end.get(x, 0)])
            rep['mentions_whose_text_is_the_masked_page_text_between_the_offsets'] = ok
            need(ok == len(mentions), 'page mentions whose text is not the masked page text between the offsets', len(mentions) - ok)
            need(all(len(masked.get(p[len(DS + 'page/'):], '')) == len(t) for p, t in text.items()), 'a page whose masked text has another length than its text')
    rep['problems'] = dict(problems)
    if missing or unexpected:
        rep['examples'] = examples
    return rep


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--runs', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--base-ontology', type=Path, required=True)
    ap.add_argument('--db', type=Path)
    ap.add_argument('--workers', type=int, default=4)
    a = ap.parse_args()
    concepts_csv = a.runs / '_concepts' / 'data' / 'concepts.csv'
    files = sorted((a.out / 'per_document').glob('*.nt'), key=lambda p: -p.stat().st_size)
    jobs = [(nt, a.runs / nt.stem, nt.stem, a.base_ontology, concepts_csv, a.db) for nt in files]
    jobs.append((a.out / 'concepts.nt', a.runs / '_concepts', '_concepts', a.base_ontology, None, None))
    with ProcessPoolExecutor(a.workers) as pool:
        reps = sorted(pool.map(verify, jobs), key=lambda r: r['name'])
    total, classes, db, extra = Counter(), Counter(), Counter(), Counter()
    for r in reps:
        total.update(r['per_property'])
        classes.update(r['classes'])
        db.update(r.get('database', {}))
        extra.update({k: r[k] for k in ('statements_compared_with_the_mapping', 'mentions_whose_text_is_the_masked_page_text_between_the_offsets',
                                        'mentions_whose_text_is_the_page_text_between_the_offsets', 'mentions_with_accepted_concept',
                                        'mentions_with_alignment', 'text_units_linked', 'entities_linked') if k in r})
    statements = sum(r['statements'] for r in reps)
    merged = a.out / 'knowledge_graph_page_mentions.nt'
    lines = 0
    if merged.exists():
        with open(merged, 'rb') as f:
            while data := f.read(1 << 24):
                lines += data.count(b'\n')
    problems = {r['name']: {**r['problems'], **({'examples': r['examples']} if 'examples' in r else {})} for r in reps if r['problems']}
    if lines != statements:
        problems['merged file'] = {f'{lines} lines, {statements} statements in the single files': 1}
    alignments, aligned = a.out / 'page_mention_alignments.nt', 0
    if alignments.exists():
        with open(alignments, 'rb') as f:
            aligned = sum(1 for _ in f)
        want = sum(total[DS + x] for x in ('inTextUnit', 'alignedEntity'))
        if aligned != want:
            problems['alignment file'] = {f'{aligned} lines, {want} alignment statements in the single files': 1}
    extra['lines_of_alignment_file'] = aligned
    short = lambda d: {k.replace(DS, 'ds:').replace(RDFS, 'rdfs:').replace(RDF_TYPE, 'rdf:type'): v for k, v in sorted(d.items(), key=lambda kv: -kv[1])}
    rep = {'files_checked': len(reps), 'documents': len(reps) - 1, 'statements': statements, 'lines_of_merged_file': lines, **extra,
           'statements_per_property': short(total), 'resources_per_class': short(classes), 'staging_database': dict(db), 'problems': problems}
    (a.out / 'VALIDATION.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    print(json.dumps(rep, indent=1))
    if problems:
        raise SystemExit('problems found, see VALIDATION.json')


if __name__ == '__main__':
    main()
