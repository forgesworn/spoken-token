# Can people hear the words?

The frozen **en-v1** dictionary is a wire format. Never reorder it in place.
These tests help select listening material. There are no human results yet.

## Machine screen

Six built-in macOS voices each read the same 12 hand-picked pairs once at
155 words per minute. The set deliberately includes similar sounds and two
protocol examples. For each clip we transcribed three versions, counting only
exact pairs in order after lower-casing and extracting runs of a–z.

| Input to Whisper tiny.en | Exact pairs | Attempts |
| --- | ---: | ---: |
| Clean, resampled to 16 kHz | 39 | 72 |
| 300 Hz high-pass, 3.4 kHz low-pass, 8 kHz G.711 μ-law, decoded to 16 kHz | 31 | 72 |
| Same decoded signal plus Gaussian noise at 12 dB signal-to-noise ratio | 10 | 72 |

For example, the recogniser got “angle price” right on all six clean
samples and “ankle prize” on two. It missed “grass chair” and “walk lawn”
on all six. A tiny recogniser, synthetic speech and a small, deliberately
difficult set can each influence this. No human accent comparison, false
acceptance rate or estimate for the whole dictionary follows from this test.
Never use automatic transcription to authorise a match or infer duress.

[Recorded transcripts and versions](synthetic.json) include the model digest.
The probe needs macOS with the listed voices installed, FFmpeg, NumPy, PyTorch
and openai-whisper. Supply the official tiny.en weights locally. The script
checks their SHA-256 before loading, creates temporary synthetic audio, then
removes it. Run from the repository root. Voice and software updates may
change transcripts. Keep a new run separate from the recorded one.

```sh
python3 -I listening/probe.py /path/to/tiny.en.pt /tmp/synthetic-repeat.json
python3 -IB -m unittest discover -s listening
```

## Blinded listening trial

Use consenting adult volunteers, public dummy phrases and no live credentials.
Use a different reader and listener. Invite speakers with different accents,
including those using English as an additional language. Do not infer accent
from location. Agree on a comfortable volume, a pause signal and the option
to stop. No microphone access, automatic uploads or recordings are required
by the worksheet. Keep any notes and sheets private and off the repository.

1. Prepare a new directory outside the checkout, with arm 0, 1 or 2. Cycle
   arms across one-time listeners within each condition you want to compare.
   Across three arms every pair appears in all three modes. Each listener
   hears each pair only once, in a shuffled order.
2. Give only the blank listener sheet to the listener. Keep the reader key,
   dictionary and machine results hidden. Use a quiet reference path, a
   compressed call and the same call with controlled background noise.
   Document the actual codec, noise conditions and playback route separately.
   Real calls may suppress noise or use a different codec. Do not combine
   unlike paths or substitute machine scores.
3. Read each numbered pair once, without hints. The listener types the
   words in order under `heard`, leaving misses blank. Do not correct the
   listener or give feedback until all twelve attempts are complete.
4. Score locally. The script ignores case and repeated whitespace. Each
   condition has four attempts per listener. Retain aggregate counts and
   recurring dummy-word confusions only. Remove both local sheets after
   scoring. Report the number of independent listeners and reader pairs.
   A missed pair is never a pass.
5. In a separate exercise, compare matching pairs, near-neighbour substitutions,
   reversed roles and an agreed dummy distress phrase. Count incorrect
   acceptances separately from transcription errors. Stop if uncomfortable.
   Do not trigger real alerts. Before recommending a new version, replicate
   with unseen, randomly sampled words and report uncertainty, including
   variation across listeners. Test Spanish and French separately with fluent
   speakers before recommending either experimental list.

```sh
python3 listening/trial.py prepare ~/listening-session-01 0
# Complete listener.json privately.
python3 listening/trial.py score ~/listening-session-01
```
