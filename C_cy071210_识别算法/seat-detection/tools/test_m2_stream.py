import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from algos.m2_stream import M2Stream


class StreamTests(unittest.TestCase):
    def test_reject_and_rebuild(self):
        stream = M2Stream(0.2, {"lo": 1, "hi": 3})
        profile = np.ones(16, dtype=np.complex64)
        row = dict(presence=1, quality="ok", timestamp=0)
        for i in range(stream.size + 20):
            stream.update(profile, dict(row, timestamp=i * 0.2))
        self.assertEqual(stream.status, "rejected")
        self.assertEqual(len(stream.anchor), stream.size)
        stream.update(profile, dict(row, timestamp=100))
        self.assertEqual(len(stream.anchor), 1)
        self.assertEqual(stream.status, "collecting")
        stream.update(profile, dict(row, presence=0))
        self.assertEqual(stream.status, "waiting")
        self.assertEqual(stream.anchor, [])
        stream.update(profile, row)
        stream.update(profile, dict(row, presence=-1, quality="invalid_frame"))
        self.assertEqual(stream.status, "invalid")
        self.assertEqual(stream.anchor, [])


if __name__ == "__main__":
    unittest.main()
