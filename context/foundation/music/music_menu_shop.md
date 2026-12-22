---
project: Pits of the Mystic Titan (OpenGL port)
status: draft
created: 2026-12-22
updated: 2026-12-22
---

# Music for the menu and the shop (Suno prompts)

Both are **dark** fantasy, like the rest of the soundtrack. Every prompt is in a minor key or mode and excludes `happy`,
`cheerful` and `major key`, because Suno reads "ballad" and "tavern" as bright.

- **Menu:** the gothic doom of [music_B3.md](music_B3.md) with less weight. Clean guitars, piano and strings carry it; the heavy
  guitars come in only once. It is grim and ominous, just quieter than the arenas.
- **Shop:** the contrast is the acoustic sound, not the mood. It is a tavern at the bottom of the pit: smoky, heavy, worn out,
  survivors who barely talk, a merchant you shouldn't trust. Slow and tense, never cheerful or festive.

Today the menu plays `The_Winnowing_Hall.mp3` (the last entry of `music_tracks` in `sounds/sound_player.py`), so a new menu
track only needs a new file. The shop has no music of its own yet; giving it a track is a small code change.

Other directions are in [music-proposals.md](music-proposals.md).

## How to use

- "Style" and "Exclude" go in their own fields. "Structure" goes in the lyrics field; it is optional.
- If switching Instrumental on hides the lyrics field, leave it off and put `[Instrumental]` above the structure.
- If a result still comes out too bright, add `grim` and `sinister` near the start of the style text and `uplifting` to "Exclude".
- Menu and shop are heard for a long time while choosing, so keep them steady: no big drops or long silences that sound like the
  track has ended. Cut a 1-2 minute loop out of the result.
- The menu should be quieter than the arena tracks, and the shop quieter than the floors. Match the loudness by ear.

## Menu: quieter gothic doom

| # | Name | Lead | Tempo | Key | Feel |
| --- | --- | --- | --- | --- | --- |
| M1 | Gates of the pit | clean guitar arpeggios, cello | 70 bpm, 4/4 | D minor | grim, majestic, foreboding; the closest to B3 |
| M2 | Requiem for the fallen | piano, then guitars | 64 bpm, 3/4 | E minor | mournful, funereal, a lament for dead heroes |
| M3 | Waiting titan | organ and low choir | 60 bpm, 4/4 | C minor | vast, ominous, something sleeps below |

### M1. Gates of the pit

```
Style: instrumental dark gothic doom metal, grim dark fantasy title theme, clean reverb-drenched guitar arpeggios in a minor key, dark cello melody, low organ drone, slow heavy drums, heavy downtuned guitars only in the chorus, D minor, 70 bpm, foreboding, majestic, cold, descent into the abyss, no vocals
Exclude: vocals, lyrics, growls, screaming, blast beats, double bass drums, pop, EDM, happy, cheerful, uplifting, major key
```

Structure:

```
[Intro: clean guitar arpeggios, low drone]
[Theme: cello melody, slow drums]
[Chorus: heavy guitars and organ, crushing and slow]
[Theme: clean again, cello and guitar]
[Outro: arpeggios fade into the drone]
```

### M2. Requiem for the fallen

```
Style: instrumental dark gothic doom metal lament, grim dark fantasy title theme, mournful solo piano in a minor key, dissonant cello and viola, funeral bell, heavy guitars swelling slowly under the second half, slow 3/4 dirge, E minor, 64 bpm, funereal, bleak, grieving for the fallen, no vocals
Exclude: vocals, lyrics, growls, screaming, blast beats, double bass drums, pop, EDM, happy, cheerful, uplifting, major key, romantic
```

Structure:

```
[Intro: piano alone, funeral bell]
[Theme: piano and low strings]
[Swell: heavy guitars rise slowly]
[Theme: full, dirge drums]
[Outro: piano alone, bell]
```

### M3. Waiting titan

```
Style: instrumental dark doom ambient, grim dark fantasy title theme, slow cathedral organ chords, low wordless male choir, distant downtuned guitar drones, sparse heavy drum hits, tolling bell, C minor, 60 bpm, vast, ominous, menacing, an ancient titan sleeping below, no vocals
Exclude: lyrics, growls, screaming, blast beats, fast tempo, guitar solo, pop, EDM, happy, cheerful, uplifting, major key
```

Structure:

```
[Intro: organ chord, bell]
[Theme: low choir, guitar drone]
[Swell: heavy drum hits]
[Theme: organ melody]
[Outro: bell, organ fades]
```

## Shop: tavern in the pit

The word "tavern" is kept out of the style text on purpose. Suno reads `tavern`, `jig`, `drinking`, `dance`, `6/8`, a bright
fiddle and a bodhran as a jolly Celtic pub, whatever mood words come after them. Instead the prompts describe a hidden refuge:
low acoustic instruments, slow tempo, drones and dissonance. The tavern feeling comes from the sounds of the room (fire, a
few low voices far off, a creaking door), not from the music. Every exclude bans the pub styles outright.

| # | Name | Lead | Tempo | Key | Feel |
| --- | --- | --- | --- | --- | --- |
| S1 | The last refuge | low-tuned lute, bowed bass | 72 bpm, 4/4 | D Phrygian | heavy, smoky, tense rest; the reference |
| S2 | Merchant of the deep | hurdy-gurdy, crooked flute | 66 bpm, 4/4 | A Phrygian | sinister, sly, wares taken from the dead |
| S3 | Embers and bones | solo lute, low flute | 60 bpm, 3/4 | G harmonic minor | weary, mournful, almost silent |

S1 is still livelier than the floors, but only through its steady pulse. S2 is the darkest. S3 is the quietest.

### S1. The last refuge

```
Style: dark medieval folk, grim dark fantasy, instrumental, low-tuned lute playing a slow brooding minor melody, bowed double bass drone, dark nyckelharpa answers, slow heavy frame drum pulse, dying hearth fire, a few low voices muttering far away, creaking wood, D Phrygian, 72 bpm, smoky, heavy, tense, exhausted survivors in a hidden refuge deep in the dungeon, acoustic, close and dry
Exclude: vocals, lyrics, singing, tavern, pub, jig, reel, dance, celtic, irish, sea shanty, festive, bright fiddle, tin whistle, bodhran, accordion, electric guitar, synth, drum kit, pop, EDM, modern, happy, cheerful, uplifting, upbeat, major key
```

Structure:

```
[Intro: fire, distant muttering, lute alone]
[Theme: slow lute melody, bass drone]
[Answer: nyckelharpa, frame drum pulse]
[Theme: lute and nyckelharpa together]
[Outro: lute, unresolved last chord, fire]
```

### S2. Merchant of the deep

```
Style: dark medieval folk, grim dark fantasy, instrumental, sinister slow hurdy-gurdy melody, crooked out-of-tune wooden flute, low plucked lute, dissonant cello drone, faint coins and rattling chains, whispering, A Phrygian, chromatic slides, 66 bpm, creepy, untrustworthy, a shady merchant selling wares taken from the dead, acoustic, close and dry
Exclude: vocals, lyrics, singing, tavern, pub, jig, reel, dance, celtic, irish, sea shanty, festive, playful, comedic, bright fiddle, tin whistle, accordion, electric guitar, synth, drum kit, pop, EDM, modern, happy, cheerful, uplifting, upbeat, major key
```

Structure:

```
[Intro: cello drone, coins]
[Theme: hurdy-gurdy]
[Answer: crooked flute]
[Theme: both together, chains]
[Outro: one wrong last note]
```

### S3. Embers and bones

```
Style: dark medieval folk, grim dark fantasy, instrumental, weary solo lute playing a slow mournful minor melody, low breathy wooden flute, soft bowed drone, embers of a dying fire, slow 3/4 lament, G harmonic minor, 60 bpm, melancholic, exhausted, grieving, a brief silent rest among strangers before going back down, acoustic, intimate
Exclude: vocals, lyrics, singing, tavern, pub, jig, reel, dance, celtic, irish, festive, bright fiddle, tin whistle, accordion, electric guitar, synth, drums, pop, EDM, modern, happy, cheerful, uplifting, upbeat, major key, cosy
```

Structure:

```
[Intro: embers, lute]
[Theme: lute lament]
[Theme: low flute joins]
[Bridge: darker, drone and flute alone]
[Theme: lute and flute]
[Outro: embers]
```
