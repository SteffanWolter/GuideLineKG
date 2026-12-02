"""Draw the EER diagram of step 5 (the branch Page -> mentions -> concepts of GuidelineEER.png, as it is built here).

  python eer/build_eer.py

Writes eer/step5_page_mentions_eer.drawio (open it at app.diagrams.net and copy the shapes into the main diagram)
and eer/step5_page_mentions_eer.svg (the same picture for viewing; step5_page_mentions_eer.png is this SVG rendered by
a browser). Notation as in GuidelineEER.png: yellow box =
entity, green diamond = relationship, oval = attribute, double oval = attribute with several values. Entities with
a dashed border are nodes of step 3. The names are the class and property names of
ontology/ds-ontology-page-mentions.ttl and ds-ontology-tables.ttl without the prefix ds:; "label" is rdfs:label.

The diagram shows the result of the concept linking only: a mention on a page and, per terminology, the concept it
was linked to. The UMLS link is hasAcceptedUmlsConcept of ds-ontology-tables.ttl, and UMLSConcept with umlsCui and
umlsCanonicalName is its entity; step 5 adds the semantic types of the concept (hasSemanticType, UMLSSemanticType).
The link to SNOMED CT, MeSH, RxNorm, LOINC and Wikidata is hasAcceptedConcept; WikidataEntity and wikidataId are terms
of ds-ontology-tables.ttl.
"""
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
EW, EH, RW, RH, AH = 150, 44, 150, 60, 28                      # entity, relationship, attribute sizes
shapes, edges = [], []                                          # (id, kind, label, x, y, w, h), (from id, to id)


def entity(key, label, x, y, step3=False, width=EW):
    shapes.append((key, 'entity3' if step3 else 'entity', label, x, y, width, EH))


def relation(key, label, x, y, *ends, width=RW):
    shapes.append((key, 'relation', label, x, y, width, RH))
    edges.extend((key, e) for e in ends)


def attributes(owner, names, x, y, width=170, columns=1, multi=()):
    """Ovals in a block with its top left corner at (x, y), each joined to its owner."""
    for i, name in enumerate(names):
        key = f'{owner}.{name}'
        shapes.append((key, 'multi' if name in multi else 'attribute', name, x + (i % columns) * (width + 10), y + (i // columns) * (AH + 8), width, AH))
        edges.append((owner, key))


# Lines run straight from centre to centre. Attributes therefore stand in one row or one column beside their
# entity, far enough away that the lines fan out between the ovals. Two rows: the upper one runs from the
# guideline to the page mention and on to the text unit of step 3, the lower one from the page mention (the
# two relationships below and right below it) back to the left to the UMLS concept and its semantic type,
# and to the right to the extracted entity of step 3.

# upper row: Guideline - hasPage - Page - hasPageMention - PageMention - inTextUnit - TextUnit
entity('Guideline', 'Guideline', 420, 200)
attributes('Guideline', ['documentKey', 'title', 'date', 'doi', 'issuingBody', 'documentType', 'documentLanguage', 'firstAuthor', 'topic', 'updatesText'],
           20, 42, 140, multi=('documentLanguage',))
relation('hasPage', 'hasPage', 630, 192, 'Guideline', 'Page')
entity('Page', 'Page', 840, 200)
attributes('Page', ['pageId', 'pageNumber', 'pageText'], 710, 70, 130, 3)

relation('hasPageMention', 'hasPageMention', 1060, 192, 'Page', 'PageMention')
entity('PageMention', 'PageMention', 1345, 200)
attributes('PageMention', ['label (text)', 'charStart', 'charEnd'], 1215, 70, 130, 3)

relation('inTextUnit', 'inTextUnit', 1620, 192, 'PageMention', 'TextUnit')
entity('TextUnit', 'TextUnit (step 3)', 1860, 200, step3=True, width=170)

# lower row: UMLSSemanticType - hasSemanticType - UMLSConcept - hasAcceptedUmlsConcept (below PageMention),
# then alignedEntity - ExtractedEntity. hasAcceptedUmlsConcept, UMLSConcept and its two attributes are terms
# of ds-ontology-tables.ttl.
relation('hasAcceptedUmlsConcept', 'hasAcceptedUmlsConcept', 1325, 410, 'PageMention', 'UMLSConcept', width=190)
entity('UMLSConcept', 'UMLSConcept', 1000, 418)
attributes('UMLSConcept', ['umlsCui', 'umlsCanonicalName'], 920, 510, 150, 2)
relation('hasSemanticType', 'hasSemanticType', 655, 410, 'UMLSConcept', 'UMLSSemanticType')
entity('UMLSSemanticType', 'UMLSSemanticType', 305, 418)
attributes('UMLSSemanticType', ['semanticTypeId', 'label (name)'], 225, 510, 150, 2)

relation('alignedEntity', 'alignedEntity', 1620, 410, 'PageMention', 'ExtractedEntity')
entity('ExtractedEntity', 'ExtractedEntity (step 3)', 1860, 418, step3=True, width=170)

# third row: hasAcceptedConcept (below and right of PageMention, its line passes left of alignedEntity) and the
# concepts of the other five terminologies, each with its code and name.
relation('hasAcceptedConcept', 'hasAcceptedConcept', 1580, 640, 'PageMention', 'SnomedConcept', 'MeshConcept', 'RxNormConcept', 'LoincConcept',
         'WikidataEntity', width=180)
for i, (key, code) in enumerate((('SnomedConcept', 'conceptCode'), ('MeshConcept', 'conceptCode'), ('RxNormConcept', 'conceptCode'),
                                 ('LoincConcept', 'conceptCode'), ('WikidataEntity', 'wikidataId'))):
    entity(key, key, 960 + i * 220, 820)
    attributes(key, [code, 'label (name)'], 930 + i * 220, 900, 100, 2)

STYLE = {'entity': 'rounded=0;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;fontStyle=1;',
         'entity3': 'rounded=0;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;dashed=1;',
         'relation': 'rhombus;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;fontSize=10;',
         'attribute': 'ellipse;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#666666;fontColor=#333333;fontSize=10;',
         'multi': 'ellipse;shape=doubleEllipse;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#666666;fontColor=#333333;fontSize=10;'}
ids = {key: f's{i}' for i, (key, *_) in enumerate(shapes, 2)}
cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
for key, kind, label, x, y, w, h in shapes:
    cells.append(f'<mxCell id="{ids[key]}" value="{escape(label, {chr(34): "&quot;"})}" style="{STYLE[kind]}" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
for i, (a, b) in enumerate(edges):
    cells.append(f'<mxCell id="e{i}" style="endArrow=none;html=1;strokeColor=#333333;" edge="1" parent="1" source="{ids[a]}" target="{ids[b]}"><mxGeometry relative="1" as="geometry"/></mxCell>')
drawio = ('<mxfile host="app.diagrams.net"><diagram name="Step 5: pages, page mentions, concepts" id="step5"><mxGraphModel dx="1400" dy="900" grid="1" gridSize="10" '
          'guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="0" pageScale="1" math="0" shadow="0"><root>' + ''.join(cells) + '</root></mxGraphModel></diagram></mxfile>\n')
(HERE / 'step5_page_mentions_eer.drawio').write_text(drawio, encoding='utf-8', newline='\n')

CAPTION = ['Step 5 of GuideLineKG: pages, page mentions and their concepts. Yellow box: entity (dashed border: node of step 3). '
           'Green diamond: relationship. Oval: attribute (double: several values).',
           'PageMention is a specialization of Mention. hasAcceptedUmlsConcept, UMLSConcept, umlsCui, umlsCanonicalName, WikidataEntity and '
           'wikidataId are terms of ds-ontology-tables.ttl. label is rdfs:label.']
box = {key: (x, y, w, h) for key, _, _, x, y, w, h in shapes}
width, height = max(x + w for x, y, w, h in box.values()) + 20, max(y + h for x, y, w, h in box.values()) + 30 + 20 * len(CAPTION)
FILL = {'entity': ('#fff2cc', '#d6b656'), 'entity3': ('#fff2cc', '#d6b656'), 'relation': ('#d5e8d4', '#82b366'), 'attribute': ('#f5f5f5', '#666666'),
        'multi': ('#f5f5f5', '#666666')}
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="Helvetica, Arial, sans-serif">',
       f'<rect width="{width}" height="{height}" fill="#ffffff"/>']
for a, b in edges:
    (x1, y1, w1, h1), (x2, y2, w2, h2) = box[a], box[b]
    svg.append(f'<line x1="{x1 + w1 / 2}" y1="{y1 + h1 / 2}" x2="{x2 + w2 / 2}" y2="{y2 + h2 / 2}" stroke="#333333" stroke-width="1"/>')
for key, kind, label, x, y, w, h in shapes:
    fill, stroke = FILL[kind]
    cx, cy = x + w / 2, y + h / 2
    if kind in ('entity', 'entity3'):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"' + ('' if kind == 'entity' else ' stroke-dasharray="6 4"') + '/>')
    elif kind == 'relation':
        svg.append(f'<polygon points="{cx},{y} {x + w},{cy} {cx},{y + h} {x},{cy}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')
    else:
        svg.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{w / 2}" ry="{h / 2}" fill="{fill}" stroke="{stroke}" stroke-width="1"/>')
        if kind == 'multi':
            svg.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{w / 2 - 4}" ry="{h / 2 - 4}" fill="none" stroke="{stroke}" stroke-width="1"/>')
    size, weight = (12, 'bold') if kind == 'entity' else (12, 'normal') if kind == 'entity3' else (10, 'normal')
    parts = label.split(' / ') if kind == 'relation' and ' / ' in label else [label]
    for i, part in enumerate(parts):
        svg.append(f'<text x="{cx}" y="{cy + 4 + (i - (len(parts) - 1) / 2) * 12}" font-size="{size}" font-weight="{weight}" text-anchor="middle" fill="#222222">{escape(part)}</text>')
for i, line in enumerate(CAPTION):
    svg.append(f'<text x="20" y="{height - 20 * (len(CAPTION) - i) + 4}" font-size="12" fill="#444444">{escape(line)}</text>')
svg.append('</svg>')
(HERE / 'step5_page_mentions_eer.svg').write_text('\n'.join(svg) + '\n', encoding='utf-8', newline='\n')
print(len(shapes), 'shapes,', len(edges), 'lines,', f'{width} x {height}')
