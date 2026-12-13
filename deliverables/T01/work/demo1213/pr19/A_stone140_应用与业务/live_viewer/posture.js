"use strict";
const el = id => document.getElementById(id);
const poses = {
  upright: ["坐正", "#4df3e4"], forward: ["前倾", "#ff83ac"],
  backward: ["后靠", "#aa9bff"], unknown: ["未知", "#ffc46b"], not_applicable: ["不适用", "#53647e"]
};
const calibrations = {valid:"有效", invalid:"无效", calibrating:"标定中", uncalibrated:"未标定"};
const seek = el("seek"), source = el("source"), strip = el("strip");
let frames, threshold, target, timer, version = 0;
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
  el("note").textContent = alert ? "检测到持续" + poses[frame.posture][0] + "，请回到自然坐姿。"
      : "模拟数据 · 持续前倾或后靠达到 " + threshold + " 秒时，由座位状态机发出提醒。";
}

function stop() {
  clearTimeout(timer);
  timer = null;
  el("play").textContent = "播放";
}
function play(index) {
  show(index);
  if (index === frames.length - 1) return stop();
  el("play").textContent = "暂停";
  timer = setTimeout(() => play(index + 1),
    (frames[index+1].time - frames[index].time) * 1000 / Number(el("speed").value));
}
el("play").onclick = () => timer ? stop() : play(+seek.value === frames.length-1 ? 0 : +seek.value);
el("jump").onclick = () => { stop(); show(target); };
seek.oninput = () => { stop(); show(+seek.value); };
strip.onclick = event => { stop(); show(Math.round(event.offsetX / strip.clientWidth * (frames.length-1))); };
document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); });

async function load() {
  const request = ++version;
  stop();
  const demo = source.value === "demo";
  el("player").hidden = el("details").hidden = true;
  el("review").hidden = demo;
  el("message").classList.remove("alert");
  el("origin").textContent = demo ? "模拟数据 · 提醒演示" : "实测姿态 · 未开放";
  el("message").textContent = demo ? "正在读取模拟数据…" : "坐姿未知";
  el("note").textContent = demo ? "" : "当前仅检测座位占用，不发出实测坐姿提醒。";
  if (!demo) return;
  try {
    const response = await fetch("/api/posture/demo");
    const data = await response.json();
    if (request !== version) return;
    if (!response.ok || data.posture_mode !== "demo" || data.source_kind !== "synthetic") {
      throw new Error("模拟数据不可用");
    }
    frames = data.frames;
    threshold = data.threshold;
    target = frames.findIndex(f => f.reminder === "reminded");
    el("jump").hidden = target < 0;
    strip.width = frames.length;
    const ctx = strip.getContext("2d");
    frames.forEach((frame,i) => {
      ctx.fillStyle = poses[frame.posture][1];
      ctx.fillRect(i,0,1,strip.height);
    });
    seek.max = frames.length - 1;
    show(Math.max(0, frames.findIndex(f => f.reminder === "accumulating")));
    el("player").hidden = el("details").hidden = false;
  } catch (error) {
    if (request !== version) return;
    el("message").textContent = "录制读取失败";
    el("note").textContent = error.message;
  }
}
source.onchange = load;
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
  if (recording.value) summary();
}).catch(() => { el("summary").textContent = "复核列表暂不可用。"; });
load();
