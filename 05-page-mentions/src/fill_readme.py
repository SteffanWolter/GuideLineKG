"""Write the generated sections of README.md and of ../README.md from the reports of a build.

  python src/fill_readme.py [--date "29 November 2026"] [--step3-output <knowledge_graph_json.nt of the step 3 run>]

Reads
  output/VALIDATION.json                            src/verify_output.py
  output/run_report.json                            src/run_batch.py
  output/JENA.txt                                   the result line of Apache Jena RIOT --validate
  output/LINKS_TO_STEP3.json                        src/verify_links_to_step3.py
  work/runs/staging_counts.json                     src/stage_from_graph.py csv
  work/runs/_concepts/semantic_types_counts.json    src/stage_semantic_types.py (a copy in output/ is read if this one is missing)
  queries/results/results.json                      src/run_queries.py
  ../step3-run/step3_report.json, step3_repair_report.json, JENA_STEP3.txt      the step 3 run
and ontology/ds-ontology-page-mentions.ttl for the number of new terms.

A section lies between two marker comments, <!-- NAME --> and <!-- /NAME -->, so the script can be run again after a
new build. Written in README.md: SUMMARY, TYPES_RESULT, BY_TERMINOLOGY, STAGING_CHECKS, RESULT_TABLE, CHECK_RESULT,
LINKS_RESULT, QUERIES_RESULT, and the number of new terms in the folder table. Written in ../README.md: TYPES_TOP, and
with --step3-output also STEP3_NOTES (the file is read once to count the statements that carry the quotation marks
SDM-RDFizer rewrites; without the option that section stays as it is).

Before anything is written the reports are compared with each other (same number of statements, mentions, UMLS
concepts, edges and semantic types in every report that has it). The script stops if a report is missing, lacks a
number, reports a problem, or does not belong to the same build as the others. --date is the day of the build in the
text; the default is the day output/VALIDATION.json was written.
Needs Python 3.11+. No other package.
"""
import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

STEP = Path(__file__).resolve().parent.parent
TOP = STEP.parent
MONTHS = ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December')
# Keys of "checks" in staging_counts.json. The csv step counts, per terminology, the selected concepts of the mentions
# (they become ds:hasAcceptedUmlsConcept or ds:hasAcceptedConcept edges) and the different concepts.
LEFT_OUT = 'mentions left out: no selected concept and no alignment'
EDGES, CONCEPTS_OF = 'selected concepts of the mentions, ', 'concepts, '
# key in staging_counts.json, name in the text, class; UMLS is linked with ds:hasAcceptedUmlsConcept, the others with ds:hasAcceptedConcept
TERMINOLOGIES = (('umls', 'UMLS', 'ds:UMLSConcept'), ('snomed', 'SNOMED CT', 'ds:SnomedConcept'), ('mesh', 'MeSH', 'ds:MeshConcept'),
                 ('wikidata', 'Wikidata', 'ds:WikidataEntity'), ('loinc', 'LOINC', 'ds:LoincConcept'), ('rxnorm', 'RxNorm', 'ds:RxNormConcept'))
CODED = ('ds:SnomedConcept', 'ds:MeshConcept', 'ds:LoincConcept', 'ds:RxNormConcept')
# Counters of the csv step that are counts, not checks (the same split as in stage_from_graph.py, write_csv), with the
# words they get in the table. Every other key of "checks" is a check: a number above 0 stops the csv step.
COUNTED = (('documents without a title', 'guideline documents without a title'),
           ('pages', 'pages'),
           ('mentions detected on the pages', 'mentions detected on the pages'),
           ('mentions', 'mentions kept: a selected concept or an alignment'),
           ('mentions kept for their alignment only', '… of them kept for their alignment only'),
           (LEFT_OUT, LEFT_OUT),
           ('mentions whose text is also the page text between the offsets', 'kept mentions whose text is also the page text between the offsets'),
           ('concepts without a name', 'concepts without a name'))
PER_TERMINOLOGY = (EDGES, CONCEPTS_OF)
APART = 'entity label equals mention text apart from quotation marks, backslashes and white space'
METADATA = ('documentKey', 'title', 'documentLanguage', 'topic', 'documentType', 'issuingBody', 'firstAuthor', 'date', 'doi', 'updatesText')


def n(x):
    return f'{x:,}'


def size(b):
    return f'{b / 1e9:.1f} GB' if b >= 1e9 else f'{b / 1e6:.0f} MB'


def load(path, needed=True):
    if not path.exists():
        if needed:
            sys.exit(f'{path} is missing: run the build first (README.md, Building the graph)')
        return None
    return json.loads(path.read_text(encoding='utf-8'))


def put(text, name, body, where):
    """`text` with the section between <!-- name --> and <!-- /name --> replaced by `body`."""
    if f'<!-- {name} -->' not in text or f'<!-- /{name} -->' not in text:
        sys.exit(f'{where} has no section <!-- {name} --> … <!-- /{name} -->')
    return re.sub(rf'<!-- {name} -->.*?<!-- /{name} -->', lambda _: f'<!-- {name} -->\n{body}\n<!-- /{name} -->', text, count=1, flags=re.S)


def table(head, rows, text_columns=1):
    """A Markdown table; the first `text_columns` columns hold text, the others numbers (right-aligned)."""
    rule = '|' + '---|' * text_columns + '---:|' * (len(head) - text_columns)
    return '\n'.join(['| ' + ' | '.join(head) + ' |', rule] + ['| ' + ' | '.join(r) + ' |' for r in rows])


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--date', help='the day of the build, as it is written in the text (default: the day output/VALIDATION.json was written)')
ap.add_argument('--step3-output', type=Path, help='knowledge_graph_json.nt of the step 3 run, for the notes on step 3 in ../README.md')
a = ap.parse_args()
if a.step3_output and not a.step3_output.exists():
    sys.exit(f'{a.step3_output} does not exist')

V = load(STEP / 'output' / 'VALIDATION.json')
R = load(STEP / 'output' / 'run_report.json')
L = load(STEP / 'output' / 'LINKS_TO_STEP3.json')
S = load(STEP / 'work' / 'runs' / 'staging_counts.json')
Q = load(STEP / 'queries' / 'results' / 'results.json')
types_written, types_copy = STEP / 'work' / 'runs' / '_concepts' / 'semantic_types_counts.json', STEP / 'output' / 'semantic_types_counts.json'
C = load(types_written, needed=False) or load(types_copy)
T = load(TOP / 'step3-run' / 'step3_report.json', needed=bool(a.step3_output))                 # step 3 as it is
T2 = load(TOP / 'step3-run' / 'step3_repair_report.json', needed=bool(a.step3_output))         # its second pass, with the line breaks escaped
jena_file = STEP / 'output' / 'JENA.txt'
if not jena_file.exists():
    sys.exit(f'{jena_file} is missing: run Apache Jena RIOT --validate on the merged file first (README.md, Building the graph)')
jena = jena_file.read_text(encoding='utf-8').strip()
if not a.date:
    day = datetime.fromtimestamp((STEP / 'output' / 'VALIDATION.json').stat().st_mtime)
    a.date = f'{day.day} {MONTHS[day.month - 1]} {day.year}'

c, p, chk, db = V['resources_per_class'], V['statements_per_property'], S['checks'], V['staging_database']
lit, j, m, per_unit = R['literals'], L['level4_json'], L.get('step3_merged_graph'), L.get('step3_per_unit_files')
loaded, use = Q['loaded_statements'], C['use']
edges = {k: chk[EDGES + k] for k, _, _ in TERMINOLOGIES}                                        # terminology -> edges from a mention to a concept
onto = (STEP / 'ontology' / 'ds-ontology-page-mentions.ttl').read_text(encoding='utf-8')
terms = [onto.count('a owl:Class'), onto.count('a owl:ObjectProperty'), onto.count('a owl:DatatypeProperty')]

# The reports must be free of problems and describe one and the same build.
wrong = []


def need(ok, text):
    if not ok:
        wrong.append(text)


need(not V['problems'], 'output/VALIDATION.json reports problems')
need(not S['failed_checks'], 'work/runs/staging_counts.json reports failed checks')
need(L['all_links_resolve'] is True, 'output/LINKS_TO_STEP3.json: not all links resolve')
need(m is not None, 'output/LINKS_TO_STEP3.json has no check against the merged graph of step 3 (run verify_links_to_step3.py with --merged)')
need(V['statements'] == V['lines_of_merged_file'] == V['statements_compared_with_the_mapping'] == R['statements'], 'VALIDATION.json and run_report.json differ in the number of statements')
need(V['lines_of_alignment_file'] == R['alignment_statements'] == p['ds:alignedEntity'] + p['ds:inTextUnit'], 'the alignment file does not have the alignment statements of VALIDATION.json')
need(V['files_checked'] == R['runs'] and V['documents'] == R['documents'] == S['documents'] == c['ds:Guideline'], 'the reports differ in the number of runs or documents')
need(c['ds:PageMention'] == chk['mentions'] == S['mentions'] == db['page mentions'] == p['ds:hasPageMention'], 'the reports differ in the number of page mentions')
need(chk['mentions'] + chk[LEFT_OUT] == chk['mentions detected on the pages'], 'kept and left out mentions do not add up to the detected mentions')
need(V['mentions_with_accepted_concept'] + chk['mentions kept for their alignment only'] == c['ds:PageMention'], 'mentions with a concept and mentions kept for their alignment do not add up')
need(c['ds:Page'] == chk['pages'] == db['pages'], 'the reports differ in the number of pages')
need(p['ds:hasAcceptedUmlsConcept'] == edges['umls'] == S['accepted_umls'], 'the reports differ in the number of ds:hasAcceptedUmlsConcept edges')
need(p['ds:hasAcceptedConcept'] == sum(edges.values()) - edges['umls'] == S['accepted'], 'the reports differ in the number of ds:hasAcceptedConcept edges')
need(db['selected concepts'] == sum(edges.values()), 'the staging database has another number of selected concepts than the output')
need(db['alignments'] == j['alignment_rows'] == p['ds:alignedEntity'] == S['alignments'], 'the reports differ in the number of alignments')
need(c['ds:UMLSConcept'] == S['concepts_umls'] == p['ds:umlsCui'], 'the reports differ in the number of UMLS concepts')
need(all(c[cls] == chk[CONCEPTS_OF + k] for k, _, cls in TERMINOLOGIES) and S['concepts'] == sum(c[cls] for _, _, cls in TERMINOLOGIES),
     'VALIDATION.json and staging_counts.json differ in the concepts of a terminology')
need(p['ds:conceptCode'] == S['concepts_coded'] == sum(c[cls] for cls in CODED) and p['ds:wikidataId'] == S['concepts_wikidata'] == c['ds:WikidataEntity'],
     'the reports differ in the number of concepts of SNOMED CT, MeSH, RxNorm, LOINC or Wikidata')
named = p['ds:umlsCanonicalName'] + p['rdfs:label'] - c['ds:PageMention'] - c['ds:UMLSSemanticType']                  # concepts with a name
need(S['concepts'] - named == chk['concepts without a name'], 'the concepts without a name are not those of the csv step')
need(set(c) == {'ds:Guideline', 'ds:Page', 'ds:PageMention', 'ds:UMLSSemanticType'} | {cls for _, _, cls in TERMINOLOGIES}, f'the output has other classes than this script describes: {sorted(c)}')
need(C['umls_concepts'] == c['ds:UMLSConcept'] and C['rows']['concept_types'] == p['ds:hasSemanticType'] and C['semantic_types_used'] == c['ds:UMLSSemanticType'],
     'semantic_types_counts.json does not belong to this output')
need(use['selected UMLS concepts of mentions'] == p['ds:hasAcceptedUmlsConcept'], 'semantic_types_counts.json counts other ds:hasAcceptedUmlsConcept edges than the output has')
need(not (types_written.exists() and types_copy.exists()) or load(types_written) == load(types_copy), 'the two files semantic_types_counts.json differ')
need(0 <= V['statements'] - loaded['step 5'] <= V['statements'], 'queries/results/results.json was not written for this output')
need(not (T2 and loaded['step 3'] != T2['merged_statements']), 'the queries were run on another step 3 graph than step3_repair_report.json describes')
need(not (a.step3_output and m is None), '--step3-output needs the check against the merged graph of step 3')
if wrong:
    sys.exit('README not written:\n  ' + '\n  '.join(wrong))

ontology = f'{terms[0]} classes, {terms[1]} object properties, {terms[2]} datatype properties'
summary = f"""- The step states the result of the concept linking: a mention on a page and, per terminology, one edge to the concept it
  was linked to: `ds:hasAcceptedUmlsConcept` of `ds-ontology-tables.ttl` for UMLS, `ds:hasAcceptedConcept` for SNOMED CT, MeSH,
  RxNorm, LOINC and Wikidata. It has {n(V['statements'])} statements ({size(R['bytes'])}) and {terms[0]} new classes, {terms[1]} object properties and
  {terms[2]} datatype properties.
- It keeps {n(c['ds:PageMention'])} of the {n(chk['mentions detected on the pages'])} detected mentions: those with at least one selected concept or an alignment
  with an entity of step 3. {n(chk[LEFT_OUT])} mentions have neither and are not in the graph."""

resources = table(('resource', 'number'), [
    ('guideline documents (`ds:Guideline`)', n(c['ds:Guideline'])),
    ('pages (`ds:Page`)', n(c['ds:Page'])),
    ('page mentions (`ds:PageMention`)', n(c['ds:PageMention'])),
    ('… with at least one concept', n(V['mentions_with_accepted_concept'])),
    ('… kept for their alignment only', n(chk['mentions kept for their alignment only'])),
    ('concepts of the six terminologies', n(S['concepts'])),
    ('UMLS semantic types (`ds:UMLSSemanticType`)', n(c['ds:UMLSSemanticType']))])
statement_table = table(('statement', 'number'), [
    ('`ds:hasPage`', n(p['ds:hasPage'])),
    ('`ds:pageText`', n(p['ds:pageText'])),
    ('`ds:hasPageMention`', n(p['ds:hasPageMention'])),
    ('`ds:hasAcceptedUmlsConcept` (UMLS)', n(p['ds:hasAcceptedUmlsConcept'])),
    ('`ds:hasAcceptedConcept` (the other five terminologies)', n(p['ds:hasAcceptedConcept'])),
    ('`ds:umlsCui`', n(p['ds:umlsCui'])),
    ('`ds:umlsCanonicalName`', n(p['ds:umlsCanonicalName'])),
    ('`ds:conceptCode` (SNOMED CT, MeSH, RxNorm, LOINC)', n(p['ds:conceptCode'])),
    ('`ds:wikidataId`', n(p['ds:wikidataId'])),
    ('`ds:hasSemanticType`', n(p['ds:hasSemanticType'])),
    ('`ds:alignedEntity` (page mention = entity of the Level-4 extraction)', n(p['ds:alignedEntity'])),
    ('`ds:inTextUnit`', n(p['ds:inTextUnit']))])
nameless = chk['concepts without a name']
facts = ', '.join(f'`ds:{k}` {n(p["ds:" + k])}' for k in METADATA if 'ds:' + k in p)
result = f"""`output/knowledge_graph_page_mentions.nt`: {n(V['statements'])} statements ({size(R['bytes'])}), from {n(R['runs'])} RDFizer runs
({n(R['documents'])} guideline documents and the concepts).

{resources}

{statement_table}

- {n(c['ds:Page'] - p['ds:pageText'])} pages have no `ds:pageText`: their transcription is empty.
- {n(V['mentions_with_alignment'])} page mentions are aligned with {n(V['entities_linked'])} different entities in {n(V['text_units_linked'])} text units of step 3. A page mention can
  be the same span as more than one extracted entity; `ds:inTextUnit` is stated once per mention and text unit, which
  is why the two alignment properties have different counts.
- {n(nameless)} concepts have no name in the source records and so no `ds:umlsCanonicalName` or `rdfs:label`.
- Facts about the guideline documents, in statements: {facts}."""

by_terminology = table(('terminology', 'class of the concepts', 'mentions with a concept', 'different concepts'),
                       [(name, f'`{cls}`', n(edges[k]), n(c[cls])) for k, name, cls in sorted(TERMINOLOGIES, key=lambda t: -edges[t[0]])], text_columns=2)

check = f"""Result of the run of {a.date}: {n(V['files_checked'])} files checked, no problem found.

- {n(V['statements_compared_with_the_mapping'])} statements were built from the CSV rows by the check itself; the output has exactly these
  {n(V['statements'])} statements.
- The merged file has {n(V['lines_of_merged_file'])} lines, the sum of the single files.
- The staging database holds {n(db['pages'])} pages, {n(db['page mentions'])} mentions with a selected concept or an alignment, {n(db['alignments'])}
  alignments and {n(db['selected concepts'])} selected concepts of the six terminologies; the output has the same numbers.
- {n(V['mentions_whose_text_is_the_masked_page_text_between_the_offsets'])} of {n(c['ds:PageMention'])} page mentions have the text that stands in the masked text of their page between their
  offsets; for {n(V['mentions_whose_text_is_the_page_text_between_the_offsets'])} of them it is also `ds:pageText` between the offsets (the others span markup).
- The alignment file has {n(V['lines_of_alignment_file'])} lines, the alignment statements of the merged file.
- Literals: RDFizer wrote {n(lit['literal statements of RDFizer'])} literal statements; {n(lit['equal to the cell'])} equal their cell,
  {n(lit['differing from the cell, replaced'])} differed and were replaced, and {n(lit['cells RDFizer left without a statement'])} cells had no statement and got one.
- Apache Jena RIOT 5.2.0 `--validate` on the merged file: {jena}."""

rows3 = n(j['alignment_rows'])
step3_graph = '`knowledge_graph_json.nt`'
if T and T2:
    step3_graph = (f"{n(T2['merged_statements'])} statements; step 3 was run on all {n(T['input_files'])} JSON files, {n(T['per_unit_files'])} mapped as they are, the other\n"
                   f"  {n(len(T['failed']))} after escaping the line breaks RDFizer leaves inside a literal, see `../README.md`")
links = f"""Checked (`output/LINKS_TO_STEP3.json`):

- Level-4 JSON: all {rows3} alignment rows name a semantic unit with a JSON file ({n(j['semantic_units'])} units), a text unit of that
  file and an entity of that text unit ({n(j['text unit and entity found in the JSON file'])} of {rows3}), and the text of that entity equals the text of the page
  mention ({n(j['entity text equals mention text'])} of {rows3}).
- Merged graph of step 3 ({step3_graph}):
  for {n(m['alignment rows checked'])} of {rows3} alignment rows the text unit is a `ds:TextUnit` there ({n(m['text unit is a ds:TextUnit there'])}) and the entity a
  `ds:ExtractedEntity` ({n(m['entity is a ds:ExtractedEntity there'])})."""
if per_unit:
    links += f"""
- Per-unit files of step 3: the same for {n(per_unit['alignment rows checked'])} of {rows3} alignment rows in the file of their semantic unit
  ({n(per_unit['text unit is a ds:TextUnit there'])} text units, {n(per_unit['entity is a ds:ExtractedEntity there'])} entities)."""
links += f"""
- The label of the entity in step 3 equals the mention text for {n(m['entity label equals mention text'])} rows; for the other {n(m.get(APART, 0))} it differs only in
  quotation marks, backslashes or white space, which SDM-RDFizer changes in the output of step 3 (see Literals).
- Shared nodes: {n(m['of them a ds:Page in step 3'])} of the {n(m['pages of this step'])} pages of this step are a `ds:Page` in step 3 (the pages with a Level-4 extraction),
  and {n(m['of them a ds:Guideline in step 3'])} of the {n(m['guideline documents of this step'])} guideline documents are a `ds:Guideline` there; `ds:documentKey` has the same value on both
  sides for {n(m['of them with the same ds:documentKey'])} of {n(m['of them with ds:documentKey in step 3'])}."""

counted = {k for k, _ in COUNTED}
staging = table(('check', 'rows that fail'), [(k, n(v)) for k, v in chk.items() if k not in counted and not k.startswith(PER_TERMINOLOGY)]) + \
    '\n\nCounted in the same pass:\n\n' + table(('what', 'number'), [('guideline documents', n(S['documents']))] + [(words, n(chk[k])) for k, words in COUNTED])

in_both = V['statements'] - loaded['step 5']
queries = table(('query', 'rows'), [(f'`{k}`', n(len(v['rows']))) for k, v in Q['queries'].items()]) + f"""

Loaded for the queries: {n(loaded['step 3'])} statements of step 3 and the {n(V['statements'])} statements of step 5. {n(in_both)} statements of step 5
are in the graph of step 3 as well (pages and guideline documents have the same IRIs in both steps), so the store
holds {n(loaded['step 3'] + loaded['step 5'])} statements."""

missing_t, sel, selt = C['umls_concepts_without_semantic_type'], use['selected UMLS concepts of mentions'], use['selected UMLS concepts of mentions with semantic type']
sources = C['sources_in_order']
src_rows = [(k, n(C['concepts_per_source'].get(k, 0))) for k in sources] + ([('none of them', n(missing_t))] if missing_t else [])
agree = '; '.join(f"{k.replace(' | ', ' and ')}: the same types for {n(v['same_types'])} of the {n(v['concepts_in_both'])} concepts both have"
                  for k, v in C['agreement_where_sources_overlap'].items())
if missing_t:
    tail = 'A concept without a type has a CUI that none of these releases has.'
elif len(sources) == 1:
    tail = 'Every UMLS concept of this graph has its semantic types from this one release.'
else:
    tail = 'Every UMLS concept of this graph has semantic types; all types of a concept come from one release.'
types = f"""{n(C['umls_concepts_with_semantic_type'])} of the {n(C['umls_concepts'])} UMLS concepts have semantic types ({n(p['ds:hasSemanticType'])} `ds:hasSemanticType` statements, {n(C['semantic_types_used'])} different
types). Concepts by number of types: {', '.join(f'{n(v)} with {k}' for k, v in C['types_per_concept'].items())}. By use: {n(selt)} of the {n(sel)}
`ds:hasAcceptedUmlsConcept` edges lead to a concept with semantic types ({100 * selt / sel:.1f} %).

{table(('source (newest first)', 'UMLS concepts typed from it'), src_rows)}

{('Where two sources have a concept: ' + agree + '. ') if agree else ''}{tail}"""

path = STEP / 'README.md'
text = path.read_text(encoding='utf-8')
for name, body in (('SUMMARY', summary), ('TYPES_RESULT', types), ('BY_TERMINOLOGY', by_terminology), ('STAGING_CHECKS', staging), ('RESULT_TABLE', result),
                   ('CHECK_RESULT', check), ('LINKS_RESULT', links), ('QUERIES_RESULT', queries)):
    text = put(text, name, body, 'README.md')
text, replaced = re.subn(r'(extension of `ds-ontology-tables.ttl`: )[^|]*\|', lambda mm: mm.group(1) + ontology + ' |', text)
if replaced != 1:
    sys.exit('README.md: the folder table has no line "extension of `ds-ontology-tables.ttl`: …" for the number of new terms')

top = TOP / 'README.md'
top_text = put(top.read_text(encoding='utf-8'), 'TYPES_TOP', types + '\n\nDetails in `05-page-mentions/README.md` (Semantic types).', '../README.md')
if a.step3_output:
    # The notes on the step 3 run: how many statements of its graph carry \' (what SDM-RDFizer writes for " and '), and under which properties.
    quoted = statements = 0
    where = {}
    with open(a.step3_output, 'rb') as f:
        for line in f:
            statements += 1
            if b"\\\\'" in line:                           # the two characters \' inside a literal, written \\' in N-Triples
                quoted += 1
                predicate = line.split(b' ', 2)[1].decode().strip('<>').rsplit('/', 1)[-1].rsplit('#', 1)[-1]
                where[predicate] = where.get(predicate, 0) + 1
    if statements != T2['merged_statements']:
        sys.exit(f"{a.step3_output} has {n(statements)} lines, step3_repair_report.json says {n(T2['merged_statements'])} statements: not the graph of that run")
    most = ', '.join(f'`{k}` ({n(v)})' for k, v in sorted(where.items(), key=lambda kv: -kv[1])[:4])
    jena3_file = TOP / 'step3-run' / 'JENA_STEP3.txt'
    jena3 = jena3_file.read_text(encoding='utf-8').strip().splitlines() if jena3_file.exists() else ['not run']
    example = next((x.strip() for x in jena3[1:] if x.strip()), '')
    kinds = {}
    for error in T['failed'].values():
        kinds[error.split(':')[0]] = kinds.get(error.split(':')[0], 0) + 1
    joined = T2['files_with_joined_line_breaks']
    notes = f"""- Step 3 as it is maps {n(T['per_unit_files'])} of the {n(T['input_files'])} JSON files. The other {n(len(T['failed']))} stop in `process_one()`
  ({', '.join(f'{v} x {k}' for k, v in sorted(kinds.items())) or 'no error'}): a text of the file has a line break (CR LF), the carriage return reaches the
  literal as it is, rdflib ends the line there and rejects the file ("Invalid line"). `run_json_batch.py`
  catches CalledProcessError, RuntimeError and ValueError; this parser error is none of them, so its batch ends at the
  first such file. `step3-run/step3_report.json` lists the files.
- For this package these line breaks were written as escapes after the RDFizer run and before `process_one()` reads
  the file (`run_step3_parallel.py --join-broken-lines`: {n(len(joined))} files, {n(sum(joined.values()))} line breaks, now `\\r`; no file of step 3 is
  edited). Then all {n(T2['per_unit_files'])} files are mapped ({n(len(T2['failed']))} failed), with {n(T2['statements_in_per_unit_files'])} statements in the per-unit files and
  {n(T2['merged_statements'])} in the merged graph `knowledge_graph_json.nt` after `merge_all()`.
- `source.document_key` was added to the JSON files (the key of the document in the dataset manifest), because
  `mapping-json.rml.ttl` of 23 November reads it for `ds:documentKey` and the label of the guideline.
- Strict parsing: Apache Jena RIOT 5.2.0 `--validate` on `knowledge_graph_json.nt` gives {jena3[0]}.{(' First message: `' + example[:300] + '`.') if example else ''}
- Literals: SDM-RDFizer writes `"` and `'` as `\\'`, reads a backslash followed by `t`, `n`, `r`, `b` or `f` as a control character and
  removes outer white space (`05-page-mentions/README.md`, section Literals). {n(quoted)} of the {n(statements)} statements of
  `knowledge_graph_json.nt` carry `\\'` for that reason, most of them under {most or 'no property'}. Step 5 corrects
  its own literals after the RDFizer run (`run_batch.py`, `correct_literals()`); the same function works for any mapping
  with CSV sources.
- {n(m.get(APART, 0))} of the {rows3} aligned entities have a label in step 3 that differs from the mention text of step 5 only by
  these characters."""
    top_text = put(top_text, 'STEP3_NOTES', notes, '../README.md')

path.write_text(text, encoding='utf-8', newline='\n')
print('README.md written')
top.write_text(top_text, encoding='utf-8', newline='\n')
print('../README.md written' + ('' if a.step3_output else ' (STEP3_NOTES left as it is: no --step3-output)'))
