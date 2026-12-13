#!/usr/bin/env python3
"""Decode Civilization DOS PIC files and crop original sprites without retouching.

Requires Pillow. LZW/RLE adapted from civ-clone/civ1-asset-extractor (MIT);
see vendor/civ1-asset-extractor/LICENSE and ORIGIN.txt for attribution.
"""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct

from PIL import Image, ImageDraw, ImageFont


VENDOR = Path(__file__).parent / "vendor" / "civ1-asset-extractor"
EGA = [
    (0, 0, 0), (0, 0, 170), (0, 170, 0), (0, 170, 170),
    (170, 0, 0), (170, 0, 170), (170, 85, 0), (170, 170, 170),
    (85, 85, 85), (85, 85, 255), (85, 255, 85), (85, 255, 255),
    (255, 85, 85), (255, 85, 255), (255, 255, 85), (255, 255, 255),
]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def chunks(data):
    offset = 0
    while offset < len(data):
        if offset + 4 > len(data):
            raise ValueError(f"Truncated chunk header at {offset}")
        kind, length = struct.unpack_from("<2sH", data, offset)
        offset += 4
        if offset + length > len(data):
            raise ValueError(f"Truncated {kind!r} chunk")
        yield kind, data[offset:offset + length]
        offset += length


def palette_from(data):
    for kind, body in chunks(data):
        if kind != b"M0":
            continue
        first, last = body[:2]
        if first > last or len(body) != 2 + 3 * (last - first + 1):
            raise ValueError("Invalid VGA palette")
        values = [tuple(body[i:i + 3]) for i in range(2, len(body), 3)]
        if any(c > 63 for rgb in values for c in rgb):
            raise ValueError("Unexpected VGA component above 63")
        return first, values
    return None


def lzw_codes(data, max_bits):
    """The MicroProse stream grows at 256, 768, ... codes, then resets."""
    if not 9 <= max_bits <= 12:
        raise ValueError(f"Unsupported LZW width: {max_bits}")
    reservoir = count = decoded = 0
    width, threshold = 9, 256
    for byte in data:
        reservoir |= byte << count
        count += 8
        while count >= width:
            code = reservoir & ((1 << width) - 1)
            reservoir >>= width
            count -= width
            yield code
            decoded += 1
            if decoded == threshold:
                decoded = 0
                threshold *= 2
                width += 1
                if width > max_bits:
                    width, threshold = 9, 256


def decompress(data, max_bits, expected):
    dictionary = None
    output = bytearray()
    last = 0
    escaped = False
    for code in lzw_codes(data, max_bits):
        if dictionary is None or next_index == 1 << max_bits:
            dictionary = {i: bytes([i]) for i in range(256)}
            next_index = 257
            if code >= 256:
                raise ValueError("Invalid first LZW code")
            entry = dictionary[code]
        else:
            if code == next_index:
                entry = previous + previous[:1]
            elif code in dictionary:
                entry = dictionary[code]
            else:
                raise ValueError(f"Invalid LZW dictionary index: {code}")
            dictionary[next_index] = previous + entry[:1]
            next_index += 1
        previous = entry
        for byte in entry:
            if escaped:
                if byte == 0:
                    output.append(0x90)
                    last = 0x90
                else:
                    output.extend([last] * (byte - 1))
                escaped = False
            elif byte == 0x90:
                escaped = True
            else:
                output.append(byte)
                last = byte
            if len(output) > expected:
                raise ValueError(f"Image exceeds expected {expected} bytes")
    if escaped or len(output) != expected:
        raise ValueError(f"Decoded {len(output)} bytes, expected {expected}")
    return bytes(output)


def decode_pic(path):
    data = path.read_bytes()
    colour_data = palette_from(data)
    for kind, body in chunks(data):
        if kind not in (b"X0", b"X1"):
            continue
        if len(body) < 5:
            raise ValueError("Missing image header")
        width, height, max_bits = struct.unpack_from("<HHB", body)
        if not (0 < width <= 4096 and 0 < height <= 4096):
            raise ValueError("Invalid image dimensions")
        packed_width = width if kind == b"X0" else (width + 1) // 2
        pixels = decompress(body[5:], max_bits, packed_width * height)
        if kind == b"X1":
            rows = []
            for y in range(height):
                row = pixels[y * packed_width:(y + 1) * packed_width]
                expanded = bytes(v for byte in row for v in (byte & 15, byte >> 4))
                rows.append(expanded[:width])
            pixels = b"".join(rows)
        palette = [(0, 0, 0)] * 256
        if colour_data is None:
            if kind != b"X1":
                raise ValueError("No palette for VGA image")
            palette[:16] = EGA
            palette_source = "standard EGA preview; source has no embedded palette"
        else:
            first, values = colour_data
            if any(not first <= index < first + len(values) for index in pixels):
                raise ValueError("Pixel references an undefined palette entry")
            palette[first:first + len(values)] = [tuple(v * 4 for v in rgb) for rgb in values]
            palette_source = "embedded M0; 6-bit VGA components multiplied by 4"
        image = Image.frombytes("P", (width, height), pixels)
        image.putpalette([v for rgb in palette for v in rgb])
        return image, {"width": width, "height": height, "encoding": kind.decode(),
                       "palette": palette_source, "pixels_sha256": hashlib.sha256(pixels).hexdigest()}
    raise ValueError("No image chunk")


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def preview_grid(entries, path, title, columns=5, width=200, height=170, max_scale=8):
    rows = (len(entries) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * width + 32, rows * height + 72), "#202124")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=13)
    draw.text((16, 16), title, fill="#e5e7eb", font=ImageFont.load_default(size=18))
    for i, (name, image) in enumerate(entries):
        x, y = 16 + (i % columns) * width, 54 + (i // columns) * height
        scale = max(1, min(max_scale, (width - 16) // image.width, (height - 36) // image.height))
        thumb = image.convert("RGB").resize((image.width * scale, image.height * scale), Image.Resampling.NEAREST)
        sheet.paste(thumb, (x, y))
        draw.text((x, y + height - 27), name, fill="#c3c8d1", font=font)
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)


def extract(game, output):
    output.mkdir(parents=True, exist_ok=True)
    source_files = [{"file": p.name, "bytes": p.stat().st_size, "sha256": sha256(p)}
                    for p in sorted(game.iterdir()) if p.is_file()]
    manifest = {
        "source_page": "https://www.old-games.ru/game/download/12.html",
        "download_page": "https://www.old-games.ru/game/download/get.php?fileid=10752&modal=1",
        "edition": "DOS 474.01; original four 720 KiB floppy images, as labelled by Old-Games.RU",
        "downloaded_on": "2026-12-13",
        "source_files": source_files,
        "colour_conversion": "VGA RGB6 * 4, preserving original palette indices in full PNG sheets",
        "images": [], "sprites": [], "palettes": [], "excluded_modern_overlays": [],
    }
    archive = game.parent / "Sid_Meiers_Civilization_IMA.rar"
    if archive.exists():
        manifest["archive"] = {"file": archive.name, "bytes": archive.stat().st_size, "sha256": sha256(archive)}
    manifest["disks"] = [{"file": p.name, "bytes": p.stat().st_size, "sha256": sha256(p)}
                         for p in sorted((game.parent / "disks").glob("*.ima"))]
    images = {}
    for path in sorted(game.glob("*.PIC")):
        image, info = decode_pic(path)
        name = f"images/{path.stem}.png"
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        image.save(target)
        images[path.name] = image
        manifest["images"].append({"source": path.name, "file": name, "sha256": sha256(target), **info})
    for path in sorted(game.glob("*.PAL")):
        result = palette_from(path.read_bytes())
        if result is None:
            raise ValueError(f"Missing palette in {path}")
        first, rgb6 = result
        colours = [{"index": first + i, "rgb6": rgb, "rgb8": [v * 4 for v in rgb]}
                   for i, rgb in enumerate(rgb6)]
        name = f"palettes/{path.stem}.json"
        write_json(output / name, colours)
        manifest["palettes"].append({"source": path.name, "file": name, "colours": len(colours)})
    spec = json.loads((VENDOR / "extract-data.json").read_text())
    for source, groups in spec["files"].items():
        sheet = images[source].convert("RGB")
        for prefix, parents in groups.items():
            for parent in parents:
                for child in parent["contents"]:
                    params = {**spec["defaults"], **parent, **child}
                    name = prefix + params["name"]
                    if params.get("overlay"):
                        manifest["excluded_modern_overlays"].append(name)
                        continue
                    x, y, w, h = [params[key] for key in ("x", "y", "width", "height")]
                    if x < 0 or y < 0 or x + w > sheet.width or y + h > sheet.height:
                        raise ValueError(f"Crop out of bounds: {source}:{name}")
                    relative = Path("sprites") / f"{name}.png"
                    if relative.is_absolute() or ".." in relative.parts:
                        raise ValueError("Unsafe crop filename")
                    target = output / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    sheet.crop((x, y, x + w, y + h)).save(target)
                    manifest["sprites"].append({"source": source, "file": relative.as_posix(),
                                                "rect": [x, y, w, h], "sha256": sha256(target)})
    manifest["counts"] = {"source_files": len(source_files), "images": len(images),
                          "sprites": len(manifest["sprites"]), "palettes": len(manifest["palettes"])}
    manifest["sprite_categories"] = dict(sorted(Counter(Path(s["file"]).parts[1] for s in manifest["sprites"]).items()))
    manifest["sprite_policy"] = "Exact opaque RGB crops; original backdrops retained; overlays excluded"
    manifest["crop_definitions"] = {"repository": "https://github.com/civ-clone/civ1-asset-extractor",
                                    "commit": "1b28963c249091c4fa0bd1bb2e68de5577bfb7a2"}
    write_json(output / "manifest.json", manifest)
    terrain = []
    for name in ("desert", "plains", "grassland", "forest", "hills", "mountains", "tundra", "arctic", "swamp", "jungle", "ocean"):
        candidates = sorted((output / "sprites" / "terrain").glob(f"{name}*.png"))
        if candidates:
            terrain.append((name, Image.open(candidates[0])))
    preview_grid(terrain, output / "previews" / "terrain.png", "Civilization 1991 - original terrain (nearest-neighbour x8)", columns=6)
    unit_entries = [(p.stem, Image.open(p)) for p in sorted((output / "sprites" / "units").glob("*.png")) if not p.stem.startswith("combat")]
    preview_grid(unit_entries, output / "previews" / "units.png", "Civilization 1991 - original units", columns=7, width=150, height=130, max_scale=5)
    for source in ("TER257.PIC", "SP257.PIC", "SP299.PIC"):
        images[source].resize((1280, 800), Image.Resampling.NEAREST).save(output / "previews" / f"{Path(source).stem}-4x.png")
    print(json.dumps(manifest["counts"], ensure_ascii=False))
    print(json.dumps(manifest["sprite_categories"], ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path, help="Directory with original DOS files")
    parser.add_argument("output", type=Path, help="Directory for PNG and JSON files")
    args = parser.parse_args()
    extract(args.game, args.output)
