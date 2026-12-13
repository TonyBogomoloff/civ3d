#!/usr/bin/env python3
"""Extract original Civilization DOS 474.01 tables and text, without running it.

Standard library only. Offsets refer to the unrelocated EXEPACK load module,
not the compressed EXE. The exact input and output hashes are checked first.
Field meanings were checked against sjmelia/civd's matching 474.01 revision;
see the generated manifest and README for provenance and interpretation limits.
"""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import struct


EXE_SHA = "21861cbb5eca78ddf22d7b84219b41a22a1d283c3f7b27f3d1bce98c30eb8e3b"
MODULE_SHA = "014af0a349da959d7f7762f3a15ecaca2e8a31b5b4cb2e82d4c5f31a89384bba"
REVISION = "edb32b495af4acc47c8a9ac4e93b74871f8ab70f"
RECONSTRUCTION = f"https://github.com/sjmelia/civd/blob/{REVISION}/"
TABLES = {
    "terrain": (0x2A432, 24, "12s7b"),
    "terrain_work": (0x2A5FA, 12, "6h"),
    "technologies": (0x2A68A, 72, "20s2b"),
    "technology_ai": (0x2ACBA, 72, "2b"),
    "buildings": (0x2AD4A, 46, "24s3h"),
    "wonder_expiration": (0x2B2AE, 22, "h"),
    "units": (0x2B2DA, 28, "12s11h"),
    "civilizations": (0x2B692, 16, "16s16s16s5h"),
    "city_names": (0x26180, 256, "13s"),
    "historical_rank_names": (0x26E80, 20, "25s"),
    "spiral_x": (0x2BA32, 49, "h"),
    "spiral_y": (0x2BA94, 49, "h"),
    "civilization_colours": (0x2BAF6, 8, "h"),
    "civilization_shadows": (0x2BB06, 8, "h"),
}
UNIT_SPRITES = (
    "settlers warrior spearman swordman musketman rifleman horseman knight "
    "catapult cannon chariot tank mechanizedinfantry artillery fighter bomber "
    "trireme sail frigate ironclad cruiser battleship submarine carrier "
    "transport nuclear diplomat caravan"
).split()
BUILDING_SPRITES = (
    "palace barracks granary temple marketplace library courthouse citywalls "
    "aqueduct bank cathedral university masstransit colosseum factory "
    "manufacturingplant sdidefence recyclingcenter powerplant hydroplant nuclearplant"
).split()
TOKENS = ["$US", "$THEM", "$BUCKS", "$RPLC1", "$RPLC2"]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def unpack_exepack(data):
    """Decode the backwards B0/B2 run stream; do not load or execute x86 code."""
    if sha(data) != EXE_SHA:
        raise ValueError("Expected the original DOS 474.01 CIV.EXE; refusing unknown offsets")
    header = struct.unpack_from("<14H", data)
    start = header[4] * 16
    stub = start + header[11] * 16
    real_ip, real_cs, memory, packed_size, real_sp, real_ss, paragraphs, signature = struct.unpack_from("<8H", data, stub)
    if signature != 0x4252 or memory != 0:
        raise ValueError("Unexpected 16-byte EXEPACK header")
    source = data[start:stub]
    result = bytearray(paragraphs * 16)
    s, d, commands = len(source) - 1, len(result) - 1, 0
    while s >= 0 and source[s] == 0xFF:
        s -= 1
    while True:
        if s < 2:
            raise ValueError("Truncated EXEPACK command")
        op = source[s]
        length = source[s - 1] * 256 + source[s - 2]
        s -= 3
        if length == 0 or length > d + 1:
            raise ValueError("Invalid EXEPACK output range")
        if op & 0xFE == 0xB0:
            if s < 0:
                raise ValueError("Missing EXEPACK fill byte")
            chunk = bytes([source[s]]) * length
            s -= 1
        elif op & 0xFE == 0xB2:
            if length > s + 1:
                raise ValueError("Invalid EXEPACK literal range")
            chunk = source[s - length + 1:s + 1]
            s -= length
        else:
            raise ValueError(f"Unknown EXEPACK command {op:#x}")
        result[d - length + 1:d + 1] = chunk
        d -= length
        commands += 1
        if op & 1:
            break
    if s != d:
        raise ValueError("EXEPACK uncompressed prefix does not align")
    result[:s + 1] = source[:s + 1]
    if sha(result) != MODULE_SHA:
        raise ValueError("Unexpected unpacked module checksum")
    return bytes(result), {
        "sha256": MODULE_SHA, "bytes": len(result), "commands": commands,
        "uncompressed_prefix_bytes": s + 1, "compressed_module_file_offset": start,
        "stub_file_offset": stub, "overlay_file_offset": stub + packed_size,
        "relocations_applied": False, "executed": False,
    }


def cstring(value):
    return value.split(b"\0", 1)[0].decode("cp437")


def source_range(module, offset, length):
    return {"address_space": "unpacked_load_module", "offset": offset,
            "offset_hex": hex(offset), "length": length,
            "sha256": sha(module[offset:offset + length])}


def rows(module, table):
    offset, count, layout = TABLES[table]
    size = struct.calcsize("<" + layout)
    for i in range(count):
        position = offset + i * size
        yield i, struct.unpack_from("<" + layout, module, position), source_range(module, position, size)


def read_strings(module, offset, count):
    result = []
    for i in range(count):
        end = module.index(0, offset)
        result.append({"id": i, "name": cstring(module[offset:end]),
                       "source": source_range(module, offset, end + 1 - offset)})
        offset = end + 1
    return result, offset


def tech_id(raw):
    return raw if 0 <= raw <= 66 else None


def text_links(texts, filename, name, two_pages=False):
    keys = [name.upper()]
    if two_pages:
        keys.append(name.upper() + "2")
    doc = texts[filename]
    return [doc["lookup"][key]["entry_id"] for key in keys if key in doc["lookup"]]


def extract_rules(module, texts):
    rules = {}
    technology_ai = [values for _, values, _ in rows(module, "technology_ai")]
    technologies = []
    for i, (name, p1, p2), source in rows(module, "technologies"):
        name = cstring(name)
        technologies.append({
            "id": i, "name": name,
            "kind": "standard" if i < 67 else "future_repeatable" if i == 71 else "unused",
            "prerequisites_raw": [p1, p2],
            "requires_all_technology_ids": [p for p in (p1, p2) if tech_id(p) is not None],
            "leads_to_technology_ids": [], "unlocks_unit_ids": [], "unlocks_building_ids": [],
            "ai_value_base": technology_ai[i][0], "ai_value_civilized_multiplier": technology_ai[i][1],
            "text_entry_ids": text_links(texts, "BLURB0.TXT", name), "source": source,
            "ai_source": source_range(module, TABLES["technology_ai"][0] + i * 2, 2),
        })
    for item in technologies:
        for parent in item["requires_all_technology_ids"]:
            technologies[parent]["leads_to_technology_ids"].append(item["id"])
    rules["technologies"] = technologies

    units = []
    for i, values, source in rows(module, "units"):
        name = cstring(values[0])
        fields = dict(zip(("obsolete_by_raw", "domain_id", "movement", "fuel_turns", "attack", "defense",
                           "cost_factor", "sight_raw", "capacity", "ai_role_id", "prerequisite_raw"), values[1:]))
        item = {"id": i, "name": name, **fields,
                "domain": ["land", "air", "sea"][fields["domain_id"]],
                "human_shield_cost": fields["cost_factor"] * 10,
                "requires_technology_id": tech_id(fields["prerequisite_raw"]),
                "obsolete_by_technology_id": tech_id(fields["obsolete_by_raw"]),
                "sprite": f"sprites/units/{UNIT_SPRITES[i]}.png",
                "text_entry_ids": text_links(texts, "BLURB2.TXT", name, True), "source": source}
        units.append(item)
        if item["requires_technology_id"] is not None:
            technologies[item["requires_technology_id"]]["unlocks_unit_ids"].append(i)
    rules["units"] = units

    expires = [v[0] for _, v, _ in rows(module, "wonder_expiration")]
    buildings = []
    for i, (raw_name, cost, maintenance, prereq), source in rows(module, "buildings"):
        name = cstring(raw_name)
        item = {"id": i, "name": name,
                "kind": "unused" if i == 0 else "building" if i <= 21 else "spaceship_part" if i <= 24 else "wonder",
                "cost_factor": cost, "human_shield_cost": cost * 10,
                "maintenance_gold_raw": maintenance, "prerequisite_raw": prereq,
                "requires_technology_id": tech_id(prereq),
                "text_entry_ids": text_links(texts, "BLURB1.TXT", name, True), "source": source}
        if i >= 25:
            item.update({"wonder_id": i - 24, "expires_technology_raw": expires[i - 24],
                         "expires_when_any_civilization_knows_technology_id": tech_id(expires[i - 24]),
                         "expiration_source": source_range(module, TABLES["wonder_expiration"][0] + (i - 24) * 2, 2),
                         "sprite": "sprites/wonders/" + re.sub(r"[^a-z0-9]", "", name.lower()) + ".png"})
        elif 1 <= i <= 21:
            item["sprite"] = f"sprites/city-improvements/{BUILDING_SPRITES[i - 1]}.png"
        buildings.append(item)
        if item["requires_technology_id"] is not None:
            technologies[item["requires_technology_id"]]["unlocks_building_ids"].append(i)
    rules["buildings"] = buildings

    terrains = []
    for i, (raw_name, movement, defense, food, shields, trade, f5, tile_code), source in rows(module, "terrain"):
        terrains.append({"id": i, "name": cstring(raw_name), "base_terrain_id": i % 12,
                         "is_resource_variant": i >= 12, "movement_cost": movement,
                         "defense_halves": defense, "defense_multiplier": defense / 2,
                         "base_yield": {"food": food, "shields": shields, "trade": trade},
                         "field5_raw": f5, "map_tile_code": tile_code, "source": source})
    rules["terrain"] = terrains
    tile_ids = {t["map_tile_code"]: t["id"] for t in terrains[:12]}

    def effect(value, resource):
        if value == -1:
            return {"kind": "unavailable"}
        if value < -1:
            return {"kind": "yield_bonus", "resource": resource, "amount": -1 - value}
        return {"kind": "transform_terrain", "map_tile_code": value, "terrain_id": tile_ids[value]}

    rules["terrain_work"] = [
        {"terrain_id": i, "name": terrains[i]["name"], "raw": list(v),
         "irrigation": {"effect": effect(v[0], "food"), "turn_threshold": v[1]},
         "mining": {"effect": effect(v[2], "shields"), "turn_threshold": v[3]},
         "ai_road_flags_raw": list(v[4:]), "source": source}
        for i, v, source in rows(module, "terrain_work")]

    civilizations = []
    for i, (leader, plural, adjective, aggression, expansion, civilized, motif, anthem), source in rows(module, "civilizations"):
        civilizations.append({"id": i, "used": i not in (0, 8), "leader": cstring(leader),
                              "plural_raw": cstring(plural), "adjective": cstring(adjective),
                              "aggression": aggression, "expansion": expansion, "civilized": civilized,
                              "music_short_id": motif, "music_long_id": anthem,
                              "player_slot": i & 7, "source": source})
    rules["civilizations"] = civilizations
    rules["city_names"] = [
        {"id": i, "name": cstring(value[0]).rstrip(), "group": i // 16,
         "ordinal_in_group": i % 16, "source": source}
        for i, value, source in rows(module, "city_names")]
    rules["historical_rank_names"] = [
        {"id": i, "name": cstring(value[0]), "source": source}
        for i, value, source in rows(module, "historical_rank_names")]
    rules["governments"], position = read_strings(module, 0x2A25C, 6)
    rules["trade_goods"], _ = read_strings(module, position, 8)
    for gov, key in zip(rules["governments"], ("ANARCHY", "DESPOTISM", "MONARCHY", "COMMUNISM", "REPUBLIC", "DEMOCRACY")):
        gov["text_entry_ids"] = text_links(texts, "BLURB4.TXT", key, True)
    for table in ("spiral_x", "spiral_y", "civilization_colours", "civilization_shadows"):
        rules[table] = [{"id": i, "value": v[0], "source": source} for i, v, source in rows(module, table)]
    return rules


def presentation(raw):
    """Convenient readable text, separate from the byte-preserving raw_body."""
    template = " ".join(line.strip() for line in raw.splitlines() if line.strip())
    return template, re.sub(r"\^\s*", "\n", template).strip()


def extract_text(path):
    data = path.read_bytes()
    matches = list(re.finditer(rb"(?m)^\*([^\r\n\x1a]+)\r?$", data))
    doc = {"source_file": path.name, "sha256": sha(data), "bytes": len(data),
           "encoding": "cp437", "entries": [], "lookup": {}, "sentinels": []}
    if matches:
        doc["format"] = "indexed_named_sections"
        doc["excluded_binary_prefix_bytes"] = matches[0].start()
        doc["excluded_prefix_sha256"] = sha(data[:matches[0].start()])
        raw_entries = []
        occurrences = Counter()
        for index, match in enumerate(matches):
            key = match[1].decode("cp437")
            occurrences[key.upper()] += 1
            start = match.end() + (1 if data[match.end():match.end() + 1] == b"\n" else 0)
            end = matches[index + 1].start() if index + 1 < len(matches) else len(data)
            raw_entries.append({"id": f"{path.stem}:{key.upper()}:{occurrences[key.upper()]}",
                                "key": key, "occurrence": occurrences[key.upper()],
                                "header_offset": match.start(), "body_offset": start, "body_end": end,
                                "raw_body": data[start:end].decode("cp437")})
        for index, entry in enumerate(raw_entries):
            if entry["key"].upper() == "END":
                doc["sentinels"].append(entry)
                continue
            target = index
            while not raw_entries[target]["raw_body"].strip() and target + 1 < len(raw_entries):
                target += 1
            if raw_entries[target]["key"].upper() == "END":
                raise ValueError(f"Unresolved alias {entry['id']}")
            body = raw_entries[target]["raw_body"]
            if target != index:
                entry["alias_of"] = raw_entries[target]["id"]
            entry["template"], entry["display_text"] = presentation(body)
            entry["placeholders"] = [token for token in TOKENS if token in body]
            doc["entries"].append(entry)
        by_offset = {e["header_offset"]: e for e in doc["entries"]}
        by_key = defaultdict(list)
        for entry in doc["entries"]:
            by_key[entry["key"].upper()].append(entry)
        for key, entries in by_key.items():
            selected, method = entries[0], "first_section_scan"
            # Reproduce the original lookup cache, including duplicate keys.
            query = "*" + key
            slot = sum(ord(char) * i for i, char in enumerate(query)) & 255
            for _ in range(256):
                offset = struct.unpack_from("<H", data, (slot + slot // 32) * 2)[0]
                if offset <= 511 or offset == 0x3030:
                    break
                if offset in by_offset and by_offset[offset]["key"].upper() == key:
                    selected, method = by_offset[offset], "original_cached_offset"
                    break
                slot = (slot + 1) & 255
            doc["lookup"][key] = {"entry_id": selected["id"], "method": method}
        readable = data[matches[0].start():].rstrip(b"\x1a").decode("cp437")
    elif path.name == "STORY.TXT":
        doc["format"] = "underscore_separated_intro_panels"
        markers = list(re.finditer(rb"(?m)^_\r?$", data))
        for i, marker in enumerate(markers):
            start = marker.end() + 1
            end = markers[i + 1].start() if i + 1 < len(markers) else len(data.rstrip(b"\x1a"))
            raw = data[start:end].decode("cp437")
            doc["entries"].append({"id": f"STORY:PANEL:{i + 1}", "panel": i + 1,
                                   "body_offset": start, "body_end": end, "raw_body": raw,
                                   "display_text": raw.replace("\r\n", "\n").strip(), "placeholders": []})
        readable = data.rstrip(b"\x1a").decode("cp437")
    else:
        doc["format"] = "plain_text"
        readable = data.rstrip(b"\x1a").decode("cp437")
        doc["entries"].append({"id": f"{path.stem}:TEXT:1", "body_offset": 0,
                               "body_end": len(data.rstrip(b"\x1a")), "raw_body": readable,
                               "display_text": readable.replace("\r\n", "\n").strip(), "placeholders": []})
    # The readable copy normalizes whitespace; raw_body remains byte-exact.
    readable = "\n".join(line.rstrip() for line in readable.splitlines()).rstrip() + "\n"
    return doc, readable


def embedded_strings(module, exe, overlay_offset):
    """Uncurated candidates, including short UI fragments outside TXT resources."""
    items = []
    for space, data, base in (("unpacked_load_module", module, 0),
                              ("original_exe_overlay", exe[overlay_offset:], overlay_offset)):
        for match in re.finditer(rb"[\x09\x0a\x0d\x20-\x7e]{4,}\x00", data):
            raw = match[0][:-1]
            if len(re.findall(rb"[A-Za-z]", raw)) < 3:
                continue
            items.append({"address_space": space, "offset": base + match.start(),
                          "bytes": len(raw), "text": raw.decode("ascii")})
    return {"status": "unreviewed_candidates", "warning": "May include code false positives, format strings, paths and incomplete message fragments. Not a ready UI catalogue.", "entries": items}


def validate(rules, texts, game, root):
    techs = rules["technologies"]
    state = {}

    def visit(i):
        if state.get(i) == "active":
            raise ValueError("Cycle in technology prerequisites")
        if state.get(i) == "done":
            return
        state[i] = "active"
        for parent in techs[i]["requires_all_technology_ids"]:
            visit(parent)
        state[i] = "done"

    for i in range(67):
        visit(i)
    entries = {e["id"]: e for doc in texts.values() for e in doc["entries"]}
    for doc in texts.values():
        data = (game / doc["source_file"]).read_bytes()
        for entry in doc["entries"]:
            if entry["raw_body"].encode("cp437") != data[entry["body_offset"]:entry["body_end"]]:
                raise ValueError(f"Text round-trip failure: {entry['id']}")
            if "alias_of" in entry and entry["alias_of"] not in entries:
                raise ValueError(f"Missing alias target: {entry['id']}")
        for value in doc["lookup"].values():
            if value["entry_id"] not in entries:
                raise ValueError("Invalid text lookup")
    for records in rules.values():
        for item in records:
            if any(key not in entries for key in item.get("text_entry_ids", [])):
                raise ValueError("Invalid Civilopedia link")
            if "sprite" in item and not (root / item["sprite"]).is_file():
                raise ValueError(f"Missing sprite {item['sprite']}")
    for records, expected in ((techs[:67], 1), (rules["units"], 2), (rules["buildings"][1:], 2)):
        if any(len(r["text_entry_ids"]) != expected for r in records):
            raise ValueError("Incomplete Civilopedia coverage")
    return {"technology_graph_acyclic": True, "text_byte_round_trips": len(entries),
            "civilopedia_links_valid": True, "sprite_links_valid": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("destination", type=Path, help="Existing civ1-original graphics reference directory")
    args = parser.parse_args()
    exe = (args.game / "CIV.EXE").read_bytes()
    module, unpacked = unpack_exepack(exe)
    destination = args.destination / "data"
    texts = {}
    generated = []
    for path in sorted([*args.game.glob("*.TXT"), args.game / "READ.ME"]):
        doc, readable = extract_text(path)
        texts[path.name] = doc
        target = destination / "texts" / (path.name + ".json")
        save_json(target, doc)
        plain = destination / "texts" / (path.name + ".utf8.txt")
        plain.write_text(readable, encoding="utf-8")
        generated.extend((target, plain))
    rules = extract_rules(module, texts)
    checks = validate(rules, texts, args.game, args.destination)
    for name, records in rules.items():
        target = destination / "rules" / (name + ".json")
        save_json(target, {"schema_version": 1, "edition": "DOS 474.01", "records": records})
        generated.append(target)
    strings = embedded_strings(module, exe, unpacked["overlay_file_offset"])
    strings_path = destination / "texts" / "embedded-strings.json"
    save_json(strings_path, strings)
    generated.append(strings_path)
    index = {"schema_version": 1, "edition": "DOS 474.01", "encoding": "UTF-8",
             "placeholder_tokens": TOKENS,
             "sources": [{"file": name, "json": f"texts/{name}.json", "utf8": f"texts/{name}.utf8.txt",
                          "entries": len(doc["entries"]), "format": doc["format"]} for name, doc in texts.items()],
             "welcome_template_entry_id": "KING:INIT:1",
             "intro_panel_entry_ids": [e["id"] for e in texts["STORY.TXT"]["entries"]]}
    index_path = destination / "texts" / "index.json"
    save_json(index_path, index)
    generated.append(index_path)
    manifest = {
        "schema_version": 1, "edition": "DOS 474.01", "source_exe": {"file": "CIV.EXE", "sha256": EXE_SHA, "bytes": len(exe)},
        "unpacked_module": unpacked,
        "interpretation_sources": [RECONSTRUCTION + "VERSIONS.md", RECONSTRUCTION + "src/GAME.C", RECONSTRUCTION + "src/CIV.H", RECONSTRUCTION + "src/MESSAGE.C"],
        "interpretation_note": "civd is a third-party reconstruction, not original MicroProse source. Its published 474.01 executable SHA-256 matches our input. We did not build that project.",
        "tables": {name: {"offset": off, "offset_hex": hex(off), "count": count, "record_size": struct.calcsize("<" + layout), "struct_format": "<" + layout} for name, (off, count, layout) in TABLES.items()},
        "counts": {**{name: len(records) for name, records in rules.items()}, "original_text_files": len(texts),
                   "text_entries": sum(len(d["entries"]) for d in texts.values()),
                   "text_aliases": sum("alias_of" in e for d in texts.values() for e in d["entries"]),
                   "embedded_string_candidates": len(strings["entries"])},
        "checks": checks,
        "outputs": [{"file": str(p.relative_to(destination)), "sha256": sha(p.read_bytes()), "bytes": p.stat().st_size} for p in generated],
    }
    save_json(destination / "manifest.json", manifest)
    print(json.dumps({"destination": str(destination), "counts": manifest["counts"], "checks": checks}, ensure_ascii=False))


if __name__ == "__main__":
    main()
