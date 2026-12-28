"""Holds that are the same shape moved along the neck, worked out from chord_shapes.json.

A hold without open strings can be moved: F (133211) one fret up is F#. An open chord is the parent of
the holds that repeat it higher, with the first finger in place of the nut: E (022100) of F, F#, G...
"""

import re

NOTES = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6,
         'G': 7, 'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}
HIGHEST = 9  # frets are single digits


def split(chord):
    root = re.match('[A-G][#b]?', chord)[0]
    return NOTES[root], chord[len(root):]


def lowest(hold):
    return min(int(f) for f in hold.split()[0] if f != 'x')


def move(hold, by):
    """The hold moved by frets, or None if it would leave the neck."""
    frets, fingers = hold.split()
    moved = [f if f == 'x' else int(f) + by for f in frets]
    if any(f != 'x' and not 0 <= f <= HIGHEST for f in moved):
        return None
    return ''.join(map(str, moved)) + ' ' + fingers


def parent(chord, hold, chords):
    """The open chord whose shape the hold repeats, on all or some of its strings, or None."""
    fret = lowest(hold)
    root, kind = split(chord)
    if not fret or re.search('/[A-G]', kind):
        return None
    pattern = move(hold, -fret).split()[0]
    for name, holds in chords.items():
        if split(name) == ((root - fret) % 12, kind):
            open_frets = holds[0].split()[0]
            if not lowest(holds[0]) and all(a in ('x', b) for a, b in zip(pattern, open_frets)):
                return name
    return None


def families(chords, levels, extra):
    """What chords.js needs beside the holds themselves; extra: the "others" of chord_shapes.json.
    of: chord -> for each of its holds [parent, fret] or None
    more: chord -> its other holds [hold, level, parent or None], made from extra or by moving the holds of other chords, easiest first
    shapes: parent -> its movable holds [hold at the lowest fret, level]"""
    movable = {}  # kind -> {hold at fret 1: (level, parent)}
    of = {}
    for chord, holds in chords.items():
        of[chord] = []
        root, kind = split(chord)
        for hold, level in zip(holds, levels[chord]):
            fret = lowest(hold)
            open_chord = parent(chord, hold, chords)
            of[chord].append([open_chord, fret] if open_chord else None)
            if fret and not re.search('/[A-G]', kind):
                movable.setdefault(kind, {}).setdefault(move(hold, 1 - fret), (level, open_chord, (root - fret) % 12))
    own = {chord: [(hold, int(level)) for hold, level in (o.rsplit(' ', 1) for o in extra.get(chord, []))] for chord in chords}
    for chord, holds in own.items():
        root, kind = split(chord)
        for hold, level in holds:
            fret = lowest(hold)
            if fret and not re.search('/[A-G]', kind):
                movable.setdefault(kind, {}).setdefault(move(hold, 1 - fret), (level, parent(chord, hold, chords), (root - fret) % 12))
    more = {}
    for chord, holds in chords.items():
        root, kind = split(chord)
        known = {hold.split()[0] for hold in holds}
        others = []
        for hold, level in own[chord]:
            known.add(hold.split()[0])
            others.append([hold, level, parent(chord, hold, chords)])
        for hold, (level, open_chord, open_root) in movable.get(kind, {}).items():
            fret = (root - open_root) % 12
            moved = fret and move(hold, fret - 1)
            if moved and moved.split()[0] not in known:
                known.add(moved.split()[0])
                others.append([moved, level, open_chord])
        if others:
            more[chord] = sorted(others, key=lambda o: (o[1], lowest(o[0])))
    shapes = {}
    for holds in movable.values():
        for hold, (level, open_chord, _) in holds.items():
            if open_chord:
                shapes.setdefault(open_chord, []).append([hold, level])
    return {'of': of, 'more': more, 'shapes': shapes}
