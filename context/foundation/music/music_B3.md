---
project: Pits of the Mystic Titan (OpenGL port)
status: draft
created: 2026-12-21
updated: 2026-12-21
---

# Music B3: gothic doom metal (Suno prompts)

The original B3 prompt and 10 variations on it, built the same way as [music_A.md](music_A.md). Every variation keeps the genre and
the heavy downtuned guitars. What changes is the subgenre, the lead, the tempo and metre, the key, and how the piece is built.
Other directions are in [music-proposals.md](music-proposals.md).

## Original

```
Style: instrumental gothic doom metal, heavy downtuned riffs, church organ, epic choir, slow crushing tempo building to fast double bass, dark fantasy boss battle, no vocals
Exclude: vocals, lyrics, growls, screaming, pop, EDM, happy
```

The original had no exclude text; the one above is suggested. Metal prompts drift towards sung or growled vocals more than any
other genre here, so keep `growls` and `screaming` in every exclude.

## Overview

| # | Name | Lead | Tempo, metre | Key | Composition | Fits |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Funeral procession | guitar wall and organ | 45 bpm, 4/4 | C minor | very long chords, one riff per minute | the deepest, slowest floor |
| 2 | Cathedral riff | riff doubled by organ | 72 bpm, 4/4 | E minor | classic verse-chorus shape built on one big riff | arenas, the reference track |
| 3 | Weeping violin | violin | 66 bpm, 3/4 | D minor | violin carries the melody over slow riffs | crypt floors, elite packs |
| 4 | Tremolo storm | tremolo guitars | slow 60, then blasts at 180 | B minor | crawling doom that bursts into fury and back | arena waves, rising danger |
| 5 | Dirge and fall | piano, then guitars | 68 bpm, 4/4 | F minor | quiet piano theme, then the same theme crushingly heavy | boss floor, before the cutscene |
| 6 | Chained giant | bass and drums groove | 82 bpm, swung | A minor | groovy riff with stop-start hits | Ettin packs, floor 3 |
| 7 | Bells and blasts | bells and choir stabs | 170 bpm, 4/4 | C# minor | short, fast, stabbing, no rest | the last arena waves |
| 8 | Gallop of the damned | galloping riff | 138 bpm, 6/8 | E Phrygian | running riff with twin guitar harmonies | arenas, chases |
| 9 | Ritual doom | frame drums and guitars | 70 bpm, 4/4 | D minor | tribal drums under doom riffs | floor 5, the B2 folk tracks next to it |
| 10 | Ascension of the lich | everything | builds 60 to 150 bpm | D minor | three phases, like the boss fight | Iron Lich |

## How to use

- "Style" and "Exclude" go in their own fields. "Structure" goes in the lyrics field; it is optional.
- If switching Instrumental on hides the lyrics field, leave it off and put `[Instrumental]` above the structure.
- If a choir or throat singing goes missing (2, 5, 7, 9, 10), remove `vocals` from "Exclude"; keep `lyrics`, `growls` and `screaming`.
- If a track still gets a singer, add `[Instrumental]` and `[No vocals]` before every section of the structure.
- Suno follows tempo, key and structure only loosely. Judge by ear, and make 3-4 versions before changing a prompt.
- Try 1, 4 and 6 first: they are the furthest apart.
- These are much louder than the ambient tracks. Match the loudness before putting one next to a floor track.

## Variations

### 1. Funeral procession

Very long chords, one riff per minute. Fits: the deepest, slowest floor.

```
Style: instrumental gothic doom metal, dark fantasy, funeral doom, glacial crushing guitar chords ringing out, cathedral organ doubling the riff, sparse heavy drums, mournful lead guitar melody far in the mix, C minor, 45 bpm, grief, overwhelming weight, heavy downtuned guitars, no vocals
Exclude: vocals, lyrics, growls, screaming, pop, EDM, happy, fast tempo, double bass drums, guitar solo shred
```

Structure:

```
[Intro: organ alone]
[Riff: one chord at a time]
[Lead: slow mournful melody]
[Break: feedback and organ]
[Riff: heavier, choir pad]
[Outro: last chord rings out]
```

### 2. Cathedral riff

Classic verse-chorus shape built on one big riff. Fits: arenas, the reference track.

```
Style: instrumental gothic doom metal, dark fantasy, epic doom metal, one massive memorable main riff doubled by church organ, solid mid-tempo drums, wordless choir on the chorus sections, short melodic guitar solo, E minor, 72 bpm, proud, ominous, monumental, heavy downtuned guitars, no vocals
Exclude: vocals, lyrics, growls, screaming, pop, EDM, happy, blast beats, piano
```

Structure:

```
[Intro: riff on organ alone]
[Main Riff: band enters]
[Chorus: choir on top]
[Main Riff]
[Solo: melodic guitar]
[Chorus]
[Outro: riff slows down]
```

### 3. Weeping violin

Violin carries the melody over slow riffs. Fits: crypt floors, elite packs.

```
Style: instrumental gothic doom metal, dark fantasy, gothic doom with violin, weeping solo violin lead melody over slow heavy riffs, clean arpeggiated guitar passages, soft organ pad, 3/4 time, D minor, 66 bpm, romantic, tragic, haunted, heavy downtuned guitars, no vocals
Exclude: vocals, lyrics, growls, screaming, pop, EDM, happy, blast beats, brass, choir
```

Structure:

```
[Intro: clean guitar and violin]
[Riff: heavy, violin on top]
[Break: violin alone]
[Riff: heavier]
[Outro: violin fades]
```

### 4. Tremolo storm

Crawling doom that bursts into fury and back. Fits: arena waves, rising danger.

```
Style: instrumental gothic doom metal, dark fantasy, death doom, crawling sludgy riff that bursts into fast tremolo picking and blast beats, then back to crushing slowness, dissonant organ chords, B minor, 60 bpm and 180 bpm sections, violent contrast, chaotic, heavy downtuned guitars, no vocals
Exclude: vocals, lyrics, growls, screaming, pop, EDM, happy, piano, violin, choir
```

Structure:

```
[Intro: slow crushing riff]
[Burst: tremolo and blast beats]
[Riff: slow again]
[Burst: longer]
[Outro: slow riff, feedback]
```

### 5. Dirge and fall

Quiet piano theme, then the same theme crushingly heavy. Fits: boss floor, before the cutscene.

```
Style: instrumental gothic doom metal, dark fantasy, quiet-loud gothic doom, sorrowful solo piano theme, then the same theme played by crushing guitars and pounding drums, faint choir, distant bells, F minor, 68 bpm, melancholic turning to devastating, heavy downtuned guitars, no vocals
Exclude: vocals, lyrics, growls, screaming, pop, EDM, happy, blast beats, violin
```

Structure:

```
[Intro: piano theme alone]
[Piano and soft bells]
[Drop: whole band plays the theme]
[Break: piano alone]
[Drop: heavier, choir]
[Outro: piano last note]
```

### 6. Chained giant

Groovy riff with stop-start hits. Fits: Ettin packs, floor 3.

```
Style: instrumental gothic doom metal, dark fantasy, groovy sludge doom, swinging lumbering riff, thick distorted bass in front, tom-heavy tribal drums, heavy stop-start hits, chains and anvil hits, low organ swells, A minor, 82 bpm swung, brutish, earthy, colossal, heavy downtuned guitars, no vocals
Exclude: vocals, lyrics, growls, screaming, pop, EDM, happy, choir, violin, piano, blast beats
```

Structure:

```
[Intro: bass riff alone]
[Groove: full band]
[Stops: start and stop hits]
[Groove]
[Break: drums and chains]
[Outro: one final hit]
```

### 7. Bells and blasts

Short, fast, stabbing, no rest. Fits: the last arena waves.

```
Style: instrumental gothic doom metal, dark fantasy, fast symphonic doom-death metal, blast beats and double bass drums, tolling church bells on every downbeat, short wordless choir stabs, dissonant organ, C# minor, 170 bpm, frantic, apocalyptic, heavy downtuned guitars, no vocals
Exclude: vocals, lyrics, growls, screaming, pop, EDM, happy, slow intro, piano, violin
```

Structure:

```
[Intro: bells, then drums at once]
[Blast: full speed]
[Choir stabs]
[Half-time break]
[Blast: full speed]
[Outro: bells ring out]
```

### 8. Gallop of the damned

Running riff with twin guitar harmonies. Fits: arenas, chases.

```
Style: instrumental gothic doom metal, dark fantasy, dark heavy doom metal, galloping riff in 6/8, twin harmonized lead guitars, driving bass, pounding drums, organ stabs, E Phrygian, 138 bpm, heroic dread, relentless charge, heavy downtuned guitars, no vocals
Exclude: vocals, lyrics, growls, screaming, pop, EDM, happy, choir, blast beats, piano
```

Structure:

```
[Intro: gallop on toms]
[Riff: gallop]
[Twin Leads: harmonies]
[Riff]
[Break: bass alone]
[Twin Leads: higher]
[Outro: last gallop]
```

### 9. Ritual doom

Tribal drums under doom riffs. Fits: floor 5, the B2 folk tracks next to it.

```
Style: instrumental gothic doom metal, dark fantasy, ritual doom metal, tribal frame drums and floor toms under slow heavy riffs, hurdy-gurdy drone, throat singing drone, low horn calls, D minor, 70 bpm, pagan, primal, ominous, heavy downtuned guitars, no vocals
Exclude: vocals, lyrics, growls, screaming, pop, EDM, happy, choir, piano, blast beats
```

Structure:

```
[Intro: frame drums alone]
[Riff: guitars join the drums]
[Drone: hurdy-gurdy and throat singing]
[Riff: heavier]
[Outro: drums alone]
```

### 10. Ascension of the lich

Three phases, like the boss fight. Fits: Iron Lich.

```
Style: instrumental gothic doom metal, dark fantasy, epic symphonic gothic doom boss battle, three phases: slow crushing riff with organ, then mid-tempo march with wordless choir, then fast double bass climax with bells and choir, dissonant lead guitar, D minor, 60 bpm building to 150 bpm, necromantic, overwhelming, heavy downtuned guitars, no vocals
Exclude: vocals, lyrics, growls, screaming, pop, EDM, happy, calm, piano, violin solo
```

Structure:

```
[Intro: organ and bell]
[Phase 1: slow crushing riff]
[Phase 2: march, choir]
[Phase 3: double bass, full choir and bells]
[Outro: organ chord cut short]
```

## Making more

Keep the start (`instrumental gothic doom metal, dark fantasy`) and the end (`heavy downtuned guitars, no vocals`), then change the
middle: a subgenre word (funeral, epic, death, sludge, symphonic), one lead, at most two supporting instruments, a metre, a key
and one composition idea. Exclude the instruments that lead the neighbouring tracks.
