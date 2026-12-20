# art lane

![art lane header illustration](sections/art-readme.webp)

every section page carries one header image, generated through the muse image
api (`muse-image-2.0`) by `scripts/generate_section_art.py`. the script runs
dry by default, never overwrites an output unless told to, and keeps the api
key in memory only. prompts sit beside the outputs so a picture can be traced:
the full prompt plan is [section-prompts.json](section-prompts.json) and
[section-log.csv](section-log.csv) carries page, title, prompt hash, output
path, output hash, model, and date for each finished image.

geography is part of the prompt rule: southern new mexico and the chihuahuan
desert, organ mountains near las cruces, yucca and ocotillo. saguaro cactus and
arizona scenery stay out. pieces never carry lettering, prices, claims, medals,
or trophies.

## outputs

- section headers: [sections](sections), one webp per markdown section page

## run

- dry run (plan only): `python3 scripts/generate_section_art.py`
- live run: `python3 scripts/generate_section_art.py --live`
- a stopped live run resumes by skipping finished sections.
