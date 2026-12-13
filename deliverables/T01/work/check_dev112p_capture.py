"""Check ONELAB DEV112P 1DFFT data against its saved run configuration."""

from collections import Counter
import json
from pathlib import Path
import re
import struct
import sys


def read_integer(config, key):
    match = re.search(rb"(?m)^" + key + rb"[ \t]*=[ \t]*(\d+)", config)
    if match is None:
        raise ValueError(f"missing configuration field: {key.decode('ascii')}")
    return int(match[1])


def inspect_capture(config_path, data_path):
    config = config_path.read_bytes()
    if not re.search(rb"(?mi)^DataType[ \t]*=[ \t]*1dfft[ \t]*\r?$", config):
        raise ValueError("saved configuration does not specify 1DFFT")
    bins = read_integer(config, b"1DFFTOutputCols")
    chirps = read_integer(config, b"ChirpsPerFrame")
    chips = read_integer(config, b"ChipCount")
    packet_size = 4 * bins + 8
    unpack_iq = struct.Struct(f">{bins * 2}H")
    data = data_path.read_bytes()
    offset = 0
    unreadable = 0
    non_data_types = Counter()
    channels = Counter()
    invalid_packets = 0
    frame_sizes = []
    frame_keys = set()
    previous_frame = None
    skipped_counters = 0
    duplicate_positions = 0

    while offset < len(data):
        start = data.find(b"ICLH", offset)
        if start == -1 or start + 12 > len(data):
            unreadable += len(data) - offset
            break
        unreadable += start - offset
        length = int.from_bytes(data[start + 4:start + 6], "little")
        payload_end = start + 8 + length
        if data[payload_end:payload_end + 4] != b"ICLT":
            unreadable += 4
            offset = start + 4
            continue
        offset = payload_end + 4
        kind = data[start + 6]
        if kind != 0:
            non_data_types[kind] += 1
            continue

        packet = memoryview(data)[start + 8:payload_end]
        if len(packet) != packet_size or packet[0] != 0xAA or packet[-1] != 0x55:
            invalid_packets += 1
            continue
        tag, high, low = packet[1:4]
        if (tag >> 4) & 7 != 3 or ((high & 7) << 8) + low != bins + 1:
            invalid_packets += 1
            continue
        expected_checksum = int.from_bytes(packet[-4:-2], "big")
        if sum(unpack_iq.unpack_from(packet, 4)) & 0xFFFF != expected_checksum:
            invalid_packets += 1
            continue
        chip = packet[-2] & 3
        rx = tag >> 7
        chirp = (((high >> 3) & 1) << 8) | ((tag & 15) << 4) | (high >> 4)
        frame = packet[-2] >> 4
        if previous_frame is not None and frame != previous_frame:
            frame_sizes.append(len(frame_keys))
            frame_keys.clear()
            skipped_counters += ((frame - previous_frame) % 16) - 1
        previous_frame = frame
        key = chip, rx, chirp
        if key in frame_keys:
            duplicate_positions += 1
        frame_keys.add(key)
        channels[f"chip{chip}/rx{rx}"] += 1
    if frame_keys:
        frame_sizes.append(len(frame_keys))

    expected_positions = chips * 2 * chirps
    return {
        "bytes": len(data),
        "bins": bins,
        "expected_chirps": chirps,
        "validated_packets": sum(channels.values()),
        "packets_by_channel": channels,
        "invalid_data_packets": invalid_packets,
        "bytes_outside_wrappers": unreadable,
        "non_data_wrappers": non_data_types,
        "frame_groups": len(frame_sizes),
        "groups_with_expected_packet_positions": frame_sizes.count(expected_positions),
        "partial_groups": len(frame_sizes) - frame_sizes.count(expected_positions),
        "first_and_last_group_positions": [frame_sizes[0], frame_sizes[-1]] if frame_sizes else [],
        "counter_skips_within_modulo16": skipped_counters,
        "duplicate_positions": duplicate_positions,
    }


if __name__ == "__main__":
    print(json.dumps(inspect_capture(*map(Path, sys.argv[1:])), ensure_ascii=False, indent=2))
