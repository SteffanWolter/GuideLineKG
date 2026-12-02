# 07_guideline_page_text.rq

```sparql
# A guideline document with its metadata, and the words of a page that a mention points to: the page text between
# the offsets of the mention.
PREFIX ds: <http://digistrucmed.org/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?title ?year ?issuingBody ?pageNumber ?mentionText ?fromPageText WHERE {
  ?guideline ds:hasPage ?page ; ds:title ?title .
  OPTIONAL { ?guideline ds:date ?year }
  OPTIONAL { ?guideline ds:issuingBody ?issuingBody }
  ?page ds:pageNumber ?pageNumber ; ds:pageText ?text ; ds:hasPageMention ?mention .
  ?mention rdfs:label ?mentionText ; ds:charStart ?start ; ds:charEnd ?end .
  BIND(SUBSTR(?text, ?start + 1, ?end - ?start) AS ?fromPageText)
  FILTER(?page = <http://digistrucmed.org/page/001e8c5a94b5b58f062af82e479fcdd57a0282d84242b143b353e3b5b2029c05_p0001>)
}
ORDER BY ?start
LIMIT 15
```

15 rows:

| title | year | issuingBody | pageNumber | mentionText | fromPageText |
|---|---|---|---|---|---|
| SGLT2 (Natrium-Glucose-Cotransporter 2)-Inhibitoren |  | ESC | 1 | SGLT2 | SGLT2 |
| SGLT2 (Natrium-Glucose-Cotransporter 2)-Inhibitoren |  | ESC | 1 | Natrium-Glucose-Cotransporter 2 | Natrium-Glucose-Cotransporter 2 |
| SGLT2 (Natrium-Glucose-Cotransporter 2)-Inhibitoren |  | ESC | 1 | Natrium-Glucose-Cotransporter 2 | Natrium-Glucose-Cotransporter 2 |
| SGLT2 (Natrium-Glucose-Cotransporter 2)-Inhibitoren |  | ESC | 1 | SGLT2 | SGLT2 |
| SGLT2 (Natrium-Glucose-Cotransporter 2)-Inhibitoren |  | ESC | 1 | Inhibitoren | Inhibitoren |
| SGLT2 (Natrium-Glucose-Cotransporter 2)-Inhibitoren |  | ESC | 1 | Medikamenten | Medikamenten |
| SGLT2 (Natrium-Glucose-Cotransporter 2)-Inhibitoren |  | ESC | 1 | Patienten | Patienten |
| SGLT2 (Natrium-Glucose-Cotransporter 2)-Inhibitoren |  | ESC | 1 | Herzinsuffizienz | Herzinsuffizienz |
| SGLT2 (Natrium-Glucose-Cotransporter 2)-Inhibitoren |  | ESC | 1 | Diabetes | Diabetes |
| SGLT2 (Natrium-Glucose-Cotransporter 2)-Inhibitoren |  | ESC | 1 | Stabilisierung | Stabilisierung |
| SGLT2 (Natrium-Glucose-Cotransporter 2)-Inhibitoren |  | ESC | 1 | Besserung | Besserung |
| SGLT2 (Natrium-Glucose-Cotransporter 2)-Inhibitoren |  | ESC | 1 | Herzinsuffizienz | Herzinsuffizienz |
| SGLT2 (Natrium-Glucose-Cotransporter 2)-Inhibitoren |  | ESC | 1 | SGLT2 | SGLT2 |
| SGLT2 (Natrium-Glucose-Cotransporter 2)-Inhibitoren |  | ESC | 1 | Hemmer | Hemmer |
| SGLT2 (Natrium-Glucose-Cotransporter 2)-Inhibitoren |  | ESC | 1 | verringern | verringern |
