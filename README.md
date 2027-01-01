# QRX.pack

Public glyph content for [QRX](https://github.com/apphaus2/QRX): the documents a QR code points at, and the
bodies, minds, sounds and images they use. QRX bundles `glyphs/` (to share over Bluetooth and for its Demo
button), and anything here can be fetched by URL, so a printed code works for anyone.

Encode a *payload* below into a QR code (any generator works) and point QRX at it. Each payload is the
document's URL on this repository's GitHub Pages, with an optional `size:` line first ([GLYPH.md](https://github.com/apphaus2/QRX/blob/master/docs/GLYPH.md)
in QRX describes the format).

| glyph | what it shows | payload |
| --- | --- | --- |
| [image.json](glyphs/image.json) | the test card | `https://qrx-pack.apphaus.us/glyphs/image.json` |
| [video.json](glyphs/video.json) | a looping sample video | `size: *2`<br>`https://qrx-pack.apphaus.us/glyphs/video.json` |
| [web.json](glyphs/web.json) | a web page | `size: 10l10x20b10`<br>`https://qrx-pack.apphaus.us/glyphs/web.json` |
| [button.json](glyphs/button.json) | a button that shows a toast | `https://qrx-pack.apphaus.us/glyphs/button.json` |
| [ui-login.json](glyphs/ui-login.json) | a JsonUI form, fields from `shared/fields.json` | `size: *3`<br>`https://qrx-pack.apphaus.us/glyphs/ui-login.json` |
| [ui-survey.json](glyphs/ui-survey.json) | a JsonUI survey | `https://qrx-pack.apphaus.us/glyphs/ui-survey.json` |
| [scene-bush.json](glyphs/scene-bush.json) | a singing bush that stands on the code and sings when tapped | `size: *4`<br>`https://qrx-pack.apphaus.us/glyphs/scene-bush.json` |
| [scene-fox-butterfly.json](glyphs/scene-fox-butterfly.json) | Rusty the fox and Flit the butterfly on the floor: Rusty wanders and comes when tapped, Flit flutters about and rests on his back now and then | `size: *4`<br>`https://qrx-pack.apphaus.us/glyphs/scene-fox-butterfly.json` |
| [scene-pet.json](glyphs/scene-pet.json) | Rusty as a house pet: he wanders the floor, gets hungry, sleepy and bored as the minutes pass, eats from his bowl, sleeps on his bed (or by the couch, where a headset knows one), and comes when tapped or spoken to | `size: *4`<br>`https://qrx-pack.apphaus.us/glyphs/scene-pet.json` |
| [scene-aquarium.json](glyphs/scene-aquarium.json) | an aquarium: five reef fish in a glass tank with sand and plants; tap a fish and it darts away, tap the tank and they come up to feed. On a TV the tank fills the screen | `size: *4`<br>`https://qrx-pack.apphaus.us/glyphs/scene-aquarium.json` |
| [scene-tank.json](glyphs/scene-tank.json) | the aquarium's tank with nobody in it: tap it to feed whatever a TV drops in. A TV looks it up once and puts every creature its phones captured in it | `size: *4`<br>`https://qrx-pack.apphaus.us/glyphs/scene-tank.json` |
| [creature-fish.json](glyphs/creature-fish.json), [creature-fish-blue.json](glyphs/creature-fish-blue.json) | Sunny the Orange Reef Fish and Indigo the Blue Reef Fish, swimming by the code. Since 2026-11-23 these are species like any other (`orange-reef-fish`, `blue-reef-fish`): `species/build.py` writes the species' own document here too, so a creature caught from this address can be talked to and does its cues. `"habitat": "water"`: a TV keeps it in the tank | `size: *4`<br>`https://qrx-pack.apphaus.us/glyphs/creature-fish.json` |
| [creature-lizard.json](glyphs/creature-lizard.json) | Biscuit the Green Spotted Lizard (`green-spotted-lizard`), written here by `species/build.py`; tap and it runs from you. `"habitat": "ground"`: a TV puts it in its terrarium | `size: *4`<br>`https://qrx-pack.apphaus.us/glyphs/creature-lizard.json` |
| [creature-butterfly.json](glyphs/creature-butterfly.json) | Clover the Amber Eyespot (`amber-eyespot`), written here by `species/build.py`; tap and she flies off. `"habitat": "air"`: a TV puts her in its aviary | `size: *4`<br>`https://qrx-pack.apphaus.us/glyphs/creature-butterfly.json` |
| [scene-trout.json](glyphs/scene-trout.json) | Speckle the trout, half a metre long, swimming slowly through the room at head height; tap and she swims over | `size: *4`<br>`https://qrx-pack.apphaus.us/glyphs/scene-trout.json` |

The scenes are [JsonScene](https://github.com/apphaus2/JsonScene) documents; their minds are
[JsonMind](https://github.com/apphaus2/JsonMind) fragments.

A *creature* is a scene whose `_ui` header has a `habitat` (`"water"`, `"ground"` or `"air"`) and whose
actors are all mobile: a QRX phone can catch it and a TV merges its actors into the habitat's own scene
(`habitats/tank.json`, `terrarium.json`, `aviary.json`; `scene-tank.json` is the older tank in a glass box). Its `bounds` are replaced by the habitat scene's, and its `_ui.state` keys are its own
(each copy of a creature on a TV gets its own); `drift` and `places` are not carried over.

The *habitats* are what a TV shows edge to edge: a scene with a fixed `camera` standing where the front glass would
be, the `bounds` its creatures keep to, and one `scenery` actor whose model has the floor, the plants (swaying on
`idle`) and a backdrop quad with the habitat's gradient, all running past every side of the camera's view. They are
not glyphs and nothing fetches them: the TV apps bundle `habitats/*.json` and `models/habitat-*.glb`, and the model
reference is `bundle:habitat-tank.glb`.

| habitat | `habitat` | camera (position, target, vertical field of view) | creatures keep to |
| --- | --- | --- | --- |
| [tank.json](habitats/tank.json) | `water` | (0, 0.48, 1.30) to (0, 0.48, 0), 40 | x ±0.72, y 0.12 to 0.84, z -0.45 to 0.10 |
| [terrarium.json](habitats/terrarium.json) | `ground` | (0, 0.42, 1.25) to (0, 0.12, -0.30), 40 | x ±0.75, y 0 to 0.30, z -0.80 to 0.10 |
| [aviary.json](habitats/aviary.json) | `air` | (0, 0.62, 1.35) to (0, 0.62, 0), 45 | x ±0.80, y 0.22 to 1.05, z -0.55 to 0.15 |

## Layout

```
glyphs/          the documents a code points at; QRX bundles this folder
glyphs/shared/   JsonUI fragments the forms reference
glyphs/bodies/   actor bodies: a model URL, scale, animation clips, sockets
glyphs/minds/    actor minds: persona, senses, canned replies, token budget
habitats/        the TV's three habitats (tank, terrarium, aviary): self-contained scenes the TV apps bundle
images/, sounds/ media the documents use by URL
models/          our own glTF models (CC0), written by the tools
species/         the creatures found out in the world, with no code: one small definition per species, the pipeline
                 that builds them (`python3 species/build.py`), and what it builds (creatures/, models/, sounds/, index.json).
                 105 species on the 11 ESA WorldCover land-cover classes, five rarities; see species/README.md.
                 The four glyphs/creature-*.json are four of them (species/build.py writes them; do not edit)
soundscapes/     the sound of each of the 11 land-cover classes: a day and a night bed (30 s seamless loops, Ogg Opus)
                 and short cues to scatter over them, synthesized by `python3 -I soundscapes/build.py` from one
                 recipe per biome; index.json is the catalog; see soundscapes/README.md.
                 Listen: https://qrx-pack.apphaus.us/soundscapes/preview/
tools/          the generators. assets.py makes the test card and the sounds. bush.py, butterfly.py, pet.py,
                 fish.py, tank.py, habitats.py, lizard.py and plants.py make the models (the bush, the butterfly, the
                 pet's bowl and bed, the reef fish and the trout, the aquarium's tank, the three habitats' scenery, the
                 lizard, and the wild food's seven plants, `models/plant-<kind>.glb`: berry bush, seed grass, mushrooms,
                 nectar flower, pond weed, acorns, lichen, at real size with a "sway" clip). lizard.py and plants.py
                 build with habitats.py's helpers. safari.py writes species/safari.json from species/safari/<id>/safari.json.
                 `python3 tools/bush.py .`, `python3 tools/habitats.py .`, `python3 tools/lizard.py .`,
                 `python3 tools/plants.py .` (`--check` reads the plants back and checks them),
                 `python3 tools/safari.py` (`--check` checks the safari index and writes nothing)
```

A *species* is a creature that is found by where the player stands, not by a printed code. Each is an ordinary
creature document (`species/creatures/<id>.json`, with `species`, `rarity`, `biome` and `biomes` beside `habitat` in
its header), named by its URL on this repository's GitHub Pages:
`https://qrx-pack.apphaus.us/species/creatures/bark-skink.json`. The species are not on the website.
`species/index.json` is the catalog: what can spawn in each land-cover class and how likely. Each can be talked to
(a prompt in the first person, filled in from the one creature's own name, age, home and temperament), answers in
sounds when no AI is behind it, and knows tricks the player has to find; `species/README.md` has all of it.

References inside `glyphs/` are relative (`bodies/fox.json`), so the folder works from any host. Media URLs
are absolute: `https://qrx-pack.apphaus.us/images/...`, `.../sounds/...` and `.../models/...`.

## Hosting

GitHub Pages serves this repository's `master` as it is (`.nojekyll`: nothing is built) under its own domain,
https://qrx-pack.apphaus.us/ (the `CNAME` file at the root), so every file here has an address about a minute after
it is pushed: `https://qrx-pack.apphaus.us/glyphs/image.json`, `.../species/index.json`. The payloads above, the
documents' media URLs and the species all use those addresses; check with
`curl -sI https://qrx-pack.apphaus.us/glyphs/image.json`.

The domain is the point: a caught creature and a printed code carry their address with them, and the domain stays
when the repository is renamed or moved. `https://apphaus2.github.io/QRX.pack/...`, used for a day before the domain
(2026-11-12), redirects to it while Pages serves this repository. Before that the folders were addressed through
QRX's website, `https://qrx.apphaus.us/glyphs/...`; nothing was released with either.

## Rules

- Everything here is public and released with QRX. Keep out anything that can't be: other people's
  characters, music or artwork, and anything internal. Internal development content lives elsewhere.
- New original content is CC0 (see [LICENSE](LICENSE)); generated assets keep their script here, so nothing is
  sampled. Third-party assets are referenced by URL, not copied (unless CC0, then under `models/` with their source),
  and are credited in [ATTRIBUTION.md](ATTRIBUTION.md).
- Changing a document changes what printed codes show. Rename only with a new file; keep the old one
  working. `scene-fox-duck.json` (Rusty and Pip the duck, replaced by `scene-fox-butterfly.json`) and
  `bodies/duck.json` stay for the codes printed with them.
