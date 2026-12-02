"""Staging tables for the RML mappings of the pages, the page mentions and their concepts.

  python src/stage_from_graph.py extract --nq guidelineKG_final_28_10.nq.gz --db work/stage.sqlite [--workers 4]
  python src/stage_from_graph.py csv --db work/stage.sqlite --out work/runs [--workers 4] [--document <document id> ...]

extract   reads the graph file once and stores what the mappings need in an SQLite file: the guideline documents with
          their metadata, the pages with their text, the page mentions with their character offsets and text, the
          result of linking each mention to each terminology (the status and the concept in effect), the catalogue
          entries of the concepts, and the alignment of a mention with a Level-4 entity (the identifiers are read out
          of the JSON literal the graph keeps them in).
csv       writes the tables as CSV files, the sources of the two mappings: one folder per guideline document
          (<out>/<document id>/data) and one for the concepts (<out>/_concepts/data). It also checks the staging
          tables against each other (see CHECKS) and stops if a check fails.

What goes into the tables is the result of the linking, not the way to it:
  - a mention is linked to a concept of a terminology where the linking selected exactly one concept (link status
    selected_top1). Retrieved candidates, ranks, scores, unconfirmed candidates and the single decisions with their
    reasons stay in the source graph;
  - a mention is kept if it has at least one selected concept or is aligned with an extracted entity of step 3. A
    span of text without either connects nothing in the graph;
  - of a guideline document, the facts about the document (title, year, issuing body, ...) are kept; how they were
    obtained is not.

Needs Python 3.11+. No other package.
"""
import argparse
import ast
import csv
import gzip
import json
import re
import sqlite3
import sys
import time
from collections import Counter, deque
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

csv.field_size_limit(1 << 30)
M, F, Y = rb'urn:mhh:integration:20261011:', rb'urn:mhh:final:20261016:', rb'urn:mhh:final:20261028:'
OCC = rb'^<' + M + rb'occurrence:([^>%]*)%3A([0-9]+)> <'
LS = rb'^<' + F + rb'link-set:query:([0-9a-f]+):([a-z]+)> <'
PAGE = rb'^<http://digistrucmed.org/page/([^>]*)> <'
DOC = rb'^<http://digistrucmed.org/guideline/([^>]*)> <'
CAT = rb'<' + M + rb'catalogue-entry:([^>]*)>'
INT = rb'"([0-9]+)"\^\^<http://www.w3.org/2001/XMLSchema#integer>'
STR = rb'"((?:[^"\\]|\\.)*)"'
END = rb' <[^>]*> \.\r?$'
JSON_END = rb'\^\^<http://www.w3.org/1999/02/22-rdf-syntax-ns#JSON>' + END
RX = {k: re.compile(v) for k, v in {
    'occ_start': OCC + M + rb'charStart> ' + INT + END,
    'occ_end': OCC + M + rb'charEnd> ' + INT + END,
    'occ_query': OCC + M + rb'ofQuery> <' + M + rb'query:([0-9a-f]+)>' + END,
    'align': OCC + M + rb'alignmentEvidence> ' + STR + JSON_END,
    'q_surface': rb'^<' + M + rb'query:([0-9a-f]+)> <' + F + rb'surfaceForm> ' + STR + END,
    'ls_status': LS + F + rb'linkStatus> ' + STR + END,
    'eff': LS + F + rb'effectiveConcept> ' + CAT + END,
    'c_code': rb'^' + CAT + rb' <' + F + rb'code> ' + STR + END,
    'c_term': rb'^' + CAT + rb' <' + F + rb'terminologySource> ' + STR + END,
    'c_label': rb'^' + CAT + rb' <http://www.w3.org/2000/01/rdf-schema#label> ' + STR + END,
    'page_doc': DOC + rb'http://digistrucmed.org/hasPage> <http://digistrucmed.org/page/([^>]*)>' + END,
    'page_no': PAGE + M + rb'technicalPageNumber> ' + INT + END,
    'page_text': PAGE + M + rb'originalOcr> ' + STR + END,
    'page_masked': PAGE + M + rb'maskedOcr> ' + STR + END,
    'doc_meta': DOC + Y + rb'([A-Za-z]+)> ' + STR + rb'(?:\^\^<[^>]*>)?' + END,
}.items()}
SUBJECTS = (b'<' + M + b'occurrence:', b'<' + M + b'query:', b'<' + F + b'link-set:query:', b'<' + M + b'catalogue-entry:',
            b'<http://digistrucmed.org/guideline/', b'<http://digistrucmed.org/page/')     # a line of interest starts with one of these
BY_PREDICATE = {}                                                                          # predicate -> the patterns to try on the line
for _k, _p in {'occ_start': M + b'charStart', 'occ_end': M + b'charEnd', 'occ_query': M + b'ofQuery', 'align': M + b'alignmentEvidence',
               'q_surface': F + b'surfaceForm', 'ls_status': F + b'linkStatus', 'eff': F + b'effectiveConcept', 'c_code': F + b'code',
               'c_term': F + b'terminologySource', 'c_label': b'http://www.w3.org/2000/01/rdf-schema#label', 'page_doc': b'http://digistrucmed.org/hasPage',
               'page_no': M + b'technicalPageNumber', 'page_text': M + b'originalOcr', 'page_masked': M + b'maskedOcr'}.items():
    BY_PREDICATE.setdefault(_p, []).append(_k)
ESC = re.compile(r'\\(u[0-9A-Fa-f]{4}|U[0-9A-Fa-f]{8}|[tbnrf"\'\\])')
ESC_MAP = {'t': '\t', 'b': '\b', 'n': '\n', 'r': '\r', 'f': '\f', '"': '"', "'": "'", '\\': '\\'}
TEXT = {'q_surface', 'ls_status', 'c_code', 'c_term', 'c_label', 'page_text', 'page_masked', 'doc_meta'}   # last column is an N-Triples string
COLS = {'occ_start': 'page, n INT, v INT', 'occ_end': 'page, n INT, v INT', 'occ_query': 'page, n INT, v',
        'align': 'page, n INT, su, tu, ent', 'q_surface': 'query, v', 'ls_status': 'query, term, v',
        'eff': 'query, term, concept', 'c_code': 'concept, v', 'c_term': 'concept, v', 'c_label': 'concept, v',
        'page_doc': 'doc, page', 'page_no': 'page, v INT', 'page_text': 'page, v', 'page_masked': 'page, v', 'doc_meta': 'doc, key, v'}
INDEX = ['occ_query(v)', 'occ_query(page, n)', 'occ_start(page, n)', 'occ_end(page, n)', 'q_surface(query)', 'ls_status(query, term)',
         'eff(query, term)', 'align(page, n)', 'page_doc(page)', 'page_no(page)', 'page_text(page)', 'page_masked(page)', 'doc_meta(doc)']
SELECTED = 'selected_top1'                                                                 # the link status of a link with one selected concept
CLASS = {'umls': 'UMLSConcept', 'wikidata': 'WikidataEntity', 'snomed': 'SnomedConcept', 'mesh': 'MeshConcept', 'rxnorm': 'RxNormConcept', 'loinc': 'LoincConcept'}


def literal(text):
    return ESC.sub(lambda m: ESC_MAP.get(m.group(1)) or chr(int(m.group(1)[1:], 16)), text)


def work(chunk):
    """The rows of one piece of the file, per table. A line is looked at if its subject is of a kind we read; its
    predicate then says which pattern applies."""
    found = {}
    for line in chunk.split(b'\n'):
        if not line.startswith(SUBJECTS):
            continue
        i = line.find(b'> <')
        predicate = line[i + 3:line.find(b'>', i + 3)]
        keys = BY_PREDICATE.get(predicate) or (('doc_meta',) if predicate.startswith(Y) else ())
        for k in keys:
            m = RX[k].match(line)
            if m:
                found.setdefault(k, []).append(tuple(x.decode('utf-8') for x in m.groups()))
    out = {}
    for k, rows in found.items():
        if k in TEXT:
            rows = [r[:-1] + (literal(r[-1]),) for r in rows]
        elif k == 'align':
            fixed = []
            for page, n, raw in rows:
                j = json.loads(literal(raw))
                fixed.append((page, n, j['semantic_unit_id'], j['text_unit_id'], j['entity_id']))
            rows = fixed
        out[k] = rows
    return out


def extract(a):
    a.db.parent.mkdir(parents=True, exist_ok=True)
    if a.db.exists():
        a.db.unlink()
    db = sqlite3.connect(a.db)
    db.execute('PRAGMA journal_mode=OFF')
    db.execute('PRAGMA synchronous=OFF')
    for k, cols in COLS.items():
        db.execute(f'CREATE TABLE {k} ({cols})')
    counts = dict.fromkeys(COLS, 0)
    t0 = time.time()

    def take(res):
        for k, rows in res.items():
            db.executemany(f'INSERT INTO {k} VALUES ({",".join("?" * len(rows[0]))})', rows)
            counts[k] += len(rows)

    with gzip.open(a.nq, 'rb') as f, ProcessPoolExecutor(a.workers) as pool:
        pending, n = deque(), 0
        while data := f.read(4 << 20):
            if not data.endswith(b'\n'):
                data += f.readline()
            pending.append(pool.submit(work, data))
            n += 1
            if len(pending) >= a.workers + 2:
                take(pending.popleft().result())
            if n % 500 == 0:
                print(f'{n * 4 / 1024:.1f} GB read, {time.time() - t0:.0f} s', flush=True)
        while pending:
            take(pending.popleft().result())
    db.commit()
    for k, spec in enumerate(INDEX):
        db.execute(f'CREATE INDEX i{k} ON {spec}')
    db.commit()
    (a.db.parent / 'extract_counts.json').write_text(json.dumps(counts, indent=1), encoding='utf-8')
    print(json.dumps(counts), f'{time.time() - t0:.0f} s')


META = {'documentKey': 'document_key', 'title': 'title', 'year': 'year', 'issuingBody': 'issuing_body', 'documentType': 'document_type',
        'firstAuthor': 'first_author', 'doi': 'doi', 'topic': 'topic', 'updatesText': 'updates_text'}   # property of the 28 October layer -> column
NOT_MAPPED = {'metadataEvidence', 'pageCount'}     # how the metadata were obtained, and a number the ds:hasPage edges already give
PER_DOCUMENT = {'guidelines': ['document_id', *META.values()],
                'guideline_languages': ['document_id', 'language'],
                'pages': ['page_id', 'document_id', 'page_number', 'page_text'],
                'mentions': ['mention_id', 'page_id', 'char_start', 'char_end', 'text'],
                'alignments': ['mention_id', 'semantic_unit_id', 'text_unit_id', 'entity_id'],
                'accepted_umls': ['mention_id', 'concept_ns', 'code'],
                'accepted': ['mention_id', 'concept_ns', 'code']}
# concepts: all concepts (read by verify_output.py); one table per way a concept is mapped (mapping-concepts.rml.ttl)
CONCEPTS = {'concepts': ['concept_ns', 'code', 'concept_class', 'label'], 'concepts_umls': ['concept_ns', 'code', 'label'],
            'concepts_wikidata': ['concept_ns', 'code', 'label'], 'concepts_coded': ['concept_ns', 'code', 'concept_class', 'label']}
CHECKS = """Checks of the csv step (a failed check stops the step; the counts are in <out>/staging_counts.json):
  every page has a page number, a text, a masked text of the same length and a guideline document
  the text of a mention equals the masked page text between its offsets (the masked text is the page text with
    markup replaced by blanks; the mentions were detected on it, so the offsets hold for the page text as well)
  a link with the status selected_top1 has exactly one concept, and that concept is a catalogue entry
  a mention has at most one link per terminology
  every metadata property of a guideline document is mapped or named in NOT_MAPPED"""


def concept_ns(term):
    """The path of a concept IRI, http://digistrucmed.org/<path>/<code>. UMLS and Wikidata identifiers follow step 2
    of the source graph (entity/<id>); the other terminologies get a path of their own, because their codes are not
    unique across terminologies."""
    return 'entity' if term in ('umls', 'wikidata') else term


class Tables:
    """The CSV files of one RDFizer run, in <folder>/data."""

    def __init__(self, folder, spec):
        self.folder = folder
        (folder / 'data').mkdir(parents=True, exist_ok=True)
        self.files = {name: open(folder / 'data' / f'{name}.csv', 'w', encoding='utf-8', newline='') for name in spec}
        self.writers = {name: csv.writer(f, lineterminator='\n') for name, f in self.files.items()}
        self.rows = dict.fromkeys(spec, 0)
        for name, header in spec.items():
            self.writers[name].writerow(header)

    def add(self, name, row):
        self.writers[name].writerow(row)
        self.rows[name] += 1

    def close(self):
        for f in self.files.values():
            f.close()
        (self.folder / 'staging_counts.json').write_text(json.dumps(self.rows, indent=1), encoding='utf-8')
        return self.rows


_db = _cat = None


def _open(db_path):
    """Per process: the database and the catalogue (concept key -> terminology, code)."""
    global _db, _cat
    if _db is None:
        _db = sqlite3.connect(f'file:{Path(db_path).as_posix()}?mode=ro', uri=True)
        term = dict(_db.execute('SELECT concept, v FROM c_term'))
        _cat = {c: (term[c], code) for c, code in _db.execute('SELECT concept, v FROM c_code')}
    return _db


def write_document(job):
    """The CSV files of one guideline document. Returns (row counts, concept keys used, check counters)."""
    db_path, out, doc = job
    db = _open(db_path)
    t, used, chk = Tables(Path(out) / doc, PER_DOCUMENT), set(), Counter()

    meta = dict(db.execute('SELECT key, v FROM doc_meta WHERE doc=?', (doc,)).fetchall())
    chk['guideline metadata properties this step does not know'] += len(set(meta) - set(META) - NOT_MAPPED - {'language'})
    t.add('guidelines', [doc, *(meta.get(k, '') for k in META)])
    chk['documents without a title'] += 'title' not in meta
    language = meta.get('language', '')
    for x in (ast.literal_eval(language) if language.startswith('[') else [language] if language else []):
        t.add('guideline_languages', [doc, x])
    pages = [p for (p,) in db.execute('SELECT DISTINCT page FROM page_no WHERE page >= ? AND page < ? ORDER BY page', (doc + '_p', doc + '_q'))
             if p.rsplit('_p', 1)[0] == doc]
    for page in pages:
        no = db.execute('SELECT v FROM page_no WHERE page=?', (page,)).fetchone()
        text = db.execute('SELECT v FROM page_text WHERE page=?', (page,)).fetchone()
        masked = db.execute('SELECT v FROM page_masked WHERE page=?', (page,)).fetchone()
        owner = {d for (d,) in db.execute('SELECT doc FROM page_doc WHERE page=?', (page,))}
        chk['pages'] += 1
        chk['pages without a text statement'] += text is None
        chk['pages of another or no guideline'] += owner != {doc}
        text, masked = text[0] if text else '', masked[0] if masked else ''
        chk['pages whose masked text has another length than the text'] += len(masked) != len(text)
        t.add('pages', [page, doc, no[0], text])
        rows = db.execute("""SELECT q.n, q.v, s.v, e.v, t.v FROM occ_query q JOIN occ_start s ON s.page=q.page AND s.n=q.n
                             JOIN occ_end e ON e.page=q.page AND e.n=q.n LEFT JOIN q_surface t ON t.query=q.v
                             WHERE q.page=? ORDER BY q.n""", (page,)).fetchall()
        for n, query, start, end, surface in rows:
            mid = f'{page}_m{n:04d}'
            surface = surface if surface is not None else ''
            chk['mentions detected on the pages'] += 1
            aligned = db.execute('SELECT su, tu, ent FROM align WHERE page=? AND n=?', (page, n)).fetchall()
            status = db.execute('SELECT term, v FROM ls_status WHERE query=? ORDER BY term', (query,)).fetchall()
            chk['mentions with two links of one terminology'] += len({term for term, _ in status}) != len(status)
            eff = {}
            for term, c in db.execute('SELECT term, concept FROM eff WHERE query=?', (query,)):
                eff.setdefault(term, set()).add(c)
            selected = {}
            for term, v in status:
                if v != SELECTED:
                    continue
                concepts = eff.get(term, set())
                chk['selected links with another number of concepts than one'] += len(concepts) != 1
                chk['selected concepts that are no catalogue entry'] += sum(1 for c in concepts if c not in _cat)
                if len(concepts) == 1 and next(iter(concepts)) in _cat:
                    selected[term] = next(iter(concepts))
            if not selected and not aligned:
                chk['mentions left out: no selected concept and no alignment'] += 1
                continue
            chk['mentions'] += 1
            chk['mentions kept for their alignment only'] += not selected
            chk['mentions whose text is not the masked page text between the offsets'] += masked[start:end] != surface
            chk['mentions whose text is also the page text between the offsets'] += text[start:end] == surface
            t.add('mentions', [mid, page, start, end, surface])
            for su, tu, ent in aligned:
                t.add('alignments', [mid, su, tu, ent])
            for term, key in sorted(selected.items()):
                used.add(key)
                chk[f'selected concepts of the mentions, {term}'] += 1
                t.add('accepted_umls' if term == 'umls' else 'accepted', [mid, concept_ns(term), _cat[key][1]])
    return t.close(), used, chk


def write_csv(a):
    """One folder per guideline document (<out>/<document id>/data/*.csv) and one for the concepts (<out>/_concepts)."""
    db = sqlite3.connect(f'file:{a.db.as_posix()}?mode=ro', uri=True)
    docs = sorted({p.rsplit('_p', 1)[0] for (p,) in db.execute('SELECT DISTINCT page FROM page_no')})
    if a.document:
        docs = [d for d in docs if d in a.document]
    total, used, chk, t0 = dict.fromkeys(PER_DOCUMENT, 0), set(), Counter(), time.time()
    with ProcessPoolExecutor(a.workers) as pool:
        for k, (rows, keys, c) in enumerate(pool.map(write_document, [(str(a.db), str(a.out), d) for d in docs]), 1):
            for name, v in rows.items():
                total[name] += v
            used |= keys
            chk.update({name: int(v) for name, v in c.items()})
            if k % 20 == 0 or k == len(docs):
                print(f'{k} of {len(docs)} documents, {time.time() - t0:.0f} s', flush=True)
    _open(a.db)
    label = dict(db.execute('SELECT concept, v FROM c_label'))
    concepts = Tables(a.out / '_concepts', CONCEPTS)
    for key in sorted(used):
        term, code = _cat[key]
        chk[f'concepts, {term}'] += 1
        chk['concepts without a name'] += key not in label
        concepts.add('concepts', [concept_ns(term), code, CLASS[term], label.get(key, '')])
        if term in ('umls', 'wikidata'):
            concepts.add(f'concepts_{term}', [concept_ns(term), code, label.get(key, '')])
        else:
            concepts.add('concepts_coded', [concept_ns(term), code, CLASS[term], label.get(key, '')])
    total.update(concepts.close())
    total['documents'] = len(docs)
    counted = ('documents', 'documents without a title', 'pages', 'mentions', 'mentions detected on the pages', 'mentions kept for their alignment only',
               'mentions left out: no selected concept and no alignment', 'mentions whose text is also the page text between the offsets',
               'concepts without a name')
    failed = {k: v for k, v in chk.items() if v and k not in counted and not k.startswith(('selected concepts of the mentions, ', 'concepts, '))}
    rep = {**total, 'checks': {k: chk[k] for k in sorted(chk)}, 'failed_checks': failed}
    (a.out / 'staging_counts.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    print(json.dumps(rep, indent=1))
    if failed:
        sys.exit(f'staging checks failed: {failed}')


def main():
    ap = argparse.ArgumentParser(description=__doc__ + '\n' + CHECKS, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='step', required=True)
    e = sub.add_parser('extract')
    e.add_argument('--nq', type=Path, required=True)
    e.add_argument('--db', type=Path, required=True)
    e.add_argument('--workers', type=int, default=4)
    c = sub.add_parser('csv')
    c.add_argument('--db', type=Path, required=True)
    c.add_argument('--out', type=Path, required=True)
    c.add_argument('--workers', type=int, default=4)
    c.add_argument('--document', action='append', help='document id; repeat for several (default: all)')
    a = ap.parse_args()
    extract(a) if a.step == 'extract' else write_csv(a)


if __name__ == '__main__':
    main()
