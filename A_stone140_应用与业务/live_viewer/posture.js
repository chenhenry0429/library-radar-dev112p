"use strict";
const el = id => document.getElementById(id);
const poses = {
  upright: ["坐正", "#4df3e4"], forward: ["前倾", "#ff83ac"],
  backward: ["后靠", "#aa9bff"], unknown: ["未知", "#ffc46b"], not_applicable: ["不适用", "#53647e"]
};
const calibrations = {valid:"有效", invalid:"无效", calibrating:"标定中", uncalibrated:"未标定"};
const seek = el("seek"), source = el("source"), strip = el("strip");
let frames, threshold;
let trialEnabled = false;
const toggle = el("toggle");
async function refreshTrial() {
  try {
    const response = await fetch("/api/state");
    const data = await response.json();
    if (!response.ok || typeof data.trial_enabled !== "boolean") throw new Error();
    trialEnabled = data.trial_enabled;
    toggle.textContent = trialEnabled ? "关闭实时提醒" : "开启实时提醒";
    toggle.setAttribute("aria-pressed", String(trialEnabled));
    const active = data.mode === "live" && data.phase === "receiving";
    el("trial-state").textContent = !trialEnabled ? "实时提醒已关闭。" : active ?
      "实时提醒已开启，请在「使用者」查看当前提示。" :
      "实时提醒已开启，等待接入雷达数据。";
    toggle.disabled = false;
  } catch {
    el("trial-state").textContent = "无法确认实时提醒状态，请刷新页面。";
  }
}
toggle.onclick = async () => {
  toggle.disabled = true;
  try {
    const response = await fetch("/api/posture/" + (trialEnabled ? "off" : "on"),
      {method:"POST", headers:{"X-Radar-Control":"1"}});
    if (!response.ok) throw new Error();
    await refreshTrial();
  } catch {
    el("trial-state").textContent = "操作失败，请重试。";
    toggle.disabled = false;
  }
};
refreshTrial();
window.addEventListener("focus", refreshTrial);
for (const [name, color] of Object.values(poses)) {
  const item = document.createElement("span");
  item.textContent = name;
  item.style.setProperty("--tone", color);
  el("legend").append(item);
}

function show(index) {
  seek.value = index;
  const frame = frames[index];
  const alert = frame.reminder === "reminded" && frame.calibration_status === "valid"
    && ["forward","backward"].includes(frame.posture);
  el("message").classList.toggle("alert", alert);
  el("clock").textContent = frame.time.toFixed(1) + " / " + frames.at(-1).time.toFixed(1) + " 秒";
  el("pose").textContent = poses[frame.posture][0];
  el("cal").textContent = calibrations[frame.calibration_status];
  el("value").textContent = (frame.elapsed ?? 0).toFixed(1) + " / " + threshold + " 秒";
  el("message").textContent = alert ? "请调整坐姿" : poses[frame.posture][0];
  el("note").textContent = source.value === "trial" ? (alert ? "算法判断持续" + poses[frame.posture][0] + "，请自行确认。方向可能误判。" : "P01 原始录制逐帧计算，方向可能误判。") : alert ? "检测到持续" + poses[frame.posture][0] + "，请回到自然坐姿。"
      : "模拟数据 · 持续前倾或后靠达到 " + threshold + " 秒时，由座位状态机发出提醒。";
}

strip.onclick = event => {
  if (frames) window.radarPlayback.seek(Math.round(event.offsetX / strip.clientWidth * (frames.length - 1)));
};

function drawPlayback(state) {
  const review = state.source === "disabled";
  const trial = state.source === "trial";
  el("review").hidden = !review;
  el("player").hidden = el("details").hidden = review || !state.data;
  el("origin").textContent = review ? "实测验证进度" : trial ? "P01 实测录制回放 · 试用，可能误判" : "模拟数据 · 提醒演示";
  if (review || !state.data) {
    el("message").classList.remove("alert");
    el("message").textContent = review ? "真实坐姿仍待验证" : state.error || "正在读取录制…";
    el("note").textContent = "";
    if (review && recording.value) summary();
    return;
  }
  if (frames !== state.data.frames) {
    frames = state.data.frames;
    threshold = state.data.threshold;
    el("label").textContent = trial ? "算法判断" : "模拟姿态";
    strip.width = frames.length;
    const ctx = strip.getContext("2d");
    frames.forEach((frame,i) => {
      ctx.fillStyle = poses[frame.posture][1];
      ctx.fillRect(i,0,1,strip.height);
    });
  }
  show(state.index);
}

const recording = el("recording");
async function summary() {
  const name = recording.value;
  el("stream-counts").textContent = "";
  el("summary").textContent = "正在运行 M2 逐帧复核…";
  try {
    const response = await fetch("/api/posture/" + encodeURIComponent(name));
    const data = await response.json();
    if (recording.value !== name) return;
    if (!response.ok || data.source_kind !== "review") throw new Error();
    const c = data.m2_counts;
    el("stream-counts").textContent = "录制回放 · 共 " + data.frame_count + " 帧，等待入座 " +
      (c.waiting ?? 0) + "，采集参考与对比帧 " + (c.collecting ?? 0) + "，完成计算 " +
      (c.evaluated ?? 0) + "，拒识 " + (c.rejected ?? 0) + "，无效 " + (c.invalid ?? 0) + "。";
    el("summary").textContent = "旧版离线标定有效 " + data.valid_calibration_frames + " / " + data.frame_count
      + " 帧。" + data.reason;
  } catch {
    if (recording.value === name) el("summary").textContent = "暂时无法读取复核统计。";
  }
}
recording.onchange = summary;
fetch("/api/posture").then(r => r.json()).then(data => {
  for (const condition of data.requirements) {
    const item = document.createElement("li");
    item.textContent = condition;
    el("requirements").append(item);
  }
  for (const name of data.recordings) recording.add(new Option(name.toUpperCase(), name));
  if (data.recordings.includes("t01-p01")) recording.value = "t01-p01";
  if (recording.value && source.value === "disabled") summary();
}).catch(() => { el("summary").textContent = "复核列表暂不可用。"; });
bindPlayback(drawPlayback);
