# 01_mention_to_text_unit_and_entity.rq

```sparql
# The page mention of the example in the request of 23 November (occurrence 114 on the first page of document
# 001e8c5a…, earlier a JSON literal with "text_unit_id":"tu_0015","entity_id":"e_0065"): its text unit and its
# entity are nodes of step 3, reached by two edges of step 5.
PREFIX ds: <http://digistrucmed.org/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?mentionText ?start ?end ?textUnit ?textUnitText ?entity ?entityType WHERE {
  BIND(<http://digistrucmed.org/page-mention/001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001_m0114> AS ?mention)
  ?page ds:hasPageMention ?mention .
  ?mention rdfs:label ?mentionText ; ds:charStart ?start ; ds:charEnd ?end ;
           ds:inTextUnit ?textUnit ; ds:alignedEntity ?entity .
  ?textUnit a ds:TextUnit ; ds:verbatimText ?textUnitText .          # step 3
  ?entity a ds:ExtractedEntity ; ds:entityType ?entityType .         # step 3
}
```

1 rows:

| mentionText | start | end | textUnit | textUnitText | entity | entityType |
|---|---|---|---|---|---|---|
| medizinische Behandlung | 2410 | 2433 | ds:text-unit/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/tu_0015 | Diese schwerwiegende Erkrankung erfordert eine sofortige medizinische Behandlung. | ds:entity-mention/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/e_0065 | ds:entity-type/PROCEDURE_OR_INTERVENTION |
