# Spoken Token v2 conformance

Use the public test secret only for these fixtures. Decode it from hex.
Hash the raw UTF-8 bytes of en-v1.txt (LF separators, no final LF) with
SHA-256 and check the digest against `sha256`. Preserve word order.

For each case in vectors.json derive the exact `expected` string or role map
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
