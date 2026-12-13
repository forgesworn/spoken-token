"""Local synthetic screening only. Generates no human performance estimates."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import tempfile

import numpy as np
import torch
import whisper

digest = 'd3dd57d32accea0b295c96e26691aa14d8822fac7d9d27d5dc00b4ca2826dd03'
model_path = Path(sys.argv[1])
if hashlib.sha256(model_path.read_bytes()).hexdigest() != digest:
    raise ValueError('Expected the official Whisper tiny.en weights')
torch.set_num_threads(2)
model = whisper.load_model(str(model_path), device='cpu')
words = set(Path('conformance/en-v1.txt').read_text().splitlines())
phrases = ['angle price', 'ankle prize', 'glass share', 'grass chair', 'walk lawn', 'work law',
           'inject micron', 'steak beef', 'airport jungle', 'summer orange', 'river music', 'pencil window']
voices = {'Daniel': 'en_GB', 'Karen': 'en_AU', 'Samantha': 'en_US', 'Moira': 'en_IE',
          'Rishi': 'en_IN', 'Tessa': 'en_ZA'}
modes = ['clean', 'telephone', 'noisy-telephone']
report = {'model': 'whisper tiny.en', 'sha256': digest, 'phrases': phrases, 'voices': voices,
          'trials': [], 'ffmpeg': subprocess.check_output(['ffmpeg','-version'], text=True).splitlines()[0],
          'macOS': subprocess.check_output(['sw_vers','-productVersion'], text=True).strip(),
          'whisper': whisper.__version__}
for phrase in phrases:
    if not set(phrase.split()) <= words:
        raise ValueError(set(phrase.split()) - words)

def audio(source, mode):
    ff = ['ffmpeg', '-nostdin', '-loglevel', 'error']
    pcm = ['-ac', '1', '-ar', '16000', '-f', 'f32le', '-']
    if mode == 'clean':
        raw = subprocess.check_output(ff + ['-i', str(source)] + pcm)
    else:
        encoded = subprocess.check_output(ff + ['-i', str(source), '-af', 'highpass=f=300,lowpass=f=3400',
                                                 '-ar', '8000', '-ac', '1', '-f', 'mulaw', '-'])
        raw = subprocess.check_output(ff + ['-ar', '8000', '-f', 'mulaw', '-i', '-'] + pcm, input=encoded)
    samples = np.frombuffer(raw, dtype='<f4').copy()
    if mode == 'noisy-telephone':
        scale = np.sqrt(np.mean(samples**2)) * 10**(-12/20)
        samples += np.random.default_rng(42).normal(0, scale, len(samples))
    return samples

with tempfile.TemporaryDirectory(prefix='word-audio-') as work:
    for voice in voices:
        print(voice, flush=True)
        for phrase in phrases:
            sample = Path(work) / 'sample.aiff'
            subprocess.run(['say', '-v', voice, '-r', '155', '-o', str(sample), phrase], check=True)
            for mode in modes:
                result = model.transcribe(audio(sample, mode), language='en', temperature=0,
                                          fp16=False, condition_on_previous_text=False)
                heard = ' '.join(re.findall('[a-z]+',result['text'].lower()))
                report['trials'].append(dict(voice=voice, mode=mode, expected=phrase, heard=heard))
for mode in modes:
    trials = [trial for trial in report['trials'] if trial['mode']==mode]
    print(mode, sum(t['heard']==t['expected'] for t in trials), '/', len(trials))
Path(sys.argv[2]).write_text(json.dumps(report,indent=2)+'\n')
