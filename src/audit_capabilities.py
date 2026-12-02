"""Usage: python src/audit_capabilities.py path/to/capability.json
Read an already saved GET /metadata response. No network access or writes.
Advertised support must still be verified against the installed server.
"""
import argparse
import json
from pathlib import Path

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capability_json', type=Path)
    args = parser.parse_args()
    c = json.loads(args.capability_json.read_text(encoding='utf-8'))
    if c.get('resourceType') != 'CapabilityStatement':
        raise SystemExit('Input is not a FHIR CapabilityStatement.')
    print('Software:', c.get('software', {}))
    print('FHIR version:', c.get('fhirVersion', 'not reported'))
    resources = {}
    for rest in c.get('rest', []):
        if rest.get('mode') == 'server':
            for resource in rest.get('resource', []):
                resources.setdefault(resource['type'], set()).update(
                    i['code'] for i in resource.get('interaction', []))
    for name in ['Patient', 'Encounter', 'Condition', 'Observation', 'MedicationRequest',
                 'MedicationStatement', 'AllergyIntolerance', 'ServiceRequest', 'DocumentReference']:
        print(name, ', '.join(sorted(resources.get(name, []))) or 'not advertised', sep=': ')
