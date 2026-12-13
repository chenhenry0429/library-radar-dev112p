import unittest

from live_monitor import (ROOT, DEMO, LiveMonitor, load_metadata, posture_demo, posture_policy,
                          load_recorded_rows,
                          posture_review, read_json, validate_config)


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.config = validate_config(read_json(ROOT / "offline_config.json"))

    def test_p01_recomputed_with_c(self):
        result = posture_review.review("t01-p01")
        self.assertEqual(result, posture_review.read_review(posture_review.RECORDINGS["t01-p01"]))
        self.assertEqual(len(result["frames"]), 840)
        self.assertTrue(any(row["pose"] == "backward" for row in result["frames"]))
        summary = posture_review.summary("t01-p01")
        self.assertNotIn("frames", summary)
        self.assertEqual(summary["m2_counts"], {"waiting": 125, "collecting": 151, "evaluated": 564})
        self.assertEqual(summary["posture_mode"], "disabled")

    def test_rejected_recordings(self):
        for name in posture_review.RECORDINGS.keys() - {"t01-p01"}:
            with self.subTest(name=name):
                frames = posture_review.review(name)["frames"]
                self.assertTrue(all(f["pose"] in {"unknown", "not_applicable"} for f in frames))
                self.assertTrue(all("reminder" not in f for f in frames))

    def test_demo_reminder_clears(self):
        demo = posture_demo(self.config)
        self.assertEqual((demo["posture_mode"], demo["source_kind"]), ("demo", "synthetic"))
        frames = demo["frames"]
        self.assertTrue(all("posture_confidence" in f and "calibration_status" in f for f in frames))
        self.assertNotIn("reference", {f["posture"] for f in frames})
        first = next(i for i, row in enumerate(frames) if row["reminder"] == "reminded")
        self.assertEqual(frames[first]["posture"], "forward")
        self.assertEqual(frames[first]["elapsed"], self.config["remind_after_s"])
        self.assertTrue(any(f["reminder"] != "reminded" for f in frames[first+1:]))

    def test_snapshot_filters_extensions(self):
        prefix = str(DEMO).removesuffix("_result.csv")
        meta, algo, _ = load_metadata(prefix + "_meta.json", prefix + "_algorithm.json", replay=True)
        algo["capabilities"].update(posture=False, posture_semantics="M2", tracking=True)
        monitor = LiveMonitor(meta, algo, self.config, replay_rows=[])
        monitor.worker = True
        self.assertEqual(monitor.snapshot()["capabilities"], ["presence"])
        algo["capabilities"]["posture"] = True
        monitor = LiveMonitor(meta, algo, self.config, replay_rows=[])
        monitor.worker = True
        self.assertEqual(monitor.snapshot()["capabilities"], ["presence", "posture"])

    def test_live_disabled_even_with_posture_flag(self):
        prefix = str(DEMO).removesuffix("_result.csv")
        meta, algo, period = load_metadata(prefix + "_meta.json", prefix + "_algorithm.json", replay=True)
        meta["source_kind"] = "measured"
        monitor = LiveMonitor(meta, algo, self.config)
        rows = load_recorded_rows(DEMO, algo, period)
        monitor.push(rows[0])
        self.assertEqual(monitor.snapshot()["evidence"]["posture"], "not_applicable")
        occupied = dict(rows[300], frame_id=1, timestamp=0.1)
        for pose in ("upright", "reference", "forward", "backward"):
            with self.assertRaisesRegex(ValueError, "未开放"):
                monitor.push(dict(occupied, posture=pose))
        monitor.push(dict(occupied, posture="unknown", calibration_status="uncalibrated",
                          posture_confidence=None), m2_status="evaluated")
        snap = monitor.snapshot()
        self.assertEqual(snap["m2_status"], "evaluated")
        self.assertEqual(snap["posture_mode"], "disabled")
        self.assertEqual(snap["capabilities"], ["presence"])
        self.assertEqual(snap["state"]["posture_state"], "unknown")
        self.assertIsNone(snap["evidence"]["posture_confidence"])
        self.assertEqual(snap["evidence"]["calibration_status"], "uncalibrated")

    def test_real_replay_cannot_trigger_reminders(self):
        prefix = str(DEMO).removesuffix("_result.csv")
        meta, algo, period = load_metadata(prefix + "_meta.json", prefix + "_algorithm.json", replay=True)
        meta["source_kind"] = "measured"
        monitor = LiveMonitor(meta, algo, self.config, replay_rows=[])
        monitor.worker = True
        for row in load_recorded_rows(DEMO, algo, period)[:301]:
            monitor.push(row)
        snap = monitor.snapshot()
        self.assertEqual(snap["state"]["occupancy_state"], "in_use")
        self.assertEqual(snap["evidence"]["posture"], "unknown")
        self.assertFalse(any(e["event_type"] == "reminder" for e in snap["events"]))

    def test_trial_replay_and_toggle(self):
        from live_monitor import trial_replay
        data = trial_replay(self.config)
        self.assertEqual((data["posture_mode"], data["source_kind"]), ("trial", "measured"))
        alert = next(f for f in data["frames"] if f["reminder"] == "reminded")
        self.assertEqual(alert["posture"], "backward")
        self.assertEqual(alert["occupancy_state"], "in_use")
        self.assertFalse(alert["occupancy_pending"] or alert["review_required"])
        self.assertEqual(alert["calibration_status"], "valid")
        self.assertTrue(data["seat_id"])
        self.assertGreaterEqual(alert["elapsed"], self.config["remind_after_s"])
        prefix = str(DEMO).removesuffix("_result.csv")
        meta, algo, period = load_metadata(prefix + "_meta.json", prefix + "_algorithm.json", replay=True)
        meta["source_kind"] = "measured"
        algo["capabilities"]["posture"] = False
        monitor = LiveMonitor(meta, algo, self.config)
        monitor.set_trial(True)
        raw = load_recorded_rows(DEMO, load_metadata(prefix + "_meta.json", prefix + "_algorithm.json",
                                                     replay=True)[1], period)[300]
        result = dict(posture="forward", posture_confidence=0.9, calibration_status="valid", start=4, end=8)
        def feed(i, status="evaluated"):
            monitor.push(dict(raw, frame_id=i, timestamp=i if i < 24 else i + 3, posture="unknown", posture_confidence=None,
                              calibration_status="uncalibrated"), m2_status=status, m2_result=result)
        for i in range(23):
            feed(i)
        self.assertEqual(monitor.snapshot()["state"]["reminder_state"], "reminded")
        feed(23, "rejected")
        self.assertEqual(monitor.snapshot()["state"]["posture_state"], "unknown")
        feed(24)
        self.assertIsNone(monitor.snapshot()["state"]["posture_elapsed_s"])
        monitor.set_trial(False)
        feed(25)
        self.assertEqual(monitor.snapshot()["capabilities"], ["presence"])
        self.assertEqual(monitor.snapshot()["evidence"]["posture"], "unknown")

    def test_gate_requires_all_conditions(self):
        passed = dict(feature="test", method="leave_one_cycle_out", min_class_gap=2, repeat_range=1,
                      independent_participants=True, rejection_rules=True, fixed_reference=True, fixed_sync=True)
        self.assertTrue(posture_policy.approved(passed))
        self.assertFalse(posture_policy.approved(dict(passed, min_class_gap=1.99)))
        for key in passed:
            self.assertFalse(posture_policy.approved({k: v for k, v in passed.items() if k != key}))
        self.assertFalse(posture_policy.approved(posture_policy.VALIDATION))
