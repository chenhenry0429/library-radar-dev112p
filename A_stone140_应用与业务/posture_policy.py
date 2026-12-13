"""A 端坐姿开放条件。只接受经复核后随代码发布的证据，不读取客户端开关。"""
from math import isfinite

REQUIREMENTS = (
    "留一轮或独立轮次验证中，同一特征的最小类间差 ≥ 2 × 重复极差",
    "独立参与者复验通过",
    "明确拒识规则",
    "固定参考与同步流程",
)

# 尚无通过复核的特征及流程。以下记录只在验收后随代码更新。
VALIDATION = None


def approved(record):
    if not record or record.get("method") not in ("leave_one_cycle_out", "independent_cycle"):
        return False
    gap, spread = record.get("min_class_gap"), record.get("repeat_range")
    return (bool(record.get("feature")) and
            all(type(v) in (int, float) and isfinite(v) and v > 0 for v in (gap, spread))
            and gap >= 2 * spread and all(record.get(key) is True for key in (
                "independent_participants", "rejection_rules", "fixed_reference", "fixed_sync")))


def mode_for(meta, algorithm, replay):
    if algorithm["capabilities"].get("posture") is not True:
        return "disabled"
    if replay and meta["source_kind"] == "synthetic":
        return "demo"
    if not replay and meta["source_kind"] == "measured" and approved(VALIDATION):
        return "measured"
    return "disabled"


def input_frame(payload, mode, replay):
    if mode == "disabled":
        expected = "not_applicable" if payload["presence"] in (0, "0") else "unknown"
        if not replay and (payload["posture"] != expected or payload["posture_confidence"] not in (None, "")
                           or payload["calibration_status"] != "uncalibrated"):
            raise ValueError("实测姿态未开放，仅接受空座 not_applicable、其余 unknown，置信度为空且未标定")
        return dict(payload, posture=expected, posture_confidence=None, calibration_status="uncalibrated")
    if mode == "measured":
        pose = payload["posture"]
        if pose == "reference":
            raise ValueError("在线坐正标签须为 upright")
        if pose in ("upright", "forward", "backward") and payload["posture_confidence"] in (None, ""):
            raise ValueError("已识别姿态须提供置信度")
        if pose == "upright":
            return dict(payload, posture="reference")
    return payload


def trial_evidence(row, status, result):
    """Only accept current, gated evidence with a completed personal reference."""
    if row["presence"] != 1 or row["quality"] != "ok":
        return None
    if status == "collecting":
        row["calibration_status"] = "calibrating"
        return None
    row["calibration_status"] = "invalid"
    if status != "evaluated" or not isinstance(result, dict):
        return None
    pose = result.get("posture")
    score, start, end = (result.get(k) for k in ("posture_confidence", "start", "end"))
    if (pose not in ("upright", "forward", "backward") or result.get("calibration_status") != "valid"
            or not all(type(x) in (int, float) and isfinite(x) for x in (score, start, end))
            or not 0 <= score <= 1 or not 0 <= start < end < row["timestamp"]):
        return None
    row.update(posture="reference" if pose == "upright" else pose,
               posture_confidence=score, calibration_status="valid")
    return dict(start_timestamp=start, end_timestamp=end, valid_from_timestamp=row["timestamp"],
                invalid_from_timestamp=None)


def public_pose(pose):
    return "upright" if pose == "reference" else pose
