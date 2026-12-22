---
project: Gorefall (formerly Pits of the Mystic Titan; OpenGL port)
status: draft                    # style direction set; no new art generated or chosen yet
created: 2026-12-22
updated: 2026-12-22
---

# Art style: visuals and effects

Everything art creation needs: genre and mood, the colour palette, the rules for characters, gore and effects, the technical
limits of the screens, and the briefs and image prompts for the art being reworked. Music has its own docs
([music-proposals.md](music-proposals.md), [music_B3.md](music_B3.md)). This doc follows the B3 direction, **gothic doom metal**.

## 1. Direction in one paragraph

A doom metal album cover you can play. The art is heavy, slow and ceremonial where the game is still (menus, the screens between
floors) and absolute mayhem where it moves (packs, arenas, overkills). Cold stone and darkness everywhere, cut by a few warm
light sources: torches, candles, lava. Blood is a material, not a decoration: it pools, sprays, soaks and dries. The hero is a
lone brute in a cathedral-sized pit full of things that want him dead, and he is winning, barely, at a cost.

Keywords: gothic, doom, cathedral, crypt, ritual, funeral, iron, bone, candle smoke, wet stone, carnage.

Not: clean high fantasy, heroic shine, saturated cartoon colours, comedy gore, neon, sci-fi, anime.

## 2. What exists today (the baseline)

| Asset | Look | Keep or change |
| --- | --- | --- |
| Sprites (`images/characters/*/sprite_sheet.png`) | Pre-rendered 3D, late-90s dark-fantasy-shooter style, 8 directions, small (about 60-100 px) | Keep. All new art must agree with them |
| Overkill / death frames | Red gib bursts, bodies collapse into a red smear | Keep; this is the gore baseline |
| Menu background (`images/menu/main.png`, 1480x854) | Replaced: the hero on a pile of bodies in a gothic nave, fire on the right. Its blood flickers in the firelight and blood drips from the sword (gui shader effect 4, blood mask `main_blood.png`) | Keep |
| Upgrade screen (`images/menu/between_levels.png`, 1344x756, fitted to 1280x720 and zoomed 1.3x around y 180) | The upgrade altar: a stone face over three bowls on plinths, one per card; the cards hang above the bowls | Keep |
| Shop screen ("The Tollkeeper") | No art of its own yet: the menu background, runic text on top | Its own background (brief S below), `images/menu/shop.png` |
| Title and buttons (runic text, `utilities/runic_text.py`) | ComicRunes lettering drawn at runtime: dark ruby buttons and old-blood titles that glow crimson with a red halo on hover; the "Gorefall" title pulses | Keep; colours are constants in `utilities/shader.py` (`RUNIC_*`) |

### The cast (as the sprites show them)

Draw them the same way in every illustration, so the menu art and the game agree.

- **The hero (fighter):** a big bare-chested barbarian, tanned skin, a horned steel helmet with gold trim, heavy spiked steel
  pauldrons, a gold-yellow belt and loincloth, grey steel greaves and boots, a short broad sword. Also carries a crossbow and,
  from floor 4, the Necrolight (a dark relic that throws black holes).
- **Ettin:** a hunched brute with brown leathery hide, spiked black-iron shoulder plates, a chainmail skirt with a gold belt,
  a spiked iron mace (flail head) on each arm.
- **Dark Bishop:** a tall robed caster, dark green robes with deep blue and orange-bronze trim, spiky shoulders, a hood with
  no face, emerald-green magic crackling from the hands. Dies in a green burst and leaves a grey ash shadow.
- **Iron Lich (boss):** a huge floating iron great-helm, ribbed grey steel, gold bands, curved horns, a skeletal jaw of iron
  teeth, red glowing eyes. Breaks apart in an orange-yellow explosion and blood.
- **Elites:** the same monsters with a colour tint per family (see the elite tints in `utilities/elites.py`).

## 3. Colour palette

Mostly near-black and cold desaturated stone, so the few warm and saturated colours read as events. Values come from the art and
the shader constants in `utilities/shader.py`, so new art matches what the game draws.

### Base (60-70% of any image)

| Name | Hex | Use |
| --- | --- | --- |
| Pit black | `#08080B` | Deepest shadows, vignette, sky that isn't there |
| Crypt slate | `#1B1E24` | Shadowed stone |
| Wet stone | `#3A3F47` | Lit stone, the current menu's blue-grey |
| Cold mist | `#7C8794` | Light shafts, fog, distant cave openings |

### Organic (20-30%)

| Name | Hex | Use |
| --- | --- | --- |
| Old blood | `#3D0806` | Dried blood, pooled blood in shadow |
| Fresh blood | `#8E0F0F` | Wet blood, gibs, splatter |
| Hit red | `#CC1A1A` | Brightest blood highlight; the hero's hit flash (`HERO_FLASH_COLOR`) |
| Bone | `#C9BBA0` | Skulls, ribs, candles, parchment |
| Hide | `#6B4426` | Ettin skin, leather, the hero's skin in shadow |

### Light and accent (5-10%, never more)

| Name | Hex | Use |
| --- | --- | --- |
| Ember | `#FF5C0D` | Torch and lava light (`molten`, `LAVA_UNDERGLOW_COLOR`) |
| White heat | `#FFDB73` | Hottest flame core, the thunder stone glow |
| Tarnished gold | `#B8862B` | Gold trim on the hero, the Lich, Ettin belts; coins |
| Lich eye red | `#FF2A1A` | Red eyes and the boss's glow; the only "neon" allowed |
| Necro emerald | `#4BD86A` | Dark Bishop magic, the crossbow charge (`CHARGE_GLOW_COLOR`) |
| Void violet | `#C05BD9` | The Necrolight's black hole ring; use sparingly |

Rules:

- One warm light source dominates a scene; a second colour (emerald or violet) may appear only as a magic accent.
- Blood is never pink or orange-red. Wet blood shines in highlight (a white-red spec), dry blood goes almost black.
- Pure white only in a fire core or a spec highlight.
- The UI text (runic, lit by the gui shader) must stay readable: keep the areas behind text dark and low in detail.

## 4. Rendering style for illustrations

- **Painted, not photographic.** Dark oil-painting look with visible brush strokes and heavy chiaroscuro, the way old dark
  fantasy book covers and doom metal album covers are painted. The current menu's slightly flat cut-out shapes are fine as a
  texture layer but the new art should have real light and volume.
- **Light:** low key. One hard light from a fire or a shaft from above; rim light on the main figure; everything else falls into
  black. Smoke and dust catch the light.
- **Scale:** gothic and vertical. Pillars, ribs of vaults, chains, stairs going down into the dark. The Titan's pit should feel
  like a cathedral that fell into the earth.
- **Detail:** dense where the eye goes (the hero, the faces of the dead), loose and dark everywhere else.
- **Gore:** graphic and messy, but readable: torn armour, broken weapons, severed limbs, guts and blood pools are fine. Keep it
  "violent fantasy" (dark fantasy film / metal cover level), not medical, not sexual, no torture scenes. Gore tells what
  happened, it isn't the subject.

## 5. Effects (in-game)

Effects are mostly procedural in the shaders; new effect art should follow the same language.

| Effect | Look | Colours |
| --- | --- | --- |
| Blood, gibs, overkill | Chunky bursts, droplets in arcs, a smear that stays on the floor | Fresh blood to old blood |
| Fire, torches, lava | Flickering, smoky, warm light pool on the floor | Ember, white heat, crust `#610A05` |
| Dark Bishop magic | Crackling green lightning, wisps | Necro emerald, black core |
| Black hole (Necrolight) | Swirling dark disc, bright violet ring | Pit black, void violet, hot white-pink inner edge |
| Thunder wave | Pale refracting ring | White heat |
| Ward bubble, arena field | Translucent shields, streaks | Per-instance colours, keep them cold and pale |
| Invisibility cloak | Refracting silhouette | Pale blue edge `#B3D9FF` |

Direction for the future: more blood that persists (pools, trails, smears from knockback), heavier screen-shake and hit-stop,
smoke over fights. The "absolute mayhem" feel should come from quantity and persistence, not from brighter colours.

## 6. Technical limits of the screens

### Menu background (`images/menu/main.png`)

- Loaded as an opaque surface, then **scaled to 1480x854** and slowly **panned** (`menu.animate_background`): the 1280x720
  window drifts up to 100 px left/right and 67 px up/down from the centre.
- So make the art at 16:9, at least 1920x1080 (2560x1440 is better), and save it as `main.png` (the code scales it).
- **Always visible:** the centre 73% of the width and 69% of the height (in the 1480x854 image: x 200-1280, y 134-720). Keep
  the hero and anything that must be seen inside it. Let the edges be dark filler.
- **UI on top (screen coordinates, 1280x720):** the "Gorefall" title centred at y 134 (about 360x125), the buttons in the centre column at y 310,
  400 and 490 (about 300 px wide). Keep the **centre column dark and quiet** from y 90 to y 540. Put the focal point to one side.
- The settings, pause, results and map-select screens use the same background, so it must work behind other text too.

### Upgrade screen background (new file, for example `images/menu/upgrade.png`)

- Today it is drawn by `menu.draw_upgrade_screen` on top of the menu background. A new image needs a small code change:
  load it in `images/menu/menu_images.py` and draw it instead of `menu_bg_w` when `upgrade_menu` is set (and maybe
  `shop_menu`). Pan or not: a still image is fine here and calmer.
- **UI on top:** the title at y 120, "Choose an upgrade" at y 195; three card columns at x 240, 640 and 1040, each with a
  name at y 300 and up to three value lines from y 370 to about y 460; the hint at y 620.
- So the art needs **three dark, quiet columns** about 320 px wide from y 260 to y 480, and the strongest shapes go around
  them: between the columns, above the title, along the bottom.

### Shop screen background (`images/menu/shop.png`)

- Already wired: drop the file in and the shop draws it (`images/menu/menu_images.py`, scaled to cover 1280x720, still).
  Without it the shop keeps the menu painting.
- **UI on top:** the title "The Tollkeeper" at y 90, the gold line at y 165; up to seven rows from y 216 to y 564, the item
  names centred at x 390 (about x 200-580) and their details at x 870 (about x 700-1040); the hint at y 610 and the
  "Descend" button at y 670, both centred.
- So the art needs a **dark, quiet block from about x 180 to x 1100, top to bottom**. Strong shapes go at the left and right
  edges (x < 180, x > 1100), or stay very dark behind the text (a silhouette, a robe in shadow). The bottom centre, behind
  "Descend", is the best place for the stair down: a dark stairwell reads well under text.

## 7. Briefs and prompts

The prompts are for an image generator (for example through Higgsfield). Notes:

- Don't name living artists, games or bands. Describe the look instead (as with the Suno prompts).
- Generate at 16:9. Generate several, pick one, then paint over it: fix the hero to match the sprite (horned helmet with gold
  trim, spiked pauldrons, yellow belt), darken the UI areas, match the palette.
- Check the generator's terms for commercial use before shipping.
- The shared core of every prompt keeps the series consistent:

```
dark fantasy oil painting, gothic doom metal album cover, low key chiaroscuro lighting, cathedral-like underground pit,
cold desaturated stone, deep black shadows, one warm fire light source, smoke and dust in the light, painterly brush strokes
```

Shared negative prompt:

```
text, letters, logo, watermark, signature, frame, border, photo, 3d render look, plastic, anime, cartoon, neon,
bright colours, pink blood, sci-fi, modern clothes, clean, sunny, extra limbs on the hero, two heads on the hero
```

### M. Main menu background: the hero on a pile of corpses

The idea: the run is already over and he won, or this is what every floor looks like. The hero stands on top of a heap of dead
Ettins and Dark Bishops in the pit, sword down, chest heaving, lit from below by a fire. The menu buttons sit in the dark
beside him.

Composition: the hero and the heap on the **right third** (the heap spills down and to the left along the bottom), the centre
column dark (a black void or deep shadowed vault behind the buttons), the left third dark architecture (pillars, chains, a
stair going down). The hero's head at about one third from the top, inside the always-visible area. A warm light from below the
heap (braziers, lava, burning bodies), cold mist above.

**M1. Victor on the heap (the reference)**

```
<core>, a lone muscular bare-chested barbarian warrior standing on top of a huge heap of slain monsters, horned steel helmet
with gold trim, heavy spiked steel shoulder pauldrons, yellow-gold belt and loincloth, steel greaves, short broad sword held
low and dripping blood, seen from slightly below, the heap of corpses is brutish brown-hided ogres in spiked black iron armour
with spiked maces and robed priests in dark green robes with blue and bronze trim, torn armour, broken weapons, blood running
down the heap and pooling on the stone floor, the warrior on the right third of the image, deep empty darkness in the centre,
gothic pillars and hanging chains on the left, firelight from below the heap, cold mist and a faint shaft of light above,
gory, brutal, ominous, triumphant but exhausted, wide 16:9 composition
```

**M2. The funeral pyre (more ritual, less gore up front)**

```
<core>, a lone barbarian warrior in a horned gold-trimmed steel helmet and spiked pauldrons standing on a mound of dead
monsters that has been set on fire, flames and black smoke rising around him, burning ogre bodies in spiked iron armour and
charred green-robed priests, embers drifting up into a dark vaulted cave ceiling, the warrior silhouetted against the fire,
sword planted point down into the heap, blood hissing on hot stone, the warrior on the right third, the centre of the image
falling into black smoke, a cathedral-scale underground pit, funeral, solemn, violent aftermath, wide 16:9 composition
```

**M3. Under the eye of the Lich (sets up the boss)**

```
<core>, a lone barbarian warrior in a horned gold-trimmed steel helmet and spiked pauldrons standing on a heap of slain
brutish ogres and green-robed priests, looking up, far above him in the darkness a gigantic floating iron great-helm with
curved horns, gold bands and an iron jaw of teeth, two red glowing eyes, barely visible through smoke, red light from its eyes
falling on the heap, blood pooling below, the warrior on the right third, the giant helm in the upper left, the centre dark,
ominous, doom, wide 16:9 composition
```

Paint-over checklist for M: the hero reads at thumbnail size; the centre column (behind the title and the 3 buttons) is dark
and plain; nothing important near the edges (the pan crops them); the palette from section 3; no text in the image.

### U. Upgrade screen background: the pause between floors

The idea: after the slaughter, a moment of ritual before going deeper. The picks are offerings. Calmer than the menu: no hero
in focus, less gore, more ceremony, so the three cards read.

Composition: three arched niches, altars or bloodied stone plinths, one behind each card column (x 240, 640 and 1040), each
dark inside and lit only at the rim by candles. A stair going down into the dark along the bottom centre (the way to the next
floor). Dried blood trails across the floor leading to the stair, a few bones and a broken weapon, nothing busy behind text.

**U1. Three reliquary niches**

```
<core>, the inside of an underground crypt chapel, three tall gothic arched niches side by side evenly spaced, each niche
empty and deep black inside, rows of melting bone-white candles on the ledges at the bottom of each niche, wax and dried blood
running down the stone, between the niches carved pillars with skulls, at the bottom centre a stone staircase descending into
darkness, a trail of dried blood across the floor leading down the stairs, scattered bones, a broken spiked mace, still,
ritual, calm before the next descent, the three niches dark and plain enough for text over them, wide 16:9 composition
```

**U2. The blood altar**

```
<core>, a wide gothic altar room carved into a cave, three stone plinths in a row evenly spaced, on each plinth an empty
bowl of dark blood reflecting candlelight, the walls behind the plinths in deep shadow, above them a huge carved relief of a
titan's face eroded and cracked, hanging chains and iron censers with thin smoke, at the bottom a dark opening in the floor
with a red glow deep below, dried blood on the floor, solemn, ominous, the areas behind and above the three plinths dark and
plain, wide 16:9 composition
```

**U3. Resting among the dead (keeps the hero)**

```
<core>, a lone barbarian warrior in a horned gold-trimmed steel helmet and spiked pauldrons sitting on the lowest step of a
stair that goes down into darkness, small at the bottom centre of the image, seen from behind, head bowed, sword across his
knees, around him the bodies of slain brutish ogres and green-robed priests in the shadows, three tall dark arches above in a
row, candles on the ledges, firelight from the side, weary, grim, quiet, the three arches dark and plain enough for text over
them, wide 16:9 composition
```

Paint-over checklist for U: the three columns from y 260 to y 480 are dark and calm enough for runic text; the title area
(y 90-220) has no busy detail; the shop screen can reuse it later (it lists items down the centre, so check before reusing).

### S. Shop screen background: the Tollkeeper at the stair

The lore: the Tollkeeper is bound to the pit and can't leave it. He waits at the head of every stair down, so the hero meets
him at every floor change. The dead pay him their coin, the old fare of the dead; that is what the gold from the grave vases
is for. He makes nothing: his wares are what he took from the heroes who went down before and never came back (flasks,
stones, bolts, rune pouches), laid out on a dead adventurer's cloak. Among them, a horned helmet much like the hero's.

Composition: a stair going down into darkness at the bottom centre, a faint red glow far below. The Tollkeeper is a tall,
gaunt, hooded figure, no face visible, long grey fingers, a lantern or a bowl of coins; he either sits at one edge or stands
huge and almost black behind the list. The wares on a ragged cloak on a ledge at the other edge. Candle stubs, coins, bones.
Calmer than the menu: no fight, no fresh gore, a grim trade.

**S1. At the side of the stair (keeper at the edge)**

```
<core>, the head of a narrow stone stair going down into darkness at the bottom centre of the image with a faint red glow far
below, at the far left edge a tall gaunt hooded figure in tattered grey robes sitting on a stone block, no face visible under
the hood, long bony grey fingers holding a small brass bowl of old coins, a dim lantern hanging beside him, at the far right
edge a ragged dark cloak spread on a stone ledge with old potion flasks, rune stones, a bundle of crossbow bolts and a dented
horned steel helmet laid out on it, candle stubs, scattered coins and bones, the whole middle of the image empty dark stone
wall in deep shadow, solemn, grim, quiet, wide 16:9 composition
```

**S2. The towering keeper (silhouette behind the list)**

```
<core>, a huge hooded figure in near-black robes filling the centre of the image, seen from the front, standing at the head
of a stone stair that goes down into darkness at his feet with a faint red glow far below, no face under the hood, only two
long grey hands visible low in the image holding a brass bowl of old coins lit by a single candle, the robe and the hood in
almost total darkness, at the left and right edges stone ledges with old potion flasks, rune stones, crossbow bolts and a
dented horned steel helmet, coins and bones on the steps, ominous, still, wide 16:9 composition
```

**S3. The empty toll (the keeper only implied)**

```
<core>, the head of a stone stair going down into darkness at the bottom centre with a faint red glow far below, beside it a
stone toll table with a brass bowl full of old coins and a single candle, at the far left edge an empty stone seat with a
grey hooded cloak draped over it and a lantern, at the far right edge a ragged cloak spread on a ledge with old potion
flasks, rune stones, crossbow bolts and a dented horned steel helmet, the middle of the image dark plain stone wall in shadow,
eerie, quiet, wide 16:9 composition
```

Paint-over checklist for S: the block from x 180 to x 1100 is dark and calm enough for seven rows of runic text and the gold
line (y 140-640); the title area (y 60-120) has no busy detail; the stair sits behind "Descend" (bottom centre); the keeper
and the wares stay at the edges or in near-black; the helmet among the wares matches the hero's (horned, gold trim).

## 8. Open questions

- ~~Restyle the title and the runic buttons?~~ Done: all menu text is runic text in the blood palette (change `dynamic-menu-text`).
- ~~Does the shop get its own background, or share U?~~ Its own: the Tollkeeper at the stair (brief S); the image is still to be made.
- A results/death screen background (the hero dead on the heap?) to pair with the death track (B2.11 / B3).
- In-game: a blood decal system for persistent pools and smears (section 5).
