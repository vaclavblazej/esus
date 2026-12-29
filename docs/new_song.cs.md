# Jak zapsat píseň

Od prázdného souboru k hotové písni, krok za krokem. Potřebujete nahrávku, kytaru
a textový editor s písmem, které má všechny znaky stejně široké (Poznámkový blok, Kate, VS Code). Každý krok
odkazuje na přesná pravidla ve [formátu tabů](tab_format.md); ta jsou anglicky.

Nemusíte dokončit všechno. I neúplná píseň je vítaná, stačí vyznačit, co chybí.

## 1. Vytvořte soubor

Pojmenujte ho podle interpreta a písně. Lidová píseň má jen svůj název.
V Poznámkovém bloku zvolte při ukládání „Všechny soubory“, jinak přidá `.txt`.

```
Example Band - Paper Boats.tab
```

[Pravidla: název souboru](tab_format.md#file-naming)

## 2. Vyplňte hlavičku

Soubor začíná údaji o písni mezi dvěma řádky `---`:

```yaml
---
title: Paper Boats
artist: Example Band
capo: 2
pitch: 0
tuning: standard
key: G
time: 4/4
tempo: 96
source:
  - note: by ear from the studio recording
---
```

| Pole | Jak ho zjistit |
|---|---|
| `title`, `artist` | stejné jako v názvu souboru; u lidové písně `traditional` |
| `capo` | pražec, na kterém je kapodastr, bez něj `0` |
| `pitch` | `0`; `-1`, když musíte kvůli nahrávce všechny struny podladit o půltón |
| `tuning` | `standard`, nebo třeba `drop D` |
| `key` | většinou akord, na kterém píseň končí, tak jak ho hrajete: `G`, `Em` |
| `time` | počítejte s nahrávkou: `4/4`, u valčíku `3/4`, `6/8` |
| `tempo` | doby za minutu; vyťukáte je na stránce [Tempo](https://vaclavblazej.github.io/esus/tempo.html) |
| `source` | odkaz (`- url: https://...`), nebo poznámka, odkud akordy jsou |

**Nehádejte.** Co nevíte, vynechte.

[Pravidla: hlavička](tab_format.md#header-block) · [všechna pole](tab-header.md)

## 3. Napište text

Rozdělte píseň na části. Název části patří do hranatých závorek na začátek řádku, vždy
anglicky: `[Intro]`, `[Verse 1]` (sloka), `[Chorus]` (refrén), `[Bridge]`, `[Solo]`,
`[Outro]`. Text pod ním odsaďte o 4 mezery. Používejte mezery, ne tabulátory.

```
[Verse 1]
    Paper boats are sailing down the street
    Rain has washed the summer from my feet

[Chorus]
    Oh, let the river run
    Carry me into the sun
```

Dvě nebo tři mezery uvnitř řádku značí pauzu ve zpěvu.
Řádky do 50 znaků se vejdou na telefon.

[Pravidla: části](tab_format.md#sections) · [text](tab_format.md#lyrics-conventions) · [délka řádku](tab_format.md#line-length)

## 4. Dejte nad text akordy

Každý řádek textu má nad sebou řádek s akordy. Akord začíná nad slabikou, na které se mění:

```
[Verse 1]
    G               D
    Paper boats are sailing down the street
    Em              C          D
    Rain has washed the summer from my feet
```

Používejte anglické názvy: `B` a `Bb` místo českého `H` a `B`, `Am` místo `Ami`. Web je
umí zase ukázat jako `H` a `B`.

[Pravidla: umístění akordů](tab_format.md#chord-placement) · [názvy akordů](tab_format.md#chord-notation)

## 5. Vyznačte, jak dlouho akordy trvají

Akord trvá celý takt. Když trvá dva takty, napište ho dvakrát: `D D`. Když je kratší, přidejte hned za něj značku: `C'` je 1 doba,
`C.` 2 doby, `C;` 3 doby, `C"` půl doby. Tady se `C` a `D` dělí o jeden takt:

```
[Verse 1]
    G               D
    Paper boats are sailing down the street
    Em              C.         D.
    Rain has washed the summer from my feet
```

Značky se sčítají, takže `E'"` trvá jednu a půl doby.

[Pravidla: délka](tab_format.md#duration-suffixes) · [trioly](tab_format.md#tuplets)

## 6. Části bez textu a opakování

Akordy bez textu patří za název části. `[2x]` znamená zahrát dvakrát:

```
[Intro]  G D Em C  [2x]
```

Když se část vrací, začněte její název slovem `repeat` a vypište ji znovu, aby hráč
nemusel skákat zpátky. `+` na začátku řádku značí, co je tentokrát navíc:

```
[repeat Chorus]
    C           G
    Oh, let the river run
    C.       D. G
    Carry me into the sun
+   C.       D. G
+   Carry me into the sun
```

Místo zpívané dvakrát za sebou patří mezi `[:` a `:]`:

```
    C.       D. G
    [: Carry me into the sun :]
```

Jak se část hraje, napište do závorky za její název, také anglicky: `[Verse 2]  (quiet)`.

[Pravidla: opakování](tab_format.md#repeat-markers) · [značka `+`](tab_format.md#the-prefix) · [styly](tab_format.md#styles)

## 7. Vyznačte ticho a nejistotu

Samotné `-` znamená, že se nehrají akordy. `C?` je akord, kterým si nejste jistí, `?` ten, který neznáte.
Délka patří před otazník, `C.?`:

```
    -
    Paper boats are sailing down the street
    Em              C.?        ?.
    Rain has washed the summer from my feet
```

[Pravidla: neznámé akordy](tab_format.md#unknown-or-uncertain-chords)

## 8. Přidejte sólo

Sóla a vybrnkávání pište jako tabulaturu. Její řádky začínají úplně vlevo, nejtenčí
struna je nahoře a číslo znamená pražec:

```
[Solo]
   G           D
e|-3---2-0---|-2-------0-|
B|-------3---|-3---3-----|
G|-----------|-----2-----|
D|-----------|-----------|
A|-----------|-----------|
E|-----------|-----------|
```

Vybrnkávání k celé písni může být úplně na konci, v části `[Tablature]`.

[Pravidla: řádky tabulatury](tab_format.md#tab-lines-and-melodies) · [tabulatura](tab_format.md#the-tablature-section) · [symboly](tab_format.md#ascii-tab-technique-symbols)

## 9. Napište, co zbývá

Když něco chybí nebo není jisté, přidejte do hlavičky `status`, nad `source`. Poznámky pište do uvozovek. Do `checked` patří jen
to, co jste porovnali s nahrávkou, a `tab`, až píseň celou přehrajete:

```yaml
status:
  checked: [capo, tuning, time, tempo]
  missing:
    - solo
  notes:
    - "the last chord of the chorus may be wrong"
```

[Pravidla: status](tab_format.md#status)

## 10. Pošlete ji

Stiskněte Zpětná vazba, zvolte e-mail a soubor přiložte. Zkontrolujeme ho.

Pokud umíte s Gitem a Pythonem, zkontrolujte ho sami v
[repozitáři](https://github.com/vaclavblazej/esus) a otevřete pull request:

```
python3 scripts/code/tab_parser.py "Example Band - Paper Boats.tab" > /dev/null
python3 scripts/check_headers.py "Example Band - Paper Boats.tab"
```

## Celá píseň

```
---
title: Paper Boats
artist: Example Band
capo: 2
pitch: 0
tuning: standard
key: G
time: 4/4
tempo: 96
status:
  checked: [capo, pitch, tuning, key, time, tempo]
source:
  - note: by ear from the studio recording
---

[Intro]  G D Em C  [2x]

[Verse 1]
    G               D
    Paper boats are sailing down the street
    Em              C.         D.
    Rain has washed the summer from my feet

[Chorus]
    C           G
    Oh, let the river run
    C.       D. G
    Carry me into the sun

[Verse 2]  (quiet)
    G                D
    Streetlights are waking one by one
    Em                C.        D.
    Nobody told them  the day is done

[repeat Chorus]
    C           G
    Oh, let the river run
    C.       D. G
    Carry me into the sun
+   C.       D. G
+   Carry me into the sun

[Outro]  G D Em C  G
```
