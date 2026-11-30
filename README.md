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
  extract.py     build the tables of any mod without Blizzard's texts (no game needed)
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
    rez_lines.json              {English line: translation} for rez/*.txt and
                                campaign/**/rez/*.txt (load screens, epilogues)
    stat_txt.official.json      official translation of unchanged stat_txt strings
    stat_txt.json               translation of strings the mod changed or added
    stat_txt.pending.json       work list: changed/added strings with "ref"
    stat_txt.add.json           new keys for samase plugins (mtl.dll ARMOR_TYPE_n...)
    tips_txt.*, GLUHIST.*, network.*   same for the other rez/*.xml (vanilla has
                                GLUHIST = mission list, network = side names)
    rez_json/RC3.json           {Key: raw value} for rez/RC3.json (campaign menu)
    ini_terms.json              term replacements in samase/mtl.ini tooltips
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

### Other mods (no official translation)

For a mod that does not reuse Blizzard's campaigns, or to translate without the
official texts, 'extract.py' builds all the tables straight from the mod's git commit
(the game is not needed):

```
UEDAIP_REPO=<path to the mod checkout> python -I tools/extract.py --lang de --branch main
```

It writes 'maps/*.json' (every visible map string), '<name>.pending.json' for every
'rez/<name>.xml' (translate into '<name>.json' as '{id: text}'), 'briefing/*.json' and
'rez_lines.json' with empty translations, and lists the files that need a hand-made
table ('rez/*.json' such as RC3.json -> 'rez_json/', samase tooltips -> 'ini_terms.json').
Re-running it keeps what is already translated. 'apply.py' skips empty entries, so a
table can be applied while it is being filled in, and the 'locale' layout only writes
files that have at least one translated string.

Maps can be unpacked ('campaign/**/<mission>/staredit/scenario.chk', mission = folder
name) or packaged ('campaign/**/*.scx' / '.scm', mission = file name in lower case);
mission names must be unique within a branch. Inside a packaged map, 'staredit/briefing.ini'
and 'rez/*.txt' are translated too.

Two layouts:
- 'replace' (default): the English files are overwritten and the voice copies in
  'remove.json' are deleted. The result is a mod in that language only.
- 'locale': the English files are untouched; translated copies go to
  'locales/<locale>/Assets/<same path>'. The game loads them only when it runs in that
  language, so every language can ship inside the same mod. 'remove.json' cannot be
  applied this way: those voice copies have to be removed from the mod itself.

What was tested in game from 'locales/esES/Assets/' (StarCraft: Remastered 1.23.10,
game in Spanish, mod launched with samase):

| File | Loaded from the locale folder |
|---|---|
| 'campaign/**/staredit/scenario.chk' (maps) | yes |
| 'campaign/**/staredit/briefing.ini' (samase briefing choices) | yes |
| 'rez/*.txt' (load screens, epilogues) | yes |
| 'rez/stat_txt.xml', 'rez/tips_txt.xml' | yes |
| 'samase/mtl.ini' (unit panel tooltips) | yes |
| 'campaign/**/rez/pre_mission*.txt' (vanilla load screens) | yes |
| 'rez/RC3.json' (campaign menu) | yes |
| 'rez/GLUHIST.*' (mission list) | yes |
| 'rez/network.xml' (side names, campaign warnings) | yes |
| 'campaign/packaged maps/*.scx' | n/a: the game never reads them from the mod (see Testing in game) |
| stat_txt keys read by mtl.dll ('ARMOR_TYPE_n'...) | no: mtl reads the main 'rez/stat_txt' |

## Testing in game

UEDAIP runs through samase, the StarCraft modloader by neivv: it starts the installed
'StarCraft.exe' and makes it read the mod folder first, without touching the install.
sezam (github.com/BoneHorror/sezam) is a small GUI around it.

```
samase64.exe --no-debug --fake-gpu-mem <path to UEDAIP-Source>
```

- '--no-debug' hides samase's debug overlay.
- '--fake-gpu-mem' is needed: launched through samase the game reports too little video
  memory and greys out "HD graphics" (and with it widescreen and the related options),
  even on a card with plenty of memory. Without HD the mod shows its classic SD sprites,
  whose colours depend on the tileset palette.

Packaged maps (the 'beyond' missions, the extra '.scx' campaigns of BW) are not in the
campaign menu: the three expansion slots load Blizzard's Brood War missions
('arr/mapdata.dat' is unchanged). To test one, copy it to '<StarCraft>/Maps/<folder>',
open Custom from the campaign screen and pick **Use Map Settings** as game type; in Melee
the triggers don't run (no briefing, transmissions or objectives). Loaded this way the
game skips the map's own load screen ('rez/pre_mission.txt' inside the '.scx').
The map browser only shows '<StarCraft>/Maps' (and the replay/save folders), never the
'.scx' files inside the mod, so a translated packaged map has to be handed out as a
file to copy there: the 'locale' layout cannot carry it.

## Pitfalls found

- **A stray backslash in 'stat_txt' breaks samase's mtl.dll.** samase converts
  'rez/stat_txt.xml' to JSON at start-up; a lone '\' makes that JSON invalid and the
  tooltips of the unit panel show '???' instead of every upgrade/weapon name. Blizzard's
  own esES 'stat_txt.json' has such a typo ('Ragnasaurio\\00Planeta de ceniza', a
  literal '\00' instead of '\u0000'); 'official.py' treats it as a separator.
- **Per-mission load screens (vanilla).** Besides 'rez/*.txt', the vanilla branch has
  'campaign/<campaign>/<mission>/rez/pre_mission*.txt'; 'rez_lines.json' covers both.
- **Size and damage type in the tooltips.** mtl.dll (github.com/neivv/mtl,
  src/status_screen.rs) looks up 'ARMOR_TYPE_1'-'3' and 'DAMAGE_TYPE_1'-'4' in stat_txt
  for '{armor_type}' / '{damage_type}' and falls back to the English word (Small,
  Medium, Large / Explosive, Concussive, Normal, Ignores armor). 'stat_txt.add.json' adds
  those keys. They work only in the replace layout: mtl reads the main
  'rez/stat_txt', not the one in 'locales/<locale>/' (so for a locale build the mod
  itself would need the keys, with the English words as values).
- **Briefing choice width.** The dropdown of 'briefing.ini' choices is 140 UI units wide:
  about 23 characters.
- **Official names first.** Mission titles, campaign names ("Rebelión", "La
  Supermente", "El ocaso") and many lines the mod kept have an official translation;
  'official/<locale>/rez/' (GLUHIST, Est*.txt, RC3.json) is worth searching before
  translating a title.

Table rules (enforced by 'check.py'):
- transmissions are written 'NAME\ntext' in one line; they are re-wrapped with the
  original indentation and width. A single '\n' is a forced break, '\n\n' an empty line.
- other texts keep their leading spaces/line breaks and all control characters
  ('\u0001'-'\u001f'), and objectives keep their number of lines.

## CI

'rebuild.yml' runs daily, on demand and when tables change. It clones upstream **without
Git LFS content**, applies the translation and commits the result to an output branch
only when something changed: 'es-bw', 'es-vanilla' and 'es-beyond' (replace layout),
'es-bw-locale', 'es-vanilla-locale' and 'es-beyond-locale' (locale layout: upstream plus
'locales/esES/'). The run summary
lists the strings whose English changed upstream. Add languages/branches/layouts to the
matrix.

It also keeps one issue per language/branch, "Translation needs attention: es/bw", with
what needs a translator: strings whose English changed, and what is new in the mod
(new strings, maps, load-screen lines, stat_txt entries...; found by 'tools/todo.py',
which runs 'extract.py' on a temporary copy of the tables). The issue is opened (an
e-mail to the repo owner), updated only when the list changes, and closed when the
tables cover everything again. Locally: 'python -I tools/todo.py --branch bw'.

## Limitations

- Rewritten '.scx' maps keep the old copy of the changed files as unused space, so they
  grow a little (the new ones are zlib-compressed: Beyond01 3.53 -> 3.64 MB, all 21
  maps +1.6 MB). Tested in game (Beyond01).
- Packaged maps are played from '<StarCraft>/Maps', not from the mod: in the 'locale'
  layout their translated copies are written but the game won't pick them up; they
  have to be distributed as separate files.
- Maps with several string sections are reported and skipped ('STR ' and 'STRx' are
  supported).
- Voice lines that are new in the mod have no localized dub.
- Unit size and damage type in the tooltips are translated only in the replace layout
  (see Pitfalls).

## Credits

UEDAIP is made by Nekron. StarCraft is a trademark of Blizzard Entertainment.
Translations reuse Blizzard's official localized texts from the game.
