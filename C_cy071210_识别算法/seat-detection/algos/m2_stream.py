"""Run C's M2 on an occupied segment without publishing unvalidated directions."""
import json
from pathlib import Path

import numpy as np

from .m2_posture import run_m2


class M2Stream:
    def __init__(self, period, region):
        path = Path(__file__).resolve().parents[1] / "config/M2_posture_v0.1.json"
        self.config = json.loads(path.read_text(encoding="utf-8"))
        self.region = region
        self.period = period
        self.size = (max(1, round(self.config["settle_s"] / period))
                     + self.config["ref_frames"] + self.config["next_frames"])
        self.reset("waiting")

    def reset(self, status):
        self.anchor = []
        self.last = None
        self.status = status

    def update(self, profile, row):
        if row["quality"] != "ok" or row["presence"] != 1:
            self.reset("waiting" if row["presence"] == 0 else "invalid")
            return
        time = row["timestamp"]
        if self.last is not None and time - self.last > 1.5 * self.period:
            self.reset("waiting")
        self.last = time
        if profile.ndim != 1 or not np.isfinite(profile).all():
            self.reset("invalid")
            return
        # Keep the original settle/reference/contrast windows and only the newest
        # observation after that. Never shift the reference to follow a lean.
        sample = (time, profile.copy())
        if len(self.anchor) < self.size:
            self.anchor.append(sample)
            if len(self.anchor) < self.size:
                self.status = "collecting"
                return
            samples = self.anchor
        else:
            samples = self.anchor + [sample]
        times, profiles = zip(*samples)
        n = len(samples)
        with np.errstate(divide="raise", invalid="raise", over="raise"):
            result = run_m2(np.stack(profiles), np.asarray(times), [1] * n,
                            ["ok"] * n, self.config, self.region)
        self.status = "evaluated" if result["gate_pass"] and result["posture"][-1] in (
            "reference", "forward", "backward") else "rejected"
