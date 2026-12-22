"""Benchmark: faster-whisper medium (CPU int8) vs mlx-whisper models on one built episode's takes (WER vs script).

  python scripts/asr_bench.py <episode_id> [mlx-repo ...]      # đọc outputs/<episode_id>/_work (tập đã đọc giọng xong)
"""
import json, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import numpy as np
from build_audio import pcm16k, find_ffmpeg
from vi_text import load_pron, wer_vs_script
pron = load_pron(); ff = find_ffmpeg()
if len(sys.argv) < 2 or sys.argv[1].startswith('-'):
    sys.exit(__doc__)
WORK = ROOT / 'outputs' / sys.argv[1] / '_work'
rep = json.load(open(WORK / 'voice_report.json'))
takes = WORK / 'audio_parts/takes'
import hashlib
items = []
for r in rep['phrases'] if 'phrases' in rep else rep['report']:
    for t in r['takes'][:2]:
        key = hashlib.sha1(f"{r['tts_text']}|Hải Đăng|{t['take']}".encode()).hexdigest()[:12]
        w = next(takes.glob(f"{key}_0.99_*.wav"), None)
        if w: items.append((r['text'], pcm16k(ff, w)))
print('clips', len(items), 'audio sec', round(sum(len(a) for _, a in items) / 16000, 1))
res = {}
from faster_whisper import WhisperModel
m = WhisperModel('medium', device='cpu', compute_type='int8')
t0 = time.time(); ws = []
for txt, a in items:
    segs, _ = m.transcribe(a, language='vi', beam_size=5, word_timestamps=True)
    ws.append(wer_vs_script(txt, ' '.join(s.text for s in segs), pron)[0])
res['faster-whisper medium int8 CPU'] = (time.time() - t0, float(np.mean(ws)), max(ws))
import mlx_whisper
for repo in sys.argv[2:]:
    mlx_whisper.transcribe(items[0][1], path_or_hf_repo=repo, language='vi')  # load/warm
    t0 = time.time(); ws = []
    for txt, a in items:
        o = mlx_whisper.transcribe(a, path_or_hf_repo=repo, language='vi', word_timestamps=True)
        ws.append(wer_vs_script(txt, o['text'], pron)[0])
    res[repo] = (time.time() - t0, float(np.mean(ws)), max(ws))
for k, (t, mw, xw) in res.items():
    print(f"{k:45s} {t:6.1f}s  meanWER {mw:.3f}  maxWER {xw:.3f}")
