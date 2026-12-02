"""Write the Level-4 extraction JSON of every semantic unit to a file of its own.

  python export_level4_json.py --nq guidelineKG_final_28_10.nq.gz --out level4-dataset-full

The graph file of 28 October keeps the extraction record of each semantic unit (schema_version 1.0: quality,
semantic_unit_id, source, table_assessment, text_units[] with entities, factual_relations, locator,
normative_assertions and source_grade_records) on the unit's annotation node. This script writes each record to
<out>/<semantic_unit_id>.json. These files are the input of step 3 (03-json-knowledge-graph).

The record is written as it is, with one addition: source.document_key, the key of the guideline document in the
dataset manifest. mapping-json.rml.ttl (version of 23 November 2026) reads it for ds:documentKey and the label of the
guideline. The graph file has the key on the guideline node (documentKey of the 28 October layer).
"""
import argparse
import gzip
import json
import re
from pathlib import Path

MARK = b'<urn:mhh:integration:20261011:sourceRecord> "{'
LINE = re.compile(rb'^<urn:mhh:integration:20261011:annotation:([0-9a-f]+):[^>]*> <urn:mhh:integration:20261011:sourceRecord> "(.*)"\^\^<http://www.w3.org/1999/02/22-rdf-syntax-ns#JSON> <[^>]*> \.\r?$')
KEY = re.compile(rb'^<http://digistrucmed.org/guideline/([^>]*)> <urn:mhh:final:20261028:documentKey> "((?:[^"\\]|\\.)*)" <[^>]*> \.\r?$', re.M)
ESC = re.compile(r'\\(u[0-9A-Fa-f]{4}|U[0-9A-Fa-f]{8}|[tbnrf"\'\\])')
ESC_MAP = {'t': '\t', 'b': '\b', 'n': '\n', 'r': '\r', 'f': '\f', '"': '"', "'": "'", '\\': '\\'}


def literal(text):
    return ESC.sub(lambda m: ESC_MAP.get(m.group(1)) or chr(int(m.group(1)[1:], 16)), text)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--nq', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    records, keys = {}, {}
    with gzip.open(a.nq, 'rb') as f:
        while data := f.read(1 << 24):
            if not data.endswith(b'\n'):
                data += f.readline()
            if b'20261028:documentKey>' in data:
                keys.update({d.decode(): literal(k.decode('utf-8')) for d, k in KEY.findall(data)})
            if b':annotation:' not in data or MARK not in data:
                continue
            for line in data.split(b'\n'):
                m = LINE.match(line)
                if not m:
                    continue
                record = json.loads(literal(m.group(2).decode('utf-8')))
                su = record['semantic_unit_id']
                if su in records:
                    raise ValueError(f'semantic unit twice: {su}')
                records[su] = record
    stats = {'text_units': 0, 'entities': 0, 'normative_assertions': 0, 'source_grade_records': 0, 'factual_relations': 0}
    with_key, documents = 0, set()
    for su, record in records.items():
        doc = record['source']['document_sha256']
        documents.add(doc)
        if doc in keys:
            record['source']['document_key'] = keys[doc]
            with_key += 1
        (a.out / f'{su}.json').write_text(json.dumps(record, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
        stats['text_units'] += len(record['text_units'])
        for tu in record['text_units']:
            for k in stats:
                if k != 'text_units':
                    stats[k] += len(tu.get(k) or [])
    rep = {'semantic_units': len(records), **stats, 'guideline_documents': len(documents), 'semantic_units_with_document_key': with_key}
    (a.out.parent / 'export_counts.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    print(json.dumps(rep))


if __name__ == '__main__':
    main()
