# Thesis continuation kit — 14 November 2026
Mohammad Omar Sharieff · Supervisor: Prof. Iris Steenhout

**Next milestone: a reviewed annotation protocol and five manually annotated development notes. No GPU is needed.**

## What has and has not been done
This kit was prepared from your attached proposal and Notebook 01, including its saved outputs. The raw `mtsamples.csv`, split manifest and exported notes were not attached. Consequently, the dataset has NOT been rerun, inspected or annotated here. Synthetic examples are explicitly labelled and are not gold data. No model has been trained, no extraction accuracy measured, and no OpenEMR integration demonstrated.

## Start here
1. Read `docs/plan_review.md`, then `docs/annotation_guide.md`.
2. Keep your original Notebook 01 and its existing split unchanged for now. Back up its outputs. Do not rerun it into the same directory: its current save cell overwrites files.
3. Copy this kit's contents into your thesis project root. Keep `src/`, `schemas/`, `examples/` and Notebook 02 together. Your existing exports should remain at `data/processed/dev_notes.jsonl` and `data/processed/split_manifest.json`.
4. In your thesis Python environment install the small dependency: `python -m pip install -r requirements.txt` (Jupyter is needed to open notebooks).
5. Open `02_schema_and_annotation_pilot.ipynb`. Run the synthetic example first. Then set `USE_REAL_DEV = True` and run the real-data cells. The notebook loads only development notes and the manifest. It never reads `test_notes.jsonl` or `all_encounters.csv`.
6. It creates up to five JSON tasks in `data/annotations/pilot/`. Open each task beside its corresponding development note, add evidence-backed items, fill annotator details, and move status from `draft` to `annotated`. The notebook prints a note and example template to help you.
7. Validate your edits, review ambiguities with an appropriate reviewer, revise the guide, and reannotate the pilot consistently. An `annotated` label means you completed it; `reviewed` requires an actual separate review. Never mark templates as gold automatically.
8. Continue the LaTeX draft at `thesis/main.tex`. Upload `main.tex` and `references.bib` together to your LaTeX project. Ensure the VUB package and its assets are installed. Compile with pdfLaTeX, BibTeX, pdfLaTeX, pdfLaTeX (or latexmk).

## Files
- `docs/plan_review.md`: corrected execution plan, research questions, notebook audit and compute fallback.
- `docs/annotation_guide.md`: proposed MVED v0.1, rules, evidence, review and mapping policy.
- `docs/evaluation_protocol.md`: proposed metrics, ablations, test-set protocol and logging requirements.
- `docs/literature_matrix.csv`: verified starting references and questions for full-text reading, not a completed systematic review.
- `02_schema_and_annotation_pilot.ipynb`: CPU-only next notebook with protected split handling.
- `schemas/annotation.schema.json`, `src/annotation.py`: JSON validation and evidence-span checks.
- `src/audit_capabilities.py`: offline audit of a saved OpenEMR CapabilityStatement; does not contact or write to a server.
- `thesis/main.tex`, `thesis/references.bib`: editable VUB-based thesis working draft with sourced background, documented current work and explicit planned sections.
- `logs/`: research diary, decision log, experiment register, integration matrix templates.

## Boundaries
The pilot schema is an intermediate annotation format, NOT FHIR. This kit does not implement a clinical extraction model, terminology service, full evaluator or FHIR importer. Those follow once the annotation rules are stable. Span checks prove that quoted text exists, not that an interpretation is clinically correct. JSON validity is not FHIR conformance or clinical safety.

The LaTeX source retains your VUB template. The VUB package is absent in the preparation environment, and the local pdfLaTeX format is unavailable, so the LaTeX source has not been compiled here. Confirm the official degree wording, faculty, submission date and whether a Dutch title page is required before submission. The Dutch page is disabled rather than filled with an unapproved translation.
