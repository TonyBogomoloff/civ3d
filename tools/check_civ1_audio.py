#!/usr/bin/env python3
"""Check extracted audio against source banks and independent media decoders."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import struct
import subprocess


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_track(item):
    root, track = item
    ogg = root / track["ogg"]
    compressed = root / track["vgm"]
    if sha(ogg) != track["ogg_sha256"] or sha(compressed) != track["vgm_sha256"]:
        raise ValueError(f"Checksum mismatch: {track['id']}")
    b = gzip.decompress(compressed.read_bytes())
    word = lambda offset: struct.unpack_from("<I", b, offset)[0]
    if b[:4] != b"Vgm " or word(4) + 4 != len(b) or word(8) != 0x151 or word(0x50) != 3579545:
        raise ValueError(f"Invalid VGM header: {track['id']}")
    position = 0x34 + word(0x34)
    loop_position = 0x1C + word(0x1C) if word(0x1C) else None
    ticks = writes = 0
    loop_tick = None
    while True:
        if position == loop_position:
            loop_tick = ticks
        op = b[position]
        position += 1
        if op == 0x61:
            ticks += struct.unpack_from("<H", b, position)[0]
            position += 2
        elif op == 0x5A:
            writes += 1
            position += 2
        elif op == 0x66:
            break
        else:
            raise ValueError(f"Unexpected VGM opcode {op:#x}: {track['id']}")
    if ticks != word(0x18) or ticks != track["vgm_frames"] or writes != track["vgm_register_writes"]:
        raise ValueError(f"VGM duration or register count mismatch: {track['id']}")
    if position != 0x14 + word(0x14) or b[position:position + 4] != b"Gd3 ":
        raise ValueError(f"Invalid VGM metadata position: {track['id']}")
    if word(position + 8) + position + 12 != len(b):
        raise ValueError(f"Invalid VGM metadata size: {track['id']}")
    if track["loop_start_frame"] is not None:
        if loop_tick != track["loop_start_frame"] or word(0x20) != ticks - loop_tick:
            raise ValueError(f"Invalid VGM loop: {track['id']}")
    elif loop_position is not None:
        raise ValueError(f"Unexpected VGM loop: {track['id']}")
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                            "stream=codec_name,sample_rate,channels,duration_ts,time_base", "-of", "json", str(ogg)],
                           check=True, capture_output=True, text=True)
    stream = json.loads(probe.stdout)["streams"][0]
    if (stream["codec_name"], int(stream["sample_rate"]), stream["channels"], stream["time_base"], stream["duration_ts"]) != ("vorbis", 44100, 2, "1/44100", track["frames"]):
        raise ValueError(f"Unexpected audio stream: {track['id']}: {stream}")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(ogg), "-f", "null", "-"],
                   check=True, capture_output=True)
    if track["pcm_peak"] <= 0 or track["nonzero_samples"] <= 0:
        raise ValueError(f"Silent render: {track['id']}")
    return track["id"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", type=Path)
    parser.add_argument("game", type=Path)
    args = parser.parse_args()
    manifest_path = args.audio / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    expected_banks = {"ASOUND.CVL", "ISOUND.CVL", "NSOUND.CVL", "RSOUND.CVL", "TSOUND.CVL"}
    if len(manifest["banks"]) != 5 or {b["source"] for b in manifest["banks"]} != expected_banks:
        raise ValueError("Incomplete original sound-driver bank coverage")
    for bank in manifest["banks"]:
        source = args.game / bank["source"]
        if sha(source) != bank["source_sha256"]:
            raise ValueError(f"Changed source driver: {source.name}")
        bank_path = args.audio / bank["file"]
        data = source.read_bytes()
        start, length = bank["data_file_offset"], bank["initialized_bytes_copied"]
        if bank_path.read_bytes() != data[start:start + length] or sha(bank_path) != bank["sha256"]:
            raise ValueError(f"Data-bank mismatch: {source.name}")
    tracks = manifest["tracks"]
    if len(tracks) != 91:
        raise ValueError("The complete AdLib export must contain 91 tracks")
    if len({t["id"] for t in tracks}) != len(tracks):
        raise ValueError("Duplicate track IDs")
    if any(t["limited_at_seconds"] is not None for t in tracks):
        raise ValueError("Some tracks reached the duration guard before ending or looping")
    if {t["command_id"] for t in tracks} != set(range(3, 45)):
        raise ValueError("Incomplete audible command coverage")
    for command in range(5, 19):
        if {t["argument"] for t in tracks if t["command_id"] == command} != {0, 1, 2, 3}:
            raise ValueError(f"Missing anthem arrangement: {command}")
    for command, count in ((33, 7), (35, 2)):
        if {t["rotating_variant"] for t in tracks if t["command_id"] == command} != set(range(1, count + 1)):
            raise ValueError(f"Missing rotating variant: {command}")
    with ThreadPoolExecutor(max_workers=4) as executor:
        checked = list(executor.map(check_track, [(args.audio, t) for t in tracks]))
    receipt = {"manifest_sha256": sha(manifest_path), "checked_tracks": len(checked),
               "source_banks_byte_exact": len(manifest["banks"]), "all_audible_commands_present": True,
               "all_anthem_arrangements_present": True, "all_rotating_variants_present": True,
               "vgm_headers_waits_register_counts_and_loops_valid": True,
               "ogg_stream_metadata_matches_manifest": True, "all_ogg_files_decoded_with_ffmpeg": True,
               "all_renders_non_silent": True, "duration_limited_tracks": [t["id"] for t in tracks if t["limited_at_seconds"] is not None],
               "tracks_with_clipped_pcm_samples": [t["id"] for t in tracks if t["clipped_samples"]]}
    (args.audio / "verification.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(receipt, ensure_ascii=False))


if __name__ == "__main__":
    main()
