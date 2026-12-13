#!/usr/bin/env python3
"""Capture Civilization's original AdLib driver and render OGG + lossless VGM.

Requires Unicorn 2.1.4, a C compiler and ffmpeg. The DOS driver runs only in
Unicorn's memory, with no host system calls, files, audio device or hardware IO.
Only its sound entry points are called; CIV.EXE is never run.
"""

import argparse
import array
import ctypes
from concurrent.futures import ProcessPoolExecutor, as_completed
import gzip
import hashlib
import json
import multiprocessing
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import wave


DRIVER_SHA = "8a9b5b097bf7e5d3cf3202c065c58d7a3e2bf1bcf6a1adfebc021e407bec86f9"
RATE = 44100
PIT_CLOCK = 1193182
NORMAL_DIVISOR = 0x4DAE
FAST_MULTIPLIER = 5
TAIL_FRAMES = RATE * 3
NATIONS = "american aztec egyptian zulu french roman russian greek english babylonian chinese mongol indian german".split()
COMMANDS = {3: "title-theme", 4: "world-creation",
            **{5 + i: nation + "-anthem" for i, nation in enumerate(NATIONS)},
            **{19 + i: nation + "-motif" for i, nation in enumerate(NATIONS)},
            33: "audience-interlude", 34: "celebration", 35: "city-growth",
            36: "bad-news", 37: "unit-move", 38: "battle-won-light",
            39: "battle-lost-light", 40: "battle-won-heavy", 41: "battle-lost-heavy",
            42: "nuclear-explosion", 43: "bomber-hit", 44: "city-ambience"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class Driver:
    def __init__(self, path):
        from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_INSN, UC_HOOK_INTR
        import unicorn.x86_const as x86
        self.x86 = x86
        data = path.read_bytes()
        if sha(data) != DRIVER_SHA:
            raise ValueError("Unsupported ASOUND.CVL checksum")
        header = struct.unpack_from("<14H", data)
        self.image = bytearray(data[header[4] * 16:])
        self.load_segment = 0x1000
        code_segment, data_segment, self.data_size, first_slot, slot_count = struct.unpack_from("<5H", self.image, 0x28)
        if (first_slot, slot_count, self.data_size) != (100, 11, 0x76A0):
            raise ValueError("Unexpected AdLib driver header")
        self.cs = code_segment + self.load_segment
        self.ds = data_segment + self.load_segment
        self.slots = struct.unpack_from("<11H", self.image, 0x32)
        for i in range(header[3]):
            offset, segment = struct.unpack_from("<HH", data, header[12] + i * 4)
            position = segment * 16 + offset
            old = struct.unpack_from("<H", self.image, position)[0]
            struct.pack_into("<H", self.image, position, (old + self.load_segment) & 0xFFFF)
        self.uc = Uc(UC_ARCH_X86, UC_MODE_16)
        self.uc.mem_map(0, 0x100000)
        self.uc.mem_write(self.load_segment * 16, bytes(self.image))
        self.frame = 0
        self.events = []
        self.register = 0
        self.timer_status = 0
        input_hook = self.uc.hook_add(UC_HOOK_INSN, self._in, None, 1, 0, x86.UC_X86_INS_IN)
        self.uc.hook_add(UC_HOOK_INSN, self._out, None, 1, 0, x86.UC_X86_INS_OUT)
        self.uc.hook_add(UC_HOOK_INTR, self._interrupt)
        if self.call(100, 0) != 0:
            raise ValueError("The original driver did not detect the emulated AdLib")
        # Subsequent IN instructions are discarded AdLib delay reads. Unicorn's
        # default zero response is identical, without a Python call per read.
        self.uc.hook_del(input_hook)

    def _in(self, uc, port, size, context):
        # The AdLib timer probe is the only supported detected card.
        return self.timer_status if port == 0x388 else 0

    def _out(self, uc, port, size, value, context):
        if size != 1:
            raise ValueError("Unexpected wide hardware write")
        if port == 0x388:
            self.register = value
        elif port == 0x389:
            if self.register == 4:
                self.timer_status = 0xC0 if value == 0x21 else 0
            self.events.append((self.frame, self.register, value))
        elif port not in (0xB8A, 0xB8B, 0x224, 0x225):
            raise ValueError(f"Unexpected hardware port {port:#x}")

    @staticmethod
    def _interrupt(uc, interrupt, context):
        raise ValueError(f"DOS/BIOS interrupt {interrupt:#x} is blocked")

    def call(self, slot, *args):
        x = self.x86
        uc = self.uc
        stack = struct.pack("<" + "H" * (2 + len(args)), 0, 0x9000, *[a & 0xFFFF for a in args])
        uc.mem_write(0x80000 + 0xFF00, stack)
        uc.reg_write(x.UC_X86_REG_SS, 0x8000)
        uc.reg_write(x.UC_X86_REG_SP, 0xFF00)
        uc.reg_write(x.UC_X86_REG_CS, self.cs)
        uc.reg_write(x.UC_X86_REG_IP, self.slots[slot - 100])
        uc.reg_write(x.UC_X86_REG_EFLAGS, 2)
        # An instruction budget bounds malformed calls without creating a
        # wall-clock watchdog thread for every 60 Hz driver invocation.
        uc.emu_start(self.cs * 16 + self.slots[slot - 100], 0x90000, count=2000000)
        if uc.reg_read(x.UC_X86_REG_CS) != 0x9000 or uc.reg_read(x.UC_X86_REG_IP) != 0:
            raise ValueError(f"Driver slot {slot} exceeded its execution budget")
        return uc.reg_read(x.UC_X86_REG_AX)

    def capture(self, command, argument, variant, maximum_seconds):
        # Select rotating alternatives without retaining the preceding voices.
        for _ in range(variant):
            self.call(101, command, argument)
            self.call(101, 0, 0)
        self.call(101, command, argument)
        fast = False
        limit = int(maximum_seconds * PIT_CLOCK / NORMAL_DIVISOR)
        natural = False
        loop_start = None
        states = {}
        tick = 0
        for tick in range(limit):
            self.frame = tick * NORMAL_DIVISOR * RATE // PIT_CLOCK
            request = self.call(103)
            if request == 1:
                fast = True
            elif request == 0xFFFF:
                fast = False
            if fast:
                for part in range(FAST_MULTIPLIER):
                    clocks = tick * NORMAL_DIVISOR + part * (NORMAL_DIVISOR // FAST_MULTIPLIER)
                    self.frame = clocks * RATE // PIT_CLOCK
                    self.call(104)
            if self.call(101, 2, 0) == 0:
                natural = True
                break
            if command < 37:
                # Signed negative repeat operands become very long 16-bit loops.
                state = bytearray()
                for offset in (0x741C, 0x743A, 0x7458, 0x7476, 0x7494, 0x74B2, 0x74D0, 0x74F0, 0x7510):
                    channel = bytearray(self.uc.mem_read(self.ds * 16 + offset, 30))
                    for counter in (22, 24):
                        if struct.unpack_from("<H", channel, counter)[0] >= 0x8000:
                            struct.pack_into("<H", channel, counter, 0xFFFF)
                    state.extend(channel)
                state.extend(self.uc.mem_read(self.ds * 16 + 0x7536, 256))
                state = bytes(state)
                boundary = (tick + 1) * NORMAL_DIVISOR * RATE // PIT_CLOCK
                if state in states and boundary - states[state] >= RATE:
                    loop_start = states[state]
                    break
                states.setdefault(state, boundary)
        end_frame = (tick + 1) * NORMAL_DIVISOR * RATE // PIT_CLOCK
        musical_writes = len(self.events)
        if not natural:
            self.frame = end_frame
            self.call(101, 0, 0)
        return self.events, end_frame + TAIL_FRAMES, {
            "sequence_ticks": tick + 1, "sequence_seconds": round(end_frame / RATE, 6),
            "natural_end": natural,
            "loop_start_frame": loop_start,
            "loop_end_frame": end_frame if loop_start is not None else None,
            "vgm_frames": end_frame if loop_start is not None else end_frame + TAIL_FRAMES,
            "vgm_register_writes": musical_writes if loop_start is not None else len(self.events),
            "limited_at_seconds": None if natural or loop_start is not None else maximum_seconds,
            "tail_seconds": TAIL_FRAMES / RATE,
        }


def vgm(events, total_frames, title, loop_start_frame=None):
    stream = bytearray()
    position = 0
    loop_position = None
    timeline = [*events, (total_frames, None, None)]
    if loop_start_frame is not None:
        timeline.insert(0, (loop_start_frame, None, None))
        timeline.sort(key=lambda event: event[0])
    for frame, reg, value in timeline:
        delay = frame - position
        if delay < 0:
            raise ValueError("Register writes are not chronological")
        while delay:
            step = min(delay, 65535)
            stream.extend(b"\x61" + struct.pack("<H", step))
            delay -= step
        position = frame
        if reg is None and frame == loop_start_frame:
            loop_position = len(stream)
        if reg is not None:
            stream.extend((0x5A, reg, value))
    stream.append(0x66)
    header = bytearray(0x100)
    header[:4] = b"Vgm "
    struct.pack_into("<I", header, 8, 0x151)
    struct.pack_into("<I", header, 0x18, total_frames)
    struct.pack_into("<I", header, 0x34, 0x100 - 0x34)
    struct.pack_into("<I", header, 0x50, 3579545)
    if loop_position is not None:
        struct.pack_into("<I", header, 0x1C, 0x100 + loop_position - 0x1C)
        struct.pack_into("<I", header, 0x20, total_frames - loop_start_frame)
    fields = [title, "", "Sid Meier's Civilization (1991)", "", "IBM PC / AdLib", "", "", "", "1991", "Original ASOUND.CVL capture", "DOS 474.01; original driver, emulated AdLib; standard fallback timer."]
    metadata = ("\0".join(fields) + "\0").encode("utf-16le")
    gd3 = b"Gd3 " + struct.pack("<II", 0x100, len(metadata)) + metadata
    struct.pack_into("<I", header, 0x14, len(header) + len(stream) - 0x14)
    result = header + stream + gd3
    struct.pack_into("<I", result, 4, len(result) - 4)
    return bytes(result)


def build_synth(directory):
    here = Path(__file__).resolve().parent
    library = Path(directory) / "civ1-opl.so"
    subprocess.run(["cc", "-std=c99", "-O2", "-shared", "-fPIC", str(here / "civ1_opl.c"),
                    str(here / "vendor/nuked-opl3/opl3.c"), "-o", str(library)], check=True)
    return library


def load_synth(library):
    lib = ctypes.CDLL(str(library))
    lib.civ_opl_create.argtypes = [ctypes.c_uint]
    lib.civ_opl_create.restype = ctypes.c_void_p
    lib.civ_opl_write.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint]
    lib.civ_opl_generate.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int16), ctypes.c_uint]
    lib.civ_opl_destroy.argtypes = [ctypes.c_void_p]
    return lib


def render(lib, events, total_frames, wav_path):
    chip = lib.civ_opl_create(RATE)
    if not chip:
        raise MemoryError("Could not allocate OPL emulator")
    buffer = (ctypes.c_int16 * (4096 * 2))()
    position = peak = nonzero = clipped = 0
    try:
        with wave.open(str(wav_path), "wb") as output:
            output.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
            for frame, reg, value in [*events, (total_frames, None, None)]:
                remaining = frame - position
                while remaining:
                    count = min(remaining, 4096)
                    lib.civ_opl_generate(chip, buffer, count)
                    raw = ctypes.string_at(buffer, count * 4)
                    samples = array.array("h", raw)
                    peak = max(peak, max(map(abs, samples), default=0))
                    nonzero += sum(s != 0 for s in samples)
                    clipped += sum(s in (-32768, 32767) for s in samples)
                    output.writeframesraw(raw)
                    remaining -= count
                position = frame
                if reg is not None:
                    lib.civ_opl_write(chip, reg, value)
    finally:
        lib.civ_opl_destroy(chip)
    if nonzero == 0:
        raise ValueError("Rendered audio is completely silent")
    return {"pcm_peak": peak, "nonzero_samples": nonzero, "clipped_samples": clipped}


def export_banks(game, destination):
    records = []
    for path in sorted(game.glob("*.CVL")):
        data = path.read_bytes()
        header = struct.unpack_from("<14H", data)
        base = header[4] * 16
        _, segment, declared_size, first, count = struct.unpack_from("<5H", data, base + 0x28)
        offset = base + segment * 16
        bank = data[offset:offset + declared_size]
        target = destination / "banks" / (path.stem + ".data.bin")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(bank)
        records.append({"source": path.name, "source_sha256": sha(data), "source_bytes": len(data),
                        "data_file_offset": offset, "declared_data_bytes_including_bss": declared_size,
                        "initialized_bytes_copied": len(bank), "file": str(target.relative_to(destination)),
                        "sha256": sha(bank), "first_slot": first, "slot_count": count})
    return records


def render_track(job):
    game, destination, library, command, arrangement, variant, maximum_seconds = job
    identifier = f"{command:02d}-{COMMANDS[command]}"
    if 5 <= command <= 18:
        identifier += f"-arrangement-{arrangement}"
    elif command in (33, 35):
        identifier += f"-variant-{variant + 1}"
    driver = Driver(game / "ASOUND.CVL")
    events, frames, capture_info = driver.capture(command, arrangement, variant, maximum_seconds)
    target_vgm = destination / "vgm" / (identifier + ".vgz")
    target_vgm.parent.mkdir(parents=True, exist_ok=True)
    target_vgm.write_bytes(gzip.compress(vgm(events[:capture_info["vgm_register_writes"]], capture_info["vgm_frames"], identifier, capture_info["loop_start_frame"]), mtime=0))
    target_wav = library.parent / (identifier + ".wav")
    stats = render(load_synth(library), events, frames, target_wav)
    target_ogg = destination / "ogg" / (identifier + ".ogg")
    target_ogg.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(target_wav),
                    "-map_metadata", "-1", "-c:a", "libvorbis", "-q:a", "6", str(target_ogg)], check=True)
    target_wav.unlink()
    return {"id": identifier, "command_id": command, "argument": arrangement,
            "rotating_variant": variant + 1 if command in (33, 35) else None,
            "category": "sound_effect" if command >= 37 else "music",
            "sample_rate": RATE, "channels": 2, "frames": frames, "seconds": round(frames / RATE, 6),
            "register_writes": len(events), **capture_info, **stats,
            "vgm": str(target_vgm.relative_to(destination)), "vgm_sha256": sha(target_vgm.read_bytes()),
            "ogg": str(target_ogg.relative_to(destination)), "ogg_sha256": sha(target_ogg.read_bytes())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("destination", type=Path, help="Audio output directory")
    parser.add_argument("--dependency-dir", type=Path, help="Optional directory containing the unicorn Python package")
    parser.add_argument("--commands", type=int, nargs="+", default=list(COMMANDS))
    parser.add_argument("--full-arrangement-only", action="store_true")
    # Layered anthem parts can take over nine minutes to repeat together.
    parser.add_argument("--maximum-seconds", type=int, default=1200)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    if args.workers < 1 or args.maximum_seconds < 1:
        parser.error("workers and maximum-seconds must be positive")
    if args.dependency_dir:
        sys.path.insert(0, str(args.dependency_dir.resolve()))
    import unicorn
    for command in args.commands:
        if command not in COMMANDS:
            parser.error(f"Unsupported command {command}")
    args.destination.mkdir(parents=True, exist_ok=True)
    banks = export_banks(args.game, args.destination)
    records = []
    with tempfile.TemporaryDirectory(prefix="civ1-audio-") as temporary:
        library = build_synth(temporary)
        jobs = []
        for command in args.commands:
            arrangements = range(4) if 5 <= command <= 18 and not args.full_arrangement_only else (3,)
            variants = range(7 if command == 33 else 2 if command == 35 else 1)
            for arrangement in arrangements:
                for variant in variants:
                    jobs.append((args.game, args.destination, library, command, arrangement, variant, args.maximum_seconds))
        # spawn uses pipes and avoids the forkserver's local socket requirement.
        with ProcessPoolExecutor(max_workers=args.workers, mp_context=multiprocessing.get_context("spawn")) as executor:
            futures = [executor.submit(render_track, job) for job in jobs]
            for future in as_completed(futures):
                record = future.result()
                records.append(record)
                print(json.dumps({"completed": len(records), "total": len(jobs), "track": record["id"], "seconds": record["seconds"], "natural_end": record["natural_end"], "loop": record["loop_start_frame"] is not None, "peak": record["pcm_peak"]}), flush=True)
    records.sort(key=lambda r: r["id"])
    manifest = {
        "schema_version": 1, "edition": "DOS 474.01", "audio_rendered": "Original ASOUND.CVL, AdLib / OPL2 mode",
        "original_executable_run": "Only relocated sound-driver entry points inside Unicorn; no DOS/BIOS, filesystem, network or host hardware access",
        "unicorn_version": unicorn.__version__, "nuked_opl3_commit": "765ec962e473aeb767e4cba74ffdc8f588ffbfe8",
        "timer": {"profile": "original standard fallback", "pit_clock_hz": PIT_CLOCK, "normal_divisor": NORMAL_DIVISOR,
                  "fast_multiplier": FAST_MULTIPLIER, "note": "Register writes within one driver call share its timestamp. Hardware-specific retrace calibration and ISA IO delays are not emulated."},
        "formats": {"ogg": "Vorbis quality 6, 44.1 kHz stereo; convenient playback", "vgz": "gzip-compressed VGM 1.51 YM3812 register commands; lossless capture of timestamped commands"},
        "random_effects": "Deterministic original driver PRNG, initialized to its original seed. City ambience and light combat effects can vary with runtime PRNG state; not every random outcome is enumerated.",
        "banks": banks, "tracks": records,
        "counts": {"tracks": len(records), "music": sum(r["category"] == "music" for r in records),
                   "sound_effects": sum(r["category"] == "sound_effect" for r in records), "driver_data_banks": len(banks),
                   "natural_end": sum(r["natural_end"] for r in records), "looped": sum(r["loop_start_frame"] is not None for r in records),
                   "duration_limited": sum(r["limited_at_seconds"] is not None for r in records)},
        "references": ["https://github.com/sjmelia/civd/blob/edb32b495af4acc47c8a9ac4e93b74871f8ab70f/src/ASOUND.ASM",
                       "https://github.com/sjmelia/civd/blob/edb32b495af4acc47c8a9ac4e93b74871f8ab70f/src/TIMER.INC",
                       "https://github.com/nukeykt/Nuked-OPL3/tree/765ec962e473aeb767e4cba74ffdc8f588ffbfe8"]
    }
    save_json(args.destination / "manifest.json", manifest)
    print(json.dumps({"counts": manifest["counts"]}), flush=True)


if __name__ == "__main__":
    main()
