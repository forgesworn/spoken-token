"""Check the two Signet Contacts profiles against its public v1 transcripts."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROFILES = [
    ('invite', 'contact-invite-v1.json', 'words-material', 'exchange'),
    ('channel', 'channel-check-v1.json', 'channel-words-material', 'channel-check'),
]


def suite(name, source, domain, namespace):
    # Signet Contacts hashes a compact JSON array of strings, all ASCII.
    # The reveal timestamp does not enter the word material.
    fields = [f'signet-contacts:{domain}:v1', source['requestHash'],
              source['acceptanceHash'], source['reveal']['nonce']]
    material = hashlib.sha256(json.dumps(fields, separators=(',', ':')).encode()).hexdigest()
    requester, responder = source['request']['from'], source['request']['to']
    words = source['requesterWords']
    expected = {requester: words['youSay'], responder: words['theySay']}
    cases = []
    for side, speaker, listener in [('requester', requester, responder),
                                    ('responder', responder, requester)]:
        # Use the published phrases directly. No SDK under test generates them.
        valid = expected[speaker]
        checks = [
            dict(counter=0, input=valid, tolerance=0, status='valid'),
            dict(counter=0, input=expected[listener], tolerance=0, status='invalid'),
            dict(counter=0, input=' '.join(reversed(valid.split())), tolerance=0, status='invalid'),
            dict(counter=1, input=valid, tolerance=0, status='invalid'),
        ]
        cases.append(dict(id=f'signet-{name}-{side}', context=f'signet-contacts:{namespace}:v1',
                          counter=0, encoding=dict(format='words', count=3),
                          roles=[speaker, listener], speaker=speaker, expected=expected, checks=checks))
    return dict(version=2, secret=material,
                sha256=hashlib.sha256((HERE / 'en-v1.txt').read_bytes()).hexdigest(), cases=cases)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vectors', type=Path, help='signet-contacts-conformance/vectors')
    parser.add_argument('--write', action='store_true', help='deliberately update the frozen profiles')
    args = parser.parse_args()
    for name, filename, domain, namespace in PROFILES:
        source = json.loads((args.vectors / filename).read_text(encoding='utf-8'))
        target = HERE / f'signet-{name}.json'
        data = (json.dumps(suite(name, source, domain, namespace), indent=2) + '\n').encode()
        if args.write:
            target.write_bytes(data)
        elif target.read_bytes() != data:
            raise SystemExit(f'{target.name} differs from {filename}')
