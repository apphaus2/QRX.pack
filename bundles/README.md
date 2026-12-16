# bundles

`python3 -I bundles/build.py [--release N] [--keep-raw]` builds the pack's bundle files from this working tree into
`bundles/dist/`: one file a pack, `app.pak`, `world.pak`, `world.low.pak` and `world.quest.pak`, and `pack.json`
(release N, default 1). The design and the `.pak` format are QRX's `docs/CORE.md`, "Bundles".

- `app.pak` (need `always`): the demo glyphs, the TV habitats and their scenery, the welcome's picture, the glyphs'
  own models and sounds, the soundscapes (`soundscapes/index.json`, the night beds, the cues; day beds are
  never fetched), and the welcome's creature under `welcome/`, so the welcome runs with `app.pak` alone:
  `welcome/thornback-hedgehog.json`, a copy of `species/creatures/thornback-hedgehog.json` whose addresses are
  `pack://app/welcome/...`, and the files it names (`thornback-hedgehog.glb`, one model for every device, from
  the plain-glTF `.quest.glb`; the `hedgehog-*.wav` sounds). `WELCOME` in `build.py` declares it; the files are
  read from the document, and an address the copy cannot place, a `$ref`, or a model a Quest cannot read
  (meshopt, Draco, `KHR_mesh_quantization`, or a buffer outside the file) fails the build. `world` keeps its
  hedgehog unchanged.
- `world.pak` (`always`): the base, on every device: the species documents, `species/index.json`,
  `species/safari.json`, `species/sounds/`, the food plants' models and the full creature models, species and safari.
- `world.low.pak` (`always`) and `world.quest.pak` (`quest`): layers on top of `world`, holding only the
  `.low.glb` and `.quest.glb` copies under their plain names. A layer may hold only a path the base has.

A `.pak` file is one xz stream of the format 1 container (magic, index, entries), compressed as VoiceLib's packs
are: LZMA2 preset 6 (an 8 MiB dictionary), check CRC64. An app downloads it and unpacks it whole into a folder named
for the pack, once. In `pack.json`, `bytes` and `sha256` are of the `.pak` as downloaded and `unpacked` is the total
of its entries' bytes. `--keep-raw` keeps the uncompressed container beside each as `<pack>.pak.raw`, for
debugging: it is not a release file and `pack.json` does not name it.

The documents and catalogs in the packs are copies whose `https://qrx-pack.apphaus.us/` addresses become
`pack://app/...` or `pack://world/...`; the web copies are not touched. `--check` unpacks every `.pak` (one xz
stream, CRC64, nothing after it), reads the container back, and checks it against `pack.json`; in `app.pak` it
also reads the welcome's copy: no address on the pack's domain, every `pack://app/welcome/...` it names is in
`app.pak`, nothing else under `welcome/`, and its model passes the check above.

`bundles/dist/` is not committed. The script publishes nothing: a release (the files and `pack.json`) is cut by
hand from the Mac, only at the owner's word. There are no GitHub Actions.
