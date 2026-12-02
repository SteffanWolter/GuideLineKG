# 05_assertions_with_umls_concepts.rq

```sparql
# What the two steps give together: the normative assertions of step 3 in one guideline document, with the UMLS
# concept and the semantic type of each entity they are about. Concept and type come from step 5: the entity is the
# same span as a page mention, and the page mention has a UMLS concept.
PREFIX ds: <http://digistrucmed.org/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?assertion ?role ?entityText ?cui ?conceptName ?typeName WHERE {
  <http://digistrucmed.org/guideline/001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05> ds:hasPage ?page .
  ?page ds:hasPageMention ?mention .
  ?mention ds:alignedEntity ?entity ; ds:inTextUnit ?textUnit ; ds:hasAcceptedUmlsConcept ?concept .
  ?concept ds:umlsCui ?cui ; ds:umlsCanonicalName ?conceptName ; ds:hasSemanticType ?type .
  ?type rdfs:label ?typeName .
  ?textUnit ds:hasNormativeAssertion ?assertion .                                      # step 3
  ?assertion ?role ?entity .                                                           # step 3
  ?entity rdfs:label ?entityText .
  FILTER(?role IN (ds:hasTargetEntity, ds:hasPopulationEntity, ds:hasConditionEntity, ds:hasParameterEntity))
}
ORDER BY ?assertion ?role
```

33 rows, the first 20:

| assertion | role | entityText | cui | conceptName | typeName |
|---|---|---|---|---|---|
| ds:normative-assertion/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/na_0004 | ds:hasParameterEntity | Niere | C0022646 | Kidney | Body Part, Organ, or Organ Component |
| ds:normative-assertion/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/na_0006 | ds:hasParameterEntity | komplex | C0439855 | Complex | Qualitative Concept |
| ds:normative-assertion/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/na_0008 | ds:hasConditionEntity | Nierenprobleme | C0812426 | Kidney problem | Sign or Symptom |
| ds:normative-assertion/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/na_0008 | ds:hasTargetEntity | SGLT2-Inhibitoren | C3273807 | Sodium-Glucose Transporter 2 Inhibitors | Pharmacologic Substance |
| ds:normative-assertion/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/na_0008 | ds:hasTargetEntity | SGLT2-Inhibitoren | C3273807 | Sodium-Glucose Transporter 2 Inhibitors | Organic Chemical |
| ds:normative-assertion/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/na_0009 | ds:hasParameterEntity | Blutzuckerspiegel | C0428554 | Finding of blood glucose level | Laboratory or Test Result |
| ds:normative-assertion/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/na_0009 | ds:hasTargetEntity | SGLT2-Inhibitoren | C3273807 | Sodium-Glucose Transporter 2 Inhibitors | Pharmacologic Substance |
| ds:normative-assertion/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/na_0009 | ds:hasTargetEntity | SGLT2-Inhibitoren | C3273807 | Sodium-Glucose Transporter 2 Inhibitors | Organic Chemical |
| ds:normative-assertion/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/na_0010 | ds:hasTargetEntity | SGLT2-Inhibitoren | C3273807 | Sodium-Glucose Transporter 2 Inhibitors | Pharmacologic Substance |
| ds:normative-assertion/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/na_0010 | ds:hasTargetEntity | SGLT2-Inhibitoren | C3273807 | Sodium-Glucose Transporter 2 Inhibitors | Organic Chemical |
| ds:normative-assertion/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/na_0011 | ds:hasConditionEntity | Pilzinfektionen | C0026946 | Mycoses | Disease or Syndrome |
| ds:normative-assertion/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/na_0012 | ds:hasConditionEntity | sinkendem Blutdruck | C0232107 | Decreased blood pressure | Sign or Symptom |
| ds:normative-assertion/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/na_0013 | ds:hasTargetEntity | Diuretika | C0012798 | Diuretics | Pharmacologic Substance |
| ds:normative-assertion/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/na_0014 | ds:hasTargetEntity | Diuretika | C0012798 | Diuretics | Pharmacologic Substance |
| ds:normative-assertion/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/na_0015 | ds:hasConditionEntity | Dehydrierung | C0011175 | Dehydration | Disease or Syndrome |
| ds:normative-assertion/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/na_0015 | ds:hasParameterEntity | SGLT2-Inhibitoren | C3273807 | Sodium-Glucose Transporter 2 Inhibitors | Pharmacologic Substance |
| ds:normative-assertion/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/na_0015 | ds:hasParameterEntity | SGLT2-Inhibitoren | C3273807 | Sodium-Glucose Transporter 2 Inhibitors | Organic Chemical |
| ds:normative-assertion/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/na_0016 | ds:hasTargetEntity | medizinische Behandlung | C0237726 | general medical treatment | Health Care Activity |
| ds:normative-assertion/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/na_0017 | ds:hasParameterEntity | beendet | C0457454 | Discontinuation | Functional Concept |
| ds:normative-assertion/su_001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001/na_0017 | ds:hasTargetEntity | SGLT2-Inhibitoren | C3273807 | Sodium-Glucose Transporter 2 Inhibitors | Pharmacologic Substance |
