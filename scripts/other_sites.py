"""Render docs/other_sites.yaml, the comparison of websites with songs, as Markdown."""

import datetime
from pathlib import Path

import yaml

PATH = Path(__file__).resolve().parent.parent / 'docs' / 'other_sites.yaml'
MARKS = {'yes': '✓', 'no': '✗', 'unknown': '?'}
KINDS = ('individual', 'company', 'unknown')
GROUPS = {'access': 'Access and ownership', 'playing': 'Playing'}


def load(text):
    """(facet groups, sites with a state for each facet); ValueError on a mistake"""
    data = yaml.load(text, yaml.BaseLoader)  # keeps yes and no as text
    groups = data['facets']
    names = [key for facets in groups.values() for key in facets]
    for site in data['sites']:
        yes, no = site.get('yes', []), site.get('no', [])
        wrong = [key for key in yes + no if key not in names] + [key for key in yes if key in no]
        if wrong:
            raise ValueError(f'{site["name"]}: unknown facet, or both yes and no: {", ".join(wrong)}')
        if site.setdefault('kind', 'unknown') not in KINDS:
            raise ValueError(f'{site["name"]}: kind must be one of {", ".join(KINDS)}')
        try:
            datetime.date.fromisoformat(site.get('checked', ''))
        except ValueError:
            raise ValueError(f'{site["name"]}: checked must be a date like 2026-12-27') from None
        site['states'] = {key: 'yes' if key in yes else 'no' if key in no else 'unknown' for key in names}
    return groups, data['sites']


def table(head, rows):
    lines = [head, ['---'] * len(head), *rows]
    return '\n'.join('| ' + ' | '.join(line) + ' |' for line in lines)


def generate(text):
    groups, sites = load(text)

    def link(site):
        return f'[{site["name"]}]({site["url"]})'

    out = ['# Other Websites with Songs',
           'Websites with chords and lyrics, mainly for Czech and Slovak songs, and how this one compares. '
           'Each fact is ✓ yes, ✗ no or ? unknown, and holds for the day in the Checked column. '
           'Song counts are what each site says about itself. Corrections are welcome.',
           '## Overview',
           table(['Website', 'What it has', 'Songs', 'Run by', 'Who', 'Checked'],
                 [[link(s), s['about'], s.get('songs', '?'), s.get('run_by', '?'),
                   '?' if s['kind'] == 'unknown' else s['kind'], s['checked']] for s in sites])]
    for group, facets in groups.items():
        out += [f'## {GROUPS[group]}',
                table(['Website', *(f['name'] for f in facets.values()), 'Checked'],
                      [[link(s), *(MARKS[s['states'][key]] for key in facets), s['checked']] for s in sites]),
                '\n'.join(f'- **{f["name"]}:** {f["about"]}' for f in facets.values())]
    return '\n\n'.join(out) + '\n'
