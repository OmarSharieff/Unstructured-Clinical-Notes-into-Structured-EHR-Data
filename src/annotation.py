"""Annotation utilities only; not a medical correctness or FHIR validator."""
import hashlib
import json
from pathlib import Path
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / 'schemas/annotation.schema.json').read_text(encoding='utf-8'))
Draft202012Validator.check_schema(SCHEMA)
VALIDATOR = Draft202012Validator(SCHEMA)
ALLOWED = {
    'reason_for_visit': set(), 'history': set(), 'condition': set(),
    'medication': {'dose', 'dose_unit', 'route', 'frequency', 'duration', 'action'},
    'allergy': {'reaction'}, 'observation': {'value', 'unit'},
    'plan': {'action', 'timing'},
}

def sha256_text(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()

def blank_annotation(note_id, text):
    return dict(schema_version='0.1', note_id=note_id, source_sha256=sha256_text(text),
                status='draft', annotator='', reviewer='', comment='', items=[])

def evidence_span(text, quote, occurrence=0):
    """Select an exact occurrence. Review its context, especially repeated text."""
    if not quote or occurrence < 0:
        raise ValueError('Supply a nonempty quote and a nonnegative occurrence.')
    start = -1
    for _ in range(occurrence + 1):
        start = text.find(quote, start + 1)
        if start == -1:
            raise ValueError('This exact occurrence does not exist in the note.')
    return {'start': start, 'end': start + len(quote), 'quote': quote}

def validate_annotation(annotation, text, expected_note_id=None, require_complete=False):
    """Return errors; an empty list proves structural/span validity only."""
    errors = [f"{list(e.path)}: {e.message}" for e in VALIDATOR.iter_errors(annotation)]
    if errors:
        return errors
    if annotation['source_sha256'] != sha256_text(text):
        errors.append('Source checksum mismatch: annotation belongs to different text.')
    if expected_note_id is not None and annotation['note_id'] != expected_note_id:
        errors.append('Note ID does not match the expected development note.')
    if require_complete and annotation['status'] == 'draft':
        errors.append('Draft annotations are not completed references.')
    if annotation['status'] != 'draft' and not annotation['annotator'].strip():
        errors.append('Completed annotation requires an annotator name/identifier.')
    if annotation['status'] == 'reviewed':
        if not annotation['reviewer'].strip() or annotation['reviewer'] == annotation['annotator']:
            errors.append('Reviewed status requires a separate named reviewer.')
    def check_span(e, label):
        if not 0 <= e['start'] < e['end'] <= len(text):
            errors.append(f'{label}: offsets outside the source text.')
        elif text[e['start']:e['end']] != e['quote']:
            errors.append(f'{label}: quote does not match the source at these offsets.')
    for i, item in enumerate(annotation['items']):
        check_span(item['evidence'], f'item {i}')
        if item['text'] not in item['evidence']['quote']:
            errors.append(f'item {i}: literal entity text must appear inside its evidence.')
        seen = set()
        for a in item['attributes']:
            if a['name'] not in ALLOWED[item['kind']]:
                errors.append(f"item {i}: unsupported attribute {a['name']} for {item['kind']}.")
            if a['name'] in seen:
                errors.append(f"item {i}: repeated attribute {a['name']}; split conflicting mentions.")
            seen.add(a['name'])
            check_span(a['evidence'], f"item {i}/{a['name']}")
            if a['value'] not in a['evidence']['quote']:
                errors.append(f"item {i}/{a['name']}: literal value not present in evidence.")
    return errors

def load_dev(root=ROOT):
    """Read exactly dev + manifest; never load the test text or all_encounters."""
    root = Path(root)
    manifest_path = root / 'data/processed/split_manifest.json'
    dev_path = root / 'data/processed/dev_notes.jsonl'
    if not manifest_path.exists() or not dev_path.exists():
        raise FileNotFoundError('Copy your existing split_manifest.json and dev_notes.jsonl '
                                'to data/processed/. Do not regenerate the split here.')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    rows = [json.loads(line) for line in dev_path.read_text(encoding='utf-8').splitlines() if line.strip()]
    ids = [r['note_id'] for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate note IDs in dev.')
    if set(ids) != set(manifest['dev_ids']) or len(ids) != manifest['counts']['dev']:
        raise ValueError('Dev IDs/count do not match the existing manifest.')
    if set(ids).intersection(manifest['test_ids']):
        raise ValueError('Dev and test IDs overlap.')
    if any(not isinstance(r.get('transcription'), str) or not r['transcription'].strip() for r in rows):
        raise ValueError('Missing or empty development transcription.')
    return sorted(rows, key=lambda row: row['note_id']), manifest

def write_new_json(path, payload):
    """Exclusive creation: edits and prior annotations cannot be overwritten."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
