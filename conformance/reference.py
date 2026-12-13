"""Independent v2 vector builder using Python's standard HMAC and SHA-256."""
import hashlib
import hmac
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
raw = (here / 'en-v1.txt').read_bytes()
words = raw.decode().split('\n')
secret = '00' * 31 + '01'
cases = []


def add(name, context, counter, encoding, *, identity=None, roles=None):
    def token(label):
        data = label.encode() + counter.to_bytes(4, 'big')
        digest = hmac.digest(bytes.fromhex(secret), data, 'sha256')
        if encoding['format'] == 'pin':
            digits = encoding['digits']
            n = [0, 2, 2, 3, 3, 3, 4, 4, 5, 5, 6][digits]
            return str(int.from_bytes(digest[:n], 'big') % 10**digits).zfill(digits)
        if encoding['format'] == 'hex':
            return digest.hex()[:encoding['length']]
        return ' '.join(words[int.from_bytes(digest[i:i+2], 'big') % 2048]
                        for i in range(0, 2 * encoding['count'], 2))

    case = dict(id=name, context=context, counter=counter, encoding=encoding)
    if roles:
        expected = {role: token('pair\0' + context + '\0' + role) for role in roles}
        case.update(roles=roles, speaker=roles[0], expected=expected)
        correct, wrong = expected.values()
    else:
        if identity:
            case.update(identity=identity)
        correct = token(context + ('\0' + identity if identity else ''))
        wrong = token(context) if identity else 'missing!'
        case.update(expected=correct)
    adjacent = counter + 1 if counter < 0xffffffff else counter - 1
    case['checks'] = [
        dict(counter=counter, input=correct, tolerance=0, status='valid'),
        dict(counter=counter, input=wrong, tolerance=0, status='invalid'),
        dict(counter=adjacent, input=' ' + correct.upper().replace(' ', '\t  ') + ' ',
             tolerance=1, status='valid'),
    ]
    cases.append(case)


for digits in range(1, 11):
    add('pin-' + str(digits), 'dispatch:handoff', 0, dict(format='pin', digits=digits))
for length in (1, 8, 63, 64):
    add('hex-' + str(length), 'test', 0, dict(format='hex', length=length))
add('basic', 'test', 0, dict(format='words', count=1))
add('identity', 'test', 0, dict(format='words', count=3), identity='alice')
add('unicode', 'café', 42, dict(format='words', count=16), identity='李')
add('pair', 'aviva', 0, dict(format='words', count=1), roles=['caller', 'agent'])
add('rideshare', 'rideshare', 42, dict(format='words', count=1), roles=['driver', 'rider'])
add('upper-bound', 'équipe', 0xffffffff, dict(format='words', count=2), roles=['hôte', '客'])
add('pair-pin', 'dispatch', 1, dict(format='pin', digits=7), roles=['a:b', 'b'])
add('pair-hex', 'room', 12345, dict(format='hex', length=9), roles=['peer', 'local'])
suite = dict(version=2, secret=secret, sha256=hashlib.sha256(raw).hexdigest(), cases=cases)
target = here / 'vectors.json'
content = json.dumps(suite, ensure_ascii=False, indent=2) + '\n'
if sys.argv[1:] == ['--write']:
    target.write_text(content, encoding='utf-8')
elif target.read_bytes() != content.encode():
    raise SystemExit('Frozen vectors differ from Python reference')
