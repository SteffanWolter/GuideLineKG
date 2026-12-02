# 06_semantic_types_of_the_corpus.rq

```sparql
# What the guidelines talk about: the UMLS semantic types with the most mentions, and how many different concepts
# and guideline documents stand behind each.
PREFIX ds: <http://digistrucmed.org/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?typeId ?typeName (COUNT(DISTINCT ?mention) AS ?mentions) (COUNT(DISTINCT ?concept) AS ?concepts) (COUNT(DISTINCT ?guideline) AS ?guidelines) WHERE {
  ?guideline ds:hasPage ?page .
  ?page ds:hasPageMention ?mention .
  ?mention ds:hasAcceptedUmlsConcept ?concept .
  ?concept ds:hasSemanticType ?type .
  ?type ds:semanticTypeId ?typeId ; rdfs:label ?typeName .
}
GROUP BY ?typeId ?typeName
ORDER BY DESC(?mentions)
LIMIT 20
```

20 rows:

| typeId | typeName | mentions | concepts | guidelines |
|---|---|---|---|---|
| T047 | Disease or Syndrome | 21302 | 960 | 190 |
| T033 | Finding | 13116 | 1879 | 192 |
| T061 | Therapeutic or Preventive Procedure | 11628 | 962 | 186 |
| T080 | Qualitative Concept | 9365 | 678 | 182 |
| T121 | Pharmacologic Substance | 9328 | 901 | 152 |
| T170 | Intellectual Product | 8629 | 717 | 193 |
| T098 | Population Group | 8108 | 172 | 175 |
| T097 | Professional or Occupational Group | 7636 | 253 | 178 |
| T058 | Health Care Activity | 7208 | 599 | 182 |
| T169 | Functional Concept | 6752 | 475 | 185 |
| T101 | Patient or Disabled Group | 6551 | 26 | 156 |
| T081 | Quantitative Concept | 6314 | 542 | 146 |
| T078 | Idea or Concept | 6165 | 284 | 167 |
| T074 | Medical Device | 5931 | 361 | 165 |
| T079 | Temporal Concept | 5553 | 343 | 171 |
| T046 | Pathologic Function | 4163 | 301 | 149 |
| T073 | Manufactured Object | 4132 | 437 | 166 |
| T109 | Organic Chemical | 3999 | 618 | 106 |
| T016 | Human | 3869 | 3 | 131 |
| T062 | Research Activity | 3740 | 209 | 105 |
