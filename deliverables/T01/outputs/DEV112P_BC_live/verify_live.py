"""Verify the B-to-C stream using an existing clean ONELAB capture and its NPZ."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shutil
import struct
import sys
from tempfile import TemporaryDirectory
from threading import Event
import time

import numpy as np

from dev112p_live import FrameAssembler, Observation, Profile, decode_arrays, follow_frames, produce


def append(path, data):
    with path.open("ab") as stream:
        stream.write(data)


def write_source(folder, ini):
    folder.mkdir()
    shutil.copyfile(ini, folder / ini.name)
    dat = folder / "RadarData_1.dat"
    dat.touch()
    return dat


def await_event(path, event, timeout=4):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        if path.exists() and f'"event":"{event}"' in path.read_text(encoding="utf-8"):
            return
        time.sleep(0.025)
    raise AssertionError(f"Timeout waiting for {event}")


def compare_growing_capture(root, ini, data, npz):
    output = root / "stream"
    source = root / "source"
    dat = write_source(source, ini)
    stop = Event()
    with ThreadPoolExecutor(max_workers=2) as pool:
        producer = pool.submit(produce, source, output, "T01_verify", stop)
        consumer = follow_frames(output, start_timeout_s=3)
        try:
            append(dat, data[:32_768])
            first = pool.submit(next, consumer).result(timeout=4)
            assert first["frame_id"] == 0 and not (output / "summary.json").exists()
            assert dat.stat().st_size < len(data)
            append(dat, data[32_768:])
        finally:
            stop.set()
        summary = producer.result(timeout=12)
    session = json.loads((output / "session.json").read_text(encoding="utf-8"))
    backlog_events = []
    rows = list(follow_frames(output, on_backlog=backlog_events.append))
    assert [evt["event"] for evt in backlog_events] == ["consumer_backlog", "consumer_caught_up"]
    assert (output / "source.dat").read_bytes() == data
    with np.load(npz, allow_pickle=False) as archived:
        expected = {name: archived[name] for name in archived.files}
    assert len(rows) == len(expected["frame_ids"]) == summary["frames"]
    for index, frame in enumerate(rows):
        iq, mask = decode_arrays(frame, session)
        assert frame["frame_id"] == expected["frame_ids"][index]
        assert frame["device_frame_id"] == expected["device_frame_ids"][index]
        assert frame["timestamp"] == expected["nominal_time_s"][index]
        assert np.array_equal(iq, expected["raw_data"][index])
        assert np.array_equal(mask, expected["valid_chirps"][index])
    return summary


def four_frame_groups(data, profile):
    groups = []
    cursor = 0
    while cursor < len(data):
        size, kind = struct.unpack_from("<HB", data, cursor + 4)
        end = cursor + 8 + size
        if kind == 0:
            counter = data[end - 2] >> 4
            if not groups or counter != groups[-1][0]:
                groups.append((counter, []))
            groups[-1][1].append(data[cursor:end + 4])
        cursor = end + 4
    for index in range(len(groups) - 3):
        candidate = groups[index:index + 4]
        if [counter for counter, _ in candidate] == [15, 0, 1, 2] and all(
            len(frames) == profile.positions for _, frames in candidate
        ):
            return [frames for _, frames in candidate]
    raise AssertionError("Capture needs a complete 15, 0, 1, 2 counter sequence")


def check_integrity_faults(ini, data):
    profile = Profile.from_ini(ini.read_bytes())
    group15, group0, _, group2 = four_frame_groups(data, profile)
    corrupted = bytearray(group2[0])
    corrupted[12] ^= 1
    stream = b"".join([*group15, *group0, corrupted, group2[2], *group2[2:]])
    frames, events = [], []
    parser = FrameAssembler(profile, "T01_faults", frames.append,
                            lambda kind, **info: events.append((kind, info)))
    for start in range(0, len(stream), 37):
        parser.feed(stream[start:start + 37], Observation.now())
    parser.finish()
    assert [frame["device_frame_id"] for frame in frames] == [15, 0, 2]
    assert [frame["frame_id"] for frame in frames] == [0, 1, 2]
    assert frames[-1]["timestamp"] == 3 * profile.frame_period_s
    assert frames[-1]["valid_chirp_count"] == profile.positions - 2
    assert frames[-1]["integrity_status"] == "partial"
    assert parser.counts["invalid_packets"] == parser.counts["duplicate_packets"] == 1
    assert parser.counts["minimum_missing_groups"] == 1
    assert [kind for kind, _ in events].count("counter_gap") == 1


def check_stall_and_restart(root, ini, data):
    output = root / "restart-stream"
    source = root / "restart-source"
    dat = write_source(source, ini)
    stop = Event()
    append(dat, data[:2_000])
    events = output / "events.ndjson"
    with ThreadPoolExecutor(max_workers=1) as pool:
        producer = pool.submit(produce, source, output, "T01_restart", stop,
                               poll_s=0.01, stall_s=0.25, group_timeout_s=0.1)
        try:
            await_event(events, "source_stalled")
            append(dat, data[2_000:32_768])
            await_event(events, "source_resumed")
            dat.write_bytes(b"")
            summary = producer.result(timeout=4)
        finally:
            stop.set()
    assert summary["reason"] == "source_replaced_or_truncated"
    assert summary["events"]["group_timeout"] >= 1
    next_output = root / "new-session"
    append(dat, data)
    produce(source, next_output, "T01_restart_2", Event(), replay=True)
    first = next(follow_frames(next_output))
    assert (first["recording_id"], first["frame_id"], first["timestamp"]) == ("T01_restart_2", 0, 0.0)


def main():
    source, npz = map(Path, sys.argv[1:])
    ini = source / "FILE_Radar_Config.ini"
    data = (source / "RadarData_1.dat").read_bytes()
    with TemporaryDirectory(dir=Path.cwd(), prefix="bc_verify_") as folder:
        root = Path(folder)
        summary = compare_growing_capture(root, ini, data, npz)
        check_integrity_faults(ini, data)
        check_stall_and_restart(root, ini, data)
    print(json.dumps({"growing_input_matches_npz": summary["frames"], "counts": summary["counts"],
                      "fault_paths": ["chunk_splits", "checksum", "duplicate", "missing_group",
                                      "mod16_wrap", "consumer_backlog", "source_stall_resume",
                                      "group_timeout", "truncation_new_session"]}, indent=2))


if __name__ == "__main__":
    main()
