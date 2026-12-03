#!/usr/bin/env python3
"""타바타 영어 코치 음성(audio/*.wav) 만들기

edge-tts(en-US-GuyNeural, +10%)로 문장을 만들고,
앞뒤 무음을 잘라 '말이 0.000초에 바로 시작'하게 만듭니다.
(브라우저 TTS는 시작까지 0.2~0.4초가 걸려 띵 소리와 숫자가 어긋났습니다.)

mp3가 아니라 wav(24kHz·모노·16bit)로 저장합니다.
mp3는 인코더 지연이 30~50ms 남아 디코딩한 오디오가 늦게 시작해,
'띵 소리와 같은 순간'을 0ms로 맞출 수 없기 때문입니다.

    python3 tests/make-audio.py
"""
import os
import shutil
import subprocess
import sys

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


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, text, rate in CLIPS:
        raw = os.path.join(OUT, '.raw-%s.mp3' % name)
        dst = os.path.join(OUT, name + '.wav')
        run([sys.executable, '-m', 'edge_tts', '--voice', VOICE,
             '--rate=' + (rate if rate != '+0%' else RATE),
             '--text', text, '--write-media', raw])
        run([FFMPEG, '-hide_banner', '-loglevel', 'error', '-y', '-i', raw,
             '-af', TRIM + ',asetpts=N/SR/TB',
             '-ac', '1', '-ar', '24000', '-c:a', 'pcm_s16le', dst])
        os.remove(raw)
        size = os.path.getsize(dst)
        print('  %-9s %-32s %8s  %6d B' % (name + '.wav', text, duration(dst), size))


if __name__ == '__main__':
    main()
