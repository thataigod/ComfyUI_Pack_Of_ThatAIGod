# photography_india/ Authoring Spec (Wave 1)

Read this before writing any pool. Write only the files assigned to you. Do not modify templates, routers, manifest, validator, or another author's files.

## Pack contract

- India pack, adult-only, SFW photography. All subjects and settings must be India-plausible.
- Entry: `__photography_india/all__`. It routes all 19 color genres plus `mono`; `all` is all.
- Full India port: 73 color scene templates across 19 genres, 14 mono scenes, 146 local pools, 40 shared pools, 21 routers (20 entries including all).
- Naming is intentionally distinct from `wildcards/photography/` and the legacy India pack. Every India basename carries the `in_` segment:
  - scene: `ph_sc_in_<genre>_<scene>.txt`
  - local subject: `ph_loc_in_<genre>_<scene>_subj.txt`
  - local setting: `ph_loc_in_<genre>_<scene>_env.txt`
  - shared: `ph_sh_in_<pool>.txt`
  - router: `ph_go_in_<genre>.txt`
- Do not introduce basenames without `in_`; the validator hard-fails that.

## Global line rules

- Plain UTF-8, ASCII only: straight quotes, hyphen `-`, no em dashes, no accents, no smart quotes.
- One option per line. No blank filler lines, comments, `#@` lines, duplicate lines, or consecutive double spaces.
- Start every leaf line lowercase unless it begins with an all-caps acronym such as `ISO`.
- Target lines: exactly **24** for every local `ph_loc_in_*` pool; exactly **20** for every shared `ph_sh_in_*` pool.
- Inline `{a|b}` micro-choices: optional, max 1 per line, leaf prose only, never empty, never containing `__tag__`. Never use choices in `*_env.txt` lines.
- Zero leading commas, trailing commas, or terminal periods on leaf lines.
- Word budgets:
  - `subj`: 14-20 words, complete indefinite noun phrase plus active/participial state, starts with `a`, `an`, `two`, or a plural noun; no leading preposition.
  - `env`: 10-15 words, complete locative prepositional phrase; must start with `inside`, `along`, `on`, `in`, `at`, `beside`, `across`, `beneath`, `outside`, `overlooking`, `near`, `under`, `between`, `against`, `around`, `through`, `above`, `within`, `resting on`, `set on`, `arranged on`, `perched on`, or `standing on`.
  - `comp`: 7-11 words, standalone participial framing/vantage phrase, orientation-neutral.
  - `lgt`: 11-16 words, standalone fused time + weather + light clause.
  - `opt`: 6-10 words, standalone optical/perspective phrase; `f/1.8` through `f/11` allowed.
  - `tch`: 6-9 words, standalone shutter/ISO/motion phrase; `1/250s`, `1/1000s`, `ISO 3200` allowed.
  - `fin`: 7-10 words, standalone color/tonal/grain phrase; no terminal period or comma.

## India content rules

- People: Indian adults 20s-70s+, balanced genders, varied builds, heights, regions, and natural features. No minors. Regional clothing is welcome but must be everyday-plausible, not costume.
- Street and documentary: region, weather, clothing, work, and architecture must agree. No foreign landmarks or non-Indian street furniture as the main anchor.
- Landscape and architecture: name the Indian region/biome only when the paired local pool matches it. Do not mix Himalayan foregrounds with Thar horizons.
- Wildlife: biome-locked Indian species only. Tiger forest, wetland, Western Ghats, Himalayan, and Northeast species must fit every paired micro-habitat.
- Food: Indian dishes and ingredients; regional specificity belongs in `subj`, while `env` owns the surface. Do not name a second plate/board/banana leaf in the subject and again in the setting.
- Sports: cricket and kabaddi only in Wave 1; use cricket grounds/maidans and kabaddi courts, not baseball fields or velodromes.
- Editorial: Indian adult fashion/portrait subjects; props are allowed only in the background, never implied by the pose.
- Astro: Indian dark-sky geography (Himalaya, Thar, Western Ghats, high plateau); no foreign landmarks.
- Underwater: Andaman and Lakshadweep reef contexts; species must fit warm Indian Ocean reefs.
- Mono: self-contained neutral prose; no hue words. `mono` is a mode, not a color genre.
- Avoid tourist clichés, brand names, camera gear names, fake EXIF, aspect/orientation phrases, slop words, and underage terms.

## Core genre scene map

| Genre | Scene | Local subject pool | Local setting pool | Brief |
|---|---|---|---|---|
| people | `ph_sc_in_ppl_studio` | `ph_loc_in_ppl_studio_subj` | `ph_loc_in_ppl_studio_env` | Indian studio portraits, adult 20s-70s+, calm direct gaze, unretouched features, no stool/plinth pose. |
| people | `ph_sc_in_ppl_outdoor` | `ph_loc_in_ppl_outdoor_subj` | `ph_loc_in_ppl_outdoor_env` | Indian adults in dry/warm everyday outdoor settings; candid pause or environmental portrait. |
| street | `ph_sc_in_str_bazaar` | `ph_loc_in_str_bazaar_subj` | `ph_loc_in_str_bazaar_env` | Indian bazaar vendors, shoppers, and workers; subject action portable, setting supplies the market. |
| street | `ph_sc_in_str_monsoon` | `ph_loc_in_str_monsoon_subj` | `ph_loc_in_str_monsoon_env` | Indian monsoon pedestrians, umbrellas, wet cuffs, puddles; no dry-season setting. |
| landscape | `ph_sc_in_lnd_himalaya` | `ph_loc_in_lnd_himalaya_subj` | `ph_loc_in_lnd_himalaya_env` | Indian Himalayan peaks, deodar, glacial streams, high meadows; no Andes/Alps labels. |
| landscape | `ph_sc_in_lnd_desert` | `ph_loc_in_lnd_desert_subj` | `ph_loc_in_lnd_desert_env` | Thar/Rajasthan dunes, sandstone, dry scrub; no saguaro or foreign desert icons. |
| arch | `ph_sc_in_arc_temple` | `ph_loc_in_arc_temple_subj` | `ph_loc_in_arc_temple_env` | Indian temple/tank/stepwell exterior and architectural detail; no people required. |
| arch | `ph_sc_in_arc_modern` | `ph_loc_in_arc_modern_subj` | `ph_loc_in_arc_modern_env` | Contemporary Indian civic/commercial architecture; env must stay exterior. |
| food | `ph_sc_in_fod_thali` | `ph_loc_in_fod_thali_subj` | `ph_loc_in_fod_thali_env` | Indian thali/regional meal; food specificity in subject, neutral tabletop in setting. |
| food | `ph_sc_in_fod_street` | `ph_loc_in_fod_street_subj` | `ph_loc_in_fod_street_env` | Indian street-food prep: hands, steam, tawa/griddle; env supplies stall/counter surface. |
| wildlife | `ph_sc_in_wld_tiger` | `ph_loc_in_wld_tiger_subj` | `ph_loc_in_wld_tiger_env` | Indian forest species: tiger, leopard, chital, gaur, dhole, sloth bear, langur; deciduous forest only. |
| wildlife | `ph_sc_in_wld_wetland` | `ph_loc_in_wld_wetland_subj` | `ph_loc_in_wld_wetland_env` | Indian wetland species: stork, heron, crane, otter, kingfisher, swamp deer; marsh/backwater only. |
| macro_nature | `ph_sc_in_mac_monsoon` | `ph_loc_in_mac_monsoon_subj` | `ph_loc_in_mac_monsoon_env` | Monsoon insects, frogs, droplets, fungi; wet foliage micro-habitat. |
| macro_nature | `ph_sc_in_mac_western_ghats` | `ph_loc_in_mac_western_ghats_subj` | `ph_loc_in_mac_western_ghats_env` | Western Ghats endemic flora/fauna; moss, fern, bark, leaf-litter micro-habitat. |
| astro | `ph_sc_in_ast_milky_way` | `ph_loc_in_ast_milky_way_subj` | `ph_loc_in_ast_milky_way_env` | Indian dark-sky Milky Way; Himalayan/Thar/Ghats horizon; no foreign landmarks. |
| astro | `ph_sc_in_ast_moon` | `ph_loc_in_ast_moon_subj` | `ph_loc_in_ast_moon_env` | Indian lunar-rise/set framing; close lunar detail or ridge-line context. |
| aerial | `ph_sc_in_aer_river_delta` | `ph_loc_in_aer_river_delta_subj` | `ph_loc_in_aer_river_delta_env` | Indian river deltas, braided channels, backwaters; no foreign delta names. |
| aerial | `ph_sc_in_aer_city` | `ph_loc_in_aer_city_subj` | `ph_loc_in_aer_city_env` | Indian city form: dense blocks, ring roads, rooftops, waterfront; no foreign skyline. |
| underwater | `ph_sc_in_und_reef` | `ph_loc_in_und_reef_subj` | `ph_loc_in_und_reef_env` | Andaman/Lakshadweep reef wide scenes; warm clear water, coral structure. |
| underwater | `ph_sc_in_und_macro` | `ph_loc_in_und_macro_subj` | `ph_loc_in_und_macro_env` | Indian Ocean reef macro: polyps, nudibranchs, crustaceans; no cold-water species. |
| abstract | `ph_sc_in_abs_texture` | `ph_loc_in_abs_texture_subj` | `ph_loc_in_abs_texture_env` | Indian material texture: stone, spice, rust, water, clay; no location claims. |
| abstract | `ph_sc_in_abs_textile` | `ph_loc_in_abs_textile_subj` | `ph_loc_in_abs_textile_env` | Indian textile/weave/dye detail as abstraction; pattern and fiber close-ups. |
| sports | `ph_sc_in_spt_cricket` | `ph_loc_in_spt_cricket_subj` | `ph_loc_in_spt_cricket_env` | Cricket batting, bowling, fielding, gully/mohalla or stadium; no baseball terms. |
| sports | `ph_sc_in_spt_kabaddi` | `ph_loc_in_spt_kabaddi_subj` | `ph_loc_in_spt_kabaddi_env` | Kabaddi raid/tackle/court action; dusty akhara or mat court. |
| editorial | `ph_sc_in_edi_studio` | `ph_loc_in_edi_studio_subj` | `ph_loc_in_edi_studio_env` | Indian adult fashion/portrait studio; prop-free pose, backdrop owns set. |
| editorial | `ph_sc_in_edi_street` | `ph_loc_in_edi_street_subj` | `ph_loc_in_edi_street_env` | Indian street-style portrait; real urban context, no studio lighting. |
| documentary | `ph_sc_in_doc_rural` | `ph_loc_in_doc_rural_subj` | `ph_loc_in_doc_rural_env` | Indian farm/rural work; region, crop, and setting must agree. |
| documentary | `ph_sc_in_doc_craft` | `ph_loc_in_doc_craft_subj` | `ph_loc_in_doc_craft_env` | Indian craft work; tools/materials in subject, craft-agnostic workshop in setting. |

## Mono scenes

`scenes/mono/ph_sc_in_mono_<genre>.txt` covers all 14 genres. Each file is self-contained prose plus shared comp/light/optics/tech/finish tags. Keep two active lines per file, India-specific subjects/settings, neutral monochrome language, and zero hue words. Mono is included in `all.txt`.

## Shared pools

Wave 1 uses 40 `shared/ph_sh_in_*` pools copied from the photography core and renamed with the `in_` segment. They are intentionally region-neutral: anchor, composition, light, optics, tech, and finish. Do not localize shared lighting to a single Indian region; local specificity belongs in the 56 local pools. All shared pools stay at exactly 20 active lines.

## Validation gates

Run from the repository root:

```bash
python wildcards/photography_india/check_pool.py --dir wildcards/photography_india
python wildcards/photography_india/validate_photo_wildcards.py --root wildcards --stage full --samples 20
```

The India validator additionally enforces: `in_` basename naming, slot budgets, no choices in env lines, max one inline choice per line, double-aperture detection, mono hue detection, aerial bad-tech detection, and modern-architecture exterior-only envs. Fix every error and warning before handing off.

## Ported legacy genres

The old India pack's remaining coverage is ported into first-class genres:

- `festival`: 9 scenes (christmas, colours, eid, harvest_north, harvest_south, lights, northeast, procession, ritual)
- `transport`: 4 scenes (animal, rail, road, water)
- `textile_craft`: 4 scenes (embroidery, metalwork, pottery, weaving)
- `performing_arts`: 4 scenes (classical_dance, folk_dance, music, theatre)
- `still_life`: 2 scenes (spices_produce, craft_textile)

Existing genres also gained the old missing biomes: landscape coast/island/plateau/riverine; wildlife Himalaya/northeast/western_ghats; macro desert/Himalaya; aerial coast/farmland; street night/railway/small_town; documentary coastal/community/urban; arch monument/sacred_other/vernacular.
