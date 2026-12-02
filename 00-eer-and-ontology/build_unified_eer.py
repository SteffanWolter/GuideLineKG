"""Generate the unified GuideLineKG EER diagram combining Mahsa's original GuidelineEER.png
with the Step 5 extension (ds-ontology-page-mentions.ttl), visually distinguishing:
  - Existing / Reused elements (Mahsa's GuidelineEER.png & ds-ontology-tables.ttl): warm yellow / green / grey
  - New Step 5 additions (ds-ontology-page-mentions.ttl): red
  - Cross-step alignment links (Step 5 <-> Step 3): bold dashed dark red edges

Step 5 adds the guideline pages with their text, the mentions on them and, per terminology, the concept each
mention was linked to: Page -hasPageMention-> PageMention -hasAcceptedUmlsConcept-> UMLSConcept (relationship and
entity of ds-ontology-tables.ttl, reused), UMLSConcept -hasSemanticType-> UMLSSemanticType, PageMention
-hasAcceptedConcept-> SnomedConcept, MeshConcept, RxNormConcept, LoincConcept and WikidataEntity (the last of
ds-ontology-tables.ttl), and the two links from a page mention into Step 3 (inTextUnit, alignedEntity).

Run:
  python build_unified_eer.py

Outputs:
  - unified_guideline_eer_with_step5.svg
  - unified_guideline_eer_with_step5.drawio  (editable in app.diagrams.net)
unified_guideline_eer_with_step5.png is the SVG rendered by a browser at the SVG's own width and height.

Lines run straight from centre to centre, so attributes stand in one row or one column beside their entity
and sub-types stand far enough from their d circle that no line touches another shape.
"""
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent

W, H = 2910, 2195

shapes = []  # (id, kind, label, x, y, w, h, sublabel)
edges = []   # (src_id, dst_id, style)  style: 'base' | 'new' | 'bridge' | 'isa'
groups = []  # (x, y, w, h, title, color, fill)


def add_group(x, y, w, h, title, stroke, fill):
    groups.append((x, y, w, h, title, stroke, fill))


DX = 0  # added to the x of every shape drawn while it is set: moves a whole block without retyping its coordinates


def entity(key, label, x, y, w=146, h=42, new=False, extended=False, sub=None):
    kind = 'entity_new' if new else ('entity_ext' if extended else 'entity_base')
    shapes.append((key, kind, label, x + DX, y, w, h, sub))


def relation(key, label, x, y, ends, w=134, h=52, new=False, bridge=False):
    kind = 'rel_bridge' if bridge else ('rel_new' if new else 'rel_base')
    shapes.append((key, kind, label, x + DX, y, w, h, None))
    estyle = 'bridge' if bridge else ('new' if new else 'base')
    for e in ends:
        edges.append((key, e, estyle))


def attr(key, owner, label, x, y, w=138, h=26, new=False, multi=False):
    if new:
        kind = 'attr_new_multi' if multi else 'attr_new'
    else:
        kind = 'attr_base_multi' if multi else 'attr_base'
    shapes.append((key, kind, label, x + DX, y, w, h, None))
    edges.append((owner, key, 'new' if new else 'base'))


def attr_grid(owner, items, x, y, w=142, h=26, cols=1, gx=8, gy=6):
    """items: list of (label, is_new, is_multi)"""
    for i, item in enumerate(items):
        lbl = item[0]
        is_new = item[1] if len(item) > 1 else False
        is_multi = item[2] if len(item) > 2 else False
        col, row = i % cols, i // cols
        ax = x + col * (w + gx)
        ay = y + row * (h + gy)
        attr(f'{owner}.{lbl}', owner, lbl, ax, ay, w, h, new=is_new, multi=is_multi)


def circle_d(key, x, y, parent, children, new=False):
    shapes.append((key, 'circle_new' if new else 'circle_base', 'd', x + DX, y, 36, 36, None))
    edges.append((parent, key, 'new' if new else 'base'))
    for c in children:
        edges.append((key, c, 'new' if new else 'base'))


def note_box(key, label, x, y, w=140, h=30):
    shapes.append((key, 'note', label, x + DX, y, w, h, None))


# ==============================================================================
# REGION BACKGROUNDS (subtle visual grouping for instant readability)
# ==============================================================================
add_group(25, 1135, 1215, 1015,
          'STEP 3 — Level-4 Extraction Branch (Mahsa\'s ds-ontology-tables.ttl / mapping-json.rml.ttl — unchanged)',
          '#C5A345', '#FFFDF5')
add_group(1555, 1020, 825, 1130,
          'STEP 5 — Page Mentions and their Concepts (NEW: ds-ontology-page-mentions.ttl)\n+6 classes, +5 object properties, +9 datatype properties',
          '#D8472B', '#FEF8F6')

# ==============================================================================
# 1. TOP-LEFT & CENTER: GUIDELINE + CLINICAL DOMAIN (MAHSA)
# ==============================================================================
# Sections 1 and 2 are drawn 310 px left of their coordinates, so that the drawing starts at the left margin
# and is no wider than the clinical domain needs.
DX = -310
entity('Guideline', 'Guideline', 915, 535, w=140, h=46, extended=True, sub='ds:Guideline')

# Guideline existing attrs (grey) & NEW Step 5 attrs (red), one column left of the entity
attr_grid('Guideline', [
    ('documentKey / id', False, False),
    ('title', False, False),
    ('date', False, False),
    ('doi', False, False),
    ('issuingBody', True, False),
    ('documentType', True, False),
    ('documentLanguage', True, True),
    ('firstAuthor', True, False),
    ('topic', True, False),
    ('updatesText', True, False),
], x=489, y=397, w=152, h=26, cols=1, gy=7)

# Mahsa's Clinical Domain (Top Center & Top Right — faithfully preserved)
entity('Methodology', 'Methodology', 1120, 170, w=120, h=38)
entity('Abbreviations', 'Abbreviations', 1365, 170, w=120, h=38)
relation('explain', 'explain', 1245, 255, ['Methodology', 'Abbreviations', 'Explanation'], w=100, h=44)
entity('Explanation', 'Explanation', 1235, 365, w=120, h=38)

relation('contains_gl', 'contains', 1240, 534, ['Guideline', 'Explanation', 'Recommendation', 'ScientificResource'], w=105, h=46)
entity('Recommendation', 'Recommendation', 1435, 455, w=138, h=38)
entity('ScientificResource', 'Scientific Resource', 1350, 665, w=142, h=38)
attr('sr_doi', 'ScientificResource', 'doi', 1190, 660, w=95, h=24)
attr('sr_authors', 'ScientificResource', 'authors', 1205, 720, w=100, h=24)

# Recommendation hub
relation('recommend', 'recommend', 1805, 532,
         ['Recommendation', 'ClassOfRec', 'LevelOfEv', 'Evaluation', 'Comorbidities', 'Interventions', 'Population', 'Disease'],
         w=112, h=48)
entity('ClassOfRec', 'ClassOfRecommendation', 1619, 390, w=176, h=36)
attr('cor_id', 'ClassOfRec', 'grade_record_id', 1625, 325, w=135, h=24)
entity('LevelOfEv', 'LevelOfEvidence', 1930, 390, w=135, h=36)
attr('loe_id', 'LevelOfEv', 'grade_record_id', 1930, 325, w=135, h=24)
entity('Comorbidities', 'Comorbidities', 1605, 635, w=125, h=36)
entity('Population', 'Population', 2135, 445, w=115, h=36)
attr('pop_ids', 'Population', 'population_entity_ids', 2135, 505, w=150, h=24)

# Interventions + SideEffect + disjoint subtypes
entity('Interventions', 'Interventions', 1805, 645, w=126, h=38)
relation('hasSideEffect', 'hasSideEffect', 1995, 642, ['Interventions', 'SideEffect'], w=118, h=44)
entity('SideEffect', 'SideEffect', 2165, 645, w=105, h=38)
circle_d('d_interv', 1850, 725, 'Interventions', ['device', 'drugs', 'clinical_proc'])
entity('device', 'device', 1635, 795, w=105, h=36)
entity('drugs', 'drugs', 1815, 795, w=105, h=36)
entity('clinical_proc', 'clinical procedures', 1985, 795, w=138, h=36)
attr('drug_info', 'drugs', 'informations', 1705, 875, w=100, h=24)
attr('drug_name', 'drugs', 'drugName', 1815, 875, w=95, h=24)
attr('drug_dbid', 'drugs', 'DBId', 1920, 875, w=78, h=24)

# Evaluation + 9 disjoint subtypes (one column, far enough right that the lines from d fan out between the boxes)
entity('Evaluation', 'Evaluation', 1795, 240, w=120, h=38)
eval_subs = [
    ('Imaging', 'Imaging'),
    ('PhysExam', 'Physical Examination'),
    ('LabTest', 'Laboratory Testing'),
    ('Biomarkers', 'Biomarkers'),
    ('GenTest', 'Genetic Testing'),
    ('RemoteMon', 'Remote Monitoring'),
    ('ExTest', 'Exercise Testing'),
    ('InvEval', 'Invasive Evaluation'),
    ('RiskScore', 'Risk Score'),
]
circle_d('d_eval', 2010, 241, 'Evaluation', [k for k, _ in eval_subs])
for i, (k, lbl) in enumerate(eval_subs):
    entity(k, lbl, 2700, 118 + i * 32, w=162, h=26)

# Disease + diagnosedBy + definedBy -> Type, Stage, Symptom, Cause
entity('Disease', 'Disease', 2480, 540, w=118, h=42)
relation('diagnosedBy', 'diagnosedBy', 2485, 420, ['Evaluation', 'Disease'], w=116, h=46)
attr('dis_id', 'Disease', 'id', 2415, 635, w=72, h=24)
attr('dis_name', 'Disease', 'name', 2535, 635, w=82, h=24)

relation('definedBy', 'definedBy', 2715, 538, ['Disease', 'DisType', 'Stage', 'Symptom', 'Cause'], w=108, h=46)
# each entity's attributes in one column right of it
entity('DisType', 'Type', 2890, 395, w=110, h=36)
attr('dt_id', 'DisType', 'id', 3045, 374, w=112, h=22)
attr('dt_title', 'DisType', 'TypeTitle', 3045, 402, w=112, h=22)
attr('dt_crit', 'DisType', 'Criteria', 3045, 430, w=112, h=22)

entity('Stage', 'Stage', 2890, 495, w=110, h=36)
attr('st_id', 'Stage', 'id', 3045, 474, w=112, h=22)
attr('st_title', 'Stage', 'StageTitle', 3045, 502, w=112, h=22)
attr('st_crit', 'Stage', 'Criteria', 3045, 530, w=112, h=22)

entity('Symptom', 'Symptom', 2890, 595, w=110, h=36)
attr('sy_id', 'Symptom', 'id', 3045, 588, w=112, h=22)
attr('sy_title', 'Symptom', 'SymptomTitle', 3045, 616, w=112, h=22)

entity('Cause', 'Cause', 2890, 710, w=110, h=36)
attr('ca_id', 'Cause', 'id', 3045, 689, w=112, h=22)
attr('ca_name', 'Cause', 'name', 3045, 717, w=112, h=22)
attr('ca_type', 'Cause', 'Type', 3045, 745, w=112, h=22)
note_box('ca_note', 'cardiac or noncardiac', 3028, 790, w=146, h=26)
edges.append(('ca_type', 'ca_note', 'base'))

# ==============================================================================
# 2. PAGE HUB (BRIDGING GUIDELINE -> STEP 3 & STEP 5)
# ==============================================================================
relation('hasPage', 'hasPage', 922, 740, ['Guideline', 'Page'], w=126, h=50)
entity('Page', 'Page', 915, 920, w=140, h=46, extended=True, sub='ds:Page')

# Existing Page attrs (grey, left of Page)
attr_grid('Page', [
    ('pageId', False, False),
    ('pageNumber', False, False),
    ('benchmark category', False, False),
], x=690, y=898, w=150, h=26, cols=1, gy=6)

# NEW Step 5 Page attr (red, right of Page)
attr_grid('Page', [
    ('pageText', True, False),
], x=1130, y=930, w=150, h=26)

# ==============================================================================
# 3. BOTTOM-LEFT: STEP 3 BRANCH (MAHSA'S LEVEL-4 EXTRACTION — UNCHANGED)
# ==============================================================================
DX = 0
relation('contains_pg', 'contains', 775, 1185, ['Page', 'Table'], w=110, h=46)
entity('Table', 'table', 770, 1305, w=120, h=40)
attr('tbl_title', 'Table', 'title', 935, 1312, w=95, h=26)

entity('TextUnit', 'text unit', 760, 1455, w=142, h=44, sub='ds:TextUnit')
edges.append(('Table', 'TextUnit', 'base'))
attr('tu_id', 'TextUnit', 'unit id', 900, 1372, w=110, h=24)
attr('tu_verb', 'TextUnit', 'verbatim text', 960, 1420, w=120, h=24)
attr('tu_pbi', 'TextUnit', 'physical block ids', 945, 1528, w=134, h=24)

# source grade records (left of Table/TextUnit)
entity('SourceGrade', 'source grade records', 485, 1415, w=166, h=40)
edges.append(('TextUnit', 'SourceGrade', 'base'))
attr_grid('SourceGrade', [
    ('grade_dimension', False, False),
    ('grade_record_id', False, False),
    ('grade_source_text', False, False),
    ('grading_system_name', False, False),
    ('grading_system_version', False, False),
    ('normalization_scheme', False, False),
    ('raw_grade', False, False),
    ('notes', False, False),
], x=50, y=1314, w=164, h=25, cols=1, gy=6)

# normative assertions (bottom-left of TextUnit)
entity('NormAssert', 'normative assertions', 485, 1735, w=166, h=40)
edges.append(('TextUnit', 'NormAssert', 'base'))
attr_grid('NormAssert', [
    ('assertion id', False, False),
    ('lexical trigger family', False, False),
    ('operation', False, False),
    ('parameter_entity_ids', False, False),
    ('patient_applicability', False, False),
    ('population_entity_ids', False, False),
    ('recommendation_status', False, False),
    ('source_grade_record_ids', False, True),
    ('source_trigger_texts', False, False),
    ('target_entity_ids', False, False),
], x=50, y=1590, w=164, h=25, cols=1, gy=9)

# locators, factual relations, entities (below TextUnit)
entity('Locators', 'locators', 530, 1985, w=116, h=38)
edges.append(('TextUnit', 'Locators', 'base'))
attr('loc_hp', 'Locators', 'header path', 420, 2090, w=104, h=24)
attr('loc_ci', 'Locators', 'cell index', 535, 2090, w=95, h=24)
attr('loc_ri', 'Locators', 'row index', 640, 2090, w=95, h=24)

entity('FactualRel', 'factual relations', 740, 1985, w=134, h=38)
edges.append(('TextUnit', 'FactualRel', 'base'))

entity('ExtractedEntity', 'entities', 1030, 1765, w=156, h=46, sub='ds:ExtractedEntity')
edges.append(('TextUnit', 'ExtractedEntity', 'base'))
attr_grid('ExtractedEntity', [
    ('entity id', False, False),
    ('entity type', False, False),
    ('normalization', False, False),
    ('span confidence', False, False),
    ('surface form', False, False),
], x=850, y=1711, w=140, h=25, cols=1, gy=7)

# ==============================================================================
# 4. BOTTOM-RIGHT: STEP 5 EXTENSION (RED — +2 CLASSES, +4 OBJ, +8 DATA)
# ==============================================================================
# One chain from top to bottom: PageMention - hasAcceptedUmlsConcept - UMLSConcept - hasSemanticType -
# UMLSSemanticType, with the three relationships towards Page and Step 3 in a column left of it.
# The block is drawn 180 px right of its coordinates (as is its box), midway between Step 3 and the right margin.
DX = 180
relation('hasPageMention', 'hasPageMention', 1415, 1164, ['Page', 'PageMention'], w=150, h=52, new=True)
entity('PageMention', 'PageMention', 1767, 1166, w=176, h=48, new=True, sub='subClassOf ds:Mention')

# PageMention attrs: all three reused (grey), in one row above the entity
attr_grid('PageMention', [
    ('rdfs:label (surface text)', False, False),
    ('charStart', False, False),
    ('charEnd', False, False),
], x=1590, y=1085, w=170, h=26, cols=3, gx=10)

# BOLD CROSS-STEP ALIGNMENT BRIDGES (PageMention <-> Step 3 TextUnit & ExtractedEntity)
relation('inTextUnit', 'inTextUnit', 1420, 1451, ['PageMention', 'TextUnit'], w=140, h=52, bridge=True)
relation('alignedEntity', 'alignedEntity', 1420, 1665, ['PageMention', 'ExtractedEntity'], w=140, h=52, bridge=True)

# PageMention -> hasAcceptedUmlsConcept -> UMLSConcept: relationship and entity of ds-ontology-tables.ttl, reused
relation('hasAcceptedUmlsConcept', 'hasAcceptedUmlsConcept', 1748, 1412, ['PageMention', 'UMLSConcept'], w=214, h=56)
entity('UMLSConcept', 'UMLSConcept', 1777, 1647, w=156, h=46, extended=True, sub='ds:UMLSConcept')
attr_grid('UMLSConcept', [
    ('umlsCui', False, False),
    ('umlsCanonicalName', False, False),
], x=2000, y=1716, w=166, h=26, cols=1, gy=6)

# The other five terminologies, the same way as UMLS: one edge from a mention to the concept selected for it
DX = 0
add_group(2405, 1080, 480, 700,
          'The other terminologies, the same way as UMLS:\none edge per mention and terminology',
          '#D8472B', '#FEF8F6')
relation('hasAcceptedConcept', 'hasAcceptedConcept', 2420, 1302, ['PageMention'], w=190, h=56, new=True)
for i, (key, kind, sub) in enumerate([
        ('SnomedConcept', 'entity_new', '166,692 mentions · 11,218 concepts'),
        ('MeshConcept', 'entity_new', '113,585 mentions · 3,409 concepts'),
        ('WikidataEntity', 'entity_ext', '14,267 mentions · 2,618 concepts'),
        ('LoincConcept', 'entity_new', '2,761 mentions · 445 concepts'),
        ('RxNormConcept', 'entity_new', '489 mentions · 164 concepts')]):
    shapes.append((key, kind, key, 2652, 1150 + i * 112, 214, 48, sub))
    edges.append(('hasAcceptedConcept', key, 'new'))
note_box('conceptAttrs', 'each: conceptCode (Wikidata: wikidataId), rdfs:label\nUMLS: 201,071 mentions · 15,700 concepts', 2420, 1720, w=446, h=40)

# UMLSConcept -> hasSemanticType -> UMLSSemanticType
relation('hasSemanticType', 'hasSemanticType', 1778, 1834, ['UMLSConcept', 'UMLSSemanticType'], w=154, h=52, new=True)
entity('UMLSSemanticType', 'UMLSSemanticType', 1766, 2026, w=178, h=48, new=True)
attr_grid('UMLSSemanticType', [
    ('semanticTypeId (TUI)', True, False),
    ('rdfs:label (type name)', False, False),
], x=2000, y=2021, w=166, h=26, cols=1, gy=6)

# ==============================================================================
# BUILD SVG (razor sharp, zero clipping, clean typography + legend)
# ==============================================================================
box = {k: (x, y, w, h) for k, _, _, x, y, w, h, _ in shapes}

SVG_STYLE = {
    'entity_base':     ('#FFF2CC', '#C9A227', 1.6, '#1F2937'),
    'entity_ext':      ('#FFF2CC', '#D8472B', 2.4, '#111827'),
    'entity_new':      ('#FBE3DC', '#D8472B', 2.2, '#A32E17'),
    'rel_base':        ('#D5E8D4', '#6FA353', 1.6, '#1F2937'),
    'rel_new':         ('#D8472B', '#A32E17', 2.0, '#FFFFFF'),
    'rel_bridge':      ('#A32E17', '#6E1D0D', 2.6, '#FFFFFF'),
    'attr_base':       ('#F5F5F5', '#6B7280', 1.2, '#374151'),
    'attr_base_multi': ('#F5F5F5', '#6B7280', 1.2, '#374151'),
    'attr_new':        ('#FDF1ED', '#D8472B', 1.6, '#A32E17'),
    'attr_new_multi':  ('#FDF1ED', '#D8472B', 1.6, '#A32E17'),
    'circle_base':     ('#FFFFFF', '#374151', 1.6, '#111827'),
    'circle_new':      ('#FDF1ED', '#D8472B', 2.0, '#A32E17'),
    'note':            ('#F8FAFC', '#64748B', 1.2, '#334155'),
}

svg = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Segoe UI, Helvetica, Arial, sans-serif">',
    f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>',
    # Title bar
    f'<rect x="25" y="18" width="{W-55}" height="82" rx="10" fill="#0F172A"/>',
    '<text x="52" y="54" font-size="26" font-weight="700" fill="#FFFFFF">GuideLineKG — Unified EER Diagram: Base Schema (Steps 1–4) + Step 5 Ontology Extension</text>',
    '<text x="52" y="84" font-size="14.5" fill="#CBD5E1">Mahsa\'s original GuidelineEER.png (warm yellow/green/grey) and the Step 5 additions of ds-ontology-page-mentions.ttl (red): guideline pages, the mentions on them and the concept each mention was linked to in UMLS, SNOMED CT, MeSH, RxNorm, LOINC and Wikidata</text>',
]

# Legend box (top-left inside canvas below banner)
lx, ly = 45, 118
svg.extend([
    f'<rect x="{lx}" y="{ly}" width="700" height="140" rx="8" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.5"/>',
    f'<text x="{lx+16}" y="{ly+24}" font-size="13" font-weight="700" fill="#0F172A">LEGEND — WHAT WAS ALREADY IN GuidelineEER.png VS. WHAT WE ADDED IN STEP 5</text>',
    # Base entity
    f'<rect x="{lx+16}" y="{ly+38}" width="32" height="20" fill="#FFF2CC" stroke="#C9A227" stroke-width="1.6"/>',
    f'<text x="{lx+56}" y="{ly+53}" font-size="12.5" fill="#1F2937">Existing Entity (Mahsa)</text>',
    # Extended entity
    f'<rect x="{lx+210}" y="{ly+38}" width="32" height="20" fill="#FFF2CC" stroke="#D8472B" stroke-width="2.4"/>',
    f'<text x="{lx+250}" y="{ly+53}" font-size="12.5" fill="#1F2937">Reused Entity, extended</text>',
    # New entity
    f'<rect x="{lx+422}" y="{ly+38}" width="32" height="20" fill="#FBE3DC" stroke="#D8472B" stroke-width="2.2"/>',
    f'<text x="{lx+462}" y="{ly+53}" font-size="12.5" font-weight="700" fill="#A32E17">NEW Class (Step 5: +6)</text>',
    # New relation (second row)
    f'<polygon points="{lx+32},{ly+68} {lx+52},{ly+80} {lx+32},{ly+92} {lx+12},{ly+80}" fill="#D8472B" stroke="#A32E17" stroke-width="2"/>',
    f'<text x="{lx+60}" y="{ly+85}" font-size="12.5" font-weight="700" fill="#A32E17">NEW Relation (+5)</text>',
    # New attribute
    f'<ellipse cx="{lx+226}" cy="{ly+80}" rx="20" ry="11" fill="#FDF1ED" stroke="#D8472B" stroke-width="1.6"/>',
    f'<text x="{lx+254}" y="{ly+85}" font-size="12.5" font-weight="700" fill="#A32E17">NEW Attr (+9)</text>',
    f'<text x="{lx+16}" y="{ly+113}" font-size="11.5" fill="#475569">Bold dashed red lines = verified cross-step alignment edges (ds:inTextUnit &amp; ds:alignedEntity)</text>',
    f'<text x="{lx+16}" y="{ly+129}" font-size="11.5" fill="#475569">connecting Step 5 PageMentions directly to Step 3 TextUnit &amp; ExtractedEntity nodes.</text>',
])

# Group containers
for gx, gy, gw, gh, title, stroke, fill in groups:
    svg.append(f'<rect x="{gx}" y="{gy}" width="{gw}" height="{gh}" rx="12" fill="{fill}" stroke="{stroke}" stroke-width="2" stroke-dasharray="10 6"/>')
    for n, part in enumerate(title.split('\n')):                                   # a title may have several lines
        svg.append(f'<text x="{gx+18}" y="{gy+26+n*18}" font-size="14" font-weight="700" fill="{stroke}">{escape(part)}</text>')

# Edges first (underneath shapes)
for a, b, estyle in edges:
    x1, y1, w1, h1 = box[a]
    x2, y2, w2, h2 = box[b]
    cx1, cy1 = x1 + w1 / 2, y1 + h1 / 2
    cx2, cy2 = x2 + w2 / 2, y2 + h2 / 2
    if estyle == 'bridge':
        svg.append(f'<line x1="{cx1}" y1="{cy1}" x2="{cx2}" y2="{cy2}" stroke="#A32E17" stroke-width="3.2" stroke-dasharray="8 4"/>')
    elif estyle == 'new':
        svg.append(f'<line x1="{cx1}" y1="{cy1}" x2="{cx2}" y2="{cy2}" stroke="#D8472B" stroke-width="1.6"/>')
    else:
        svg.append(f'<line x1="{cx1}" y1="{cy1}" x2="{cx2}" y2="{cy2}" stroke="#64748B" stroke-width="1.2"/>')

# Shapes on top
for key, kind, label, x, y, w, h, sub in shapes:
    fill, stroke, sw, fg = SVG_STYLE[kind]
    cx, cy = x + w / 2, y + h / 2
    if kind.startswith('entity') or kind == 'note':
        rx = 4 if kind == 'note' else 3
        dash = ' stroke-dasharray="5 3"' if kind == 'note' else ''
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{dash}/>')
        if kind == 'entity_new':
            # tiny crisp "NEW" corner tag
            svg.append(f'<rect x="{x+w-34}" y="{y-9}" width="34" height="14" rx="3" fill="#D8472B"/>')
            svg.append(f'<text x="{x+w-17}" y="{y+1.5}" font-size="9" font-weight="700" text-anchor="middle" fill="#FFFFFF">NEW</text>')
    elif kind.startswith('rel'):
        svg.append(f'<polygon points="{cx},{y} {x+w},{cy} {cx},{y+h} {x},{cy}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
    elif kind.startswith('circle'):
        svg.append(f'<circle cx="{cx}" cy="{cy}" r="{w/2}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
    else:
        svg.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{w/2}" ry="{h/2}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
        if kind.endswith('multi'):
            svg.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{w/2-3.5}" ry="{h/2-3.5}" fill="none" stroke="{stroke}" stroke-width="1.1"/>')

    # Label text
    lines = label.split('\n')
    if kind.startswith('entity'):
        fsize, fweight = 13, '700'
        base_y = cy - 3 if sub else cy + 4.5
        svg.append(f'<text x="{cx}" y="{base_y}" font-size="{fsize}" font-weight="{fweight}" text-anchor="middle" fill="{fg}">{escape(label)}</text>')
        if sub:
            svg.append(f'<text x="{cx}" y="{cy+14}" font-size="10" font-weight="600" text-anchor="middle" fill="{stroke}">{escape(sub)}</text>')
    elif kind.startswith('rel'):
        fsize, fweight = (11, '700') if kind != 'rel_base' else (11, '600')
        for idx, part in enumerate(lines):
            dy = (idx - (len(lines) - 1) / 2) * 13
            svg.append(f'<text x="{cx}" y="{cy+4+dy}" font-size="{fsize}" font-weight="{fweight}" text-anchor="middle" fill="{fg}">{escape(part)}</text>')
    elif kind.startswith('circle'):
        svg.append(f'<text x="{cx}" y="{cy+5}" font-size="13" font-weight="700" text-anchor="middle" fill="{fg}">{escape(label)}</text>')
    elif kind == 'note':
        for idx, part in enumerate(lines):
            dy = (idx - (len(lines) - 1) / 2) * 13
            svg.append(f'<text x="{cx}" y="{cy+4+dy}" font-size="10.5" font-style="italic" text-anchor="middle" fill="{fg}">{escape(part)}</text>')
    else:
        fweight = '600' if kind.startswith('attr_new') else '400'
        svg.append(f'<text x="{cx}" y="{cy+3.8}" font-size="10.8" font-weight="{fweight}" text-anchor="middle" fill="{fg}">{escape(label)}</text>')

svg.append('</svg>')
out_svg = HERE / 'unified_guideline_eer_with_step5.svg'
out_svg.write_text('\n'.join(svg) + '\n', encoding='utf-8', newline='\n')

# ==============================================================================
# BUILD EDITABLE .drawio
# ==============================================================================
DRAW_STYLE = {
    'entity_base':     'rounded=0;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;fontStyle=1;',
    'entity_ext':      'rounded=0;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d8472b;strokeWidth=2;fontStyle=1;',
    'entity_new':      'rounded=0;whiteSpace=wrap;html=1;fillColor=#fbe3dc;strokeColor=#d8472b;strokeWidth=2;fontColor=#a32e17;fontStyle=1;',
    'rel_base':        'rhombus;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;fontSize=10;',
    'rel_new':         'rhombus;whiteSpace=wrap;html=1;fillColor=#d8472b;strokeColor=#a32e17;strokeWidth=2;fontColor=#ffffff;fontSize=10;fontStyle=1;',
    'rel_bridge':      'rhombus;whiteSpace=wrap;html=1;fillColor=#a32e17;strokeColor=#6e1d0d;strokeWidth=2;fontColor=#ffffff;fontSize=10;fontStyle=1;',
    'attr_base':       'ellipse;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#666666;fontColor=#333333;fontSize=10;',
    'attr_base_multi': 'ellipse;shape=doubleEllipse;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#666666;fontColor=#333333;fontSize=10;',
    'attr_new':        'ellipse;whiteSpace=wrap;html=1;fillColor=#fdf1ed;strokeColor=#d8472b;fontColor=#a32e17;fontSize=10;fontStyle=1;',
    'attr_new_multi':  'ellipse;shape=doubleEllipse;whiteSpace=wrap;html=1;fillColor=#fdf1ed;strokeColor=#d8472b;fontColor=#a32e17;fontSize=10;fontStyle=1;',
    'circle_base':     'ellipse;whiteSpace=wrap;html=1;aspect=fixed;fillColor=#ffffff;strokeColor=#333333;fontStyle=1;',
    'circle_new':      'ellipse;whiteSpace=wrap;html=1;aspect=fixed;fillColor=#fdf1ed;strokeColor=#d8472b;fontColor=#a32e17;fontStyle=1;',
    'note':            'rounded=1;whiteSpace=wrap;html=1;fillColor=#f8fafc;strokeColor=#64748b;dashed=1;fontStyle=2;fontSize=10;',
}
ids = {k: f'n{i}' for i, (k, *_) in enumerate(shapes, 2)}
cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
for key, kind, label, x, y, w, h, sub in shapes:
    txt = f'{label} ({sub})' if sub else label
    val = escape(txt.replace('\n', ' '), {'"': '&quot;'})
    cells.append(f'<mxCell id="{ids[key]}" value="{val}" style="{DRAW_STYLE[kind]}" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
for i, (a, b, estyle) in enumerate(edges):
    if estyle == 'bridge':
        st = 'endArrow=none;html=1;strokeColor=#a32e17;strokeWidth=3;dashed=1;'
    elif estyle == 'new':
        st = 'endArrow=none;html=1;strokeColor=#d8472b;strokeWidth=1.5;'
    else:
        st = 'endArrow=none;html=1;strokeColor=#64748b;strokeWidth=1;'
    cells.append(f'<mxCell id="e{i}" style="{st}" edge="1" parent="1" source="{ids[a]}" target="{ids[b]}"><mxGeometry relative="1" as="geometry"/></mxCell>')
drawio = ('<mxfile host="app.diagrams.net"><diagram name="GuideLineKG Unified EER (Steps 1-5)" id="unified">'
          '<mxGraphModel dx="1800" dy="1100" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" '
          'fold="1" page="0" pageScale="1" math="0" shadow="0"><root>' + ''.join(cells) + '</root></mxGraphModel></diagram></mxfile>\n')
out_drawio = HERE / 'unified_guideline_eer_with_step5.drawio'
out_drawio.write_text(drawio, encoding='utf-8', newline='\n')

print(f'Wrote {out_svg.name} and {out_drawio.name}: {len(shapes)} shapes, {len(edges)} edges ({W}x{H})')
