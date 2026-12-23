"""Suy ra mốc từng từ từ tệp giọng và lời đọc, dùng cho giọng không tự xuất mốc (VieNeu-TTS).

Chỉ cần ffmpeg. Đo bằng 188 từ của giọng Edge có mốc thật: một nửa số từ lệch dưới 0,02 giây, 95% dưới 0,2 giây.
Lời cần khớp với tiếng nói: thừa, thiếu câu hoặc đọc lắp thì báo lỗi thay vì đoán.
"""
import array
import math
import re
import subprocess
import unicodedata

RATE, HOP = 16000, .01
LEAD = .06                      # mốc báo sớm hơn tiếng một chút, giống giọng Edge
SLOWEST, FASTEST = 2.2, 8.0     # âm tiết mỗi giây, không tính khoảng nghỉ


def levels(path):
    """Loudness of every 10 ms, from 0 (silence) to 1 (loud)."""
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(RATE),
                          "-f", "s16le", "-"], capture_output=True)
    if raw.returncode:
        raise ValueError("không đọc được tệp giọng")
    pcm, step = array.array("h", raw.stdout[:len(raw.stdout) // 2 * 2]), int(RATE * HOP)
    db = [10 * math.log10(sum(x * x for x in pcm[i:i + step]) / step + 1) for i in range(0, len(pcm) - step + 1, step)]
    if not db or max(db) < 30:
        raise ValueError("tệp giọng không có tiếng")
    quiet = sorted(db)[int(len(db) * .95)] - 38
    smooth = [sum(db[max(0, i - 1):i + 2]) / len(db[max(0, i - 1):i + 2]) for i in range(len(db))]
    return [min(1., max(0., (x - quiet) / 38)) for x in smooth]


def silences(level, first, last):
    """{start: end} of the pauses between two spoken frames, counted from the first one."""
    gaps, i = {}, first
    while i < last:
        j = i
        while j < last and level[j] < .1:
            j += 1
        if j - i >= 6:
            gaps[i - first] = j - first
        i = max(j, i + 1)
    return gaps


def pauses_after(word):
    return bool(re.search(r"[,.?!;:…]$", word))


def syllables(word):
    """One for a Vietnamese word, more for names such as Takashi and for digits."""
    plain = unicodedata.normalize("NFD", word.lower())
    plain = "".join(c for c in plain if not unicodedata.combining(c))
    return max(1, len(re.findall(r"[aeiouy]+", plain)) + len(re.findall(r"\d", plain)))


def weight(word, final):
    size = .55 + .17 * min(len(re.sub(r"\W", "", word)), 6) + .8 * (syllables(word) - 1)
    return size * (1.35 if final or pauses_after(word) else 1)


def times(path, text):
    """[[start, duration, word], …] for every word of `text` spoken in `path`."""
    words, level = text.split(), levels(path)
    if not words:
        raise ValueError("thiếu lời đọc")
    loud = [i for i, x in enumerate(level) if x > .12]
    first, last = loud[0], loud[-1] + 1
    gaps, size = silences(level, first, last), last - first
    spoken = size - sum(b - a for a, b in gaps.items())
    speed = sum(map(syllables, words)) / (spoken * HOP)
    if not SLOWEST <= speed <= FASTEST:
        raise ValueError(f"tiếng nói không khớp lời đọc ({speed:.1f} âm tiết mỗi giây)")
    share = [weight(w, i == len(words) - 1) for i, w in enumerate(words)]
    want = [max(6., s * spoken / sum(share)) for s in share]
    inside = [False] * (size + 1)
    for a, b in gaps.items():
        inside[a:b] = [True] * (b - a)

    # cost[t]: cheapest way to finish the words so far with the next one starting at frame t
    cost, steps = {0: 0.}, []
    for k, goal in enumerate(want):
        end, following, back = pauses_after(words[k]), {}, {}
        low, high = max(5, int(goal * .35)), int(goal * 2.4) + 2
        for start, so_far in cost.items():
            for stop in range(start + low, min(size, start + high) + 1):
                if inside[stop - 1]:
                    if stop - start > low + 3:
                        break           # a word does not continue after a pause
                    continue
                price = so_far + ((stop - start - goal) / (goal * .42)) ** 2
                upcoming = stop
                if stop in gaps:
                    upcoming = gaps[stop]
                    price += 0 if end else .6 if upcoming - stop < 14 else 2.5
                elif stop < size:
                    price += 1.6 * level[first + stop] + (1.2 if end else 0)
                if price < following.get(upcoming, math.inf):
                    following[upcoming], back[upcoming] = price, (start, stop)
        cost = following
        steps.append(back)
    if size not in cost:
        raise ValueError("tiếng nói không khớp lời đọc")
    out, at = [], size
    for k in range(len(words) - 1, -1, -1):
        start, stop = steps[k][at]
        begin = max(0., (first + start) * HOP - LEAD)
        out.append([round(begin, 3), round((first + stop) * HOP - (LEAD if k < len(words) - 1 else 0) - begin, 3), words[k]])
        at = start
    return out[::-1]
