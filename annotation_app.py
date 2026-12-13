"""Local development-note annotation and review UI. Run from the project root.
No model calls, test-note loading or schema changes.
"""
import copy
import hashlib
import html
import json
from datetime import datetime
from pathlib import Path

import streamlit as st

from src.annotation import (ALLOWED, SCHEMA, blank_annotation, load_dev,
                            sha256_text, validate_annotation)

ROOT = Path(__file__).resolve().parent
PILOT_DIR = ROOT / 'data' / 'annotations' / 'pilot'
PILOT_SIZE = 5
PROPS = SCHEMA['$defs']['item']['properties']
ATTR_NAMES = SCHEMA['$defs']['attribute']['properties']['name']['enum']


def occurrences(text, quote):
    """All exact positions, including overlapping matches."""
    if not quote:
        return []
    positions = []
    start = text.find(quote)
    while start != -1:
        positions.append(start)
        start = text.find(quote, start + 1)
    return positions


def make_span(text, quote, occurrence):
    positions = occurrences(text, quote)
    if not positions or not 1 <= occurrence <= len(positions):
        raise ValueError('Choose an exact quote and a valid occurrence number.')
    start = positions[occurrence - 1]
    return {'start': start, 'end': start + len(quote), 'quote': quote}


def original_occurrence(text, evidence):
    positions = occurrences(text, evidence.get('quote', ''))
    return positions.index(evidence.get('start')) + 1 if evidence.get('start') in positions else 1


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def save_annotation(path, annotation, text, state, complete=False):
    """Validate, detect external edits, back up, and atomically replace the file."""
    errors = validate_annotation(annotation, text, annotation['note_id'], require_complete=complete)
    if errors:
        raise ValueError('\n'.join(errors))
    if file_hash(path) != state['disk_hash']:
        raise ValueError('The file changed outside this app. Reload it before saving.')
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not state['backed_up']:
        backups = path.parent / 'backups'
        backups.mkdir(exist_ok=True)
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        (backups / f'{path.stem}_{stamp}.json.bak').write_bytes(path.read_bytes())
        state['backed_up'] = True
    temporary = path.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(annotation, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    temporary.replace(path)
    state['disk_hash'] = file_hash(path)
    state['annotation'] = annotation


def fresh_item():
    return {'kind': 'observation', 'text': '', 'assertion': 'affirmed',
            'temporality': 'current', 'experiencer': 'patient',
            'evidence': {'start': 0, 'end': 0, 'quote': ''},
            'attributes': [], 'review_reasons': []}


def note_html(text, evidence):
    """Escape all source content before inserting a highlight."""
    start = evidence.get('start', -1)
    end = evidence.get('end', -1)
    if 0 <= start < end <= len(text) and text[start:end] == evidence.get('quote'):
        body = (html.escape(text[:start]) + '<mark style="background:#fde68a;color:#111">'
                + html.escape(text[start:end]) + '</mark>' + html.escape(text[end:]))
    else:
        body = html.escape(text)
    return '<div style="white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.75">' + body + '</div>'


def move(state, index):
    state['index'] = index
    state['epoch'] += 1


def flash(message):
    st.session_state['notice'] = message
    st.rerun()


def main():
    st.set_page_config(page_title='Clinical annotation pilot', layout='wide')
    st.title('Clinical annotation pilot')
    st.caption('Local development notes only • existing schema v0.1 • no LLM calls')
    if 'notice' in st.session_state:
        st.success(st.session_state.pop('notice'))
    try:
        rows, _ = load_dev(ROOT)
    except (OSError, ValueError, KeyError) as exc:
        st.error(f'Cannot load the existing development split: {exc}')
        st.stop()
    pilot = rows[:PILOT_SIZE]
    if not pilot:
        st.error('No development notes found.')
        st.stop()
    by_id = {row['note_id']: row for row in pilot}
    note_id = st.sidebar.selectbox('Pilot note', list(by_id))
    text = by_id[note_id]['transcription']
    path = PILOT_DIR / f'{note_id}.json'
    states = st.session_state.setdefault('review_states', {})
    if st.sidebar.button('Reload note from disk (discard unsaved edits)'):
        states.pop(note_id, None)
        st.rerun()
    if note_id not in states:
        try:
            annotation = json.loads(path.read_text(encoding='utf-8')) if path.exists() else blank_annotation(note_id, text)
            if annotation['note_id'] != note_id or annotation['source_sha256'] != sha256_text(text):
                raise ValueError('Note identifier or source checksum does not match.')
            if not isinstance(annotation['items'], list) or not all(isinstance(item, dict) for item in annotation['items']):
                raise ValueError('Items must be a flat list of objects. Repair the file first.')
        except (OSError, ValueError, KeyError, TypeError) as exc:
            st.error(f'Cannot open annotation: {exc}')
            st.stop()
        states[note_id] = {'annotation': annotation, 'accepted': set(), 'index': 0,
                           'epoch': 0, 'disk_hash': file_hash(path), 'backed_up': False}
    state = states[note_id]
    annotation = state['annotation']
    items = annotation['items']
    # Completed annotations are protected until deliberately reopened.
    if annotation['status'] != 'draft':
        st.info(f'{note_id} is {annotation["status"]}. Existing annotation is protected.')
        if st.sidebar.button('Reopen as draft'):
            if annotation['status'] == 'reviewed':
                st.error('Independently reviewed files must be revised using a separate versioned workflow.')
            else:
                candidate = copy.deepcopy(annotation)
                candidate['status'] = 'draft'
                candidate['reviewer'] = ''
                candidate['comment'] += ' | Reopened for further annotation review.'
                try:
                    save_annotation(path, candidate, text, state)
                    state['accepted'].clear()
                    move(state, 0)
                    flash('Reopened as draft.')
                except (ValueError, OSError) as exc:
                    st.error(str(exc))
        st.text(text)
        st.dataframe([{'Kind': i.get('kind'), 'Text': i.get('text'), 'Assertion': i.get('assertion'),
                       'Temporality': i.get('temporality')} for i in items], hide_index=True)
        st.stop()

    count = len(items)
    st.sidebar.write(f'**{len(state["accepted"])} / {count} items accepted this session**')
    st.sidebar.progress(len(state['accepted']) / count if count else 0.0)
    st.sidebar.caption('Acceptance ticks are session-only. Saved annotation edits persist on disk.')
    annotator = st.sidebar.text_input('Annotator name / ID', value=annotation['annotator'], key=f'name_{note_id}_{state["epoch"]}')
    provenance = st.sidebar.text_area('Annotation provenance / comments', value=annotation['comment'], key=f'comment_{note_id}_{state["epoch"]}')
    if st.sidebar.button('Save draft / metadata'):
        candidate = copy.deepcopy(annotation)
        candidate.update(annotator=annotator, comment=provenance)
        try:
            save_annotation(path, candidate, text, state)
            flash('Draft saved.')
        except (ValueError, OSError) as exc:
            st.sidebar.error(str(exc))
    options = list(range(count + 1))
    state['index'] = min(state['index'], count)
    key_prefix = f'{note_id}_{state["epoch"]}'
    def item_label(index):
        if index == count:
            return '+ Add new annotation'
        item = items[index]
        mark = '✓ ' if index in state['accepted'] else ''
        return f'{mark}{index + 1}. {item.get("kind", "?")} — {item.get("text", "?")}'
    index = st.selectbox('Select an annotation', options, index=state['index'], format_func=item_label,
                         key=f'select_{key_prefix}')
    state['index'] = index
    new = index == count
    item = fresh_item() if new else items[index]
    editor_key = f'{key_prefix}_{index}'
    st.caption('Choose an item, edit if needed, then save and accept it. Switching items discards unsubmitted editor changes.')
    left, right = st.columns([1, 1])
    with right:
        st.subheader('Annotation editor')
        def enum_field(label, field):
            choices = PROPS[field]['enum']
            value = item.get(field)
            return st.selectbox(label, choices, index=choices.index(value) if value in choices else 0,
                                key=f'{editor_key}_{field}')
        kind = enum_field('Category', 'kind')
        entity = st.text_input('Literal entity text', value=item.get('text', ''), key=f'{editor_key}_entity')
        assertion = enum_field('Assertion', 'assertion')
        temporality = enum_field('Temporality', 'temporality')
        experiencer = enum_field('Experiencer', 'experiencer')
        old_evidence = item.get('evidence', {})
        quote = st.text_area('Exact supporting quotation', value=old_evidence.get('quote', ''), key=f'{editor_key}_quote')
        positions = occurrences(text, quote)
        span = None
        if positions:
            default = original_occurrence(text, old_evidence) if quote == old_evidence.get('quote') else 1
            default = min(default, len(positions))
            occurrence = st.selectbox('Evidence occurrence (start offset)', list(range(1, len(positions) + 1)),
                                      index=default - 1, format_func=lambda n: f'{n} (character {positions[n-1]})',
                                      key=f'{editor_key}_occ_{hashlib.sha256(quote.encode()).hexdigest()}')
            span = make_span(text, quote, occurrence)
            st.caption(f'Offsets: {span["start"]}–{span["end"]} (end exclusive)')
        elif quote:
            st.warning('Quotation does not exactly match the source note.')
        st.write('**Attributes**')
        st.caption('Allowed for this category: ' + (', '.join(sorted(ALLOWED[kind])) or 'none'))
        old_attributes = item.get('attributes', [])
        attr_count = st.number_input('Number of attributes', min_value=0, max_value=max(20, len(old_attributes)),
                                     value=len(old_attributes), step=1, key=f'{editor_key}_attr_count')
        attributes = []
        attribute_errors = []
        for a_index in range(int(attr_count)):
            old = old_attributes[a_index] if a_index < len(old_attributes) else {}
            ev = old.get('evidence', {})
            ak = f'{editor_key}_attr_{a_index}'
            with st.expander(f'Attribute {a_index + 1}: {old.get("name", "new")}', expanded=True):
                names = sorted(ALLOWED[kind])
                if old.get('name') and old['name'] not in names:
                    names.append(old['name'])  # show invalid existing values for repair
                if not names:
                    attribute_errors.append('Remove attributes for this category.')
                    st.warning('No attributes are allowed for this category.')
                    continue
                name = st.selectbox('Name', names, index=names.index(old['name']) if old.get('name') in names else 0, key=f'{ak}_name')
                value = st.text_input('Literal value', value=old.get('value', ''), key=f'{ak}_value')
                aq = st.text_area('Exact attribute evidence', value=ev.get('quote', quote), key=f'{ak}_quote')
                ap = occurrences(text, aq)
                if ap:
                    ao = original_occurrence(text, ev) if aq == ev.get('quote') else 1
                    ao = st.selectbox('Attribute occurrence (start offset)', list(range(1, len(ap)+1)),
                                      index=min(ao,len(ap))-1, format_func=lambda n: f'{n} (character {ap[n-1]})',
                                      key=f'{ak}_occ_{hashlib.sha256(aq.encode()).hexdigest()}')
                    attributes.append({'name': name, 'value': value, 'evidence': make_span(text, aq, ao)})
                else:
                    attribute_errors.append(f'Attribute {a_index+1}: quotation not found.')
        reasons = st.text_area('Review reasons (one per line)', value='\n'.join(item.get('review_reasons', [])), key=f'{editor_key}_reasons')
        st.caption('If rejecting a fact, use Delete instead of accepting it. Check attributes and clinical context before accepting.')
        accept = st.button('Save item & accept → next', type='primary', key=f'{editor_key}_accept')
        delete = False
        if not new:
            confirm_delete = st.checkbox('Confirm deletion of this item', key=f'{editor_key}_confirm_delete')
            delete = st.button('Delete item', disabled=not confirm_delete, key=f'{editor_key}_delete')
    with left:
        st.subheader('Original clinical note')
        st.caption(f'{note_id} • {len(text)} characters • highlighted selected evidence')
        if span:
            st.markdown('**Selected evidence**')
            st.text(span['quote'])
        st.markdown(note_html(text, span or {}), unsafe_allow_html=True)
        st.divider()
        st.subheader('Annotation overview')
        st.dataframe([{'#': i+1, 'Accepted': i in state['accepted'], 'Category': x.get('kind'),
                       'Entity': x.get('text'), 'Assertion': x.get('assertion'),
                       'Temporality': x.get('temporality')} for i,x in enumerate(items)], hide_index=True)
    if accept or delete:
        candidate = copy.deepcopy(annotation)
        candidate.update(annotator=annotator, comment=provenance)
        accepted = set(state['accepted'])
        if delete:
            candidate['items'].pop(index)
            accepted = {i if i < index else i-1 for i in accepted if i != index}
            next_index = min(index, len(candidate['items']))
        else:
            if not span or attribute_errors:
                st.error('\n'.join(([] if span else ['Exact item evidence required.']) + attribute_errors))
                st.stop()
            updated = {'kind': kind, 'text': entity, 'assertion': assertion, 'temporality': temporality,
                       'experiencer': experiencer, 'evidence': span, 'attributes': attributes,
                       'review_reasons': [line.strip() for line in reasons.splitlines() if line.strip()]}
            if new:
                candidate['items'].append(updated)
            else:
                candidate['items'][index] = updated
            accepted.add(index)
            next_index = min(index + 1, len(candidate['items']))
        try:
            save_annotation(path, candidate, text, state)
            state['accepted'] = accepted
            move(state, next_index)
            flash('Item deleted and draft saved.' if delete else 'Item accepted and draft saved.')
        except (ValueError, OSError) as exc:
            st.error(str(exc))

    st.divider()
    st.subheader('Finish the note')
    st.caption('Technical validation does not establish clinical correctness or completeness. Read the entire source, including text not highlighted.')
    errors = validate_annotation(annotation, text, note_id, require_complete=False)
    if errors:
        st.error('\n'.join(errors))
    else:
        st.success('Saved annotation passes structural and evidence validation.')
    whole_note = st.checkbox('I checked the entire note for missing items, correct context, and all attributes (or verified that it contains no in-scope facts).', key=f'complete_{key_prefix}')
    provenance_ok = st.checkbox('The annotation provenance is accurate, including any AI assistance.', key=f'provenance_{key_prefix}')
    all_accepted = len(state['accepted']) == count
    if st.button('Finalize as annotated', disabled=not (whole_note and provenance_ok and all_accepted and annotator.strip() and not errors), type='primary'):
        candidate = copy.deepcopy(annotation)
        candidate.update(status='annotated', annotator=annotator, reviewer='',
                         comment=(provenance.strip() + ' | Manually checked for completeness and correctness; independent review pending.').strip(' |'))
        try:
            save_annotation(path, candidate, text, state, complete=True)
            flash('Annotation finalized. Independent review remains pending.')
        except (ValueError, OSError) as exc:
            st.error(str(exc))


if __name__ == '__main__':
    main()
