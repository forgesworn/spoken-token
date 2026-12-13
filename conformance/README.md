# Spoken Token v2 conformance

Use the public test secret only for these fixtures. Decode it from hex.
Hash the raw UTF-8 bytes of en-v1.txt (LF separators, no final LF) with
SHA-256 and check the digest against `sha256`. Preserve word order.

For every case derive the exact `expected` string or role map
at `counter` with the supplied encoding. Use `context` as the namespace for
pairs. For each check, run verification at the **check's** counter and
tolerance against the recorded input. Expect the indicated status.
Use identity-only verification when an identity is present, explicit
speaker verification for a pair and anonymous verification otherwise.
Tolerance can extend replay to 2t + 1 intervals. These tests use no clock.

Run `python3 conformance/reference.py` to compare the frozen file against
an independent standard-library implementation. Only use `--write` when
deliberately reviewing a change to the fixtures. An implementation must
never regenerate its own expected results during testing.

## Signet Contacts v1

Alongside the 22 general cases in [vectors.json](vectors.json), each SDK
checks the public [invitation](signet-invite.json) and [channel](signet-channel.json)
examples. Each file has its own public fixture key. The first case checks
the requester speaking and the second checks the responder. Each side says
three words, with counter and tolerance both zero. Check the other person's
phrase against their role. Reject your own phrase, reversed words and the same
phrase at the next counter.

These examples use [Signet Contacts conformance at 2f740ee](https://github.com/forgesworn/signet-contacts-conformance/tree/2f740ee06ca3d529a26d322ef7169fa69b9137ca/vectors).
The converter takes the two message hashes and the reveal nonce from the
public exchange. It hashes the compact JSON array with the profile's
domain as its first element. The roles are the sender and recipient public
keys. Expected words come directly from the published requester view.

The check covers the word derivation at the end of a validated exchange.
Use the Signet Contacts implementation to authenticate messages, validate
the transcript, handle expiry and decide whether to remember a contact.
These public test inputs must never be used as credentials.

The SDK tests run offline from the frozen files. CI separately checks the
two files against the pinned upstream data. To repeat that check with a
sibling checkout at the same revision, run the following from this repo.

```sh
python3 -IB conformance/signet.py ../signet-contacts-conformance/vectors
```

Only pass `--write` when deliberately updating the upstream profiles.
Review the public words and pin together. The two sample sets are derived
from Signet Contacts conformance, copyright 2026 ForgeSworn, under the
[MIT licence](SIGNET-LICENSE.txt).
