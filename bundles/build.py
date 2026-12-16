#!/usr/bin/env python3
"""Builds the pack's bundle files (QRX's docs/CORE.md, "Bundles") from this working tree into bundles/dist/.

    python3 -I bundles/build.py [--release N] [--keep-raw]   write the .pak files and pack.json
    python3 -I bundles/build.py --check                      read back what is in bundles/dist/ and check it

Standard library only. It publishes nothing: no git, no network. The web copies are never touched; the documents
and catalogs in the packs are copies in which every https address on the pack's domain becomes a pack address.

A .pak file is one xz stream of the format 1 container (QRX's docs/CORE.md, "Format 1": magic, index, entries); the owner,
2026-12-13: "what if we just unzipped the whole files after we get them, not as requested?", "look at voicelib, it
used a similar zipping" and "no .xz extension, .pak is our extension". Compressed as VoiceLib's packs are: LZMA2,
preset 6 (an 8 MiB dictionary, VoiceLib's DICT_MAX, so a phone decodes it in about 13 MB), check CRC64 (the xz
default, which VoiceLib's decoder, lzma-rust2, reads). An app unpacks each whole into a folder once it has been
downloaded. In pack.json `bytes` and `sha256` are of the .pak as downloaded and `unpacked` is the total of the
entries' bytes. With --keep-raw the uncompressed container is kept beside it as <pack>.pak.raw, for debugging: it
is not a release file and pack.json does not name it.

The packs, one file each, named <pack>.pak (the owner, 2026-12-13); pack.json lists them in this order:
    app          app.pak (need always): the demo glyphs, the TV habitats and their scenery, the welcome's picture,
                 the glyphs' own models and sounds, the soundscapes: soundscapes/index.json and the files the
                 apps fetch from it (the night beds and the cues; day beds are never fetched, play::ambience::BED_PART),
                 and the welcome's creature under welcome/ (see WELCOME), so the welcome runs with app.pak alone
    world       world.pak (always): the base, on every device: the species documents, species/index.json,
                 species/safari.json, species/sounds/, the food plants' models (models/plant-*.glb, models/bush.glb)
                 and the full creature models, species and safari, under their plain names
    world.low    world.low.pak (always): a layer on top of world: every .low.glb, stored under the plain name
    world.quest  world.quest.pak (quest): a layer on top of world: every .quest.glb, stored under the plain name
Addresses on the pack's domain become pack://app/ or pack://world/ addresses; no packed document keeps an https
address on the pack's domain. A pack://world/ path must be in world itself; the layers hold only copies of paths
world has (the owner: ".low and .quests are layers on top of it").

The welcome's creature (WELCOME; the owner, 2026-12-16: "copy the 'welcome' creature to the App.pak") is a
self-contained copy in app.pak, beside the hedgehog world keeps as a species, so a device can run the welcome before
it has downloaded world: welcome/thornback-hedgehog.json, the species document in which every address on the pack's
domain is a pack://app/welcome/<file name> address, and every file it names, under welcome/. The list of files is
read from the document, never written here; a source may be swapped (the model is the .quest.glb, one plain glTF
every device reads, since the app pack has no layers), and the stored model must use none of QUEST_UNREADABLE and
carry everything inside it. An address the copy cannot place, a $ref, or a pack address in the source fails the
build. world's entries are not changed by it. --check reads the copy back out of app.pak.
"""

import argparse
import glob
import hashlib
import json
import lzma
import os
import re
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "bundles", "dist")
WEB = "https://qrx-pack.apphaus.us/"
MAGIC = b"QRXPAK1\n"
MAX_INDEX = 16 * 1024 * 1024
CHUNK = 1 << 20
# The compression, as VoiceLib's packs (its core/vl-core/src/models/packed.rs): xz, LZMA2 preset 6 (8 MiB dictionary),
# CRC64. Python's lzma is single-threaded and writes one block, so the same input gives the same bytes.
XZ_PRESET = 6
XZ_CHECK = lzma.CHECK_CRC64

# Model extensions a Quest cannot read (CLAUDE.md, Gotchas): a world model with no .quest copy must not use them.
QUEST_UNREADABLE = {"EXT_meshopt_compression", "KHR_draco_mesh_compression", "KHR_mesh_quantization"}


class BuildError(Exception):
    pass


# ---------------------------------------------------------------------------------------------------------------
# What goes where


def files(pattern):
    """The files under ROOT matching a glob, as sorted pack paths."""
    out = []
    for p in glob.glob(os.path.join(ROOT, pattern)):
        if os.path.isfile(p):
            out.append(os.path.relpath(p, ROOT).replace(os.sep, "/"))
    return sorted(out)


def plain_name(path):
    """species/models/alley-cat.low.glb -> species/models/alley-cat.glb (and .quest.glb likewise)."""
    for tail in (".low.glb", ".quest.glb"):
        if path.endswith(tail):
            return path[: -len(tail)] + ".glb"
    return path


def is_copy(path):
    return path.endswith(".low.glb") or path.endswith(".quest.glb")


PACKS = ("app", "world", "world.low", "world.quest")  # pack.json's order; one file each, <pack>.pak
SOUND_INDEX = "soundscapes/index.json"
# The bed that plays at every hour is the night's; day beds are never fetched (core: play::ambience::BED_PART).
SOUND_BEDS = ("night",)


def sound_files():
    """soundscapes/index.json and the files the apps fetch from it: each biome's night bed and every cue. The core
    resolves a file against the index's own folder (it ignores the index's `base`), so a file is soundscapes/<file>."""
    with open(os.path.join(ROOT, SOUND_INDEX), "rb") as f:
        index = json.loads(f.read().decode("utf-8"))
    out = [SOUND_INDEX]
    for biome in index.get("biomes", []):
        for part in SOUND_BEDS:
            bed = (biome.get("beds") or {}).get(part)
            if bed and bed.get("file"):
                out.append("soundscapes/" + bed["file"])
        for cue in biome.get("cues", []):
            if cue.get("file"):
                out.append("soundscapes/" + cue["file"])
    return sorted(set(out))


# The welcome's creature, copied whole into app.pak (the docstring says why). The document is stored as <folder><its
# file name>. Every address on the pack's domain in it names a file stored as <folder><the address's file name>,
# read from `sources` when the address's path is a key there and from that path itself otherwise; the copy names it
# as pack://<pack>/<folder><file name>. Nothing else is listed here: the files come from the document.
WELCOME = {
    "pack": "app",
    "folder": "welcome/",
    "document": "species/creatures/thornback-hedgehog.json",
    "sources": {
        # One model for every device, under the plain name (the app pack has no layers): the Quest's copy, plain glTF.
        "species/models/thornback-hedgehog.glb": "species/models/thornback-hedgehog.quest.glb",
    },
}
# A string in a copied document that ends so is taken for a file reference: it must be an address on the pack's domain.
FILE_TAIL = re.compile(r"\.(json|glb|gltf|bin|wav|mp3|ogg|m4a|png|jpe?g|webp|ktx2|mp4|onnx)$", re.IGNORECASE)


def welcome_copy():
    """The welcome's copy as (stored path of its document, {stored path: source path} of the files it names,
    {https address: pack address}). Raises on anything the copy cannot place."""
    folder, pack = WELCOME["folder"], WELCOME["pack"]
    src_doc = WELCOME["document"]
    with open(os.path.join(ROOT, src_doc), "rb") as f:
        doc = json.loads(f.read().decode("utf-8"))
    doc_stored = folder + os.path.basename(src_doc)
    problems = []
    addresses = []

    def walk(value, field):
        if isinstance(value, dict):
            for k, v in value.items():
                if k == "$ref":
                    problems.append(f"{field}.$ref: {v!r} (a fragment the copy would have to carry)")
                walk(v, k)
        elif isinstance(value, list):
            for v in value:
                walk(v, field)
        elif isinstance(value, str):
            if value.startswith(WEB):
                addresses.append((field, value))
            elif "qrx-pack.apphaus.us" in value:
                problems.append(f"{field}: the pack's domain inside a longer string: {value!r}")
            elif value.lower().startswith("pack:"):
                problems.append(f"{field}: a pack address in the source: {value!r}")
            elif FILE_TAIL.search(value):
                problems.append(f"{field}: {value!r} looks like a file the copy does not place")

    walk(doc, None)
    files_ = {}
    mapping = {}
    used = set()
    for field, value in addresses:
        path = value[len(WEB):]
        if "?" in path or "#" in path or path == "" or path.endswith("/"):
            problems.append(f"{field}: {value} is not one file")
            continue
        src = WELCOME["sources"].get(path, path)
        used.add(path)
        stored = folder + path.rsplit("/", 1)[-1]
        if not valid_path(stored) or is_copy(stored) or stored == doc_stored:
            problems.append(f"{field}: {value} cannot be stored as {stored}")
            continue
        if not os.path.isfile(os.path.join(ROOT, src)):
            problems.append(f"{field}: {value}: its source {src} is not in the tree")
            continue
        if files_.get(stored, src) != src:
            problems.append(f"{field}: {stored} comes from both {files_[stored]} and {src}")
            continue
        files_[stored] = src
        mapping[value] = f"pack://{pack}/{stored}"
    for path in sorted(set(WELCOME["sources"]) - used):
        problems.append(f"WELCOME's sources names {path}, which the document does not")
    if not files_:
        problems.append("the document names no file on the pack's domain")
    if problems:
        raise BuildError(f"the welcome's copy of {src_doc}:\n    " + "\n    ".join(problems))
    return doc_stored, files_, mapping


def sources():
    """Each pak's entries as {stored path: source path}, built from the tree. Fails on a stored path with two sources."""
    creature_models = [p for p in files("species/models/*.glb") + files("species/safari/*/*.glb")]
    plain_creature = [p for p in creature_models if not is_copy(p)]
    low = [p for p in creature_models if p.endswith(".low.glb")]
    quest = [p for p in creature_models if p.endswith(".quest.glb")]

    world_base = (
        files("species/creatures/*.json")
        + ["species/index.json", "species/safari.json"]
        + files("species/sounds/*")
        # The food plants (care::food: models/plant-<id>.glb) and the bush every kind with no model is drawn as.
        + files("models/plant-*.glb")
        + ["models/bush.glb"]
    )
    app = (
        files("glyphs/*.json")
        + files("glyphs/*/*.json")
        + files("habitats/*.json")
        + files("images/*")
        + files("sounds/*")
        + [p for p in files("models/*.glb") if not p.startswith("models/plant-") and p != "models/bush.glb"]
        + sound_files()
    )

    paks = {
        "app": ("app", "always", app),
        "world": ("world", "always", world_base + plain_creature),
        "world.low": ("world.low", "always", low),
        "world.quest": ("world.quest", "quest", quest),
    }
    out = {}
    problems = []
    for key, (pack, need, paths) in paks.items():
        entries = {}
        for src in paths:
            if not os.path.isfile(os.path.join(ROOT, src)):
                problems.append(f"{key}: {src} is not in the tree")
                continue
            stored = plain_name(src)
            if stored in entries:
                problems.append(f"{key}: {stored} comes from both {entries[stored]} and {src}")
                continue
            entries[stored] = src
        out[key] = {"pack": pack, "need": need, "entries": entries}
    # The welcome's copy, stored where WELCOME says and not under the source's name.
    doc_stored, welcome_files, mapping = welcome_copy()
    target = out[WELCOME["pack"]]["entries"]
    for stored, src in [(doc_stored, WELCOME["document"])] + sorted(welcome_files.items()):
        if stored in target:
            problems.append(f"{WELCOME['pack']}: {stored} comes from both {target[stored]} and the welcome's copy")
            continue
        target[stored] = src
    out[WELCOME["pack"]]["welcome"] = {"document": doc_stored, "files": welcome_files, "mapping": mapping}
    # The layers hold only copies of what the base has.
    for key in ("world.low", "world.quest"):
        for stored, src in out[key]["entries"].items():
            if stored not in out["world"]["entries"]:
                problems.append(f"{key}: {src} is a copy of {stored}, which world does not have")
    if problems:
        raise BuildError("two sources, a missing source or a copy with no base:\n  " + "\n  ".join(problems))
    return out


# ---------------------------------------------------------------------------------------------------------------
# Rewriting the documents' addresses


class Rewriter:
    def __init__(self, world_paths, app_paths):
        self.world = world_paths  # the base's stored paths: a pack://world/ address must be one of them
        self.app = app_paths
        self.counts = {}  # (kind of document, field, pack) -> n
        self.left = []  # https addresses on the pack's domain left in a packed document
        self.embedded = []  # the domain inside a longer string
        self.missing = []  # (document, field, address) whose path is in no pak of its pack

    def pack_of(self, path):
        if path.startswith("soundscapes/"):
            return "app"
        if path in self.app:
            return "app"
        if path in self.world or plain_name(path) in self.world:
            return "world"
        if path == "" or path.endswith("/"):
            if any(p.startswith(path) for p in self.world):
                return "world"
            if any(p.startswith(path) for p in self.app):
                return "app"
        # Not in any pak: classify by place so the address still says which pack it means, and report it.
        if path.startswith(("species/", "models/plant-")) or path == "models/bush.glb":
            return "world"
        return "app"

    def address(self, value, doc, kind, field):
        if not value.startswith(WEB):
            if WEB in value or "qrx-pack.apphaus.us" in value:
                self.embedded.append((doc, field, value))
            return value
        path = value[len(WEB):]
        if "?" in path or "#" in path:
            self.left.append((doc, field, value))
            return value
        pack = self.pack_of(path)
        plain = plain_name(path)
        names = self.app if pack == "app" else self.world
        if plain.endswith("/") or plain == "":
            found = any(p.startswith(plain) for p in names)
        else:
            found = plain in names
        if not found:
            self.missing.append((doc, field, f"pack://{pack}/{plain}"))
        key = (kind, field, pack)
        self.counts[key] = self.counts.get(key, 0) + 1
        return f"pack://{pack}/{plain}"

    def walk(self, value, doc, kind, field=None):
        if isinstance(value, dict):
            return {k: self.walk(v, doc, kind, k) for k, v in value.items()}
        if isinstance(value, list):
            return [self.walk(v, doc, kind, field) for v in value]
        if isinstance(value, str):
            return self.address(value, doc, kind, field)
        return value


def kind_of(path):
    if path.startswith("species/creatures/"):
        return "species document"
    if path in ("species/index.json", "species/safari.json"):
        return path
    if path.startswith("glyphs/creature-"):
        return "glyph creature"
    if path.startswith("glyphs/bodies/"):
        return "glyph body"
    if path.startswith("glyphs/minds/"):
        return "glyph mind"
    if path.startswith("glyphs/"):
        return "glyph"
    if path.startswith("habitats/"):
        return "habitat"
    if path == SOUND_INDEX:
        return path
    return "other"


def dump(value):
    """Compact, stable JSON (keys in the document's own order, which is the file's)."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def find_https(value, doc, out, field=None):
    if isinstance(value, dict):
        for k, v in value.items():
            find_https(v, doc, out, k)
    elif isinstance(value, list):
        for v in value:
            find_https(v, doc, out, field)
    elif isinstance(value, str) and value.startswith(WEB):
        out.append((doc, field, value))


# ---------------------------------------------------------------------------------------------------------------
# Checks beyond the addresses


def glb_extensions(path):
    with open(path, "rb") as f:
        head = f.read(20)
        if len(head) < 20 or head[:4] != b"glTF":
            return None
        n = struct.unpack("<I", head[12:16])[0]
        return set(json.loads(f.read(n)).get("extensionsUsed", []))


def welcome_model_problems(data, name):
    """What is wrong with a model in the welcome's copy, which every device reads under its plain name: not a
    binary glTF, an extension a Quest cannot read, or a buffer or image kept outside the file."""
    if len(data) < 20 or data[:4] != b"glTF":
        return [f"{name}: not a binary glTF"]
    n = struct.unpack("<I", data[12:16])[0]
    gltf = json.loads(data[20:20 + n])
    out = []
    bad = (set(gltf.get("extensionsUsed", [])) | set(gltf.get("extensionsRequired", []))) & QUEST_UNREADABLE
    if bad:
        out.append(f"{name}: uses {sorted(bad)}, which a Quest cannot read")
    for kind in ("buffers", "images"):
        for item in gltf.get(kind, []):
            if "uri" in item:
                out.append(f"{name}: {kind} names {item['uri'][:60]!r} outside the file")
    return out


def check_welcome(raw, entries, base):
    """Reads the welcome's copy back out of the app pak (an unpacked container) and checks it. Returns a summary."""
    folder, pack = WELCOME["folder"], WELCOME["pack"]
    rows = {e["path"]: e for e in entries}

    def entry(path):
        e = rows[path]
        with open(raw, "rb") as f:
            f.seek(base + e["offset"])
            return f.read(e["length"])

    doc_stored = folder + os.path.basename(WELCOME["document"])
    if doc_stored not in rows:
        raise BuildError(f"{pack}.pak: no {doc_stored}")
    doc = json.loads(entry(doc_stored).decode("utf-8"))
    problems = []
    named = set()

    def walk(value, field):
        if isinstance(value, dict):
            for k, v in value.items():
                walk(v, k)
        elif isinstance(value, list):
            for v in value:
                walk(v, field)
        elif isinstance(value, str):
            if "qrx-pack.apphaus.us" in value:
                problems.append(f"{field}: an address on the pack's domain: {value}")
            elif value.lower().startswith("pack:"):
                prefix = f"pack://{pack}/{folder}"
                if not value.startswith(prefix):
                    problems.append(f"{field}: {value} is not a {prefix} address")
                elif value[len(f"pack://{pack}/"):] not in rows:
                    problems.append(f"{field}: {value} is not in {pack}.pak")
                else:
                    named.add(value[len(f"pack://{pack}/"):])

    walk(doc, None)
    if not named:
        problems.append("names no file of its own")
    for path in sorted(named):
        if path.endswith(".glb"):
            problems.extend(welcome_model_problems(entry(path), path))
    strays = sorted(p for p in rows if p.startswith(folder) and p != doc_stored and p not in named)
    if strays:
        problems.append(f"{folder} holds files the copy does not name: {', '.join(strays)}")
    if problems:
        raise BuildError(f"{pack}.pak: the welcome's copy {doc_stored}:\n    " + "\n    ".join(problems))
    return f"{doc_stored} names {len(named)} files, all in {pack}.pak: " + ", ".join(sorted(named))


def relative_refs(docs, world, app):
    sound = app
    """Relative references the apps resolve against a document's own address or its base; those not in any pak.
    The soundscape index's day beds are left out on purpose and reported apart (see build)."""
    out = []
    soundscapes = docs.get(SOUND_INDEX)
    if soundscapes is not None:
        for biome in soundscapes.get("biomes", []):
            for part, bed in (biome.get("beds") or {}).items():
                if part in SOUND_BEDS and "soundscapes/" + bed.get("file", "") not in sound:
                    out.append((SOUND_INDEX, f"{biome.get('id')}.beds.{part}", "soundscapes/" + bed.get("file", "")))
            for cue in biome.get("cues", []):
                if "soundscapes/" + cue.get("file", "") not in sound:
                    out.append((SOUND_INDEX, f"{biome.get('id')}.cues.{cue.get('id')}", "soundscapes/" + cue.get("file", "")))
    index = docs.get("species/index.json")
    if index is not None:
        for s in index.get("species", []):
            for field in ("document", "model"):
                p = "species/" + s.get(field, "")
                if p not in world:
                    out.append(("species/index.json", f"{s.get('id')}.{field}", p))
            for name, rel in (s.get("sounds") or {}).items():
                if "species/" + rel not in world:
                    out.append(("species/index.json", f"{s.get('id')}.sounds.{name}", "species/" + rel))
    safari = docs.get("species/safari.json")
    if safari is not None:
        for s in safari.get("sightings", []):
            if s.get("model") not in world:
                out.append(("species/safari.json", f"{s.get('id')}.model", s.get("model")))

    def refs(value, doc):
        if isinstance(value, dict):
            for k, v in value.items():
                if k == "$ref" and isinstance(v, str) and "://" not in v:
                    p = os.path.normpath(os.path.join(os.path.dirname(doc), v.split("#")[0])).replace(os.sep, "/")
                    if p not in app:
                        out.append((doc, "$ref", p))
                else:
                    refs(v, doc)
        elif isinstance(value, list):
            for v in value:
                refs(v, doc)

    for doc, value in docs.items():
        if doc.startswith("glyphs/"):
            refs(value, doc)
    return out


# ---------------------------------------------------------------------------------------------------------------
# The .pak writer (QRX's docs/CORE.md, "Format 1")

PATH_RULE = re.compile(r"^[^/]+(/[^/]+)*$")


def valid_path(path):
    return bool(PATH_RULE.match(path)) and all(part not in (".", "..") for part in path.split("/"))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(CHUNK)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def write_pak(target, pack, entries):
    """entries: {path: bytes | source file}. Writes target atomically and returns its byte count and sha256."""
    rows = []
    offset = 0
    for path in sorted(entries, key=lambda p: p.encode("utf-8")):
        if not valid_path(path):
            raise BuildError(f"{pack}: not a pack path: {path!r}")
        item = entries[path]
        if isinstance(item, bytes):
            length, digest = len(item), hashlib.sha256(item).hexdigest()
        else:
            length, digest = os.path.getsize(item), sha256_file(item)
        rows.append({"path": path, "offset": offset, "length": length, "stored": length, "storage": "raw", "sha256": digest})
        offset += length
    index = json.dumps({"format": 1, "pack": pack, "entries": rows}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(index) > MAX_INDEX:
        raise BuildError(f"{pack}: index is {len(index)} bytes, over 16 MiB")
    tmp = target + ".tmp"
    whole = hashlib.sha256()
    size = 0
    with open(tmp, "wb") as out:

        def put(b):
            nonlocal size
            out.write(b)
            whole.update(b)
            size += len(b)

        put(MAGIC)
        put(struct.pack("<I", len(index)))
        put(index)
        for row in rows:
            item = entries[row["path"]]
            if isinstance(item, bytes):
                put(item)
            else:
                with open(item, "rb") as f:
                    while True:
                        b = f.read(CHUNK)
                        if not b:
                            break
                        put(b)
    os.replace(tmp, target)
    return size, whole.hexdigest(), len(rows), offset


def compress(source, target):
    """Writes source as one xz stream at target, atomically. Returns its byte count and sha256."""
    tmp = target + ".tmp"
    packer = lzma.LZMACompressor(format=lzma.FORMAT_XZ, check=XZ_CHECK, preset=XZ_PRESET)
    whole = hashlib.sha256()
    size = 0
    with open(source, "rb") as f, open(tmp, "wb") as out:

        def put(b):
            nonlocal size
            if b:
                out.write(b)
                whole.update(b)
                size += len(b)

        while True:
            b = f.read(CHUNK)
            if not b:
                break
            put(packer.compress(b))
        put(packer.flush())
    os.replace(tmp, target)
    return size, whole.hexdigest()


def decompress(source, target):
    """Unpacks an xz file to target, refusing anything but one stream with a CRC64 check. Returns the raw size."""
    unpacker = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
    size = 0
    with open(source, "rb") as f, open(target, "wb") as out:
        while True:
            b = f.read(CHUNK)
            if not b:
                break
            if unpacker.eof:
                raise BuildError(f"{source}: bytes after the xz stream")
            raw = unpacker.decompress(b)
            out.write(raw)
            size += len(raw)
    if not unpacker.eof:
        raise BuildError(f"{source}: the xz stream ends early")
    if unpacker.unused_data:
        raise BuildError(f"{source}: bytes after the xz stream")
    if unpacker.check != XZ_CHECK:
        raise BuildError(f"{source}: xz check {unpacker.check}, expected CRC64")
    return size


# ---------------------------------------------------------------------------------------------------------------
# The reader for --check, written apart from the writer


def read_pak(path):
    """Reads a .pak as an app would and checks it. Returns (pack, entry count, entries' bytes, the entries, the
    offset of the first entry's bytes). Raises on anything wrong, bytes after the last entry included (an app's
    unpack refuses them)."""
    total = os.path.getsize(path)
    with open(path, "rb") as f:
        magic = f.read(8)
        if magic != MAGIC:
            raise BuildError(f"{path}: wrong magic {magic!r}")
        raw = f.read(4)
        if len(raw) != 4:
            raise BuildError(f"{path}: no index length")
        (n,) = struct.unpack("<I", raw)
        if n > MAX_INDEX:
            raise BuildError(f"{path}: index length {n} over 16 MiB")
        text = f.read(n)
        if len(text) != n:
            raise BuildError(f"{path}: index runs past the end")
        index = json.loads(text.decode("utf-8"))
        if index.get("format") != 1:
            raise BuildError(f"{path}: unknown format {index.get('format')!r}")
        base = 12 + n
        entries = index.get("entries")
        if not isinstance(entries, list):
            raise BuildError(f"{path}: no entries")
        last = None
        spans = []
        for e in entries:
            p = e.get("path")
            if not isinstance(p, str) or not valid_path(p):
                raise BuildError(f"{path}: bad path {p!r}")
            key = p.encode("utf-8")
            if last is not None and key <= last:
                raise BuildError(f"{path}: entries not sorted or not unique at {p}")
            last = key
            if e.get("storage") != "raw":
                raise BuildError(f"{path}: {p} stored as {e.get('storage')!r}")
            off, length, stored = e.get("offset"), e.get("length"), e.get("stored")
            if not all(isinstance(x, int) and x >= 0 for x in (off, length, stored)) or stored != length:
                raise BuildError(f"{path}: {p} has bad offset or lengths")
            if base + off + stored > total:
                raise BuildError(f"{path}: {p} runs past the end of the file")
            if not re.fullmatch(r"[0-9a-f]{64}", str(e.get("sha256"))):
                raise BuildError(f"{path}: {p} has a bad sha256")
            spans.append((off, off + stored, p))
            f.seek(base + off)
            h = hashlib.sha256()
            left = stored
            while left:
                b = f.read(min(CHUNK, left))
                if not b:
                    raise BuildError(f"{path}: {p} short read")
                h.update(b)
                left -= len(b)
            if h.hexdigest() != e["sha256"]:
                raise BuildError(f"{path}: {p} sha256 does not match")
        spans.sort()
        for a, b in zip(spans, spans[1:]):
            if b[0] < a[1]:
                raise BuildError(f"{path}: {a[2]} and {b[2]} overlap")
        end = base + max((s[1] for s in spans), default=0)
        if end != total:
            raise BuildError(f"{path}: {total - end} bytes after the last entry")
    return index.get("pack"), len(entries), sum(e["length"] for e in entries), entries, base


def check():
    manifest_path = os.path.join(DIST, "pack.json")
    with open(manifest_path, "rb") as f:
        manifest = json.loads(f.read())
    if manifest.get("format") != 1 or not isinstance(manifest.get("release"), int):
        raise BuildError("pack.json: format or release wrong")
    if list(manifest.get("packs", {})) != list(PACKS):
        raise BuildError(f"pack.json: packs are {list(manifest.get('packs', {}))}, expected {list(PACKS)}")
    name_rule = re.compile(r"^[A-Za-z0-9._-]+\.pak$")
    total = raw_total = 0
    for pack, items in manifest["packs"].items():
        for item in items:
            name = item["file"]
            if not name_rule.match(name):
                raise BuildError(f"pack.json: bad file name {name!r}")
            if item.get("need") not in ("always", "hires", "quest"):
                raise BuildError(f"pack.json: {name} has need {item.get('need')!r}")
            path = os.path.join(DIST, name)
            size = os.path.getsize(path)
            if size != item["bytes"]:
                raise BuildError(f"{name}: {size} bytes, pack.json says {item['bytes']}")
            if sha256_file(path) != item["sha256"]:
                raise BuildError(f"{name}: sha256 differs from pack.json")
            raw = path + ".check.tmp"
            welcome = None
            try:
                raw_size = decompress(path, raw)
                inner, count, unpacked, entries, base = read_pak(raw)
                if pack == WELCOME["pack"]:
                    welcome = check_welcome(raw, entries, base)
            finally:
                if os.path.exists(raw):
                    os.remove(raw)
            if inner != pack:
                raise BuildError(f"{name}: its index names pack {inner!r}, pack.json lists it under {pack!r}")
            if unpacked != item.get("unpacked"):
                raise BuildError(f"{name}: entries hold {unpacked} bytes, pack.json says unpacked {item.get('unpacked')!r}")
            total += size
            raw_total += raw_size
            print(f"  ok  {name:24} {pack:12} {count:5} entries  {mb(raw_size)} raw  {mb(size)} xz")
            if welcome:
                print(f"  ok  the welcome's copy: {welcome}")
    print(f"  all files match pack.json; {mb(raw_total)} raw, {mb(total)} xz in all")


# ---------------------------------------------------------------------------------------------------------------


def mb(n):
    return f"{n / 1e6:9.2f} MB"


def build(release, keep_raw=False):
    plan = sources()
    world = set(plan["world"]["entries"])  # the base: the layers hold only copies of its paths (checked in sources)
    app = set(plan["app"]["entries"])
    rewriter = Rewriter(world, app)

    # The documents: parse, rewrite, serialize. Everything else is copied as it is.
    contents = {}
    docs = {}
    welcome = plan[WELCOME["pack"]]["welcome"]
    for key, pak in plan.items():
        contents[key] = {}
        for stored, src in pak["entries"].items():
            full = os.path.join(ROOT, src)
            if key == WELCOME["pack"] and stored == welcome["document"]:
                # The welcome's copy: its own addresses (welcome_copy placed every one), not world's.
                with open(full, "rb") as f:
                    value = json.loads(f.read().decode("utf-8"))
                mapping = welcome["mapping"]

                def swap(v):
                    if isinstance(v, dict):
                        return {k: swap(x) for k, x in v.items()}
                    if isinstance(v, list):
                        return [swap(x) for x in v]
                    return mapping.get(v, v) if isinstance(v, str) else v

                new = swap(value)
                contents[key][stored] = dump(new)
                count_key = ("welcome copy", "(all)", WELCOME["pack"])
                rewriter.counts[count_key] = rewriter.counts.get(count_key, 0) + len(mapping)
                left = []
                find_https(new, stored, left)
                rewriter.left.extend(left)
            elif src.endswith(".json"):
                with open(full, "rb") as f:
                    value = json.loads(f.read().decode("utf-8"))
                new = rewriter.walk(value, src, kind_of(src))
                docs[src] = value
                contents[key][stored] = dump(new)
                left = []
                find_https(new, src, left)
                rewriter.left.extend(left)
            else:
                contents[key][stored] = full

    errors = []
    if rewriter.left:
        errors.append("addresses left on the pack's domain:\n    " + "\n    ".join(f"{d} {k}: {v}" for d, k, v in rewriter.left))
    if rewriter.embedded:
        errors.append("the pack's domain inside a longer string:\n    " + "\n    ".join(f"{d} {k}: {v}" for d, k, v in rewriter.embedded))

    # A base model with no .quest copy is what a Quest falls back to (and a low copy with none, which a Quest with
    # "Hi-res creatures" off reads first): it must be one the Quest can read.
    quest_paths = set(plan["world.quest"]["entries"])
    for key in ("world", "world.low"):
        for stored, src in plan[key]["entries"].items():
            if stored.endswith(".glb") and stored not in quest_paths:
                ext = glb_extensions(os.path.join(ROOT, src))
                if ext is None:
                    errors.append(f"{src}: not a binary glTF")
                elif ext & QUEST_UNREADABLE:
                    errors.append(f"{src}: has no .quest copy and uses {sorted(ext & QUEST_UNREADABLE)}")
    # The welcome's models: one file a model for every device, a Quest included.
    for stored, src in welcome["files"].items():
        if stored.endswith(".glb"):
            with open(os.path.join(ROOT, src), "rb") as f:
                errors.extend(welcome_model_problems(f.read(), f"{stored} (from {src})"))

    if errors:
        raise BuildError("\n  ".join(errors))

    warnings = []
    for doc, field, addr in rewriter.missing:
        warnings.append(f"{doc} {field}: {addr} is in no pak")
    for doc, field, p in relative_refs(docs, world, app):
        warnings.append(f"{doc} {field}: relative reference {p} is in no pak")
    soundscapes = docs.get(SOUND_INDEX, {})
    day_beds = sum(1 for b in soundscapes.get("biomes", []) for part in (b.get("beds") or {}) if part not in SOUND_BEDS)
    if day_beds:
        warnings.append(
            f"{SOUND_INDEX}: its {day_beds} day beds are not in app.pak (never fetched: play::ambience::BED_PART is "
            "the night's); the packed index still names them, relative"
        )
    calls = sum(len(b.get("calls") or []) for b in soundscapes.get("biomes", []))
    if calls:
        warnings.append(
            f"{SOUND_INDEX}: {calls} relative `calls` entries (species/sounds/...) left as they are; the core does not "
            "read them, and against the index's folder they would not resolve to species/sounds/"
        )
    index = docs.get("species/index.json", {})
    copies = sum(1 for s in index.get("species", []) for f in ("quest", "low") if f in s)
    if copies:
        warnings.append(
            f"species/index.json: {copies} relative `quest` and `low` fields name .quest.glb/.low.glb files, which "
            "no pak holds under that name (left as they are; the core reads only `document` from the index)"
        )
    plain_models = [p for p in plan["world"]["entries"] if p.startswith("species/") and p.endswith(".glb")]
    no_low = sorted(p for p in plain_models if p not in plan["world.low"]["entries"])
    no_quest = sorted(p for p in plain_models if p not in plan["world.quest"]["entries"])
    if no_low:
        warnings.append(f"{len(no_low)} creature models have no low copy (safari's: {sum(1 for p in no_low if p.startswith('species/safari/'))}): a device with \"Hi-res creatures\" off draws the full model from world")
    if no_quest:
        warnings.append(f"{len(no_quest)} creature models have no .quest copy: " + ", ".join(no_quest))
    unref_plants = files("models/plants/*.glb")
    if unref_plants:
        warnings.append(f"models/plants/ ({len(unref_plants)} files, Grok's plant meshes) is in no pak: nothing in the apps names it")

    # Write.
    os.makedirs(DIST, exist_ok=True)
    for name in os.listdir(DIST):
        if name.endswith((".pak", ".pak.tmp", ".pak.raw", ".pak.raw.tmp", ".pak.xz", ".check.tmp")) or name == "pack.json":
            os.remove(os.path.join(DIST, name))
    manifest = {"format": 1, "release": release, "packs": {pack: [] for pack in PACKS}}
    rows = []
    for key in PACKS:
        pak = plan[key]
        # One file a pack, named for it, with no release number (the owner, 2026-12-13): the app tells files apart
        # by pack.json's hash. The container is written to <pack>.pak.raw, then compressed whole into <pack>.pak.
        bare = os.path.join(DIST, f"{key}.pak.raw")
        name = f"{key}.pak"
        raw_size, _, count, unpacked = write_pak(bare, pak["pack"], contents[key])
        size, digest = compress(bare, os.path.join(DIST, name))
        if not keep_raw:
            os.remove(bare)
        manifest["packs"][pak["pack"]].append(
            {"file": name, "need": pak["need"], "bytes": size, "sha256": digest, "unpacked": unpacked})
        rows.append((name, pak["pack"], pak["need"], count, raw_size, size))
    with open(os.path.join(DIST, "pack.json.tmp"), "wb") as f:
        f.write(json.dumps(manifest, indent=2).encode("utf-8") + b"\n")
    os.replace(os.path.join(DIST, "pack.json.tmp"), os.path.join(DIST, "pack.json"))

    # Report.
    print(f"release {release}, into {os.path.relpath(DIST, ROOT)}/")
    print(f"  {'file':24} {'pack':12} {'need':7} {'':5}          {'raw':>12}  {'xz':>12}")
    for name, pack, need, count, raw_size, size in rows:
        print(f"  {name:24} {pack:12} {need:7} {count:5} entries  {mb(raw_size)}  {mb(size)}  ({size / max(raw_size, 1):.0%})")
    raw_total, total = sum(r[4] for r in rows), sum(r[5] for r in rows)
    print(f"  {'in all':46} {sum(r[3] for r in rows):5} entries  {mb(raw_total)}  {mb(total)}  ({total / max(raw_total, 1):.0%})")
    print("addresses rewritten (kind of document, field, pack: count):")
    for (kind, field, pack), n in sorted(rewriter.counts.items()):
        print(f"  {kind:24} {str(field):10} pack://{pack:6} {n}")
    sound_files_in = [p for p in plan["app"]["entries"] if p.startswith("soundscapes/")]
    print(f"soundscapes in app.pak: {SOUND_INDEX}, {sum(1 for p in sound_files_in if '/beds/' in p)} night beds, "
          f"{sum(1 for p in sound_files_in if '/cues/' in p)} cues")
    print(f"the welcome's copy in {WELCOME['pack']}.pak:")
    for stored, src in [(welcome["document"], WELCOME["document"])] + sorted(welcome["files"].items()):
        print(f"  {stored:40} from {src}")
    print(f"warnings ({len(warnings)}):")
    for w in warnings:
        print("  " + w)


def main():
    parser = argparse.ArgumentParser(description="Build the pack's .pak files and pack.json into bundles/dist/.")
    parser.add_argument("--release", type=int, default=1, help="the release number n (default 1)")
    parser.add_argument("--keep-raw", action="store_true",
                        help="keep the uncompressed container beside each .pak as <pack>.pak.raw (for debugging; not a release file)")
    parser.add_argument("--check", action="store_true", help="read back bundles/dist/ and check it against pack.json")
    args = parser.parse_args()
    if args.release < 1:
        parser.error("--release must be 1 or more")
    try:
        if args.check:
            check()
        else:
            build(args.release, args.keep_raw)
    except BuildError as e:
        print(f"build.py: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
