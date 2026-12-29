"""Render docs/other_sites.yaml, the comparison of websites with songs, as HTML in English or Czech.

Run alone, it prints the claims that nobody has supported yet: other_sites.py [YAML]
"""

import datetime
import re
import sys
from html import escape
from pathlib import Path

import yaml

PATH = Path(__file__).resolve().parent.parent / 'docs' / 'other_sites.yaml'
QUALITY_PATH = PATH.with_name('song_quality.yaml')
PIE = '<span class="pie" style="--part: {:.0%}"></span>'  # for the levels between the worst and the best
MARKS = {'yes': '✓', 'some': PIE.format(.5), 'no': '✗', 'unknown': '?'}
KINDS = ('individual', 'company')
VALUES = ('yes', 'first', 'partly', 'no', 'said', 'na')  # of a check of a song
FACTS = ('songs', 'run_by', 'kind')  # claims whose value is not yes or no
TEXTS = {
    'en': {'title': 'Other websites with songs',
           'intro': 'Websites with chords and lyrics, mainly for Czech and Slovak songs, and how this one compares. '
                    'Click a mark to see how we know it, or a name for everything about the website. Something wrong? Press Feedback.',
           'yes': 'yes', 'some': 'partly', 'no': 'no', 'unknown': 'unknown', 'website': 'Website', 'songs': 'Songs',
           'access': 'Access', 'playing': 'Playing', 'columns': 'What the columns mean', 'owner': 'Website', 'unsupported': 'Not found out yet.',
           'counts': 'Song counts are what each website says about itself, or else the number of song pages in its sitemap.', 'source': 'source', 'grade': 'Grade', 'graded': 'Completeness of songs', 'average': 'average', 'ungraded': 'Not graded yet.',
           'grades': 'The grade is as in Czech schools, the average of about 10 random songs with chords. 1: complete and nicely shown; '
                     'missing timing is fine. 2: good chords, but not above every verse, or not so nicely shown. 3: the chords are there, '
                     'but unformatted or with more things missing. 4: quite unclear. 5: no chords. A song that openly says it is '
                     'unfinished gets 2 at best. Whether the chords are right was not checked by ear.',
           'first': 'later verses are without them',
           'partly': 'partly', 'said': 'missing, and the page says so', 'na': 'does not apply', 'visit': 'Open the website', 'close': 'Close',
           'run_by': 'Run by', 'kind': 'Kind of owner', 'individual': 'an individual', 'company': 'a company'},
    'cs': {'title': 'Další weby s písněmi',
           'intro': 'Weby s akordy a texty, hlavně českých a slovenských písní, a srovnání s tímto webem. '
                    'Klikněte na značku a uvidíte, jak to víme, nebo na název a uvidíte o webu vše. Je něco špatně? Stiskněte Zpětná vazba.',
           'yes': 'ano', 'some': 'zčásti', 'no': 'ne', 'unknown': 'nevíme', 'website': 'Web', 'songs': 'Písní',
           'access': 'Přístup', 'playing': 'Hraní', 'columns': 'Co znamenají sloupce', 'owner': 'Web', 'unsupported': 'Zatím nezjištěno.',
           'counts': 'Počty písní uvádějí samy weby, jinak jde o počet stránek písní v mapě webu.', 'source': 'zdroj', 'grade': 'Známka', 'graded': 'Úplnost písní', 'average': 'průměr', 'ungraded': 'Zatím bez známky.',
           'grades': 'Známka je jako ve škole, průměr asi 10 náhodných písní s akordy. 1: úplná a přehledná píseň; chybějící časování nevadí. '
                     '2: dobré akordy, ale ne nad každou slokou, nebo méně přehledné. 3: akordy tu jsou, ale bez úprav nebo chybí víc věcí. '
                     '4: dost nejasná. 5: bez akordů. Píseň, která sama přiznává, že není hotová, má nejlépe 2. '
                     'Zda jsou akordy správně, jsme poslechem neověřovali.',
           'first': 'další sloky je nemají',
           'partly': 'zčásti', 'said': 'chybí a stránka to uvádí', 'na': 'netýká se', 'visit': 'Otevřít web', 'close': 'Zavřít',
           'run_by': 'Provozuje', 'kind': 'Druh provozovatele', 'individual': 'jednotlivec', 'company': 'firma'},
}


def check_text(text, where):
    if not isinstance(text, dict) or not all(text.get(lang) for lang in TEXTS):
        raise ValueError(f'{where}: must have a text in each of {", ".join(TEXTS)}')


def levels(facet):
    """the values a claim about the facet can have, from worst to best"""
    return list(facet.get('levels', ('no', 'yes')))


def signs(facet):
    """(level, its sign) for each level of the facet, if it has them"""
    order = list(facet.get('levels', ()))
    for place, level in enumerate(order):
        share = place / (len(order) - 1)
        yield level, MARKS['no'] if place == 0 else MARKS['yes'] if share == 1 else PIE.format(share)


def check_claim(claim, where, allowed=()):
    """ValueError unless the claim has a value, a day, a reason and a usable link"""
    if not isinstance(claim, dict) or not {'is', 'on', 'why'} <= set(claim) <= {'is', 'on', 'why', 'link'}:
        raise ValueError(f'{where}: must be null or have is, on, why and maybe link')
    value = claim['is']
    if allowed and value not in allowed:
        raise ValueError(f'{where}: is must be one of {", ".join(allowed)}')
    if isinstance(value, dict):
        check_text(value, f'{where}: is')
    elif not value:
        raise ValueError(f'{where}: is must not be empty')
    if not re.fullmatch(r'\d{4}-\d\d-\d\d', claim['on']):
        raise ValueError(f'{where}: on must be a date like 2026-12-27')
    try:
        datetime.date.fromisoformat(claim['on'])
    except ValueError:
        raise ValueError(f'{where}: on is not a real date') from None
    check_text(claim['why'], f'{where}: why')
    if not re.match(r'https?://', claim.get('link', 'https://')):
        raise ValueError(f'{where}: link must start with http:// or https://')


def load(text):
    """(facet groups, sites with every claim, None for the unknown ones); ValueError on a mistake"""
    data = yaml.load(text, yaml.BaseLoader)  # keeps yes, no and dates as text
    groups = data['facets']
    allowed = {**dict.fromkeys(FACTS, ()), 'kind': KINDS, **{key: levels(facet) for facets in groups.values() for key, facet in facets.items()}}
    names = list(allowed)
    for facets in groups.values():
        for key, facet in facets.items():
            for level, meaning in facet.get('levels', {}).items():
                check_text(meaning, f'{key}: {level}')
    for site in data['sites']:
        check_text(site['about'], f'{site["name"]}: about')
        claims = site['claims']
        if set(claims) != set(names):
            raise ValueError(f'{site["name"]}: missing or unknown claims: {", ".join(sorted(set(claims) ^ set(names)))}')
        for name in names:
            if claims[name] in ('null', ''):
                claims[name] = None
            else:
                check_claim(claims[name], f'{site["name"]}: {name}', allowed[name])
    return groups, data['sites']


def grade(song, checks):
    """1 (best) to 5 for one song, explained in song_quality.yaml"""
    found = song['checks']
    if found['chords'] == 'no':
        return 5
    counted = {key: check['worse'] for key, check in checks.items() if 'worse' in check}
    result = 1 + sum(float(worse.get(found[key], 0)) for key, worse in counted.items())
    return min(max(result, 2 if any(found[key] == 'said' for key in counted) else 1), 4.5)


def load_quality(text, names):
    """(checks, website name -> its graded songs or None); ValueError on a mistake"""
    data = yaml.load(text, yaml.BaseLoader)
    checks, graded = data['checks'], data['sites']
    if set(graded) != set(names):
        raise ValueError(f'song_quality.yaml: missing or unknown websites: {", ".join(sorted(set(graded) ^ set(names)))}')
    for name, site in graded.items():
        if site in ('null', ''):
            graded[name] = None
            continue
        datetime.date.fromisoformat(site['on'])
        check_text(site['how'], f'{name}: how')
        for song in site['songs']:
            where = f'{name}: {song["name"]}'
            if set(song['checks']) != set(checks) or not set(song['checks'].values()) <= set(VALUES):
                raise ValueError(f'{where}: every check must be one of {", ".join(VALUES)}')
            if song['checks']['chords'] == 'na' or any(value == 'first' for key, value in song['checks'].items() if key != 'chords'):
                raise ValueError(f'{where}: only chords can be first, and they cannot be na')
            check_text(song['note'], f'{where}: note')
            if not re.match(r'https?://', song['link']):
                raise ValueError(f'{where}: link must start with http:// or https://')
            song['grade'] = grade(song, checks)
        site['average'] = sum(song['grade'] for song in site['songs']) / len(site['songs'])
    return checks, graded


def generate(text, quality, lang):
    """The page body: one table of all websites and facets, then what they mean and why we claim them."""
    groups, sites = load(text)
    checks, graded = load_quality(quality, [site['name'] for site in sites])
    t = TEXTS[lang]
    facets = {key: facet for group in groups.values() for key, facet in group.items()}

    def anchor(site, name=''):
        return f'{lang}-{re.sub(r"[^a-z0-9]+", "-", site["url"].split("//")[1].lower()).strip("-")}{"--" * bool(name)}{name}'

    def visit(site):
        return f'<a class="visit" href="{escape(site["url"])}" title="{t["visit"]}" aria-label="{t["visit"]}: {escape(site["name"])}">↗</a>'

    def value(claim):
        shown = claim['is']
        return shown[lang] if isinstance(shown, dict) else t.get(shown, shown)

    def count(site):
        claim = site['claims']['songs']
        if not claim:
            return ''
        shown = value(claim)
        shown = shown.replace(',', '\u00a0') if lang == 'cs' else shown
        return f'<a href="#{anchor(site, "songs")}">{escape(shown)}</a>'

    def mark(state, of=''):
        return f'<span class="mark {state}" role="img" aria-label="{escape(of)}{t[state]}" title="{escape(of)}{t[state]}">{MARKS[state]}</span>'

    def facet_mark(key, claim, of=''):
        """✓ for the best level, ✗ for the worst, a part of a circle between them"""
        facet = facets[key]
        if not claim or 'levels' not in facet:
            return mark(claim['is'] if claim else 'unknown', of)
        sign = dict(signs(facet))[claim['is']]
        state = {MARKS['no']: 'no', MARKS['yes']: 'yes'}.get(sign, 'some')
        text = escape(of + facet['levels'][claim['is']][lang])
        return f'<span class="mark {state}" role="img" aria-label="{text}" title="{text}">{sign}</span>'

    def cell(site, key):
        first = ' class="first"' if key in firsts else ''
        claim = site['claims'][key]
        shown = facet_mark(key, claim, facets[key]['name'][lang] + ': ')
        return f'<td{first}><a href="#{anchor(site, key)}">{shown}</a></td>'

    def number(value):
        shown = f'{int(value * 10 + .5 + 1e-9) / 10:.1f}'  # halves up
        return shown.replace('.', ',') if lang == 'cs' else shown

    def average(site):
        return number(graded[site['name']]['average'])

    def grade_cell(site):
        found = graded[site['name']]
        shown = (f'<span class="grade grade-{int(found["average"] + .5)}" title="{t["graded"]}: {average(site)}">{average(site)}</span>' if found
                 else mark('unknown', f'{t["graded"]}: '))
        return f'<td><a href="#{anchor(site, "grade")}">{shown}</a></td>'

    def song_row(song):
        lacks = '; '.join(f'{escape(checks[key]["name"][lang])}: {t[state]}' for key, state in song['checks'].items() if state != 'yes')
        return (f'<tr><td><span class="grade grade-{int(song["grade"] + .5)}">{number(song["grade"])}</span></td>'
                f'<td><a href="{escape(song["link"])}">{escape(song["name"])}</a></td><td>{escape(song["note"][lang])}'
                + (f' <span class="lacks">({lacks})</span>' if lacks else '') + '</td></tr>')

    def quality_part(site):
        found = graded[site['name']]
        title = f'<h3 id="{anchor(site, "grade")}">{t["graded"]}'
        if not found:
            return f'{title}</h3>\n<p>{t["ungraded"]}</p>'
        rows = '\n'.join(map(song_row, sorted(found['songs'], key=lambda song: song['grade'])))
        return (f'{title}: {t["average"]} {average(site)}</h3>\n<p>{escape(found["how"][lang])} <span class="when">({found["on"]})</span></p>\n'
                f'<table class="site-claims graded">\n{rows}\n</table>')

    def meaning(facet):
        steps = '; '.join(f'{facet_sign} {escape(facet["levels"][level][lang])}' for level, facet_sign in signs(facet))
        return f'<dt>{escape(facet["name"][lang])}</dt><dd>{escape(facet["about"][lang])}{f" ({steps})" * bool(steps)}</dd>'

    def reason(site, name):
        claim = site['claims'][name]
        label = facets[name]['name'][lang] if name in facets else t[name]
        shown = facet_mark(name, claim) if name in facets else '' if claim else mark('unknown')
        why = t['unsupported']
        if claim:
            source = f', <a href="{escape(claim["link"])}">{t["source"]}</a>' if 'link' in claim else ''
            level = facets[name].get('levels', {}).get(claim['is']) if name in facets else None
            fact = f'<b>{escape(level[lang] if level else value(claim))}</b><br>' if level or name in FACTS else ''
            why = f'{fact}{escape(claim["why"][lang])} <span class="when">({claim["on"]}{source})</span>'
        return f'<tr id="{anchor(site, name)}"><th scope="row">{escape(label)}</th><td>{shown}</td><td>{why}</td></tr>'

    def dialog(site):
        parts = [('owner', FACTS), *groups.items()]
        claims = '\n'.join(f'<tbody>\n<tr><th colspan="3" scope="rowgroup">{t[key]}</th></tr>\n'
                           + '\n'.join(reason(site, name) for name in names) + '\n</tbody>' for key, names in parts)
        return (f'<dialog class="site" id="{anchor(site)}" aria-labelledby="{anchor(site)}-title">\n<div>\n'
                f'<button type="button" class="site-close" title="{t["close"]}" aria-label="{t["close"]}">✕</button>\n'
                f'<h2 id="{anchor(site)}-title">{escape(site["name"])} {visit(site)}</h2>\n<p>{escape(site["about"][lang])}.</p>\n'
                f'<table class="site-claims">\n{claims}\n</table>\n{quality_part(site)}\n</div>\n</dialog>')

    firsts = {next(iter(group)) for group in groups.values()}
    names = ''.join(f'<th scope="col"{" class=first" * (key in firsts)} title="{escape(f["about"][lang])}"><span>{escape(f["name"][lang])}</span></th>'
                    for key, f in facets.items())
    rows = '\n'.join(f'<tr><th scope="row"><a href="#{anchor(site)}">{escape(site["name"])}</a> {visit(site)}</th><td class="count">{count(site)}</td>{grade_cell(site)}'
                     f'{"".join(cell(site, key) for key in facets)}</tr>' for site in sites)
    return f"""<h1>{t['title']}</h1>
<p>{t['intro']}</p>
<p class="site-legend">{' '.join(f'<span>{mark(state)} {t[state]}</span>' for state in MARKS)}</p>
<table class="sites">
<thead>
<tr><td colspan="3"></td>{''.join(f'<th scope="colgroup" class="first" colspan="{len(group)}">{t[key]}</th>' for key, group in groups.items())}</tr>
<tr class="facet-names"><th scope="col">{t['website']}</th><th scope="col">{t['songs']}</th><th scope="col"><span>{t['grade']}</span></th>{names}</tr>
</thead>
<tbody>
{rows}
</tbody>
</table>
<p>{t['counts']}</p>
<p>{t['grades']}</p>
<details><summary>{t['columns']}</summary>
<dl class="site-notes">
{''.join(map(meaning, [*facets.values(), *checks.values()]))}
</dl>
</details>
{chr(10).join(map(dialog, sites))}
<noscript><style>dialog.site:is(:target, :has(:target)) {{ display: block; }} .site-close {{ display: none; }}</style></noscript>"""


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else PATH
    for site in load(path.read_text(encoding='utf-8'))[1]:
        unknown = [name for name, claim in site['claims'].items() if claim is None]
        print(f'{site["name"]}: {len(unknown)} unknown{": " * bool(unknown)}{", ".join(unknown)}')


if __name__ == '__main__':
    main()
