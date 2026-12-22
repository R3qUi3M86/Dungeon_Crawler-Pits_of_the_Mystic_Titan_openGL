---
project: Pits of the Mystic Titan (OpenGL port)
status: draft
created: 2026-12-21
updated: 2026-12-21
---

# Music A: organ dungeon ambient (Suno prompts)

The original prompt and 10 variations on it. Every variation keeps the genre, the sound (retro MIDI plus orchestra, cavernous
reverb) and the instrument family of the original: organ, male choir, harpsichord, bells, ritual drums. What changes is which
one leads, the tempo and metre, the key, and how the piece is built. Other directions are in [music-proposals.md](music-proposals.md).

## Original

```
Style: dark fantasy dungeon ambient, 90s PC game soundtrack, ominous cathedral organ drones, low male choir pads, harpsichord motifs, distant tolling bells, sparse ritual frame drums, minor key, slow tempo 70 bpm, eerie and mysterious, cavernous reverb, retro MIDI soundfont texture with modern orchestral depth, instrumental, loopable
Exclude: vocals, lyrics, pop, EDM, upbeat, guitar solo, happy
```

## Overview

| # | Name | Lead | Tempo, metre | Key | Composition | Fits |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Organ passacaglia | organ | 70 bpm, 3/4 | D minor | one bass line repeats, layers pile up | a floor that grows tenser the longer you stay |
| 2 | Harpsichord labyrinth | harpsichord | 84 bpm, 4/4 | A harmonic minor | two lines chasing each other | maze-like early floor |
| 3 | Monks below | male choir | 60 bpm, free | E Phrygian | call and response | crypts, before an arena |
| 4 | Bell tower | tolling bells | 66 bpm, 4/4 | C minor | bell pattern as the clock, everything else moves around it | a floor with a sense of time running out |
| 5 | Ritual procession | frame drums | 76 bpm, 4/4 | G minor | steady groove, rises and falls | main dungeon floor, steady walking |
| 6 | Forgotten chapel | small organ | 58 bpm, 4/4 | F minor | one sad melody, stated three times | quiet floor, shop |
| 7 | Poisoned waltz | harpsichord and organ | 96 bpm, 3/4 | B minor | A-B-A dance with a wrong-sounding middle | uncanny floor, elite packs |
| 8 | The deep | sub drone | 50 bpm, no beat | atonal, on C | no melody, slow events in the dark | the most frightening floor |
| 9 | Siege of the crypt | organ and drums | 126 bpm, 4/4 | D minor | fast ostinato, short breaks, no slow intro | arenas |
| 10 | Throne of the titan | everything | builds 70 to 110 bpm | C minor | long build to one huge peak | boss floor, Iron Lich |

## How to use

- "Style" and "Exclude" go in their own fields. "Structure" goes in the lyrics field; it is optional.
- If switching Instrumental on hides the lyrics field, leave it off and put `[Instrumental]` above the structure.
- If the choir goes missing (3, 8, 9, 10), remove `vocals` from "Exclude" and keep `lyrics`.
- Suno follows tempo, key and structure only loosely. Judge by ear, and make 3-4 versions before changing a prompt.
- Try 2, 5 and 8 first: they are the furthest apart.

## Variations

### 1. Organ passacaglia

One bass line repeats, layers pile up. Fits: a floor that grows tenser the longer you stay.

```
Style: dark fantasy dungeon ambient, 90s PC game soundtrack, pipe organ passacaglia, short descending bass line repeating throughout, new organ voice added on each repeat, low male choir pads joining late, single tolling bell, D minor, solemn 3/4, 70 bpm, ominous and inevitable, cavernous reverb, retro MIDI soundfont texture with modern orchestral depth, instrumental, loopable
Exclude: vocals, lyrics, pop, EDM, upbeat, guitar solo, happy, drum kit, brass
```

Structure:

```
[Intro: bass line alone]
[Variation 1: soft organ]
[Variation 2: second organ voice]
[Variation 3: choir joins]
[Peak: full organ]
[Outro: bass line alone]
```

### 2. Harpsichord labyrinth

Two lines chasing each other. Fits: maze-like early floor.

```
Style: dark fantasy dungeon ambient, 90s PC game soundtrack, intricate harpsichord counterpoint, two interlocking melodic lines chasing each other, faint organ drone beneath, light ritual frame drum, A harmonic minor, 84 bpm, curious, winding, labyrinthine, cavernous reverb, retro MIDI soundfont texture with modern orchestral depth, instrumental, loopable
Exclude: vocals, lyrics, pop, EDM, upbeat, guitar solo, happy, choir, brass, heavy drums
```

Structure:

```
[Intro: one harpsichord line]
[Theme: second line answers]
[Development: lines interlock]
[Break: organ drone only]
[Theme returns, lower]
[Outro: one line, unfinished]
```

### 3. Monks below

Call and response. Fits: crypts, before an arena.

```
Style: dark fantasy dungeon ambient, 90s PC game soundtrack, wordless low male monk choir, call and response between a near and a distant choir, deep organ pedal note, occasional low bell, no drums, E Phrygian, slow free tempo 60 bpm, sacred and threatening, cavernous reverb, retro MIDI soundfont texture with modern orchestral depth, instrumental, loopable
Exclude: vocals, lyrics, pop, EDM, upbeat, guitar solo, happy, harpsichord, drums, female voice
```

Structure:

```
[Intro: organ pedal note]
[Call: near choir]
[Response: distant choir]
[Both choirs overlap]
[Silence, one bell]
[Outro: distant choir]
```

### 4. Bell tower

Bell pattern as the clock, everything else moves around it. Fits: a floor with a sense of time running out.

```
Style: dark fantasy dungeon ambient, 90s PC game soundtrack, large tolling bells playing a slow four-note pattern, small detuned bells answering, cold organ chords shifting underneath, muted timpani rolls, C minor, 66 bpm, foreboding, countdown to doom, cavernous reverb, retro MIDI soundfont texture with modern orchestral depth, instrumental, loopable
Exclude: vocals, lyrics, pop, EDM, upbeat, guitar solo, happy, harpsichord, choir, drum groove
```

Structure:

```
[Intro: single bell]
[Pattern: four-note bells]
[Organ chords enter]
[Small bells answer]
[Timpani swell]
[Outro: single bell]
```

### 5. Ritual procession

Steady groove, rises and falls. Fits: main dungeon floor, steady walking.

```
Style: dark fantasy dungeon ambient, 90s PC game soundtrack, ritual frame drums and low tom groove in front, steady processional rhythm, short harpsichord motif repeating over it, low male choir swells, organ drone, G minor, 76 bpm, hypnotic, marching deeper, cavernous reverb, retro MIDI soundfont texture with modern orchestral depth, instrumental, loopable
Exclude: vocals, lyrics, pop, EDM, upbeat, guitar solo, happy, brass, drum kit, strings melody
```

Structure:

```
[Intro: drums alone]
[Groove: organ drone enters]
[Motif: harpsichord]
[Swell: choir]
[Breakdown: drums alone]
[Groove returns, full]
```

### 6. Forgotten chapel

One sad melody, stated three times. Fits: quiet floor, shop.

```
Style: dark fantasy dungeon ambient, 90s PC game soundtrack, small wheezing chamber organ playing a simple mournful hymn, sparse harpsichord notes, soft female choir pad far away, no drums, F minor, 58 bpm, melancholic, abandoned, candlelit, cavernous reverb, retro MIDI soundfont texture with modern orchestral depth, instrumental, loopable
Exclude: vocals, lyrics, pop, EDM, upbeat, guitar solo, happy, drums, brass, massive organ, male choir
```

Structure:

```
[Intro: organ breath]
[Hymn: organ alone]
[Hymn: harpsichord echoes]
[Hymn: distant choir]
[Outro: last chord fades]
```

### 7. Poisoned waltz

A-B-A dance with a wrong-sounding middle. Fits: uncanny floor, elite packs.

```
Style: dark fantasy dungeon ambient, 90s PC game soundtrack, sinister slow waltz, detuned harpsichord melody, breathy organ chords on the off-beats, chromatic slips, ghostly ballroom, faint bells, B minor, 3/4, 96 bpm, elegant, uncanny, decayed, cavernous reverb, retro MIDI soundfont texture with modern orchestral depth, instrumental, loopable
Exclude: vocals, lyrics, pop, EDM, upbeat, guitar solo, happy, choir, frame drums, brass
```

Structure:

```
[Intro: off-beat organ]
[A: harpsichord waltz]
[B: chromatic, dissonant]
[A: waltz returns, slower]
[Outro: music box-like last notes]
```

### 8. The deep

No melody, slow events in the dark. Fits: the most frightening floor.

```
Style: dark fantasy dungeon ambient, 90s PC game soundtrack, horror dark ambient, sub-bass organ pedal drone, dissonant choir clusters slowly swelling, reversed bells, distant stone impacts, no melody, no beat, 50 bpm, suffocating, abyssal, cavernous reverb, retro MIDI soundfont texture with modern orchestral depth, instrumental, loopable
Exclude: vocals, lyrics, pop, EDM, upbeat, guitar solo, happy, harpsichord, melody, drum groove
```

Structure:

```
[Intro: drone]
[Choir cluster swells]
[Near silence]
[Distant impacts]
[Larger cluster]
[Outro: drone]
```

### 9. Siege of the crypt

Fast ostinato, short breaks, no slow intro. Fits: arenas.

```
Style: dark fantasy dungeon ambient, 90s PC game soundtrack, battle music, fast pipe organ ostinato, driving war drums and frame drums, racing harpsichord runs, short male choir stabs, D minor, 126 bpm, urgent, relentless, cavernous reverb, retro MIDI soundfont texture with modern orchestral depth, instrumental, loopable
Exclude: vocals, lyrics, pop, EDM, upbeat, guitar solo, happy, calm, slow intro, electronic drops
```

Structure:

```
[Intro: drums hit at once]
[Ostinato: organ]
[Runs: harpsichord]
[Stabs: choir]
[Break: organ alone]
[Ostinato: everything]
```

### 10. Throne of the titan

Long build to one huge peak. Fits: boss floor, Iron Lich.

```
Style: dark fantasy dungeon ambient, 90s PC game soundtrack, monumental gothic boss theme, colossal pipe organ, powerful wordless male choir, tolling bells, thundering ritual drums, starts slow at 70 bpm and builds to 110 bpm, C minor, majestic, terrifying, cavernous reverb, retro MIDI soundfont texture with modern orchestral depth, instrumental, loopable
Exclude: vocals, lyrics, pop, EDM, upbeat, guitar solo, happy, calm, harpsichord solo, electronic drops
```

Structure:

```
[Intro: lone bell]
[Organ theme, quiet]
[Drums enter]
[Choir takes the theme]
[Peak: everything]
[Outro: organ chord cut short]
```

## Making more

Keep the first two phrases and the ending of the style text (from `cavernous reverb`), then change the middle: one lead instrument,
at most two supporting ones, a metre, a key and one composition idea. Exclude the instruments that lead the neighbouring tracks.
