"""How hard the chords of a song are to play, 1 (easy) to 5: the score that transpose.js shows for each key."""

import json
import re
from collections import Counter
from html import unescape
from pathlib import Path

CHORDS = json.loads((Path(__file__).resolve().parent / 'chord_difficulty.json').read_text(encoding='utf-8'))['chords']
CHORD = re.compile(r'([A-G][#b]?)(.*?)(?:/([A-G][#b]?))?$')
PLAYED = re.compile(r'<span class="(?:[^"]* )?chord(?: [^"]*)?"[^>]*>([^<]*)</span>')
ENHARMONIC = {'C#': 'Db', 'D#': 'Eb', 'F#': 'Gb', 'G#': 'Ab', 'A#': 'Bb'}
ENHARMONIC |= {flat: sharp for sharp, flat in ENHARMONIC.items()}

# the lowest scores of levels 2 to 5: most songs score about 3, so equal steps would leave some levels nearly empty
LIMITS = (2, 2.4, 3, 3.4)


def lookup(root, rest, bass=None):
    for r in (root, ENHARMONIC.get(root)):
        for b in (bass, ENHARMONIC.get(bass)) if bass else (None,):
            if r and (b or not bass) and (level := CHORDS.get(r + rest + (f'/{b}' if b else ''))):
                return level
    return 0


def level(chord):
    """A chord missing from the table counts as its plain triad."""
    root, rest, bass = CHORD.match(chord).groups()
    return (lookup(root, rest, bass) or lookup(root, rest)
            or (3 if re.search('dim|aug', rest) else lookup(root, 'm' if re.match('m(?!aj)', rest) else '')) or 4)


def score(fragment):
    """The score of the tab's HTML from convert.py, or None without chords; keep in step with transpose.js."""
    names = (re.sub(r'\?$', '', unescape(c).strip()) for c in PLAYED.findall(fragment or ''))
    used = Counter(c for c in names if CHORD.match(c))
    if not used:
        return None
    weights = {c: n ** 0.25 for c, n in used.items()}
    average = sum(level(c) * w for c, w in weights.items()) / sum(weights.values())
    return 0.6 * average + 0.4 * max(map(level, used))


def group(fragment):
    """The level of a song, 1 to 5, or None without chords."""
    s = score(fragment)
    return s and 1 + sum(s >= limit for limit in LIMITS)
