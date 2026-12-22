---
project: Pits of the Mystic Titan (OpenGL port)
status: draft                    # proposals only: nothing generated or chosen yet
created: 2026-12-21
updated: 2026-12-21
---

# Music proposals (Suno prompts)

Goal: replace the current soundtrack (based on Heretic / Hexen OST remakes) with original tracks that fit a dark fantasy
retro roguelite. Either stay close to the current sound or move to a direction that fits better.

## Recommendation

Direction B2 (dark ritual folk) is being explored for the whole soundtrack: the original B2 prompt gave good results in Suno.
Direction A stays as a fallback.

| Where | Prompt |
| --- | --- |
| Floors 1-5 | B2.1 to B2.5, one per floor |
| Boss floor, before the cutscene | B2.6 |
| Arenas | B2.7, B2.8 |
| Iron Lich | B2.9 |
| Menu, shop, upgrade screen | M1-M3 and S1-S3 in [music_menu_shop.md](music_menu_shop.md) |
| Death | B2.11 |

## Where music plays today

Tracks are listed in `music_tracks` (`sounds/sound_player.py`); floors pick theirs in `utilities/floors.py`.

| Moment | Current track | Candidate prompts |
| --- | --- | --- |
| Main menu | The_Winnowing_Hall | M1-M3, C1, C2, B2.10 |
| Floors 1 and 4 | The_Docks | B2.1, B2.4 |
| Floors 2 and 5 | The_Dungeons | B2.2, B2.5 |
| Floor 3 | The_Crater | B2.3 |
| Boss floor, before the cutscene | The_Cathedral | B2.6 |
| Iron Lich fight | The_Boss | B2.9 |
| Sealed arena | none of its own | B2.7, B2.8 |
| Shop, upgrade screen | none of its own | S1-S3, B2.10 |
| Death | none of its own | B2.11 |

The last three need code changes, not just new files. Replacing a track in the other rows only needs a new file.
One track per floor also needs a small change: more entries in `music_tracks` and `GENERATED_FLOOR_MUSIC`. The menu plays
the last entry (`play_music(-1)`) and the boss entry 4, so add new tracks between those two.

## How to use the prompts

- Switch on **Instrumental**. Put "Style" in the style field and "Exclude" in the exclude field.
- Don't name games or artists: Suno rejects or ignores them. Describe the sound instead.
- Starting points: Weirdness about 30-40% for ambient tracks, Style Influence about 70%.
- Suno doesn't make clean loops. Generate 2-3 minutes, cut a section in Audacity and crossfade the ends.
- Generate several versions and match their loudness, so switching tracks doesn't jump in volume.
- Before releasing the game, check that the Suno plan used allows it (commercial use depends on the plan).

## A. Close to the current sound

### Keeping the tracks different

Every A1 and A2 prompt shares one short core: `dark medieval fantasy, 90s PC game soundtrack, instrumental`. The rest differs:
lead instrument, rhythm, scale and space. "Exclude" also bans what leads the other tracks, because Suno adds organ and choir to
anything called dark fantasy. When adding a track, change at least three of the four and keep the core.

| Track | Lead | Rhythm | Scale | Space |
| --- | --- | --- | --- | --- |
| A1.1 Gatehouse | harpsichord | steady walk, 84 bpm | D minor | dry stone hall |
| A1.2 Flooded cells | low strings, metal hits | almost none, 55 bpm | chromatic | wet, dripping |
| A1.3 Fire pits | frame drums, duduk | 7/8 groove, 100 bpm | Phrygian dominant | hot, close |
| A1.4 Necrolight crypt | music box, glass | slow waltz, 66 bpm | harmonic minor | small, icy |
| A1.5 Deep march | low brass, snare | funeral march, 76 bpm | C minor | huge cavern |
| A1.6 Titan's cathedral | organ, male choir | free, no drums | Locrian | cathedral |

### A1. Floors

**A1.1 Gatehouse** (floor 1): adventurous, uneasy, the most melodic one.

```
Style: dark medieval fantasy, 90s PC game soundtrack, solo harpsichord lead with a memorable minor melody, plucked bass, light hand percussion, steady walking pace 84 bpm, D minor, adventurous but uneasy, dry stone hall, instrumental
Exclude: vocals, lyrics, pop, EDM, happy, pipe organ, choir, brass, heavy drums
```

**A1.2 Flooded cells** (floor 2): pure dread, almost no melody.

```
Style: dark medieval fantasy, 90s PC game soundtrack, horror ambient, bowed double bass and cello drones, scraped metal, distant chain hits, water drips, chromatic dissonance, nearly beatless, 55 bpm, claustrophobic dread, wet echo, instrumental
Exclude: vocals, lyrics, pop, EDM, happy, pipe organ, choir, harpsichord, drums, catchy melody
```

**A1.3 Fire pits** (floor 3): rhythmic and hot.

```
Style: dark medieval fantasy, 90s PC game soundtrack, hypnotic frame drum and darbuka groove in 7/8, duduk lead, low oud riff, Phrygian dominant scale, 100 bpm, hot and dangerous, ancient desert ritual, close dry sound, instrumental
Exclude: vocals, lyrics, pop, EDM, happy, pipe organ, choir, harpsichord, piano, orchestra
```

**A1.4 Necrolight crypt** (floor 4, where the Necrolight lies): fragile and ghostly.

```
Style: dark medieval fantasy, 90s PC game soundtrack, detuned music box and glass harmonica lead, celesta, whispering high strings, slow ghostly waltz in 3/4, 66 bpm, harmonic minor, delicate, haunted, icy crypt, instrumental
Exclude: vocals, lyrics, pop, EDM, happy, pipe organ, male choir, brass, drums, harpsichord
```

**A1.5 Deep march** (floor 5): heavy, the boss is close.

```
Style: dark medieval fantasy, 90s PC game soundtrack, funeral march, low trombones and tuba lead, muffled military snare, deep bass drum, slow marching 76 bpm, C minor, grim, heavy, inevitable doom, enormous cavern reverb, instrumental
Exclude: vocals, lyrics, pop, EDM, happy, pipe organ, choir, harpsichord, flute, music box
```

**A1.6 Titan's cathedral** (boss floor, before the cutscene): the only floor with organ and choir, so they feel special.

```
Style: dark medieval fantasy, 90s PC game soundtrack, colossal pipe organ, deep male monk choir humming, single tolling bell, no percussion, free tempo, Locrian mode, sacred and blasphemous, vast cathedral reverb, instrumental
Exclude: vocals, lyrics, pop, EDM, happy, drums, harpsichord, guitar, fast tempo
```

### A2. Arenas

**A2.1 War drums:** brutal and percussive.

```
Style: dark medieval fantasy, 90s PC game soundtrack, battle music, pounding war drums and taiko lead, short low brass stabs, anvil hits, 130 bpm, E minor, brutal, primal, relentless, instrumental
Exclude: vocals, lyrics, pop, EDM, happy, pipe organ, choir, harpsichord, violin melody, electronic drops
```

**A2.2 Frenzy:** fast and melodic, strings instead of drums in front.

```
Style: dark medieval fantasy, 90s PC game soundtrack, battle music, frantic violin and cello ostinato, racing harpsichord runs, galloping 6/8 rhythm, 150 bpm, harmonic minor, panicked, swirling, baroque fury, instrumental
Exclude: vocals, lyrics, pop, EDM, happy, pipe organ, choir, taiko, brass, electronic drops
```

### A3. Iron Lich: gothic orchestral

```
Style: epic dark fantasy boss battle, gothic orchestral horror, massive pipe organ, Latin-style choir chanting, thundering timpani and war drums, dissonant brass, frantic strings, necromantic dread, D minor, 140 bpm, cinematic climax, instrumental
Exclude: vocals in English, pop, rock vocals, happy
```

Lyrics field (only sets the structure):

```
[Intro: low organ drone, distant choir]
[Build: drums enter]
[Main Theme: full choir and brass]
[Bridge: eerie quiet, bells]
[Climax]
[Outro: fade to drone]
```

### A4. Menu, shop, upgrade screen: lute and hurdy-gurdy

```
Style: dark medieval tavern ambient, solo fingerpicked lute lead, soft hurdy-gurdy drone, candlelit melancholy, slow 80 bpm, minor key, mysterious merchant theme, warm reverb, retro 90s game soundtrack, instrumental
```

### A5. Death: short sting

```
Style: short somber dark fantasy sting, solemn organ chord, mournful female choir, single funeral bell, fading drone, tragic, instrumental, 30 seconds
```

## B. Other directions

### B1. Dungeon synth (floors)

Lo-fi 90s keyboard sound; repetitive, so easier to loop.

```
Style: dungeon synth, lo-fi 90s keyboard, dark medieval fantasy, analog synth strings and choir pads, simple haunting melody, tape hiss, cold castle atmosphere, slow and hypnotic, minor key, instrumental
```

### B2. Dark ritual folk (chosen for exploration)

Earthier and more tribal; fits pits and caves. The original prompt, which worked well:

```
Style: dark ritual folk ambient, hurdy-gurdy, bone flutes, deep frame drums, throat singing drone, nyckelharpa, ancient pagan atmosphere, primal and ominous, slow, instrumental
```

It asks for all five instruments at once, so repeated runs give similar songs. Each track below keeps the genre and mood words
and puts one of those instruments in front. They come together only in the boss fight, so the run builds up to it.

| Track | Where | Lead | Rhythm | Scale | Space |
| --- | --- | --- | --- | --- | --- |
| B2.1 Threshold | floor 1 | hurdy-gurdy | slow steady drum, 72 bpm | D Dorian | stone hall |
| B2.2 Drowned hollow | floor 2 | bone flutes | free, no pulse | chromatic | wet cave |
| B2.3 Ember rite | floor 3 | frame drums, jaw harp | 7/8 trance, 104 bpm | Phrygian | close, dry |
| B2.4 Bone whispers | floor 4, the Necrolight | nyckelharpa | slow 3/4, 60 bpm | harmonic minor | icy crypt |
| B2.5 Buried giant | floor 5 | throat singing | heartbeat, 50 bpm | one-note drone | vast cavern |
| B2.6 Before the throne | boss floor, before the cutscene | ritual horns, gong | single hits, long silences | tritone | open abyss |
| B2.7 Blood circle | arena | war drums | 4/4 stomp, 126 bpm | E minor | stone pit |
| B2.8 Wild hunt | arena | bowed lyre | galloping 6/8, 150 bpm | D Phrygian | open, windy |
| B2.9 Iron Lich | boss | full ensemble | builds 90 to 140 bpm | D minor | huge hall |
| B2.10 Campfire | menu, shop, upgrade screen | plucked lyre | gentle, 76 bpm | A minor | close, warm |
| B2.11 Last breath | death | flute, one drum | one hit, then nothing | minor | fading |

Tips for this set:

- Throat singing counts as a voice. The excludes ban `lyrics` and `pop vocals` but not `vocals`, so it isn't lost. If it
  comes out missing in B2.5, B2.7 or B2.9, switch Instrumental off and put only `[Instrumental]` and `[Throat singing drone]` in the lyrics field.
- If a track drifts from the original's sound, use the good original as the audio or style reference, if your Suno plan has that.
- Generate B2.1, B2.3 and B2.5 first: they are the furthest apart, so they show quickly whether the set works.

**B2.1 Threshold** (floor 1): closest to the original; the hero steps into the old place.

```
Style: dark ritual folk ambient, ancient pagan atmosphere, droning hurdy-gurdy lead with a simple haunting melody, soft deep frame drum on a slow steady pulse, faint nyckelharpa answers, D Dorian, 72 bpm, mysterious, foreboding, torchlit stone hall, instrumental
Exclude: lyrics, pop vocals, EDM, synth, happy, epic orchestra, pipe organ, choir, throat singing, fast tempo
```

**B2.2 Drowned hollow** (floor 2): empty and lonely, almost no beat.

```
Style: dark ritual folk ambient, ancient pagan atmosphere, breathy bone flute lead with bent notes, two flutes calling and answering across a cave, low bowed drone, water drips, rattling bones, no pulse, free tempo, dissonant, lonely, uneasy, long wet cave echo, instrumental
Exclude: lyrics, pop vocals, EDM, synth, happy, epic orchestra, pipe organ, drum beat, hurdy-gurdy, throat singing
```

**B2.3 Ember rite** (floor 3): a fire ceremony heard from the next room.

```
Style: dark ritual folk ambient, ancient pagan atmosphere, hypnotic layered frame drums in 7/8, twanging jaw harp riff, shakers and bone rattles, short raw fiddle phrases, Phrygian, 104 bpm, trance-like, feverish, fire ceremony, close dry sound, instrumental
Exclude: lyrics, pop vocals, EDM, synth, happy, epic orchestra, pipe organ, flute, slow tempo, long reverb
```

**B2.4 Bone whispers** (floor 4, the Necrolight): cold, grieving, fragile.

```
Style: dark ritual folk ambient, ancient pagan atmosphere, solo nyckelharpa lament with ringing sympathetic strings, plucked bone lyre, icy bowed harmonics, whispering wind, slow 3/4, 60 bpm, harmonic minor, grieving, necromantic, fragile, frozen crypt, instrumental
Exclude: lyrics, pop vocals, EDM, synth, happy, epic orchestra, pipe organ, drums, throat singing, flute, hurdy-gurdy
```

**B2.5 Buried giant** (floor 5): something huge is breathing below.

```
Style: dark ritual folk ambient, ancient pagan atmosphere, deep throat singing drone lead, giant slow heartbeat drum, low rumbling earth, distant ritual horn, one-note drone, 50 bpm, crushing, vast, something enormous breathing below, endless cavern reverb, instrumental
Exclude: lyrics, pop vocals, EDM, synth, happy, epic orchestra, pipe organ, flute, fiddle melody, hurdy-gurdy, fast tempo
```

**B2.6 Before the throne** (boss floor, before the cutscene): held breath.

```
Style: dark ritual folk ambient, ancient pagan atmosphere, long mournful ritual horns, single gong strikes, long silences, faint metal scraping, tritone dissonance, no rhythm, dread, sacred and forbidden, open abyss reverb, instrumental
Exclude: lyrics, pop vocals, EDM, synth, happy, epic orchestra, pipe organ, drum beat, melody, flute, strings, throat singing
```

**B2.7 Blood circle** (arena): brutal, all percussion.

```
Style: dark ritual folk ambient, ancient pagan atmosphere, battle ritual, pounding tribal war drums lead, stomping feet, clashing bones and iron, guttural throat singing accents, short horn blasts, 4/4, 126 bpm, E minor, savage, relentless, stone fighting pit, instrumental
Exclude: lyrics, pop vocals, EDM, synth, happy, epic orchestra, pipe organ, flute, soft, calm, ambient intro
```

**B2.8 Wild hunt** (arena): fast, chased, string-driven.

```
Style: dark ritual folk ambient, ancient pagan atmosphere, battle ritual, frantic raw bowed lyre and nyckelharpa ostinato, hurdy-gurdy buzzing rhythm, galloping frame drums in 6/8, 150 bpm, D Phrygian, chased, frenzied, storm wind, instrumental
Exclude: lyrics, pop vocals, EDM, synth, happy, epic orchestra, pipe organ, throat singing, horns, calm, ambient intro
```

**B2.9 Iron Lich** (boss): every earlier sound at once.

```
Style: dark ritual folk ambient, ancient pagan atmosphere, epic boss battle ritual, thundering war drums, growling throat singing, screaming hurdy-gurdy and bowed lyre riff, blaring ritual horns, iron chains, starts at 90 bpm and builds to 140 bpm, D minor, necromantic fury, colossal hall, instrumental
Exclude: lyrics, pop vocals, EDM, synth, happy, epic orchestra, pipe organ, calm, soft, flute
```

**B2.10 Campfire** (menu, shop, upgrade screen): the one safe place.

```
Style: dark ritual folk ambient, ancient pagan atmosphere, gentle plucked lyre lead, warm soft hurdy-gurdy drone, crackling fire, quiet wooden flute, A minor, 76 bpm, melancholic, safe but watchful, intimate close sound, instrumental
Exclude: lyrics, pop vocals, EDM, synth, happy, epic orchestra, pipe organ, drums, throat singing, horns, dissonance
```

**B2.11 Last breath** (death): short sting.

```
Style: dark ritual folk ambient, ancient pagan atmosphere, short somber sting, one deep drum hit, single mournful bone flute phrase, fading low drone, minor key, tragic, final, 20 seconds, instrumental
Exclude: lyrics, pop vocals, EDM, synth, happy, epic orchestra, pipe organ, drum beat, horns, long intro
```

Lyrics field for B2.9 (only sets the structure):

```
[Intro: lone ritual horn, slow heartbeat drum]
[Build: throat singing, chains, drums enter]
[Main Theme: full ensemble, hurdy-gurdy riff]
[Break: near silence, single bone flute]
[Climax: fastest, all drums]
[Outro: drums stop, low drone]
```

### B3. Gothic doom metal (arenas, Iron Lich)

A clear jump in energy from the ambient floors. Variations: [music_B3.md](music_B3.md).

```
Style: instrumental gothic doom metal, heavy downtuned riffs, church organ, epic choir, slow crushing tempo building to fast double bass, dark fantasy boss battle, no vocals
```

### B4. Retro FM synth (any)

Sounds like an early 90s sound card rather than a remake. Best used for the whole soundtrack or not at all.

```
Style: 90s FM synthesis game music, OPL3 AdLib soundcard, dark fantasy dungeon theme, chiptune-adjacent, gritty FM bass, eerie arpeggios, minor key, retro DOS game soundtrack, instrumental
```

## C. Closer to The Winnowing Hall

Based on measurements of `The_Winnowing_Hall.mp3` (the menu track), not on listening. The numbers are measured; the
instruments in the prompts are a guess from the spectrogram, so correct them by ear.

| Measured | Value | In the prompt |
| --- | --- | --- |
| Pulse | very steady, 66 bpm (or 132 counted double), pattern repeats every 3.6 s (4 slow beats) | 66 bpm, hypnotic repeating one-bar pattern |
| Weight | mostly 70-85% of the energy below 200 Hz in the full sections | deep bass and low drums dominate |
| Harmony | bass moves between G, F and C; ambiguous mode, many chromatic notes | G minor, modal, slow low bass changes |
| Texture | mostly sustained tones, drums underneath | long pads and drones over a soft pulse |
| Form | hits and swell, groove from about 0:15, short breakdown 0:44-0:57, long one 1:27-2:32 (low end thins out from 1:41), groove back about 2:43, fades from 3:41 | see the lyrics field |

**C1. Slow procession:** the closest match in tempo, weight and form.

```
Style: dark medieval fantasy, 90s PC game soundtrack, brooding slow procession, deep pulsing bass ostinato, low soft drums, repeating one-bar pattern, long wavering string and synth pads, sparse eerie bell-like melody, G minor, modal, chromatic tension, 66 bpm, hypnotic, heavy low end, dark muted highs, large stone hall, instrumental
Exclude: vocals, lyrics, pop, EDM drop, happy, bright, fast tempo, guitar solo, trailer brass
```

**C2. Ritual procession:** the same skeleton played by the B2 instruments. Best fit if the rest of the soundtrack is B2.

```
Style: dark ritual folk ambient, ancient pagan atmosphere, slow hypnotic procession, deep frame drum and low bowed bass ostinato, repeating one-bar pattern, long hurdy-gurdy and nyckelharpa drones, sparse bone flute melody, G minor, modal, chromatic tension, 66 bpm, heavy low end, dark muted highs, large stone hall, instrumental
Exclude: lyrics, pop vocals, EDM, happy, bright, fast tempo, epic orchestra, pipe organ
```

**C3. Empty hall:** only the quiet middle part, stretched to a whole track. Works for a calm floor.

```
Style: dark medieval fantasy, 90s PC game soundtrack, sparse dark ambient, small repeating plucked ostinato in the middle register, slowly wavering string pads, single low drum hits far apart, almost no bass, G minor, modal, 66 bpm, suspended, watchful, abandoned stone hall, instrumental
Exclude: vocals, lyrics, pop, EDM, happy, full drum kit, heavy bass, brass, fast tempo
```

Lyrics field for C1 and C2 (only sets the structure):

```
[Intro: single heavy hits, rising swell]
[Main Groove: bass ostinato and low drums enter]
[Breakdown: bass drops out, drones only]
[Main Groove]
[Long Breakdown: small ostinato, sparse drum hits, no bass]
[Swell]
[Main Groove: full return]
[Outro: drums stop, fading drone]
```

Don't upload the current track to Suno as audio input: its tags name it a remaster of the Hexen track, so the result would be
a derivative of someone else's music. The prompts borrow mood, tempo and form only, so the melody will be new.

## Open decisions


- One track per floor (B2.1 to B2.5), or keep the cycle of three? For three, use B2.1, B2.2 and B2.3.
- Do arenas, the shop and death get their own music? If so, that is a separate change.
