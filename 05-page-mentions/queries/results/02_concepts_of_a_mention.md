# 02_concepts_of_a_mention.rq

```sparql
# The concepts one mention was linked to, one per terminology: the UMLS concept with ds:hasAcceptedUmlsConcept of
# ds-ontology-tables.ttl, the concepts of SNOMED CT, MeSH, RxNorm, LOINC and Wikidata with ds:hasAcceptedConcept.
PREFIX ds: <http://digistrucmed.org/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?mentionText ?class ?code ?conceptName WHERE {
  BIND(<http://digistrucmed.org/page-mention/001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001_m0114> AS ?mention)
  ?mention rdfs:label ?mentionText .
  {
    ?mention ds:hasAcceptedUmlsConcept ?concept .
    ?concept a ?class ; ds:umlsCui ?code .
    OPTIONAL { ?concept ds:umlsCanonicalName ?conceptName }
  } UNION {
    ?mention ds:hasAcceptedConcept ?concept .
    ?concept a ?class .
    OPTIONAL { ?concept ds:conceptCode ?code }
    OPTIONAL { ?concept ds:wikidataId ?code }
    OPTIONAL { ?concept rdfs:label ?conceptName }
  }
}
ORDER BY ?class
```

3 rows:

| mentionText | class | code | conceptName |
|---|---|---|---|
| medizinische Behandlung | ds:MeshConcept | D013812 | Therapeutic |
| medizinische Behandlung | ds:SnomedConcept | 781087000 | Medical care |
| medizinische Behandlung | ds:UMLSConcept | C0237726 | general medical treatment |
