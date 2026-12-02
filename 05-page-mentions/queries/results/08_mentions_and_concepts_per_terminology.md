# 08_mentions_and_concepts_per_terminology.rq

```sparql
# How many mentions have a concept in each terminology, and how many different concepts that are.
PREFIX ds: <http://digistrucmed.org/>
SELECT ?class (COUNT(?mention) AS ?mentions) (COUNT(DISTINCT ?concept) AS ?concepts) WHERE {
  ?mention ds:hasAcceptedUmlsConcept|ds:hasAcceptedConcept ?concept .
  ?concept a ?class .
}
GROUP BY ?class
ORDER BY DESC(?mentions)
```

6 rows:

| class | mentions | concepts |
|---|---|---|
| ds:UMLSConcept | 201071 | 15700 |
| ds:SnomedConcept | 166692 | 11218 |
| ds:MeshConcept | 113585 | 3409 |
| ds:WikidataEntity | 14267 | 2618 |
| ds:LoincConcept | 2761 | 445 |
| ds:RxNormConcept | 489 | 164 |
