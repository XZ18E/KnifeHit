"""Процедурный синтез звуков и музыки (только стандартная библиотека).
Создаёт WAV-файлы в assets/sounds. Свои оригинальные звуки — без чужих ресурсов."""
import math
import random
import struct
import wave
from pathlib import Path

SR = 22050


def _env(i, n, attack=0.005, decay=4.0):
    t = i / SR
    a = min(1.0, t / attack) if attack > 0 else 1.0
    return a * math.exp(-decay * i / n)


def _tone(freq, dur, wave_kind="sine", decay=5.0, vol=1.0, glide=0.0, attack=0.004):
    n = int(SR * dur)
    out, ph = [], 0.0
    for i in range(n):
        f = freq * (1 + glide * i / n)
        ph += 2 * math.pi * f / SR
        if wave_kind == "sine":
            s = math.sin(ph)
        elif wave_kind == "square":
            s = 1.0 if math.sin(ph) >= 0 else -1.0
        elif wave_kind == "tri":
            s = 2 / math.pi * math.asin(math.sin(ph))
        else:
            s = ((ph / (2 * math.pi)) % 1.0) * 2 - 1
        out.append(s * vol * _env(i, n, attack, decay))
    return out


def _noise(dur, decay=8.0, vol=1.0, lp=0.3, sweep=0.0):
    n = int(SR * dur)
    out, y = [], 0.0
    for i in range(n):
        k = max(0.02, min(1.0, lp + sweep * i / n))
        y += k * (random.uniform(-1, 1) - y)
        out.append(y * vol * _env(i, n, 0.003, decay))
    return out


def _mix(*tracks):
    n = max(len(t) for t in tracks)
    out = [0.0] * n
    for t in tracks:
        for i, v in enumerate(t):
            out[i] += v
    return out


def _seq(parts):
    out = []
    for p in parts:
        out += p
    return out


def _at(track, start, total=None):
    pad = [0.0] * int(SR * start)
    res = pad + track
    if total and len(res) < total:
        res += [0.0] * (total - len(res))
    return res


def _write(path, samples, peak=0.85):
    m = max(abs(s) for s in samples) or 1.0
    k = peak / m
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, s * k)) * 32767)) for s in samples))


def note(n):                                  # MIDI -> Гц
    return 440.0 * 2 ** ((n - 69) / 12)


def build_sfx():
    random.seed(7)
    sfx = {}
    sfx["throw"] = _noise(0.18, 9, 0.9, 0.08, 0.55)
    for i, pitch in enumerate((0.88, 1.0, 1.14), start=1):
        thud = _tone(150 * pitch, 0.16, "sine", 16, 1.0, -0.5)
        tok = _tone(520 * pitch, 0.06, "tri", 40, 0.7)
        click = _noise(0.04, 60, 0.8, 0.7)
        sfx[f"hit{i}"] = _mix(thud, tok, click)
    parts = [(520, 1.0), (1432, 0.55), (2808, 0.35), (4627, 0.2)]
    sfx["clash"] = _mix(*[_tone(f, 0.7, "sine", 6 + k * 3, v) for k, (f, v) in enumerate(parts)],
                        _noise(0.12, 25, 0.9, 0.6))
    sfx["apple"] = _mix(_noise(0.12, 25, 0.6, 0.5), _tone(600, 0.18, "sine", 12, 0.8, 0.9),
                        _at(_tone(1250, 0.12, "tri", 14, 0.5), 0.05))
    sfx["click"] = _mix(_tone(880, 0.07, "sine", 30, 0.8), _tone(1320, 0.05, "tri", 40, 0.4))
    sfx["win"] = _seq([_tone(note(n), 0.16, "tri", 3, 0.9) for n in (72, 76, 79)] +
                      [_mix(_tone(note(84), 0.55, "tri", 3.5, 0.9), _tone(note(79), 0.55, "sine", 3.5, 0.5))])
    sfx["lose"] = _seq([_tone(note(n), 0.22, "tri", 3, 0.9) for n in (67, 64)] +
                       [_tone(note(60), 0.55, "tri", 4, 0.9, -0.08)])
    sfx["phase"] = _mix(_tone(90, 0.55, "sine", 4, 1.0, -0.4), _noise(0.5, 4, 0.8, 0.12, 0.3))
    sfx["boss_intro"] = _seq([_tone(note(43), 0.3, "square", 5, 0.5), _tone(note(43), 0.3, "square", 5, 0.5),
                              _tone(note(41), 0.7, "square", 3, 0.5)])
    sfx["boss_defeat"] = _mix(_noise(0.9, 3.5, 1.0, 0.2, 0.2), _tone(70, 0.8, "sine", 3, 1.0, -0.4),
                              _at(_seq([_tone(note(n), 0.14, "tri", 3, 0.7) for n in (72, 76, 79, 84, 88)]), 0.25))
    sfx["unlock"] = _seq([_tone(note(n), 0.09, "sine", 6, 0.8) for n in (76, 79, 83, 88, 91)])
    sfx["whoosh"] = _noise(0.25, 7, 0.6, 0.05, 0.4)
    return sfx


def _soft_note(freq, dur, vol, attack, release, detune=0.004, harm=0.0):
    """Мягкая нота: две слегка расстроенные синусоиды, плавные атака и затухание."""
    n = int(SR * dur)
    out = []
    p1 = p2 = 0.0
    w1 = 2 * math.pi * freq / SR
    w2 = 2 * math.pi * freq * (1 + detune) / SR
    a_n, r_n = max(1, int(SR * attack)), max(1, int(SR * release))
    for i in range(n):
        p1 += w1
        p2 += w2
        env = 1.0
        if i < a_n:
            env = math.sin(0.5 * math.pi * i / a_n) ** 2
        if i > n - r_n:
            env = min(env, math.sin(0.5 * math.pi * (n - i) / r_n) ** 2)
        v = 0.5 * math.sin(p1) + 0.5 * math.sin(p2)
        if harm:
            v += harm * math.sin(2 * p1)
        out.append(v * vol * env)
    return out


def _pluck(freq, dur, vol):
    """Тихий «колокольчик»: быстрая атака и долгое затухание."""
    n = int(SR * dur)
    out, ph = [], 0.0
    w = 2 * math.pi * freq / SR
    for i in range(n):
        ph += w
        t = i / SR
        env = min(1.0, t / 0.012) * math.exp(-2.4 * t)
        out.append((math.sin(ph) + 0.25 * math.sin(2.01 * ph) * math.exp(-4 * t)) * vol * env)
    return out


def build_music():
    """Спокойная зацикленная композиция ~25 с (76 BPM): пэды, мягкий бас,
    редкая пентатонная мелодия и эхо. Без ударных и резких звуков."""
    random.seed(21)
    bpm = 76
    beat = 60.0 / bpm
    bar = beat * 4
    bars = 8
    total = int(SR * bar * bars)
    tail = int(SR * 4.0)
    track = [0.0] * (total + tail)

    def put(seg, start):
        i0 = int(SR * start)
        for i, v in enumerate(seg):
            j = i0 + i
            if j >= len(track):
                break
            track[j] += v

    # Am9 - Fmaj7 - Cmaj7 - G6 (два круга)
    chords = [(57, 60, 64, 67), (53, 57, 60, 64), (48, 52, 55, 59), (55, 59, 62, 64)]
    bass_roots = [45, 41, 36, 43]
    scale = [69, 72, 74, 76, 79, 81, 84]          # A C D E G A C (пентатоника ля минор)
    for b in range(bars):
        ch = chords[b % 4]
        t0 = b * bar
        for k, nn in enumerate(ch):                # пэд: длиннее такта — плавное перекрытие
            put(_soft_note(note(nn), bar + 1.6, 0.075, 1.1, 1.5, 0.003 * (k + 1)), t0 - 0.2 if b else t0)
        put(_soft_note(note(bass_roots[b % 4]), bar + 0.6, 0.16, 0.6, 1.2, 0.0), t0)
    rng = random.Random(5)
    pattern = [(0, 0), (1.5, 2), (3, 3), (4, 1), (6, 4), (7.5, 2), (8, 0), (10, 5), (11.5, 3), (12, 4),
               (14, 2), (16, 1), (17.5, 3), (19, 4), (20, 2), (22, 5), (23.5, 3), (24, 0), (26, 4), (28, 2), (30, 1)]
    for pos, idx in pattern:
        if rng.random() < 0.85:
            put(_pluck(note(scale[idx]), 2.6, 0.075), pos * beat)
    # эхо (две задержки) — создаёт ощущение пространства
    for delay, gain in ((int(SR * beat * 0.75), 0.33), (int(SR * beat * 1.5), 0.2)):
        for i in range(delay, len(track)):
            track[i] += track[i - delay] * gain
    # хвост заворачиваем в начало => бесшовный цикл
    out = track[:total]
    for i in range(tail):
        if total + i < len(track):
            out[i % total] += track[total + i]
    # лёгкий ФНЧ (убирает остатки резкости)
    y = 0.0
    for i in range(total):                 # прогрев: состояние фильтра на конце цикла
        y += 0.35 * (out[i] - y)
    for i in range(total):
        y += 0.35 * (out[i] - y)
        out[i] = y
    return out


def generate_all(directory, music=True):
    d = Path(directory)
    d.mkdir(parents=True, exist_ok=True)
    for name, data in build_sfx().items():
        _write(d / f"{name}.wav", data)
    if music:
        _write(d / "music.wav", build_music(), 0.6)


if __name__ == "__main__":
    import sys
    generate_all(sys.argv[1] if len(sys.argv) > 1 else ".")
