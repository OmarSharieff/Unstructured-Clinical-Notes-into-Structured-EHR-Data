# Annotation guide — proposed MVED v0.1
Status: pilot proposal, not yet clinically adjudicated. MVED means minimum viable encounter dataset. Freeze v1 only after the five-note pilot and review. This intermediate JSON is deliberately separate from FHIR so annotators do not have to invent administrative fields.

## Unit and input
One record is one supplied transcription, not a verified patient or encounter. Use only its transcription as evidence. Do not use sample titles, descriptions, keywords, model predictions or medical knowledge to complete missing facts. Keep text byte content stable; offsets are Python Unicode character offsets (zero-based start, exclusive end), NOT byte offsets or JavaScript UTF-16 offsets.

## Scope and minimum fields
Annotate explicit clinically relevant mentions in the following categories. Each item records kind, literal text, assertion, temporality, experiencer, exact source evidence and attributes. Each attribute has its own evidence.
| Kind | Meaning | Allowed attributes in v0.1 |
|---|---|---|
| reason_for_visit | Explicit complaint/reason | None |
| history | Relevant medical/surgical/family/social history | None; context in text and experiencer |
| condition | Assessment/diagnosis/problem mention | None; assertion/temporality separate |
| medication | Named drug mention or change | dose, dose_unit, route, frequency, duration, action |
| allergy | Allergy statement including explicit absence | reaction |
| observation | Named measurement/finding | value, unit |
| plan | Order, referral or follow-up instruction | action, timing |

For the first pilot retain source wording for attribute values. No automatic unit conversion, diagnosis inference or terminology coding is included. For a blood-pressure reading, preserve the compound value (e.g. 120/80) in this pilot; component mapping is a later deterministic normalization task.

## Rules
1. **Evidence first.** Copy literal source text for `text`; include a context span containing that literal text. A span can include nearby cues such as “denies” or “mother.” Add attribute-specific spans to disambiguate drug–dose relations. Repeated mentions at distinct positions remain distinct in the annotation; deduplication into encounter facts is a later documented step.
2. **Assertion.** `affirmed`, `negated`, `uncertain`, or `conditional`. “Possible pneumonia” is uncertain. “If symptoms persist…” is conditional. A negated diagnosis must not become an active problem.
3. **Temporality.** `current`, `historical`, `planned`, or `unspecified`. Do not manufacture dates. The note's tense and section context may support a label; log unclear cases.
4. **Experiencer.** `patient`, `family`, `other`, or `unspecified`. “Mother had diabetes” is family history, not a patient's diagnosis. Ordinary patient-focused statements may use patient; quote the family cue when it changes that interpretation.
5. **Missingness.** No mention of an allergy means no allergy item. Explicit “No known allergies” is a negated allergy item. “Allergies unknown” is an uncertain allergy item. Do not collapse these. Missing medication attributes are absent from the list; they are not empty strings, zeros or guesses. Required context labels can be `unspecified` where defined.
6. **Medication context.** Preserve reported use versus start/stop/change instructions via an `action` attribute when explicitly stated. Never infer a new prescription from a home-medication list. Never infer dose/route/frequency from a usual regimen. A dose that exists elsewhere in the note can still belong to another drug.
7. **Conflicts.** Retain separately supported conflicting mentions, flag review, and record the conflict in the annotation comment; do not choose silently. Use time/context cues where explicit.
8. **Ambiguity.** Add a review reason and preserve the defensible literal extraction; do not insert a guessed code or inferred value. Escalate clinical interpretation to the reviewer.
9. **Entity boundaries.** Use the smallest literal phrase identifying the entity; evidence can be a longer sentence. Initially preserve all explicit repeated mentions rather than selecting one arbitrary location. Decide any later aggregation policy before scoring.
10. **Unsupported/malformed notes.** Keep the record and document why annotation is difficult. Do not remove hard notes after viewing model performance.

## Synthetic illustrations (not dataset labels)
- “No known allergies.” → allergy / negated / current / patient, with that exact evidence.
- “Mother has diabetes.” → history / affirmed / current / family; not a patient Condition.
- “Possible pneumonia.” → condition / uncertain; no promotion to confirmed disease.
- “Takes aspirin; dose unknown.” → medication `aspirin`, no dose attribute.
- “Start aspirin 75 mg daily.” → medication `aspirin`, explicit action/dose/dose_unit/frequency. This is an illustration of text extraction, not prescribing advice.

## Human workflow
Time the five-note dev pilot. Record ambiguous cases and revise the guide before scaling. Annotate remaining dev under the frozen guide, rechecking pilot labels after changes. Seek independent double annotation on a prespecified subset (e.g. 10 development notes) and adjudicate disagreements. Record exact-match/span agreement for entities and attribute agreement after matching; do not report kappa without a defined unit and category scheme. If only one annotator is available, describe the reference as single-annotator and disclose the limitation. Computational validation is not clinical adjudication.

Test labels need the same guide. Prefer independent annotation blind to model output and design decisions. If impossible, freeze guide, annotate test without model outputs, hash and seal references, then develop only on dev; record that the modeller has seen test text. Supervisor review is particularly valuable for dosage, negation and temporal interpretation. Do not use model-generated annotations as an independent gold standard.

## Proposed FHIR mapping (requires implementation and profile validation)
| Intermediate information | Candidate resource/element | Boundary |
|---|---|---|
| Reason for visit | Encounter.reasonCode / narrative | Encounter metadata may be missing |
| Diagnosed problem | Condition | Preserve verification/clinical status; not all mentions are diagnoses |
| Reported medication use | MedicationStatement | Not automatically MedicationRequest; server may not support it |
| Medication order | MedicationRequest | Need supported order intent/status and patient context |
| Allergy | AllergyIntolerance | Distinguish unknown, absent, negated and positive statements |
| Measurement | Observation | Units, components, status and subject require explicit handling |
| Orders/referrals | ServiceRequest | Separate requested action from performed Procedure |
| Other history/plan text | Narrative or appropriate resource after design review | No universal one-resource mapping |
| Source note | DocumentReference where supported | Import capability must be checked |

Use deterministic mapping after extraction and normalization. Create synthetic patient identifiers and administrative test context outside the clinical extractor, and mark them as sandbox metadata. Never mix generated IDs/status assumptions into extraction accuracy. If a required FHIR field cannot be supported, reject/flag that resource or use a documented permitted absent-data mechanism; do not invent a clinical fact to pass validation.

FHIR R4 reference: https://hl7.org/fhir/R4/medicationstatement.html . Validation reference: https://hl7.org/fhir/R4/validation.html . The reference schema in this kit does not implement these FHIR rules.
