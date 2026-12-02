# 04_guidelines_that_share_a_concept.rq

```sparql
# The concepts connect the guideline documents: the UMLS concepts that occur in the most guideline documents, with
# their semantic type. A concept with several semantic types has one row per type.
PREFIX ds: <http://digistrucmed.org/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?cui ?conceptName ?typeName (COUNT(DISTINCT ?guideline) AS ?guidelines) (COUNT(DISTINCT ?mention) AS ?mentions) WHERE {
  ?guideline ds:hasPage ?page .
  ?page ds:hasPageMention ?mention .
  ?mention ds:hasAcceptedUmlsConcept ?concept .
  ?concept ds:umlsCui ?cui ; ds:umlsCanonicalName ?conceptName ; ds:hasSemanticType ?type .
  ?type rdfs:label ?typeName .
}
GROUP BY ?cui ?conceptName ?typeName
ORDER BY DESC(?guidelines) DESC(?mentions)
LIMIT 20
```

20 rows:

| cui | conceptName | typeName | guidelines | mentions |
|---|---|---|---|---|
| C0030705 | Patients | Patient or Disabled Group | 155 | 6276 |
| C0018801 | Heart failure | Disease or Syndrome | 153 | 4980 |
| C0087111 | Therapeutic procedure | Therapeutic or Preventive Procedure | 147 | 2204 |
| C0031831 | Physicians | Professional or Occupational Group | 146 | 3283 |
| C0018787 | Heart | Body Part, Organ, or Organ Component | 139 | 1259 |
| C0027361 | Persons | Population Group | 135 | 4956 |
| C0025080 | Medical Devices | Medical Device | 121 | 893 |
| C0013227 | Pharmaceutical Preparations | Pharmacologic Substance | 114 | 1050 |
| C0012634 | Disease | Disease or Syndrome | 113 | 533 |
| C1457887 | Symptoms | Sign or Symptom | 104 | 874 |
| C0037459 | Societies, Medical | Professional Society | 103 | 847 |
| C0162791 | Guidelines | Intellectual Product | 103 | 651 |
| C0011900 | Diagnosis | Diagnostic Procedure | 101 | 578 |
| C0035647 | Risk | Idea or Concept | 99 | 1132 |
| C0034866 | Recommendation | Idea or Concept | 92 | 1673 |
| C0018724 | Health Personnel | Professional or Occupational Group | 92 | 813 |
| C0442805 | Increase | Functional Concept | 90 | 488 |
| C0439228 | day | Temporal Concept | 90 | 386 |
| C0086418 | Homo sapiens | Human | 89 | 3534 |
| C0392756 | Reduced | Finding | 89 | 801 |
