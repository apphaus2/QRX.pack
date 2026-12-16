#!/usr/bin/env python3
"""Builds the pack's bundle files (QRX's docs/BUNDLES.md) from this working tree into bundles/dist/.

    python3 -I bundles/build.py [--release N] [--keep-raw]   write the .pak files and pack.json
    python3 -I bundles/build.py --check                      read back what is in bundles/dist/ and check it

Standard library only. It publishes nothing: no git, no network. The web copies are never touched; the documents
and catalogs in the packs are copies in which every https address on the pack's domain becomes a pack address.

A .pak file is one xz stream of the format 1 container (QRX's docs/BUNDLES.md: magic, index, entries); the owner,
2026-12-13: "what if we just unzipped the whole files after we get them, not as requested?", "look at voicelib, it
used a similar zipping" and "no .xz extension, .pak is our extension". Compressed as VoiceLib's packs are: LZMA2,
preset 6 (an 8 MiB dictionary, VoiceLib's DICT_MAX, so a phone decodes it in about 13 MB), check CRC64 (the xz
default, which VoiceLib's decoder, lzma-rust2, reads). An app unpacks each whole into a folder once it has been
downloaded. In pack.json `bytes` and `sha256` are of the .pak as downloaded and `unpacked` is the total of the
entries' bytes. With --keep-raw the uncompressed container is kept beside it as <pack>.pak.raw, for debugging: it
is not a release file and pack.json does not name it.

The packs, one file each, named <pack>.pak (the owner, 2026-12-13); pack.json lists them in this order:
    app          app.pak (need always): the demo glyphs, the TV habitats and their scenery, the welcome's picture,
                 the glyphs' own models and sounds, and the soundscapes: soundscapes/index.json and the files the
                 apps fetch from it (the night beds and the cues; day beds are never fetched, play::ambience::BED_PART)
    world        world.pak (always): the base, on every device: the species documents, species/index.json,
                 species/safari.json, species/sounds/, the food plants' models (models/plant-*.glb, models/bush.glb)
                 and the full creature models, species and safari, under their plain names
    world.low    world.low.pak (always): a layer on top of world: every .low.glb, stored under the plain name
    world.quest  world.quest.pak (quest): a layer on top of world: every .quest.glb, stored under the plain name
Addresses on the pack's domain become pack://app/ or pack://world/ addresses; no packed document keeps an https
address on the pack's domain. A pack://world/ path must be in world itself; the layers hold only copies of paths
world has (the owner: ".low and .quests are layers on top of it").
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
# The .pak writer (docs/BUNDLES.md, "Format 1, as built")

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
    """Reads a .pak as an app would and checks it. Returns (pack, entry count, entries' bytes). Raises on anything
    wrong, bytes after the last entry included (an app's unpack refuses them)."""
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
    return index.get("pack"), len(entries), sum(e["length"] for e in entries)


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
            try:
                raw_size = decompress(path, raw)
                inner, count, unpacked = read_pak(raw)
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
    for key, pak in plan.items():
        contents[key] = {}
        for stored, src in pak["entries"].items():
            full = os.path.join(ROOT, src)
            if src.endswith(".json"):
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
