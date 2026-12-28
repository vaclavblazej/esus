"""Render docs/other_sites.yaml, the comparison of websites with songs, as HTML in English or Czech."""

import datetime
from html import escape
from pathlib import Path

import yaml

PATH = Path(__file__).resolve().parent.parent / 'docs' / 'other_sites.yaml'
MARKS = {'yes': '✓', 'no': '✗', 'unknown': '?'}
KINDS = ('individual', 'company', 'unknown')
TEXTS = {
    'en': {'title': 'Other websites with songs',
           'intro': 'Websites with chords and lyrics, mainly for Czech and Slovak songs, and how this one compares. '
                    'Something wrong? Press Feedback.',
           'yes': 'yes', 'no': 'no', 'unknown': 'unknown', 'website': 'Website', 'songs': 'Songs',
           'access': 'Access', 'playing': 'Playing', 'columns': 'What the columns mean', 'sites': 'About the websites',
           'counts': 'Song counts are what each website says about itself.',
           'run_by': 'Run by', 'individual': 'an individual', 'company': 'a company', 'checked': 'Checked'},
    'cs': {'title': 'Další weby s písněmi',
           'intro': 'Weby s akordy a texty, hlavně českých a slovenských písní, a srovnání s tímto webem. '
                    'Je něco špatně? Stiskněte Zpětná vazba.',
           'yes': 'ano', 'no': 'ne', 'unknown': 'nevíme', 'website': 'Web', 'songs': 'Písní',
           'access': 'Přístup', 'playing': 'Hraní', 'columns': 'Co znamenají sloupce', 'sites': 'O jednotlivých webech',
           'counts': 'Počty písní uvádějí samy weby.',
           'run_by': 'Provozuje', 'individual': 'jednotlivec', 'company': 'firma', 'checked': 'Ověřeno'},
}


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


def generate(text, lang):
    """The page body: one table of all websites and facets, then what they mean."""
    groups, sites = load(text)
    t = TEXTS[lang]
    facets = {key: facet for group in groups.values() for key, facet in group.items()}

    def link(site):
        return f'<a href="{escape(site["url"])}">{escape(site["name"])}</a>'

    def count(site):
        songs = site.get('songs', '')
        return escape(songs[lang] if isinstance(songs, dict) else songs.replace(',', '\u00a0') if lang == 'cs' else songs)

    def mark(state, of=''):
        return f'<span class="mark {state}" role="img" aria-label="{t[state]}" title="{escape(of)}{t[state]}">{MARKS[state]}</span>'

    def cell(site, key):
        first = ' class="first"' if key in firsts else ''
        return f'<td{first}>{mark(site["states"][key], facets[key]["name"][lang] + ": ")}</td>'

    def about(site):
        who = site.get('run_by')
        kind = '' if site['kind'] == 'unknown' else f' ({t[site["kind"]]})' if who else t[site['kind']]
        run_by = f' {t["run_by"]}: {escape(who or "")}{kind}.' if who or kind else ''
        return (f'<dt>{link(site)}</dt>\n<dd>{escape(site["about"][lang])}.{run_by} '
                f'<span class="when">{t["checked"]} {site["checked"]}.</span></dd>')

    firsts = {next(iter(group)) for group in groups.values()}
    names = ''.join(f'<th scope="col"{" class=first" * (key in firsts)} title="{escape(f["about"][lang])}"><span>{escape(f["name"][lang])}</span></th>'
                    for key, f in facets.items())
    rows = '\n'.join(f'<tr><th scope="row">{link(site)}</th><td class="count">{count(site)}</td>'
                     f'{"".join(cell(site, key) for key in facets)}</tr>' for site in sites)
    return f"""<h1>{t['title']}</h1>
<p>{t['intro']}</p>
<p class="site-legend">{' '.join(f'<span>{mark(state)} {t[state]}</span>' for state in MARKS)}</p>
<table class="sites">
<thead>
<tr><td colspan="2"></td>{''.join(f'<th scope="colgroup" class="first" colspan="{len(group)}">{t[key]}</th>' for key, group in groups.items())}</tr>
<tr class="facet-names"><th scope="col">{t['website']}</th><th scope="col">{t['songs']}</th>{names}</tr>
</thead>
<tbody>
{rows}
</tbody>
</table>
<p>{t['counts']}</p>
<details><summary>{t['columns']}</summary>
<dl class="site-notes">
{''.join(f'<dt>{escape(f["name"][lang])}</dt><dd>{escape(f["about"][lang])}</dd>' for f in facets.values())}
</dl>
</details>
<details><summary>{t['sites']}</summary>
<dl class="site-notes">
{chr(10).join(map(about, sites))}
</dl>
</details>"""
