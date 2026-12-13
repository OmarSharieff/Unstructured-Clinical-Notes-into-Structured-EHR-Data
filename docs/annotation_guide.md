# Clinical Annotation Guide

**Project:** Methodologies for Adapting Local Large Language Models for Reliable Transformation of Unstructured Clinical Notes into Structured EHR Data  
**Guide version:** 0.2 (provisional pilot revision)  
**Annotation schema:** 0.1 (`schemas/annotation.schema.json`)  
**Last updated:** 13 December 2026  
**Status:** Working protocol; refine after the five-note pilot and supervisor feedback.

## 1. Purpose

This guide defines a consistent method for transforming unstructured physician encounter notes into an evidence-grounded Minimum Viable Encounter Dataset (MVED). The annotations are intended for methodological development and evaluation of local LLM extraction.

Annotate what the clinician documented, not what a clinician might infer or what is medically plausible. The intermediate representation is not FHIR, a new clinical diagnosis, a prescription, or a clinically approved EHR entry. Terminology normalization and OpenClinic mapping are separate downstream stages.

## 2. Scope and data separation

- Use the exact processed `transcription` associated with the note ID; do not use titles, keywords or summaries to fill gaps.
- Work on the five designated development pilot notes: `mts_3201`, `mts_3239`, `mts_3249`, `mts_3255`, `mts_3277`.
- Read the entire note, including subjective findings, history, examination, investigations, assessment and plan.
- Include encounter reasons, relevant history, diagnoses, medications, allergies, selected observations and management plans, including documented negative or uncertain findings.
- Include normal findings relevant to the presenting illness or management (e.g., preserved oral intake, absence of acute distress, normal respiratory findings). Routine unrelated normal findings can be excluded provisionally; flag doubtful exclusions. Apply the same rule across notes and revisit the pilot once the scope is agreed.
- Retain relevant family and household-contact information provisionally, with the appropriate experiencer. Never represent it as a patient finding.
- Exclude administrative identifiers, demographic fields as standalone items (not supported by this schema), billing, unrelated boilerplate and unsupported inferences. Extract relevant documented investigation results, not raw imaging/device data.
- Do not load held-out test notes in the pilot app, use them as examples, or tune on them. Keep the existing split manifest unchanged.

## 3. Clinical categories and permitted attributes

Use exactly the following `kind` values and category-specific attributes defined in `src/annotation.py`. An empty attribute list is valid where no permitted attribute is documented.

| `kind` | Definition | Permitted attribute names |
| --- | --- | --- |
| `reason_for_visit` | Explicit presenting complaint or reason for the encounter | None |
| `history` | Relevant past medical events, historical findings and family history | None |
| `condition` | Clinician-documented diagnosis or assessment, including uncertain diagnoses | None |
| `medication` | Named medication use, supply, order, change or recommendation | `dose`, `dose_unit`, `route`, `frequency`, `duration`, `action` |
| `allergy` | Documented allergen, allergy or explicit absence of allergy history | `reaction` |
| `observation` | Symptoms, examination findings, measurements, laboratory and imaging results | `value`, `unit` |
| `plan` | Non-medication management advice, referral, follow-up or intended investigation | `action`, `timing` |

Prefer the most specific applicable category. Do not duplicate a presenting complaint as an observation, or a medication recommendation as a plan, solely to populate multiple categories. Use a separate item when there is a genuinely distinct documented fact or context. A historical medication stays `medication`; an allergy history stays `allergy`. A test result is an `observation`; a proposed test not yet performed is a `plan`.

## 4. Annotation structure

Each note is a JSON object with `schema_version`, `note_id`, `source_sha256`, `status`, `annotator`, `reviewer`, `comment` and `items`.

Each element in `items` must be a single object containing:

| Field | Rule |
| --- | --- |
| `kind` | One category from Section 3 |
| `text` | Exact, nonempty contiguous substring of the supporting quotation |
| `assertion` | One value from Section 6 |
| `temporality` | One value from Section 7 |
| `experiencer` | One value from Section 8 |
| `evidence` | Object with `start`, `end` and `quote` |
| `attributes` | List of objects with `name`, `value` and `evidence` |
| `review_reasons` | List of nonempty strings documenting ambiguities or representation limitations; use `[]` if none |

Never nest a list of clinical items inside `items`. In Python, use `append(item)` for one item or `extend(items)` for multiple items. Do not add arbitrary JSON keys or unsupported attribute names.

## 5. Literal extraction and evidence

1. Copy the clinical entity exactly as written, preserving capitalization, spelling and punctuation within the chosen span. Do not rearrange words or expand abbreviations.
2. Choose the shortest meaningful contiguous entity text. If a finding cannot be expressed as a short literal phrase without losing meaning, retain the longer source phrase.
3. Choose a quotation that supports the entity **and** its clinical context. Include negation cues, relevant section/anatomical headings, timing, qualifiers and subject references when needed. A whole sentence is not mandatory if a shorter quotation is sufficient.
4. Keep negation outside the entity text where possible: `acute distress` with evidence `in no acute distress`, not a negated entity with a second negation embedded in its name.
5. Every attribute value must occur literally inside its own evidence quotation. Ensure the evidence supports its relationship to the correct entity, not merely its presence somewhere in the note.
6. Evidence offsets use zero-based Unicode character positions, with an exclusive end index: `text[start:end] == quote` for the source transcription. Let the app calculate offsets and select the correct occurrence when a quotation repeats.
7. Do not edit the processed source text to make evidence match. Preserve its SHA-256 checksum. Resolve mismatches against the correct source rather than bypassing validation.

Examples from the first pilot:

| Entity text | Appropriate evidence | Reason |
| --- | --- | --- |
| `low-grade fever` | `He has had low-grade fever` | Establishes patient and recent illness |
| `voice has been hoarse` | `his voice has been hoarse` | Preserves experiencer |
| `Eyes have been very puffy` | `Eyes have been very puffy.` | Literal wording; do not rewrite as `puffy eyes` |
| `adenopathy` | Neck examination heading and `Supple without adenopathy.` | Preserves site and negation |
| `drainage` | `Some drainage is seen in the posterior pharynx.` | Preserves location; do not infer postnasal drip |

Examples are displayed for readability; copy exact whitespace from the actual source in the app rather than from this table if there is any mismatch.

## 6. Assertion

Assertion describes whether the annotated fact is present, absent, uncertain or conditional in the documented context.

| Value | Meaning | Example |
| --- | --- | --- |
| `affirmed` | Explicitly documented as present or occurring | `Upper respiratory infection` in the assessment |
| `negated` | Explicitly absent or denied | `No shortness of breath` |
| `uncertain` | Suspected, possible or not established | Synthetic: `Possible pneumonia` |
| `conditional` | Dependent on a condition or optional future action | `May use ibuprofen or Tylenol for discomfort.` (pilot convention) |

- A single negation may apply to multiple coordinated symptoms. Annotate each separately with the shared full evidence: `No shortness of breath, vomiting, diarrhea or abdominal pain.`
- Do not interpret absence of mention as negation. An undocumented allergy history is not equivalent to a documented absence of allergies.
- A negative test result is an affirmed observation with `value = negative`. It is not a negated test. Apply the same logic to a positive result, using the literal value.
- A documented plan can be affirmed as a plan without implying it was carried out. Optional medication recommendations use `conditional` under the provisional pilot convention; this is not uncertainty about whether the clinician made the recommendation. Record and apply this convention consistently.

## 7. Temporality

| Value | Meaning | Example |
| --- | --- | --- |
| `current` | Relevant to the present encounter or current illness; includes a current assessment of change | Current congestion or documented weight increase |
| `historical` | Prior event or history not established as ongoing | Episodes of high blood pressure; Benadryl already taken |
| `planned` | Intended, recommended or future clinical action | Suggested ibuprofen use; follow-up advice |
| `unspecified` | Timing cannot be determined from the source | Synthetic: a medication listed with no temporal context |

A symptom beginning yesterday can be `current` if part of the current illness. Previous medication consumption is `historical` when ongoing use is not established (pilot convention). A medication supplied at the current encounter may be `current`; supply does not establish administration or consumption. Future recommendations are `planned`. Do not invent dates or infer that a historical condition has resolved. Use `unspecified`, not `past` or `unknown`, when timing is unsupported.

## 8. Experiencer

| Value | Meaning |
| --- | --- |
| `patient` | Information about the patient |
| `family` | Information explicitly about a family member |
| `other` | Information about another person or household contacts without an established family relationship |
| `unspecified` | The subject cannot be determined |

The speaker is not necessarily the experiencer: a parent reporting a child's sore throat does not make the parent the experiencer. For `No one else at home is sick.`, use `text = sick`, `assertion = negated`, `temporality = current`, `experiencer = other`, if household information remains in scope.

## 9. Attributes and special cases

### 9.1 Medication

- Preserve the exact documented medication name and action; do not infer the active ingredient from a trade name or correct a potentially misspelled name without separate terminology review.
- Record only explicitly supported permitted attributes. A missing dose is not zero, and `some` does not specify a dosage.
- Distinguish reported use, supplied medication, prescribed medication and optional recommendations. Use literal `action` values and retain context in evidence.
- For Benadryl, use `action = has taken`, `assertion = affirmed`, `temporality = historical`. The evidence must support both the drug name and its use.
- For ibuprofen and Tylenol, create separate medication items with `action = May use`, `assertion = conditional`, `temporality = planned`, and shared evidence `May use ibuprofen or Tylenol for discomfort.` The word `or` establishes alternatives; do not represent this as concurrent consumption or an unconditional prescription.
- For Levall samples, retain the documented spelling and wording establishing supply; do not treat supply as proof of ingestion. Flag uncertain product identity for review.
- `indication` and `purpose` are not permitted medication attributes in v0.1. Preserve these details in evidence and flag the schema limitation if clinically important.

### 9.2 Observations and numerical values

- For `Strep test is negative.`, use `kind = observation`, `text = Strep test`, `assertion = affirmed`, `temporality = current`, `experiencer = patient`, and attribute `value = negative`.
- Keep separate tests (e.g., Strep test and Strep culture) as separate items.
- Preserve approximation, direction of change and comparison periods. For `his weight is up about 14 pounds from the last year`, use literal entity `weight is up about 14 pounds from the last year`, `value = about 14`, `unit = pounds`, and the same contextual evidence. This is a weight increase, not a current weight measurement.
- Keep numerical values as strings in schema v0.1. Do not convert units, round values or create an exact measurement from an approximation.
- For qualitative findings such as low-grade fever or hoarse voice, leave attributes empty unless a supported additional value/unit is documented. Do not invent a temperature.
- `amount`, `comparison_period`, `method` and `site` are not permitted observation attributes. Preserve relevant context in the text/evidence instead. Flag missing representation capacity where needed.

### 9.3 Allergy and history

- Explicitly documented absence of allergy history can be recorded as an `allergy` item with `assertion = negated`, using the actual allergy phrase and its negation evidence. Do not infer formal allergy testing or create an allergy to an unnamed substance.
- Use `reaction` only for an explicitly documented reaction associated with the corresponding allergen.
- Distinguish past episodes from current diagnoses: `episodes of high blood pressure` belongs to `history` with `historical` temporality, not a new diagnosis of hypertension. Do not infer measurements.

### 9.4 Plans

- Record explicit advice, planned investigations, referrals and follow-up. Use literal action wording and `planned` for intended actions not yet performed.
- Split independent recommendations such as `Push fluids` and `rest`, retaining their shared evidence.
- Do not infer follow-up intervals, orders, treatment completion or medication consumption.

## 10. Granularity, repetition and ambiguity

The proposed unit is one independently interpretable clinical fact per annotation. Split independent findings, especially if their assertion, timing, experiencer or attributes differ. Use shared evidence when needed. For example, the four negated symptoms in Section 6 require four items.

Do not repeatedly annotate the same clinical fact simply because it occurs in different sections; select the most informative evidence. Retain separate occurrences when they document distinct facts, different times, actions, anatomical sites or conflicting context. For example, affirmed drainage in the posterior pharynx and negated drainage from the nares are different findings.

During the first pilot, combined `Swollen, red` was retained and `run down` and `appearing very tired` were kept separately. Flag these as granularity/overlap issues. For the remaining pilot notes, prefer splitting independently meaningful findings; retain a combined literal phrase if splitting would destroy meaning. Before freezing the guide, agree on a single policy and revisit all five notes, including `mts_3201`. Do not treat the current item count as a target or as proof of completeness.

If the source is contradictory, ambiguous, or the schema cannot represent important context, preserve supported facts without resolving uncertainty by guessing. Use `review_reasons` to explain the issue, and record scope or schema decisions in a decision log. Do not use free-text review reasons as a replacement for required structured fields or as evidence for invented clinical facts.

## 11. Streamlit review workflow

1. Launch the local app from the project root:

   ```bash
   python -m streamlit run annotation_app.py --server.address localhost --browser.gatherUsageStats false
   ```

2. Select the development pilot note. Read the original transcription first.
3. Select an annotation. Compare the highlighted quotation with the full note. Verify category, literal text, assertion, temporality, experiencer, attributes and evidence.
4. Edit or delete incorrect items; add missing in-scope items. Select the correct evidence occurrence if it appears more than once. Keep the source text unchanged.
5. Click **Save item & accept → next** after checking each item. Previously accepted items can be selected again and corrected while in draft status.
6. Read the complete note again for omissions, duplicates and incorrect relationships. A list of accepted existing items does not prove completeness.
7. Confirm that technical validation passes. Check the completeness confirmation and click **Finalize as annotated** only after genuine human review. Keep unresolved material issues in draft or explicitly flag approved limitations according to the agreed protocol.
8. Confirm the saved JSON status and preserve backups. If changes are necessary later, reopen as draft and review again. Do not rerun earlier notebook repair cells that could overwrite the saved work.

The app assists with technical checks; it does not determine clinical correctness. Acceptance progress may be session-local; saved JSON content and status are the durable records.

## 12. Validation and completion criteria

The existing validator checks JSON Schema compliance, source checksum, note ID, evidence offsets and exact quotations, literal entity and attribute values, permitted attributes, repeated attribute names and completion metadata. An empty error list does not establish that all relevant facts were captured or that their clinical context is correct.

Before finalizing a note:

- [ ] All items have been checked against the source, not merely accepted automatically.
- [ ] Categories, assertion, temporality and experiencer are correct.
- [ ] Evidence includes the context necessary to support each fact and attribute.
- [ ] Medication actions and numerical information preserve the original meaning.
- [ ] Missing information has not been invented.
- [ ] Duplicate or conflicting items have been handled consistently.
- [ ] The entire note has been checked for omissions under the agreed scope.
- [ ] Ambiguities, exclusions and schema limitations are documented.
- [ ] Full technical validation returns zero errors.
- [ ] Annotator identity and annotation provenance are recorded.

An empty `items` list can be a completed annotation only if a human has established that no in-scope facts exist; it must never be treated as complete merely because validation passes.

| Status | Meaning |
| --- | --- |
| `draft` | Incomplete, unverified or reopened annotation |
| `annotated` | Completed and manually checked by the named annotator under the current guide |
| `reviewed` | Independently checked by a separate named human reviewer, with disagreements resolved or documented |

Use `require_complete=True` for completed-reference checks. Never mark `reviewed` without a separate human reviewer. When an annotation is reopened, any previous review must be reassessed.

## 13. Provenance, reproducibility and evaluation integrity

- Record guide version, schema version, source checksum, annotator, reviewer (if applicable), annotation effort and relevant decisions in the project research diary/decision log.
- Record the use of AI assistance accurately. `mts_3201` is an AI-assisted development pilot with human verification, not an independently created human gold standard. Any subsequent AI-assisted pilot notes must be described similarly.
- Keep training labels, prompt demonstrations and independently constructed evaluation labels distinguishable. Exclude demonstration notes from their corresponding scored development evaluation.
- Prefer independent human annotation of the held-out test set without access to model predictions. If a separate annotator is unavailable, agree on a frozen, model-blind annotation and sealing procedure with the supervisor before inspecting test notes. Disclose prior exposure and limitations.
- Freeze guide, schema, reference file hashes, evaluator and selected configurations before final held-out evaluation. Do not revise them based on test performance.
- Keep raw clinical data, restricted annotations and sensitive logs out of public repositories or external services unless explicitly authorized. Use approved local storage and access controls.
- Archive previous guide versions and annotations when rules change; do not silently replace experimental references.

## 14. Pilot decisions to confirm before scaling

| Topic | Provisional approach / open decision |
| --- | --- |
| Normal examination findings | Include clinically relevant normal findings; agree on consistent boundaries for routine findings. |
| Household contact information | Retain relevant facts with `other` experiencer; confirm scope. |
| Combined findings | Prefer independent items; revisit the retained `Swollen, red` example. |
| Near-synonymous findings | Distinguish independent observations from duplicate statements; review `run down` versus `appearing very tired`. |
| Medication modality | Optional use is `conditional` + `planned`; confirm convention and handling of alternatives. |
| Temporality | Confirm current-illness versus prior medication use and planned interventions. |
| Schema limitations | Assess need for anatomical site, medication indication, method, comparison period and explicit alternative relationships; no schema change yet. |
| Review | Seek supervisor/qualified reviewer feedback and establish independent evaluation annotation protocol. |

**Pilot exit criterion:** all five development notes completed and technically validated, ambiguities recorded, scope and granularity reconciled across the pilot, guide revised and versioned, and supervisor feedback sought before freezing the reference protocol.

## 15. Revision history

| Version | Date | Changes |
| --- | --- | --- |
| 0.2 (provisional) | 2026-12-13 | Consolidated first-pilot evidence, context, medication, numerical-value and granularity decisions; introduced Streamlit workflow and explicit provenance/held-out safeguards. Schema remains v0.1. |

**Implementation references:** `schemas/annotation.schema.json`, `src/annotation.py`, `annotation_app.py`, `02_schema_and_annotation_pilot.ipynb`, and the existing development split manifest. This guide adds provisional methodological conventions; it does not change those implementation files.
