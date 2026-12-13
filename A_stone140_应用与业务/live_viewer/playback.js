"use strict";

// The console owns one playback clock. Standalone pages get their own instance.
function createPlayback() {
  const listeners = new Set();
  let timer, version = 0;
  const state = {source: "trial", speed: 5, index: 0, playing: false, data: null, error: ""};
  function render() {
    for (const listener of listeners) listener(state);
  }
  function pause() {
    clearTimeout(timer);
    state.playing = false;
  }
  function tick() {
    const frames = state.data.frames;
    if (state.index >= frames.length - 1) pause();
    render();
    if (!state.playing) return;
    const dt = frames[state.index + 1].time - frames[state.index].time;
    timer = setTimeout(() => { state.index++; tick(); }, dt * 1000 / state.speed);
  }
  async function load(source) {
    const request = ++version;
    pause();
    Object.assign(state, {source, index: 0, data: null, error: ""});
    render();
    try {
      const response = await fetch("/api/posture/" + source);
      const data = await response.json();
      if (request !== version) return;
      if (!response.ok || data.posture_mode !== source || !data.frames?.length ||
          data.source_kind !== (source === "demo" ? "synthetic" : "measured")) throw new Error();
      state.data = data;
      state.target = data.frames.findIndex(f => f.reminder === "reminded");
      state.index = Math.max(0, data.frames.findIndex(f => f.reminder === "accumulating"));
    } catch {
      if (request !== version) return;
      state.error = "录制读取失败，请检查算法环境或切换数据源。";
    }
    render();
  }
  function seek(index) {
    if (!state.data) return;
    pause();
    state.index = Math.max(0, Math.min(index, state.data.frames.length - 1));
    render();
  }
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) { pause(); render(); }
  });
  return {state, load, seek, subscribe(listener) {
    listeners.add(listener);
    if (!version) load(state.source);
    else listener(state);
    return () => listeners.delete(listener);
  }, toggle() {
    if (!state.data) return;
    if (state.playing) { pause(); render(); return; }
    if (state.index === state.data.frames.length - 1) state.index = 0;
    state.playing = true;
    tick();
  }, speed(value) { state.speed = value; render(); }};
}

window.radarPlayback = window.parent !== window && window.parent.radarPlayback || createPlayback();

function bindPlayback(draw) {
  const player = window.radarPlayback;
  const get = id => document.getElementById(id);
  get("play").onclick = player.toggle;
  get("jump").onclick = () => player.seek(player.state.target);
  get("speed").onchange = event => player.speed(Number(event.target.value));
  get("seek").oninput = event => player.seek(Number(event.target.value));
  get("source").onchange = event => {
    if (event.target.value === "disabled") {
      player.seek(player.state.index);
      draw({...player.state, source:"disabled"});
    } else player.load(event.target.value);
  };
  const unsubscribe = player.subscribe(state => {
    const {source, data, index, speed, playing, target} = state;
    const review = get("source").value === "disabled";
    if (!review) get("source").value = source;
    get("speed").value = speed;
    get("play").textContent = playing ? "暂停" : "播放";
    get("play").disabled = get("seek").disabled = !data;
    get("jump").hidden = !data || target < 0;
    get("clock").textContent = data ? data.frames[index].time.toFixed(1) + " / " +
      data.frames.at(-1).time.toFixed(1) + " 秒" : state.error || "正在计算…";
    if (data) {
      get("seek").max = data.frames.length - 1;
      get("seek").value = index;
    }
    if (!review) draw(state);
  });
  window.addEventListener("pagehide", unsubscribe, {once:true});
}
