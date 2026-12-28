#!/usr/bin/env python3
"""How far a song is, worked out from its header and its tab; nobody writes it by hand.

Usage: progress.py             counts of all songs by level, by rank and by what is left
       progress.py --next      the first song that is not done, and what is left
       progress.py PATH...     the same for the given files

level: draft (parts or chords missing), written (all there), checked (only details of the header, playing it
through or notes are left), done (nothing left open). Each needs all of the one before.
rank: 1 for being here and 1 for each of the steps in assess(), up to 10.
"""

import re
import sys
from collections import Counter, namedtuple
from html import unescape
from pathlib import Path

import i18n
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts' / 'code'))
import convert  # noqa: E402

LEVELS = ('draft', 'written', 'checked', 'done')
MAX_RANK = 10
FIELDS = ('capo', 'pitch', 'tuning', 'key', 'time', 'tempo')
# details that only the level done needs
MINOR = ('capo', 'pitch', 'tempo')
TAB = 'tab'
FOLDERS = ('songs/czech', 'songs/english', 'extras/czech', 'extras/english', 'extras/melodies')
UNKNOWN = re.compile(r'(?<!\S)(?:[A-G]\S*)?\?(?!\S)')

# todo: (string key, args) of what the scripts found; missing, notes: as written in status
Progress = namedtuple('Progress', 'level rank todo missing notes unchecked')


def status_list(data, key):
    status = data.get('status')
    value = status.get(key) if isinstance(status, dict) else None
    return [str(v) for v in value] if isinstance(value, list) else []


def unknown_chords(fragment):
    """How many chords are written as ? or X?, in the HTML from convert.py."""
    return sum(len(UNKNOWN.findall(unescape(re.sub(r'<[^>]*>', '', line))))
               for line in fragment.split('\n') if 'class="chord' in line)


def assess(data, fragment, messages):
    """The Progress of a song: its header data, and the HTML (or None) and messages from convert.py."""
    fragment = fragment or ''
    has_chords = '<span class="chord' in fragment
    broken = not fragment or any(m.startswith('error: ') for m in messages)
    bare = [m.group(1) for m in map(convert.BARE_LYRICS.match, messages) if m]
    unknown = unknown_chords(fragment)
    missing, notes, checked = (status_list(data, key) for key in ('missing', 'notes', 'checked'))
    # a melody needs no key, a song whose chords are not written yet does
    needed = [f for f in FIELDS if f != 'key' or has_chords or bare or f in data]
    absent = [f for f in ('source', 'artist', *needed) if f not in data]
    unchecked = [f for f in needed if f in data and f not in checked]

    todo = []
    if broken:
        todo.append(('todo.broken', {}))
    if bare:
        todo.append(('todo.chords', {'v': ', '.join(dict.fromkeys(bare))}))
    if unknown:
        todo.append(('todo.unknown', {'n': unknown}))
    todo += [(f'todo.add.{f}', {}) for f in absent]
    todo += [(f'todo.check.{f}', {}) for f in unchecked]
    if TAB not in checked:
        todo.append(('todo.check.tab', {}))

    def ready(*fields):
        return not any(f in absent or f in unchecked for f in fields)
    written = [not bare and not broken, not unknown and not missing and not broken]
    header = [ready('source', 'artist'), ready('key'), ready('capo', 'pitch', 'tuning'), ready('time'), ready('tempo')]
    steps = [*written, *header, TAB in checked]
    done = all(steps) and not notes
    settled = not {*absent, *unchecked} - {*MINOR}
    level = 'done' if done else 'draft' if not all(written) else 'checked' if settled else 'written'
    return Progress(level, 1 + sum(steps) + done, todo, missing, notes, unchecked)


def read(path):
    import song_header
    text = path.read_text(encoding='utf-8')
    try:
        data = song_header.front_matter(text)
    except yaml.YAMLError:
        data = {}
    return assess(data, *convert.convert(text))


def show(path, progress):
    print(f'{path}: {progress.level}, {progress.rank} of {MAX_RANK}')
    for line in ([i18n.text(key, **args) for key, args in progress.todo]
                 + [f'missing: {m}' for m in progress.missing] + [f'note: {n}' for n in progress.notes]):
        print(f'  - {line}')


def main(argv):
    if argv and argv != ['--next']:
        for path in map(Path, argv):
            show(path, read(path))
        return 0
    paths = [p for folder in FOLDERS for p in sorted((ROOT / folder).glob('*.tab')) if not p.is_symlink()]
    if argv:
        for path in paths:
            progress = read(path)
            if progress.level != 'done':
                show(path, progress)
                break
        return 0
    songs = [read(path) for path in paths]
    levels, ranks = Counter(s.level for s in songs), Counter(s.rank for s in songs)
    left = Counter(key for s in songs for key, _ in s.todo)
    left.update({'missing parts': sum(bool(s.missing) for s in songs), 'notes': sum(bool(s.notes) for s in songs)})
    print(f'{len(songs)} songs')
    print('level: ' + ', '.join(f'{levels[level]} {level}' for level in LEVELS))
    print('rank:  ' + ', '.join(f'{ranks[r]} at {r}' for r in sorted(ranks)))
    for key, n in left.most_common():
        print(f'  {n:5}  {key.removeprefix("todo.")}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
