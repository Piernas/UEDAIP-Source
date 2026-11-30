# UEDAIP translation tools

Scripts and tables to translate [UEDAIP](https://github.com/BoneHorror/UEDAIP-Source)
(StarCraft: Remastered campaign mod) into other languages, reusing Blizzard's official
translation wherever the mod kept the original lines. Spanish (es-ES) for the Brood War
campaign is done; other languages (e.g. Korean) use the same pipeline.

Plain Python 3.9+, standard library only.

## How it works

1. **Extract**: visible text is read out of every mission ('scenario.chk': strings used by
   triggers and briefings, map/force/unit names) and out of 'rez/' into JSON tables.
2. **Translate**: each string carries 'ref', the official translation of the same string
   ID in Blizzard's original mission (UEDAIP kept Blizzard's string IDs). Unchanged lines
   are copied, edited lines are adapted, new lines are translated.
3. **Apply**: every file is restored from the git commit (English) and the tables are
   injected by ID. Deterministic, so it can be re-run after every mod update; lines whose
   English changed upstream are skipped and reported.

The mod also ships copies of Blizzard's original voice lines, which take priority over
the game's localized dubs. 'voices.py' finds them and 'apply.py' removes them, so
players hear the official dub of their language. New voice lines of the mod are kept.

See 'UEDAIP_translation_method.txt' for the file formats in detail.

## Layout

```
tools/
  apply.py       apply a translation to a UEDAIP-Source checkout (used by CI)
  official.py    extract Blizzard's texts from the game; build tables with "ref"
  voices.py      find copies of original voice lines that hide the localized dub
  check.py       check formatting of translated tables (control codes, layout...)
  fill.py        merge {id: translation} drafts into a table
  normalize.py   apply terminology rules (translations/<lang>/normalize.json)
  casc.py chk.py visible.py chk_text.py rez_text.py mpq.py config.py   (libraries)
translations/<lang>/
  normalize.json                terminology rules for that language
  <branch>/                     bw, vanilla, beyond
    maps/<mission>.json         [{id, type, en, tr, ref}]
    briefing/<mission>.json     {English: translation} for briefing.ini choices
    rez_lines.json              rez/*.txt (establishing shots, epilogues)
    stat_txt.official.json      official translation of unchanged stat_txt strings
    stat_txt.json               translation of strings the mod changed or added
    stat_txt.pending.json       work list: changed/added strings with "ref"
    tips_txt.*                  same for loading tips
    rez_json/RC3.json           {Key: raw value} for rez/RC3.json
    remove.json                 mod files to delete (voice copies)
.github/workflows/rebuild.yml   CI: rebuild the output branches on upstream updates
```

## Usage

The UEDAIP-Source checkout is expected next to this folder (or set 'UEDAIP_REPO').
Tools that read the game need StarCraft: Remastered installed in the target language
(found in the registry, or set 'STARCRAFT_DIR').

```
# once per language (needs the game in that language)
python -I tools/official.py extract --lang ko
python -I tools/official.py rez     --lang ko --branch bw
python -I tools/official.py maps    --lang ko --branch bw
python -I tools/voices.py           --lang ko --branch bw --write-remove

# translate: fill "tr" in translations/ko/bw/maps/*.json, stat_txt.json, tips_txt.json...
python -I tools/check.py translations/ko/bw/maps/*.json

# apply to the checkout and test in game (samase --no-debug --fake-gpu-mem <UEDAIP-Source>)
python -I tools/apply.py --lang ko --branch bw                   # overwrite the English files
python -I tools/apply.py --lang ko --branch bw --layout locale   # or add locales/koKR/Assets/...
```

Two layouts:
- 'replace' (default): the English files are overwritten and the voice copies in
  'remove.json' are deleted. The result is a mod in that language only.
- 'locale': the English files are untouched; translated copies go to
  'locales/<locale>/Assets/<same path>' (maps, briefing.ini, rez/). The game loads them
  only when it runs in that language (tested with esES), so every language can ship
  inside the same mod. 'remove.json' cannot be applied this way: those voice copies
  have to be removed from the mod itself.

'--fake-gpu-mem' is needed when launching through samase: without it the game may
report too little video memory and grey out the HD graphics option.

Table rules (enforced by 'check.py'):
- transmissions are written 'NAME\ntext' in one line; they are re-wrapped with the
  original indentation and width. A single '\n' is a forced break, '\n\n' an empty line.
- other texts keep their leading spaces/line breaks and all control characters
  ('\u0001'-'\u001f'), and objectives keep their number of lines.

## CI

'rebuild.yml' runs daily, on demand and when tables change. It clones upstream **without
Git LFS content**, applies the translation and commits the result to an output branch
only when something changed: 'es-bw' (replace layout) and 'es-bw-locale' (locale
layout: upstream plus 'locales/esES/'). The run summary lists the strings whose English
changed upstream. Add languages/branches/layouts to the matrix.

## Limitations

- Maps packaged as '.scx' ('campaign/packaged maps') are not translated yet (needs an
  MPQ writer).
- Maps using 'STRx' or several string sections are reported and skipped.
- Voice lines that are new in the mod have no localized dub.

## Credits

UEDAIP is made by Nekron. StarCraft is a trademark of Blizzard Entertainment.
Translations reuse Blizzard's official localized texts from the game.
