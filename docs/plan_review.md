# Review and revised execution plan

## Overall assessment
The five-phase plan has a good direction: local models, held-out evaluation, provenance, an EHR demonstration and error analysis. It is not yet a defensible experimental protocol. The highest-priority work is data definition and annotation, not waiting for HPC or installing several model frameworks.

## Corrections before continuing
| Issue | Correction |
|---|---|
| Research questions changed | The proposal has four questions: faithful extraction; normalization; FHIR/OpenEMR ingestion; operational constraints. Prompting and PEFT are experimental conditions under these questions, not new approved RQ labels. Ask the supervisor to endorse any formal revision. |
| Gold standard defined only on dev | Both dev and test need human reference annotations. Train needs input–target pairs if supervised adaptation is attempted. Raw notes alone are insufficient for supervised QLoRA. |
| Test “never opened” | Test must be annotated. Prefer an independent annotator who never sees model outputs. If you are the only annotator, freeze the guide first, annotate without models, seal labels, and disclose prior exposure. Never use test labels or scores to change prompts or select checkpoints. |
| All medication mentions mapped to orders | Distinguish reported medication use, new orders, administration and discontinuation. A mention is not automatically a MedicationRequest. |
| JSON equated with FHIR validity | Separate JSON syntax, intermediate schema, FHIR structure/profiles/invariants/terminology, evidence fidelity, and successful ingestion/read-back. |
| Broad code generation | First extract literal text and evidence; normalize in a separate stage using versioned terminology candidates. Allow unmapped values; do not invent a code. |
| API write support assumed | Pin OpenEMR version/image digest, inspect its `/metadata` and Swagger per resource and operation, then perform one synthetic create/read-back test. Current development documentation does not establish your installation's capabilities. |
| EU alignment assumed from FHIR | FHIR R4 alone is not EU conformity. Pin specific published profiles and document satisfied, missing and inapplicable requirements. EPS alignment is optional in the proposal; do not expand into a complete patient-summary implementation by default. |
| Literature/writing deferred | Read and write throughout; finish methods before model experiments. |

## What Notebook 01 actually establishes
Saved outputs report 4,999 input rows, 4,966 non-empty notes, 2,357 distinct stripped transcription strings and 212 retained notes. These are observations from an existing run, not independently reproduced findings. The raw SHA-256 printed in the notebook is `83a65fd7ca071930264e27e6fb011bc5303a21294ff734d7a8198cfbb1db7a2a`.

Good practices: raw-file checksum, stable source-linked note IDs, seed 42, exact deduplication before splitting, dev/test disjointness assertions, a manifest with IDs and versions, and CSV/JSONL exports. The 40/40 split is a reasonable pilot commitment, not evidence of adequate statistical power.

Specific limitations:
1. **Order-dependent specialty filtering.** `drop_duplicates(transcription)` retains the first row globally, then specialty filtering is applied. If an identical text also occurs in a selected specialty but its first row is in another specialty, it is lost. This is a cohort-definition choice with potentially large effects. Preserve all specialty labels per duplicate group in a future cohort version. Define eligibility as “any original label belongs to the selected set” if that matches the intended scope. Do not silently replace the current cohort or its test set.
2. **Near duplicates remain.** Exact text equality does not catch formatting changes, template variants or lightly edited copies. A future audit should use normalized fingerprints and similarity candidates, review their meaning and keep related notes in the same split. A duplicate check is not patient grouping. The current export does not establish patient identity or patient-level independence.
3. **Category labels do not establish encounter type.** “General Medicine” and “Consult - History and Phy.” are selection proxies; document actual inclusion criteria using dev notes. The corpus is not proven to represent Belgian clinical records or outpatient visits.
4. **All-encounters export contains held-out notes.** Do not use it for browsing, demonstrations, retrieval or training. Exclude both dev and test IDs before considering the remainder for train; audit duplicate-group leakage too.
5. **No training split exists.** Numerically 212 − 40 − 40 = 132 notes remain outside the current split. This is only a candidate training pool, subject to eligibility and duplicate checks, not 132 annotated training examples.
6. **Metadata leakage.** Feed only `transcription` to the extraction model initially. `description`, `keywords`, and `sample_name` can reveal labels and are not ordinary note input.
7. **Reruns can overwrite exports.** Freeze current artifacts by checksums and retain a versioned copy. Future scripts should refuse overwrite or use a new dataset-version directory.
8. **CSV import assumes an index column.** `index_col=0` is appropriate only if the first column really is the source row ID. Verify uniqueness/non-null IDs and expected column names on the original export.
9. **Data rights and provenance pending.** Record how this precise CSV was obtained, usage/redistribution permissions and any privacy review. Availability of transcription examples does not establish permission to redistribute them. Do not publish raw notes in GitHub by default.

## Preserve or revise the split?
For immediate work, preserve v1 and use dev only. Before model selection, resolve the duplicate/eligibility issue. If a new cohort is necessary, record a v2 manifest, the change rationale and any prior test exposure. Preserve a truly unexposed evaluation reserve if possible; never reclassify exposed test notes as “untouched.” Keep test notes out of manual duplicate browsing by delegating their audit where possible. Report residual leakage uncertainty if it cannot be resolved.

## Proposed schedule from now (relative weeks, not a promised submission calendar)
| Window | Work | Exit evidence |
|---|---|---|
| Weeks 1–2 | Preserve split, pilot five dev notes, agree MVED and guide; literature and methods writing | Schema v1, reviewed pilot, ambiguity log; compute-independent work complete |
| Weeks 3–4 | Finish dev annotation; separate test annotation workflow; establish optional train pool and labelling budget | Frozen annotation guide, reviewer/adjudication records, label hashes |
| Weeks 3–5, parallel | Install pinned OpenEMR sandbox and probe a synthetic resource; implement evaluator using synthetic fixtures | Capability matrix, create/read-back log or documented blocking gap; checked metric implementation |
| Weeks 5–8 | One small local model; zero-shot, few-shot, constrained generation and evidence checks | Reproducible dev runs, fixed prompts and schema, raw and accepted-output results |
| Weeks 8–11 | Optional supervised LoRA/QLoRA if labelled train data and compute exist; independent normalization experiments | Learning curve and fair comparison, or documented scope reduction |
| Weeks 11–13 | Error analysis, mapping/integration, resource measurements; freeze compared configurations | Protocol and configuration hashes, no unresolved evaluator bugs |
| Week 14 onward | One final evaluation campaign, uncertainty analysis, thesis synthesis and reproducibility audit | Frozen results for predeclared systems; completed limitations and conclusions |

Write weekly throughout. If the actual deadline is nearer, reduce models and field scope before reducing validation. Your supervisor's “within a month” is relative to the email date, which was not supplied; do not invent a new deadline. If replacement data arrives, create a new versioned domain/cohort and decide its evaluation role before inspecting its results.

## Minimal experiment ladder
A: one instruction model, zero-shot, unconstrained. B: same model, few-shot with fixed training examples (or designated prompt-development examples excluded from dev scoring). C: B plus schema-constrained decoding. D: C plus evidence/semantic review gates. E: same base model adapted on separate annotated train data, using the same inference constraints as C/D.

Compare one factor at a time. Keep separate unconstrained versus constrained zero-shot runs if you need to isolate decoding from demonstrations. Record demonstration token budget and truncation. Start with a small locally runnable model chosen after a hardware smoke test; 7B/8B is not a prerequisite. Do not assert that a parameter count or 4-bit weights guarantee enough VRAM: context/KV cache and training activations matter. Pin model revision, tokenizer and runtime before reported experiments.

## HPC access
VUB's official access page says non-PhD student accounts must be requested by a professor/promoter via a form unavailable to students: https://hpc.vub.be/docs/access/ . Confirm that this step has happened; asking only for a GPU partition is not the same as an account request. You can ask HPC support about the administrative process while awaiting your supervisor. This kit sends no emails. Schema design, annotation, evaluator fixtures, writing and an EHR sandbox can proceed without a GPU.

## Decisions for the next supervision meeting
Confirm the minimum field scope and clinical reviewer; approve the four-RQ interpretation; decide whether PEFT is mandatory or conditional; agree test annotation safeguards; confirm target OpenEMR release and European profiles; check dataset permissions and compute-account sponsorship. These decisions do not block the dev-only pilot.
