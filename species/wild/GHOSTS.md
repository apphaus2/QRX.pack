# Ghosts: the request to the model builder (DRAFT)

A draft for the owner to edit. Nothing here is built: there is no ghost species, definition, biome or model yet.
It follows [GROK.md](GROK.md), which is how the animals were asked for, changed where a ghost is not an animal.

One family, for everyone: no adults' switch. The level is a family ghost comedy of the Ghostbusters kind: properly
spooky to look at, glowing and grotesque in an exaggerated way, good for a jump and a laugh straight after, and
never gory. That film is the reference for the level of scare and the glowing look only. Every ghost below is our
own design: no character, name, logo, costume or prop from any film, show or game may be copied, and the builder
is told so.

## The block to paste first

```text
You are making game-ready ghost models for QRay, a family mixed-reality game on Meta Quest 3, iPhone and Android.
The ghosts float about outdoors in quiet old places, drift up to the player, give them a fright and do a few
tricks when asked. I will give you one ghost brief at a time. For each, make and send me three files.

How scary: like the ghosts in a family ghost comedy film. Spooky and startling, with exaggerated, caricatured
features (a mouth that opens too wide, bulging or hollow glowing eyes, long fingers, a ragged trailing body), but
with a sense of fun, so the fright ends in a laugh. A ten-year-old should jump and then grin. Never gory.

These are original characters. Do not copy or imitate any ghost, monster, logo, costume or prop from a film, a
television show, a game or a book. If a brief reminds you of one, follow the brief's words and not the memory.

1. full.jpg: a studio render of the ghost, made from the brief's render prompt exactly as written. Side-on, facing
   left, eye level, far away with a long lens, the ghost small in the frame (about a fifth of its width) with empty
   space all round, floating upright and still a little above the ground, its whole body and tail in view, nothing
   in front of it. Plain dark grey seamless backdrop, soft even light, no hard shadows. Landscape 3:2, at least
   1536 px wide. No people, animals, text or watermark.

2. cutout.png: the same ghost cut out of full.jpg onto full transparency. No shadow, no ground, no glow halo left
   behind. Solid alpha inside the body, soft only at the wispy edge of the tail. At least 16 px of empty margin;
   nothing touches the edge.

3. mesh.glb: a rigged, animated, textured 3D model of that ghost, made from the render and the cutout so it looks
   like them, every marking included.
   - glTF 2.0 binary, everything embedded (no external files). Metres, +Y up, the face pointing along +Z, the
     ghost's left along +X, the origin on the ground under the middle of the body, the body floating above it as
     the brief says. Real size: its height is the brief's size in metres.
   - One continuous skinned mesh (eyes and a carried prop may be separate, parented to a bone). At most 10,000
     triangles. One base-colour texture, at most 1024 x 1024 (512 is fine), embedded; PBR metallic-roughness,
     metallic 0, roughness about 0.8. Opaque: no transparency and no emissive in the file (the game adds the glow
     and the see-through look itself). No vertex colours. The whole file 5 MB at most.
   - One skin. Bones with exactly these names (more are welcome: brows, fingers, more tail):
     Root (on the ground, never moves) > Body (the middle) > Chest > Neck > Head > Jaw;
     Body > Tail1 > Tail2 > Tail3 (the ragged tail that hangs where legs would be);
     Chest > ArmL > HandL and Chest > ArmR > HandR (leave the arms out only if the brief says no arms).
     Smooth weights, at most 4 bones per vertex; the jaw opens wide and the tail bends with no collapse or tearing.
     The rest pose is the render's floating pose, mouth closed.
   - Animation clips with exactly these names, all in place (no root motion; Root stays still):
     idle   loop, about 3 s: bobbing slowly, the tail swaying, the head turning to look about.
     float  loop, 0.8 to 1.2 s: drifting forward on the spot, leaning in, the tail streaming behind.
     and one clip for each cue the brief lists, played once, 0.8 to 3 s, starting and ending exactly in the rest pose:
     scare  rears up, arms wide, jaw dropping open far too wide, lunges a little way forward, then settles back
            shaking with silent laughter.
     stare  turns its head slowly, further than a head should, to look straight ahead at the viewer, and holds.
     fade   sinks backward and goes thin and still, then swells back.
     spin   turns a full circle on the spot, tail flaring.    bow    a deep, sweeping, theatrical bow.
     wave   lifts one long hand and waves its fingers.         dance  a jerky, gleeful jig on the spot.
     flip   a slow backward somersault in the air.
     reap   (only where the brief lists it) raises its scythe high and brings it round in one slow, wide sweep.

Look: stylised and exaggerated, between cartoon and creature effect, not photo-real. Glowing ghost colours: sickly
green, cold blue, violet, bone white. It may suggest a figure under cloth, but shows no realistic human face and
is no real or recognisable person. Where a brief asks for a human-shaped ghost it is a caricature in old-fashioned
dress, never a modern person. No blood, no wounds, no gore, no corpses, no exposed organs, no religious symbols,
no gravestones or coffins: the ghosts will be met in real quiet places that people visit. No weapons and no skull
or bones unless the brief itself asks for them (one brief does).

When you send the files, also tell me: the triangle count, the texture size, the file size, the bones and the clips
in the .glb, and anything in the brief you could not do. If you cannot make a rigged mesh, still send full.jpg and
cutout.png and say so.
```

Then send one brief at a time, as `Creature brief: <id>` followed by the brief below.

## The roster

Thirteen ghosts on the pack's five rarities. Each has a fright (what makes you jump) and a quirk (what makes you laugh
afterwards, and what its mind talks about). Ids and names are proposals; none clashes with a species in
`index.json`. Sizes grow with rarity, from knee height to taller than a person.

| id | species | rarity | size | the fright | the quirk | cue clips |
| --- | --- | --- | --- | --- | --- | --- |
| `sheet-spook` | Sheet Spook | common | 0.5 m | glowing eye holes and a jagged grin tearing through the cloth | keeps asking if that one was scary | `scare`, `spin` |
| `gutter-wisp` | Gutter Wisp | common | 0.4 m | a cold blue flame with a face that snaps at you | afraid of rain and puddles | `scare`, `fade` |
| `rag-wraith` | Rag Wraith | common | 0.7 m | a heap of rags that rises to twice its height | cannot find its other sleeve | `scare`, `stare` |
| `long-fingers` | Long Fingers | uncommon | 0.9 m | hands far too long, reaching | counts everything on them and loses count | `wave`, `stare` |
| `lantern-jaw` | Lantern Jaw | uncommon | 0.8 m | a huge underbite with a light burning inside its mouth | proud of its smile, asks you to admire it | `scare`, `bow` |
| `mothcoat` | Mothcoat | rare | 1.1 m | an old coat with nothing in it but two lit eyes in the collar | the coat is too big and keeps slipping | `stare`, `dance`, `flip` |
| `kettle-shrieker` | Kettle Shrieker | rare | 0.8 m | swells and shakes like a kettle about to boil, then shrieks | apologises and offers tea | `scare`, `bow`, `spin` |
| `pipe-howler` | Pipe Howler | epic | 1.4 m | a head of organ pipes that all moan at once | wants to know if it was in tune | `scare`, `dance`, `spin`, `bow` |
| `wailing-veil` | Wailing Veil | epic | 1.5 m | a veil sucked inward over a mouth that opens too far | terribly shy, hides behind its own veil | `scare`, `stare`, `fade`, `bow` |
| `grey-lady` | The Grey Lady | epic | 1.6 m | glides straight at you without moving a limb, her face hidden by a bonnet until the last moment | endlessly looking for her lost glove | `scare`, `stare`, `fade`, `bow` |
| `the-lamplighter` | The Lamplighter | rare | 1.7 m | a long pole with a cold blue flame reaches over your shoulder from behind | insists it is nearly dusk, whatever the time | `stare`, `wave`, `bow` |
| `the-reaper` | The Reaper (adults only) | legendary | 2.2 m | Death itself: a hooded skull, a scythe, and it has stopped to look at you | none; it is the one ghost that is not funny | `stare`, `reap`, `fade`, `scare`, and a signature |
| `the-usher` | The Usher | legendary | 1.9 m | very tall, very polite, holds out a hand to lead you somewhere | only ever wants to show you to your seat | `bow`, `stare`, `fade`, `scare`, and the signature |

Signature cues for the legendary ones: the Usher's is "show me the way" (also "lead the way", "where do I go"),
played as `bow`; the Reaper's is "swing the scythe" (also "reap", "show me the scythe"), played as `reap`.

## The briefs

Each render prompt ends with the same shot, written once here as SHOT and to be pasted in full:

> SHOT: Stylised and exaggerated, between cartoon and creature effect, glowing ghost colours. Camera at the
> ghost's eye level and far away, a near-orthographic side view with a long lens: no wide angle, no low angle, no
> looking down. The ghost floats upright and still a little above the floor, side-on, facing left, arms relaxed at
> its sides, mouth closed, its whole body and ragged tail in view. It is small in the frame, about a fifth of the
> frame's width, with generous empty space on every side, against a plain dark grey seamless studio backdrop with
> nothing else in it. Soft, even light, no hard shadows, no rim light, no glow spilling onto the backdrop. Sharp
> focus. Landscape frame, 3:2. No people, no animals, no text, no logos, no frame, no watermark.

### Sheet Spook (`sheet-spook`)

Common, 0.5 m tall, floats 0.3 m up. Clips: `idle`, `float`, `scare`, `spin`.

> A ghost like a stained bone-white sheet thrown over a round head, two ragged eye holes glowing sickly green from
> inside, a wide zigzag grin torn through the cloth below them, the hem hanging in long tattered strips, two
> clawed hands poking out under the cloth. SHOT

### Gutter Wisp (`gutter-wisp`)

Common, 0.4 m tall, floats 0.4 m up. No arms. Clips: `idle`, `float`, `scare`, `fade`.

> A ghost made of a single cold blue flame, wide at the bottom and curling to a hooked tip, with two slanted
> white-hot eyes and a broad mouth full of small pointed flame teeth, smaller tongues of flame trailing below it
> as a tail. SHOT

### Rag Wraith (`rag-wraith`)

Common, 0.7 m tall, floats 0.2 m up. Clips: `idle`, `float`, `scare`, `stare`.

> A hunched heap of torn grey and sickly green rags with no clear body beneath, a deep hood with two small
> yellow lights far back inside it, one sleeve hanging empty and the other ending in a pale long-fingered hand,
> the rags trailing into a long frayed tail. SHOT

### Long Fingers (`long-fingers`)

Uncommon, 0.9 m tall, floats 0.3 m up. Clips: `idle`, `float`, `wave`, `stare`.

> A thin violet ghost with a small smooth egg-shaped head, two round pale eyes set wide apart, a small puckered
> mouth, and arms that hang to the end of its tail, each hand with five fingers as long as its forearm, slightly
> curled, its body narrowing to a thin whip of a tail. SHOT

### Lantern Jaw (`lantern-jaw`)

Uncommon, 0.8 m tall, floats 0.3 m up. Clips: `idle`, `float`, `scare`, `bow`.

> A squat sickly green ghost whose lower jaw juts out far past its face like a shovel, lined with big square
> uneven teeth, a warm orange light glowing between them from inside its mouth, two tiny close-set eyes under a
> heavy brow, short thick arms, a stubby curled tail. SHOT

### Mothcoat (`mothcoat`)

Rare, 1.1 m tall, floats 0.3 m up. Clips: `idle`, `float`, `stare`, `dance`, `flip`.

> A long old plum-coloured overcoat hanging in the air with nobody inside it, moth holes through the cloth, one
> brass button left, the collar turned up around darkness with two round cold blue lights for eyes, the sleeves
> ending in pale grey gloves that float a little apart from the cuffs, a pale blue wisp trailing below the hem.
> SHOT

### Kettle Shrieker (`kettle-shrieker`)

Rare, 0.8 m tall, floats 0.3 m up. Clips: `idle`, `float`, `scare`, `bow`, `spin`.

> A swollen round bone-white ghost bulging out of a dented blackened iron kettle that it wears like a shell, its
> cheeks puffed as if holding its breath, two bulging eyes with tiny pupils, lips pressed tight, a jet of pale
> steam hissing from the spout behind it as its tail, two thin arms clutching the kettle's rim. SHOT

### Pipe Howler (`pipe-howler`)

Epic, 1.4 m tall, floats 0.3 m up. Clips: `idle`, `float`, `scare`, `dance`, `spin`, `bow`.

> A tall thin cold-blue ghost whose head splits upward into five tubes of different heights like organ pipes, each
> with a dark mouth-shaped opening near its top, two hollow glowing eyes below them, a long neck, long thin arms
> held out like a conductor's, a long ribbon of a tail, darker violet streaks running down its front. SHOT

### Wailing Veil (`wailing-veil`)

Epic, 1.5 m tall, floats 0.2 m up. Clips: `idle`, `float`, `scare`, `stare`, `fade`, `bow`.

> A tall narrow figure hidden under a long pale grey veil that hangs to the end of its tail, the cloth sucked
> inward into two deep hollows where eyes would be and one tall oval hollow below them like a stretched open
> mouth, two long thin bone-white hands clasped in front, a faint green glow showing through the veil. SHOT

### The Usher (`the-usher`)

Legendary, 1.9 m tall, floats 0.2 m up. Clips: `idle`, `float`, `bow`, `stare`, `fade`, `scare`.

> A very tall, very thin ghost in a long dark violet coat-like shroud with a high stiff collar, a narrow bone-white
> head twice as long as it is wide, two small cold lights for eyes, a thin smile that reaches too far up each
> cheek, one very long arm held out with the palm up as if to show the way, the other folded behind its back, its
> coat tails streaming into a long tapering tail. SHOT

### The Grey Lady (`grey-lady`)

Epic, 1.6 m tall, floats 0.1 m up. Clips: `idle`, `float`, `scare`, `stare`, `fade`, `bow`.

> A tall ghostly woman as an exaggerated caricature in a long pale grey dress of a hundred and fifty years ago,
> high collar and long sleeves, a deep bonnet that hides her whole face in shadow except two faint white lights,
> very long thin hands, one in a grey glove and one bare, held out a little as if searching, the skirt fading
> into a long trailing wisp with no feet. SHOT

### The Lamplighter (`the-lamplighter`)

Rare, 1.7 m tall, floats 0.1 m up. Clips: `idle`, `float`, `stare`, `wave`, `bow`.

> A tall stooped ghostly man as an exaggerated caricature in a long old-fashioned greatcoat and a battered tall
> hat, all cold blue-grey, a long narrow face mostly hidden by the hat's brim and a scarf, two small pale lights
> for eyes, carrying upright in one hand a pole twice his own height with a small cold blue flame at its tip,
> his coat fading into a trailing wisp with no feet. SHOT

### The Reaper (`the-reaper`)

Legendary, adults only, 2.2 m tall, floats 0.1 m up. Clips: `idle`, `float`, `stare`, `reap`, `fade`, `scare`. This brief asks
for a skull and a scythe; the rule against them does not apply to it.

> A very tall, gaunt figure in a long black hooded robe that hangs in heavy ragged folds to a trailing wisp with
> no feet, the deep hood framing a stylised bone-white skull with dark hollow eye sockets, each holding one small
> cold blue point of light, long skeletal hands, one resting on the shaft of a tall scythe with a dark wooden
> handle and a long curved dull-grey blade held upright beside it. Solemn and still. No blood, no gore. SHOT

## What has to be decided or built before these can be used

- **Adults only.** The Reaper is never rolled for a player the device knows to be under 18, and nothing tells
  the player so. The age band comes from the platform (Apple, Google Play, Meta) and rides the pairing to a
  headset or tablet; with no band a player counts as an adult. A definition will need a mark for it (for example
  `"audience": "adult"`); the build, the catalog and the apps do not have one yet. QRX's `docs/OPEN.md`, "Ghosts",
  has the rule and what is left to decide. More characters of the Reaper's kind take the same mark.

- **The Reaper.** It is Death, not a spook, and it sets the top of the scale: frightening with nothing funny to
  follow. Three things follow. Its mind needs its own speech and closing lines, since the ghost lines say "never
  frightening" and "does not talk about death", and what Death may say to a child who talks to it has to be
  written with care (solemn and brief; it never says anyone's time has come, never speaks of a real death, and
  never names the buried). It is the creature most likely to upset someone visiting a grave, so where it may
  appear (deep in a burial ground, at its edge, only at night) is a rule to set. And it weighs most in the age
  rating below.
- **Human-shaped ghosts.** The Grey Lady and the Lamplighter are period caricatures. Their minds never say who
  they were, never claim a name from a headstone or to be anyone's relative, and never say they are buried here.

- **Age rating.** With no switch, every player meets the other twelve, and an adult meets the Reaper, so QRay's store ratings have to allow "mild fantasy
  fright" or the stores' nearest wording. A children's-category listing may not. Check Apple's, Google's and
  Meta's rating questions before the ghosts ship.
- **A ghost body in the pipeline.** MeshTool's shapes and `intake.py` know the animal archetypes (`beast`,
  `critter`, `bird`, `jellyfish` and so on). A ghost needs its own archetype with the bones and clips above.
- **See-through and glow.** The models are opaque, as every model in the pack is. The ghostly look has to come
  from the apps (a transparency and glow per family) on three renderers; nothing does that today.
- **Size.** The animals are table size; these are up to 1.9 m and are meant to be met standing outdoors. Whether a
  caught ghost can be brought out on a table, and at what size, is not decided.
- **A home.** A ghost definition needs a biome with a `home` phrase, for example "the quiet old place nearby"; the
  core's cemetery reader would be what places it.
- **Cues.** `scare`, `stare` and `fade` are new and need phrases in `tricks.json` ("scare me", "boo", "look at
  me", "disappear"). "Play dead" (`dead`) is left off every ghost on purpose.
- **Sounds.** Ghosts need their own call, content and alarm sounds (a moan, a cackle, a shriek, a hiss); the animal
  sets do not fit.
- **Speech.** The `ghost` register and closing line now in `mind.json` are gentle and old-fashioned ("never
  frightening"). For this roster they should be spooky and mischievous with the quirk showing: it tries to
  frighten, then cannot help being friendly. Keep "kind to children" and "does not talk about death or graves".
- **Tone near real graves.** Whether a ghost that sets out to scare belongs inside a burial ground at all, or only
  along its edge, is the owner's call and is listed in QRX's `docs/OPEN.md`.
