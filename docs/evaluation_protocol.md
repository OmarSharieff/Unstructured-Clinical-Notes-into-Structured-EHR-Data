# Evaluation protocol — draft to freeze before model selection

## Questions and conditions
Use the proposal's four questions. RQ1 measures faithful extraction and compares prompting/constrained decoding/optional adaptation. RQ2 measures code/unit normalization separately. RQ3 measures FHIR mapping and target ingestion. RQ4 measures runtime, memory and review workload. Failure analysis crosses all four.

## Splits and annotations
Keep current dev/test IDs unless a documented dataset revision is justified before experiments. Create labelled train data from eligible remaining notes, never from test or scored dev. Select demonstrations from train, or reserve specific dev examples as a prompt-building subset and exclude them from reported dev comparisons. If reserving dev examples, report the reduced evaluation count. Do not assume that 40 test notes can demonstrate clinical safety; rare fields may have only a handful of cases.

## Proposed metrics and denominators
| Metric | Definition and caveat |
|---|---|
| JSON parse rate | Parsed outputs / all attempted notes; retain failures and timeouts |
| Intermediate schema pass rate | Valid pilot-schema outputs / all attempted notes |
| Strict extraction P/R/F1 | Match item kind, literal entity text, assertion, temporality and experiencer one-to-one within a note. Define case/whitespace normalization in code before experiments. Duplicate predictions cannot earn multiple true positives. Report a separate span-localization score, since equivalent facts may have several mentions. |
| Attribute P/R/F1 | Match name/value to the correct matched entity, not globally. End-to-end scoring includes attributes on missed/spurious entities as FN/FP. Report dose and drug–dose binding separately. |
| Note-level exact match | Notes with all required reference facts and no extras / all notes; report alongside field metrics |
| Unsupported assertion rate | Human-adjudicated unsupported or contradicted predicted atomic facts / all predicted atomic facts; separately report notes with ≥1 unsupported fact / all attempted notes |
| Missing factual content | FN counts and recall, separately from unsupported predictions |
| Coverage after gating | Accepted predicted facts / all predicted facts, alongside accepted-output precision/recall; also accepted notes / all attempted notes |
| Normalization accuracy | Correct codes among eligible gold mentions, and accuracy conditional on correct extraction; count abstentions and unmappable items explicitly |
| FHIR conformance | Counts at resource and note levels against pinned base/profile/terminology validators; log warnings separately |
| Integration | Successful create AND read-back semantic agreement / attempted resources and notes; include unsupported operations and rejects |
| Operational | Wall-clock latency p50/p95, note/prompt/output tokens, peak RAM/VRAM, load vs warm-inference time, retries, training duration and human review minutes |

An incorrect extracted value is generally a FP and leaves the correct value as FN. A null/absent predicted field when gold is present is a FN, not a safe success. All-null output must have low recall. Do not reward agreement on thousands of empty fields through generic “accuracy.” If a denominator is zero, report not applicable rather than silently treating it as 100%.

Freeze matching rules, normalization aliases and any numeric tolerances on development data. Use strict lexical metrics as reproducible measures and a separately adjudicated semantic analysis for paraphrases. Do not label lexical disagreement as clinical hallucination without review. For codes, retain system, version and code, and define whether an accepted set of equivalent codes is allowed before testing. An apparently valid SNOMED/LOINC identifier may still be clinically wrong.

## Reliability analysis
Categorize format failure, omission, unsupported addition, wrong attribute binding, negation error, experiencer error, temporality error, normalization error, and mapping/integration error. Record severity with a reviewer; do not claim a validated clinical-risk score from arbitrary weights. Evidence-span checks can detect fabricated quotes but not incorrect interpretation of a real quote.

Report raw model outputs and post-gate results separately. A system can improve precision by rejecting nearly everything, so always report recall and coverage. Schema-constrained generation addresses structure, not truth.

## Comparison design
Use identical base checkpoints where feasible. Keep train/dev/test, schema, note preprocessing, max context, decoding and test hardware controlled. Record which factor changes in each ablation. Compare normalization with gold extractions as an oracle-input analysis as well as end-to-end model extractions. Run a small training-size learning curve if PEFT is feasible; a single successful training run is not proof of benefit. Include more than one training seed if affordable, otherwise disclose seed sensitivity as unmeasured.

## Uncertainty and final test
For final P/R/F1 and pairwise differences, bootstrap whole notes (or duplicate/patient groups if known), not independent fields. A proposed setting is 2,000 resamples with a recorded seed; finalize this in the protocol. Report counts, confidence intervals and per-category denominators. A tiny test set cannot certify safety, even with zero observed harmful errors.

“Test once” means one final frozen evaluation campaign. Predeclare the baseline and final systems you intend to compare, freeze prompts/checkpoints/normalizers/evaluator, and run all of them in that campaign. Do not tune from those results. Inspect final errors afterward for reporting only. If a genuinely broken evaluator must be corrected, disclose the correction and rerun all frozen systems consistently; do not conceal it as an untouched first evaluation.

## Log every run
Run ID; timestamp/timezone; code commit; dataset/split hashes; schema and guide versions; model and tokenizer immutable revision; quantization; adapter hash and training IDs; prompt text/hash and example IDs; decoding parameters/seed; runtime dependency lock; CPU/GPU/RAM/VRAM; context limits and truncation flags; raw response; parse/validation status; retries; normalized/mapped output; elapsed time; errors. Keep secrets and unauthorized clinical text out of public logs. Store failure outputs, not only successful examples.

Before real evaluation, implement and verify fixtures: identical prediction, empty prediction, wrong dose, dose attached to wrong drug, duplicate prediction, negated/family/history confusion, malformed JSON, timeout and missing unit. The supplied next notebook validates annotation syntax/evidence only; it is not the final scoring implementation.
