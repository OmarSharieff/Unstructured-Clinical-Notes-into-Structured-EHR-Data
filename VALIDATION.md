# Validation performed on 14 November 2026

- Notebook file passed nbformat validation and every cell executed in default synthetic mode.
- Valid synthetic annotations passed. Wrong dose, offset, source checksum, note ID, draft status, self-review and inappropriate attributes were rejected.
- A fixture loaded development notes without any test-text file present. Overlapping split IDs were rejected.
- Existing annotation files resisted overwrite.
- Python source parsed successfully.
- No real notes were available: no real-data execution, annotation, model evaluation or EHR integration was performed.
- LaTeX compilation could not run: VUB package and the local pdfLaTeX format were unavailable. Source is supplied for compilation in your VUB/Overleaf environment; layout is unverified.
