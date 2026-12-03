#!/usr/bin/env python3
"""타바타 영어 코치 음성(audio/*.wav) 만들기

edge-tts(en-US-GuyNeural, +10%)로 문장을 만들고,
앞뒤 무음을 잘라 '말이 0.000초에 바로 시작'하게 만듭니다.
(브라우저 TTS는 시작까지 0.2~0.4초가 걸려 띵 소리와 숫자가 어긋났습니다.)

mp3가 아니라 wav(24kHz·모노·16bit)로 저장합니다.
mp3는 인코더 지연이 30~50ms 남아 디코딩한 오디오가 늦게 시작해,
'띵 소리와 같은 순간'을 0ms로 맞출 수 없기 때문입니다.

배경음악 위에서도 또렷하게 들리도록 소리를 다듬습니다(MASTER):
  1) 95Hz 아래 웅웅거림 정리        highpass
  2) 2.5kHz 말소리 또렷하게         equalizer
  3) 작은 말끝을 올리는 부드러운 압축 acompressor
  4) 피크를 -0.5dBFS로 최대한 올림   (파이썬에서 정확히 계산)
앞 무음은 건드리지 않아 0.000초 시작이 그대로 유지됩니다.

    python3 tests/make-audio.py
"""
import math
import os
import shutil
import struct
import subprocess
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'audio')

FFMPEG = shutil.which('ffmpeg') or '/usr/local/lib/python3.12/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2'

VOICE = 'en-US-GuyNeural'
RATE = '+10%'

# 파일 이름 → (읽을 문장, 조금 빠르게/느리게)
CLIPS = [
    ('ready', 'Ready!', '+0%'),
    ('5', '5', '+0%'),
    ('4', '4', '+0%'),
    ('3', '3', '+0%'),
    ('2', '2', '+0%'),
    ('1', '1', '+0%'),
    ('start', 'Start!', '+0%'),
    ('stop', 'Stop!', '+0%'),
    ('done', 'Done!', '+0%'),
    ('halfway', 'Halfway there!', '+0%'),
    ('rest', 'Rest!', '+0%'),
    ('complete', 'Workout complete! Great job!', '+0%'),
]

# 앞·뒤 무음 제거: -50dB 아래는 무음으로 보고 양끝을 잘라 '말이 0.000초에 시작해 바로 끝'나게
LEAD = 'silenceremove=start_periods=1:start_duration=0:start_threshold=-50dB:detection=peak'
TRIM = LEAD + ',areverse,' + LEAD + ',areverse'

# 말소리 다듬기 — 배경음악 위에서도 들리게 (0ms 시작은 그대로)
MASTER = (
    'highpass=f=95,'
    'equalizer=f=2500:t=q:w=1.4:g=2.5,'
    'acompressor=threshold=-20dB:ratio=2.4:attack=6:release=110:makeup=4dB'
)
PEAK_DBFS = -0.5     # 남는 피크 여유 (클리핑 방지)


def run(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        sys.stderr.write(p.stderr.decode('utf-8', 'replace'))
        raise SystemExit('실패: ' + ' '.join(cmd))
    return p


def duration(path):
    p = run([FFMPEG, '-hide_banner', '-i', path, '-f', 'null', '-'])
    for line in p.stderr.decode('utf-8', 'replace').splitlines():
        if 'time=' in line:
            return line.split('time=')[1].split(' ')[0]
    return '?'


def peak_normalize(path, target_dbfs=PEAK_DBFS):
    """16bit 모노 wav의 피크를 target_dbfs로 정확히 올립니다 (앞 무음 그대로)."""
    with wave.open(path, 'rb') as w:
        params = w.getparams()
        raw = w.readframes(w.getnframes())
    if params.nchannels != 1 or params.sampwidth != 2:
        raise SystemExit('16bit 모노 wav가 아닙니다: ' + path)
    n = len(raw) // 2
    if not n:
        return 0, 0, 0
    samples = struct.unpack('<%dh' % n, raw)
    peak = max(max(samples), -min(samples))
    if peak <= 0:
        return 0, 0, 0
    target = int(32768 * (10 ** (target_dbfs / 20.0)))
    gain = target / float(peak)
    lim = 32767
    out = struct.pack('<%dh' % n, *[max(-lim, min(lim, int(s * gain + (0.5 if s >= 0 else -0.5)))) for s in samples])
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(params.framerate)
        w.writeframes(out)
    rms = math.sqrt(sum(s * s for s in samples) / float(n)) * gain
    return target, rms, params.framerate


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, text, rate in CLIPS:
        raw = os.path.join(OUT, '.raw-%s.mp3' % name)
        dst = os.path.join(OUT, name + '.wav')
        run([sys.executable, '-m', 'edge_tts', '--voice', VOICE,
             '--rate=' + (rate if rate != '+0%' else RATE),
             '--text', text, '--write-media', raw])
        run([FFMPEG, '-hide_banner', '-loglevel', 'error', '-y', '-i', raw,
             '-af', TRIM + ',' + MASTER + ',asetpts=N/SR/TB',
             '-ac', '1', '-ar', '24000', '-c:a', 'pcm_s16le', dst])
        os.remove(raw)
        peak, rms, sr = peak_normalize(dst)
        size = os.path.getsize(dst)
        print('  %-9s %-32s %8s  %6d B  peak %.1fdB  rms %.1fdB' % (
            name + '.wav', text, duration(dst), size,
            20 * math.log10(max(1, peak) / 32768.0),
            20 * math.log10(max(1, rms) / 32768.0) if sr else -99))


if __name__ == '__main__':
    main()
