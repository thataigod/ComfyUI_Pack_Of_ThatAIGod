# photo/ Authoring Spec (Wave 1)

Read this before writing any pool. Write only the files assigned to you. Do not modify templates, routers, manifest, validator, or other agents' files.

## Global rules

- Plain UTF-8, ASCII only: straight quotes, hyphen `-`, no em dashes, no accents, no smart quotes.
- One option per line. No blank filler lines, no comments, no `#@` lines, no duplicate lines, no consecutive double spaces.
- Start every leaf line lowercase unless it begins with an all-caps acronym such as `ISO`; no sentence-case starts.
- Target lines: **24 lines** for every local `ph_loc_*` pool; **20 lines** for every shared `ph_sh_*` pool. Do not go below 20 or above 26 unless the brief says otherwise.
- Inline `{a|b}` micro-choices: optional, max 1 per line, leaf prose only, never empty, never containing `__tag__`. Do not use choices in `*_env.txt` lines.
- ZERO leading commas, trailing commas, or terminal periods on any leaf line.
- Word budgets per slot (aim for 70-85 words total before the DRS suffix):
  - `subj`: 14-20 words, complete indefinite noun phrase + active/participial state, starts with `a`, `an`, `two`, plural noun, etc.; no leading preposition.
  - `env`: 10-15 words, complete locative prepositional phrase; MUST start with `inside`, `along`, `on`, `in`, `at`, `beside`, `across`, `beneath`, `outside`, `overlooking`, `near`, `under`, `between`, `against`, `around`, `through`, `above`, `within`, `resting on`, `set on`, `arranged on`, `perched on`, or `standing on`.
  - `comp`: 7-11 words, standalone participial framing/vantage phrase, orientation-neutral.
  - `lgt`: 11-16 words, standalone fused time + weather + light clause.
  - `opt`: 6-10 words, standalone optical/perspective phrase; `f/1.8`, `f/8`, `wide-angle perspective`, `telephoto compression` allowed.
  - `tch`: 6-9 words, standalone shutter/ISO/motion phrase; `1/250s`, `1/1000s`, `ISO 3200` allowed.
  - `fin`: 7-10 words, standalone color/tonal/grain phrase; NO terminal period or comma.

## Lexical rules (must pass the linter with 0 errors)

BANNED: camera/film brands (`Canon`, `Nikon`, `Sony`, `Leica`, `Fuji`, `Kodak`, `Zeiss`, `Hasselblad`, `iPhone`, `DJI`, etc.); gear nouns (`camera`, `lens`, `tripod`, `monopod`, `reflector`, `softbox`, `strobe`, `housing`, `drone`, `gimbal`, `teleconverter`, `ND filter`, `polarizer`, `speedlight`, `viewfinder`); fake EXIF strings (`shot on`, `captured with`, `taken with`, `EXIF`, `ISO: 400`); framing/aspect tails (`landscape orientation`, `portrait orientation`, `aspect ratio`, `horizontal/vertical/panoramic/square composition`, `vertical/horizontal frame`, `widescreen`, `16:9`, `4:5`, `3:2`); slop (`8k`, `4k`, `UHD`, `masterpiece`, `HDR`, `hyperrealistic`, `unreal engine`, `octane`); underage terms (`child`, `kid`, `boy`, `girl`, `teen`, `toddler`, `infant`, `baby`, `youth`, `minor`).

ALLOWED: `f/1.4`-`f/11`, `1/15s`-`1/2000s`, `ISO 100`-`ISO 6400`, `wide-angle perspective`, `telephoto compression`, `square courtyard`, `tall grass`, `wide street`, `portrait` (genre), `landscape` (genre), `photorealistic`, `award-winning`, `no makeup`, `without shoes`.

Avoid `housing` even for architecture; use `apartment blocks` or `residential buildings`. Avoid `flash` in Wave 1. Avoid negative phrasing.

## Diversity and anti-clash

- People: adult-only, explicit ages spanning 20s-70s+, balanced genders, varied builds/heights, unretouched natural features (laugh lines, freckles, glasses, graying hair, weathered hands, natural skin texture).
- Regional weighting for people/street/food: about 35-40% India/South Asia, 60-65% global modern everyday life. No tourist clichés.
- `subj x env` anti-clash:
  - `people` and `street`: regional/architectural flavor lives mainly in `*_env.txt`; `*_subj.txt` uses globally plausible contemporary attire and portable actions. No snow in shared dry pools.
  - `food`: regional dish specificity lives in `*_subj.txt`; `*_env.txt` uses universally compatible surfaces.
  - `arch` and `landscape`: keep `subj` and `env` stylistically/geologically matched; no conflicting country names on opposite sides.
  - `wildlife`: strictly biome-locked; every species in `subj` must naturally inhabit every micro-habitat in its paired `env`.

## Batch assignments

### Batch 1 (shared core)
- Agent A: `shared/light/` (9 files) + `shared/comp/` (3 files)
- Agent B: `shared/optics/` (3 files) + `shared/tech/` (3 files) + `shared/finish/` (3 files)

### Batch 2
- Agent A: `scenes/people/` (7 local pools) + `scenes/street/` (6 local pools)
- Agent B: `scenes/arch/` (6 local pools) + `scenes/food/` (6 local pools)

### Batch 3
- Agent A: `scenes/landscape/` (8 local pools)
- Agent B: `scenes/wildlife/` (8 local pools)

## Per-pool briefs

### shared/light (20 lines each)
- `ph_sh_lgt_ext_golden.txt`: low morning or late-afternoon golden sunlight, warm raking shadows, clear or softly hazy air. Must work for people, streets, landscapes, architecture, still life, and wildlife.
- `ph_sh_lgt_ext_bright_day.txt`: crisp mid-morning or afternoon natural sun, defined shadows, clear sky, authentic daytime contrast (not harsh HDR). Used by street, arid landscape, modern arch, savanna wildlife.
- `ph_sh_lgt_ext_overcast.txt`: even diffused daylight under solid cloud cover, soft shadowless modeling, cool muted air. Used across all outdoor genres.
- `ph_sh_lgt_ext_rain_day.txt`: steady daytime rain or monsoon drizzle, wet reflective surfaces, diffused slate-gray daylight. Used by street, coastal, forest, and vernacular arch. Avoid `traffic` and `neon`.
- `ph_sh_lgt_ext_rain_dusk.txt`: blue-hour dusk rain or drizzle, dim slate sky, warm shopfront and streetlamp reflections across wet pavement. Used only by `street/rain_dusk` and `mono_street`; urban light cues allowed.
- `ph_sh_lgt_ext_night_urban.txt`: dry urban night lighting, mixed warm sodium/amber streetlamps, cool LED storefront glow, deep night shadows. Used by `street/night_glow` and `arch/modern`; do not mention crowds or pedestrians.
- `ph_sh_lgt_ext_mist_dawn.txt`: early dawn mist or low ground fog diffusing pale directional sunrise, cool damp morning air. Used by mountain, forest, and wildlife.
- `ph_sh_lgt_int_window.txt`: soft directional natural daylight from a side, high, or recessed window with gentle interior shadow falloff. Subject-agnostic.
- `ph_sh_lgt_int_warm.txt`: warm ambient interior lamp, pendant, or practical fixture light with soft warm falloff and natural shadow depth. Subject-agnostic.

### shared/comp (20 lines each)
- `ph_sh_cmp_intimate.txt`: close/tight framing, tactile foreground presence, clean separation. Must work for both a face and a bowl of food; no `head-and-shoulders` or `portrait crop`.
- `ph_sh_cmp_env_mid.txt`: medium environmental framing balancing subject and surrounding context, off-center balance, eye-level or slightly low vantage. No human-only or urban-only terms.
- `ph_sh_cmp_expansive.txt`: broad spatial depth, layered foreground-midground-background structure, natural leading lines. No mountain-only or urban-only terms.

### shared/optics (20 lines each)
- `ph_sh_opt_shallow.txt`: shallow depth of field (`f/1.4`-`f/2.2`), crisp focal plane isolating the subject against smooth natural background blur and gentle falloff.
- `ph_sh_opt_moderate.txt`: balanced depth of field (`f/4`-`f/5.6`), natural eye-level perspective or subtle telephoto compression keeping the subject sharp while context stays readable.
- `ph_sh_opt_deep.txt`: deep front-to-back sharpness (`f/8`-`f/11`), crisp distant clarity, clean wide-angle perspective or natural architectural rectilinear perspective.

### shared/tech (20 lines each)
- `ph_sh_tch_crisp.txt`: clean shutter freeze (`1/250s`-`1/1000s`), sharp micro-detail, steady handheld clarity across all genres.
- `ph_sh_tch_motion.txt`: subtle natural motion cues (`1/15s`-`1/60s`), gentle kinetic blur in moving elements while anchored subjects stay crisp. Do not name specific movers like `cars` or `surf`.
- `ph_sh_tch_lowlight.txt`: clean high-sensitivity capture (`ISO 1600`-`ISO 6400`), preserved shadow detail, fine natural low-light grain, steady ambient exposure. No `flash`.

### shared/finish (20 lines each)
- `ph_sh_fin_color_natural.txt`: true-to-life natural color science, restrained saturation, organic subtle grain, gentle highlight roll-off, preserved shadow texture. 100% color; zero monochrome lines.
- `ph_sh_fin_color_muted.txt`: editorial muted color palette, earthy/cool tonal restraint, soft shadow depth, subtle organic grain, understated natural contrast. 100% color; zero monochrome lines.
- `ph_sh_fin_mono.txt`: pure black-and-white monochrome tonal range, deep rich blacks, luminous midtone separation, crisp silver-gelatin micro-contrast, fine grain, zero color cast.

### scenes/people (24 lines each)
- `ph_loc_ppl_in_candid_subj.txt`: unposed adults 20s-70s+, diverse builds/features, absorbed in portable quiet activities (reading, sipping tea or coffee, jotting notes, folding linen, checking spectacles, gazing thoughtfully aside). Must fit every room in `in_env`; no stove- or library-shelf-specific actions.
- `ph_loc_ppl_in_port_subj.txt`: adults 20s-70s+, diverse builds, unretouched natural textures, calm direct eye contact with relaxed authentic posture (folded hands, leaning slightly on a chair back, standing poised). No cheesy grin clichés.
- `ph_loc_ppl_in_env.txt`: indoor settings, about 40% India/South Asia (sunlit stone verandas, lime-washed homes, wooden-shuttered rooms, quiet cafes), about 60% global (apartments, reading rooms, modest studios, corner cafes). Compatible with both candid and portrait subjects.
- `ph_loc_ppl_out_subj.txt`: adults in dry-weather everyday attire, about 50% candid pause/walk, about 50% calm direct-to-camera environmental portrait. No heavy snow gear, umbrellas, or raincoats.
- `ph_loc_ppl_out_env.txt`: dry outdoor settings, about 40% India/South Asia (shaded courtyards, riverside ghats, tree-lined residential lanes, rooftop terraces), about 60% global (stone plazas, park benches, harbor walks, brick neighborhoods). Mild/warm weather only.
- `ph_loc_ppl_work_subj.txt`: adult artisans and tradespeople actively working with hands/tools (tailors, potters, watchmakers, carpenters, bakers, metalworkers, florists, bookbinders). Put specific craft tools/materials here.
- `ph_loc_ppl_work_env.txt`: craft-agnostic workshop interiors. Never specify a single trade so any artisan in `work_subj` fits.

### scenes/street (24 lines each)
- `ph_loc_str_day_subj.txt`: everyday adult pedestrians, commuters, cyclists, and street regulars in dry-weather contemporary attire (canvas bags, sunglasses, chatting at a curb, pausing beside a bicycle). Globally plausible.
- `ph_loc_str_day_env.txt`: dry daytime streets, about 40% India/South Asia (tiled market lanes, metro-adjacent avenues, colonnaded bazaars, shady residential corners), about 60% global (brick avenues, tram streets, neighborhood walkways, sidewalks). Mild weather, no snow.
- `ph_loc_str_rain_subj.txt`: adults navigating wet or monsoon streets: dark umbrellas, folded-collar raincoats, rolled trouser cuffs, stepping around puddles, clutching tote bags or newspapers.
- `ph_loc_str_rain_env.txt`: wet streets, about 40% India/South Asia (rain-slicked market lanes, shuttered tea stalls, tarpaulin overhangs, tiled bus shelters), about 60% global (wet cobblestone alleys, glistening crosswalks, lit shop awnings).
- `ph_loc_str_night_subj.txt`: adults in late-evening dry urban life: pausing near glowing stalls, sipping evening tea, walking home in light jackets, waiting at a quiet curb, reading a lit timetable.
- `ph_loc_str_night_env.txt`: dry nocturnal streets, about 40% India/South Asia (late-open chai corners, illuminated market arcades, busy evening intersections), about 60% global (glowing diner fronts, quiet transit plazas, narrow shopfront streets).

### scenes/arch (24 lines each)
- `ph_loc_arc_int_subj.txt`: unpeopled architectural interior features: sweeping stone staircases, arched colonnades, patterned terrazzo floors, vaulted timber ceilings, sunlit plaster hallways, carved jali screens, quiet library galleries.
- `ph_loc_arc_int_env.txt`: interior building contexts (restored heritage residence, quiet civic library, minimalist concrete gallery, sunlit courtyard pavilion). Must pair cleanly with all `arc_int_subj`; keep timeless stone/wood/plaster/civic spaces.
- `ph_loc_arc_vern_subj.txt`: weathered historic/vernacular exterior elements: carved sandstone balconies, stepped stone walls, shuttered lime-washed facades, weathered teak doorways, moss-stained brick arches, terracotta rooflines. About 40% South Asian stepwells/havelis/courtyards, about 60% Mediterranean/European/East Asian/MENA vernacular.
- `ph_loc_arc_vern_env.txt`: compatible historic contexts (quiet narrow old-town lane, stone-paved neighborhood square, weathered garden wall, empty cobbled courtyard). No conflicting country names.
- `ph_loc_arc_mod_subj.txt`: contemporary architectural forms: cantilevered concrete volumes, ribbed timber-and-glass facades, geometric steel footbridges, curved skylight atriums, brutalist stair towers, recessed brick-and-concrete grids.
- `ph_loc_arc_mod_env.txt`: contemporary urban contexts (open stone civic plaza, clean waterfront promenade, modern transit concourse, landscaped urban courtyard).

### scenes/food (24 lines each)
- `ph_loc_fod_tbl_subj.txt`: visually concrete food and drink, about 40% South Asian (cutting chai glasses on steel saucers, crisp dosa with coconut chutney, spiced lentil bowls with charred flatbread, brass filter-coffee tumblers, saffron rice in clay pots), about 60% global (sourdough tartines, steaming noodle broth, roasted vegetables, ceramic espresso cups, mezze plates). Describe visual ingredients, not obscure untranslated names.
- `ph_loc_fod_tbl_env.txt`: universally compatible tabletops (scarred teak table, veined marble cafe counter, crumpled natural linen over dark wood, weathered brass tray on a wooden bench). Zero region-locked props.
- `ph_loc_fod_prp_subj.txt`: active culinary prep focused on hands, steam, and ingredients (adult hands tempering mustard seeds in hot oil, kneading chapati or bread dough, pouring frothy tea from height, crushing spices in a stone mortar, slicing ripe tomatoes, ladling simmering broth).
- `ph_loc_fod_prp_env.txt`: universal kitchen/prep surfaces (worn granite work counter, seasoned iron pan on a dark stove, flour-dusted timber cutting board, brushed stainless-steel stall counter).
- `ph_loc_fod_stl_subj.txt`: everyday editorial still-life subjects: ripe mangoes in a woven basket, unglazed stoneware pitchers, stacked brass vessels, dried marigolds and twine, open clothbound notebooks with spectacles, fresh figs and linen, ceramic teapots.
- `ph_loc_fod_stl_env.txt`: quiet resting surfaces (sunlit lime-washed windowsill, weathered wooden side table, cool stone veranda ledge, faded woven mat atop timber).

### scenes/landscape (24 lines each)
- `ph_loc_lnd_mtn_subj.txt`: alpine/Himalayan/Andean focal subjects: jagged granite ridgelines, snow-dusted slate peaks, wind-bent deodar or pine stands, glacial meltwater streams, layered terraced mountain slopes, boulder-strewn high meadows.
- `ph_loc_lnd_mtn_env.txt`: high-altitude valleys and passes (steep cloud-draped gorge, rugged high-elevation basin, rocky alpine watershed, distant layered ridges). No conflicting continent names.
- `ph_loc_lnd_cst_subj.txt`: coastal focal subjects: dark basalt sea stacks, foaming surf washing wet sand, weathered wooden fishing skiffs pulled ashore, tide-carved limestone ledges, wind-sculpted coastal palms or pines, rocky tidal pools.
- `ph_loc_lnd_cst_env.txt`: wild shorelines (windswept rocky headland, quiet crescent bay, wide damp tidal flats, unbroken expanse of dark ocean). Compatible with golden, overcast, and rain.
- `ph_loc_lnd_ard_subj.txt`: arid focal subjects: wind-rippled ochre sand dunes, stratified sandstone mesas, cracked dry mudflats, sparse thorny acacia scrub, sun-bleached limestone canyons, weathered desert boulders. No North America-only saguaro cacti.
- `ph_loc_lnd_ard_env.txt`: arid expanses (open wind-swept desert basin, dry braided riverbed, steep eroded canyon walls, arid gravel plains).
- `ph_loc_lnd_for_subj.txt`: lush forest and valley subjects (Western Ghats + temperate woods): moss-draped ancient trunks, misty fern gullies, stepped green tea or rice terraces, boulder-filled forest streams, dense bamboo groves, fallen autumn leaves on damp earth.
- `ph_loc_lnd_for_env.txt`: wooded valleys (deep mist-filled hillside forest, winding shaded river valley, lush terraced highland slopes, dense overlapping woodland canopy).

### scenes/wildlife (24 lines each)
- `ph_loc_wld_ind_subj.txt`: South Asian terrestrial forest wildlife ONLY, all species must fit dry/moist deciduous teak/sal forest floors and edges: Bengal tiger walking silently, spotted chital deer alert in ferns, sambar stag with antlers, Indian peafowl foraging, gray langur seated on a fallen log, Indian gaur grazing, wild dhole pausing on a trail, sloth bear inspecting termite earth, Indian leopard resting on a low branch. No purely aquatic species.
- `ph_loc_wld_ind_env.txt`: Indian forest micro-habitats (dusty red-earth forest track lined with bamboo, sunlit sal and teak woodland clearing, tall golden monsoon grass at a forest edge, overhanging deciduous branches near dry leaf litter).
- `ph_loc_wld_wet_subj.txt`: wetland and marsh wildlife ONLY (South Asian + global wetlands): painted stork wading, gray heron poised mid-strike, sarus crane pair in reeds, Eurasian otter surfacing on a bank, pied kingfisher perched on a reed stalk, spoonbill sweeping shallow water, marsh harrier gliding low, swamp deer standing knee-deep.
- `ph_loc_wld_wet_env.txt`: shallow wetland habitats (calm reed-fringed marsh water, muddy tidal creek bordered by cattails, mirror-still flooded meadows, submerged roots along a quiet backwater).
- `ph_loc_wld_sav_subj.txt`: open savanna and dry-grassland wildlife ONLY: African elephant matriarch walking through dust, cheetah scanning from a low mound, reticulated giraffe browsing thorny canopy, blackbuck antelope leaping across dry grass, lioness resting in golden grass, plains zebra herd grazing, secretary bird striding, crowned crane standing alert. Keep `sav_env` free of Africa-only landmarks; stick to acacia and dry-grassland scrub.
- `ph_loc_wld_sav_env.txt`: open dry-grassland habitats (sun-baked golden savanna grassland dotted with flat-topped acacias, dry sandy game trail through short scrub, sparse thorny bushes on an open plain, wide dry-season pastures under an open horizon).
- `ph_loc_wld_bor_subj.txt`: temperate/boreal mountain and northern-forest wildlife ONLY: red fox pausing in moss, bull elk standing in mist, snow leopard traversing rocky scree, golden eagle perched on weathered pine, brown bear crossing a rocky stream, mountain ibex poised on slate, great gray owl on a spruce limb, Eurasian lynx peering from ferns.
- `ph_loc_wld_bor_env.txt`: cool northern/mountain habitats (mossy conifer ridge, lichen-covered granite boulders near timberline, quiet spruce and birch forest clearing, cold gravel mountain stream bordered by ferns).

## Self-check

Run this after writing your files:

```bash
python wildcards/photography/check_pool.py --dir wildcards/photography/shared/light
```

Use the directory you wrote. It checks line counts, ASCII, punctuation, env grammar, duplicate lines, and the lexical bans. Fix every error before returning.
