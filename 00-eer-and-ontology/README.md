# Step 0 — Unified EER Diagram & Ontology Overview

This directory holds the upstream reference EER diagram from [`SDM-TIB/MahsaThesis-DigiStrucMed`](https://github.com/SDM-TIB/MahsaThesis-DigiStrucMed) (`EER/GuidelineEER.png`, commit `8bd24db`) **and** a complete, color-coded unified EER diagram showing every reused element vs. every Step 5 ontology addition:

- **Unified EER Diagram (Base Steps 1–4 in yellow/green/grey + Step 5 additions in red):**
  - Rendered PNG: [`unified_guideline_eer_with_step5.png`](unified_guideline_eer_with_step5.png)
  - Vector SVG: [`unified_guideline_eer_with_step5.svg`](unified_guideline_eer_with_step5.svg)
  - Editable Draw.io source: [`unified_guideline_eer_with_step5.drawio`](unified_guideline_eer_with_step5.drawio)
  - Generator script: [`build_unified_eer.py`](build_unified_eer.py)
- **Upstream EER Diagram (Steps 1–4 original PNG):** [`GuidelineEER.png`](GuidelineEER.png)
- **Standalone Step 5 Branch EER:** [`../05-page-mentions/eer/step5_page_mentions_eer.drawio`](../05-page-mentions/eer/step5_page_mentions_eer.drawio) · [`.svg`](../05-page-mentions/eer/step5_page_mentions_eer.svg) · [`.png`](../05-page-mentions/eer/step5_page_mentions_eer.png)
- **Ontologies:**
  - Base ontology (Step 3, 23 Nov 2026): [`../step3-run/mahsa-2026-11-23/ds-ontology-tables.ttl`](../step3-run/mahsa-2026-11-23/ds-ontology-tables.ttl)
  - Step 5 ontology extension (+6 classes, +5 object properties, +9 datatype properties): [`../05-page-mentions/ontology/ds-ontology-page-mentions.ttl`](../05-page-mentions/ontology/ds-ontology-page-mentions.ttl)

## Unified EER Diagram (Existing Base vs. Step 5 Extensions)

![Unified GuideLineKG EER with Step 5 Extensions](unified_guideline_eer_with_step5.png)

## Original Reference EER (`GuidelineEER.png`)

![Upstream GuidelineEER](GuidelineEER.png)
