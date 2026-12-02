# 03_umls_concepts_and_types_on_a_page.rq

```sparql
# What a page is about: its mentions with their UMLS concept and the semantic type of the concept.
PREFIX ds: <http://digistrucmed.org/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?start ?mentionText ?cui ?conceptName ?typeId ?typeName WHERE {
  <http://digistrucmed.org/page/001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001> ds:hasPageMention ?mention .
  ?mention rdfs:label ?mentionText ; ds:charStart ?start ; ds:hasAcceptedUmlsConcept ?concept .
  ?concept ds:umlsCui ?cui ; ds:umlsCanonicalName ?conceptName ; ds:hasSemanticType ?type .
  ?type ds:semanticTypeId ?typeId ; rdfs:label ?typeName .
}
ORDER BY ?start ?typeId
```

174 rows, the first 20:

| start | mentionText | cui | conceptName | typeId | typeName |
|---|---|---|---|---|---|
| 2 | SGLT2 | C1565154 | Sodium-Glucose Transporter 2 | T116 | Amino Acid, Peptide, or Protein |
| 2 | SGLT2 | C1565154 | Sodium-Glucose Transporter 2 | T123 | Biologically Active Substance |
| 9 | Natrium-Glucose-Cotransporter 2 | C4301634 | Sodium-glucose co-transporter 2 | T121 | Pharmacologic Substance |
| 57 | Natrium-Glucose-Cotransporter 2 | C1565154 | Sodium-Glucose Transporter 2 | T116 | Amino Acid, Peptide, or Protein |
| 57 | Natrium-Glucose-Cotransporter 2 | C1565154 | Sodium-Glucose Transporter 2 | T123 | Biologically Active Substance |
| 90 | SGLT2 | C3665047 | Sodium-Glucose Transporter 2 Inhibitors [MoA] | T044 | Molecular Function |
| 97 | Inhibitoren | C3273807 | Sodium-Glucose Transporter 2 Inhibitors | T109 | Organic Chemical |
| 97 | Inhibitoren | C3273807 | Sodium-Glucose Transporter 2 Inhibitors | T121 | Pharmacologic Substance |
| 135 | Medikamenten | C0013227 | Pharmaceutical Preparations | T121 | Pharmacologic Substance |
| 169 | Patienten | C0030705 | Patients | T101 | Patient or Disabled Group |
| 183 | Herzinsuffizienz | C0018801 | Heart failure | T047 | Disease or Syndrome |
| 209 | Diabetes | C0011849 | Diabetes Mellitus | T047 | Disease or Syndrome |
| 244 | Stabilisierung | C1293130 | Stabilization | T061 | Therapeutic or Preventive Procedure |
| 263 | Besserung | C0438108 | Patient's condition improved | T033 | Finding |
| 277 | Herzinsuffizienz | C0018801 | Heart failure | T047 | Disease or Syndrome |
| 302 | SGLT2 | C3273807 | Sodium-Glucose Transporter 2 Inhibitors | T109 | Organic Chemical |
| 302 | SGLT2 | C3273807 | Sodium-Glucose Transporter 2 Inhibitors | T121 | Pharmacologic Substance |
| 308 | Hemmer | C3273807 | Sodium-Glucose Transporter 2 Inhibitors | T109 | Organic Chemical |
| 308 | Hemmer | C3273807 | Sodium-Glucose Transporter 2 Inhibitors | T121 | Pharmacologic Substance |
| 315 | verringern | C0392756 | Reduced | T033 | Finding |
