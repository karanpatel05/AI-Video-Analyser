const $ = (id) => document.getElementById(id);
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const colours = { fact: "#ffb27d", action: "#8fe0c4", question: "#ff8fb1" };
const kinds = { fact: "Key facts", action: "Action items", question: "Questions" };

/* ---------- Small helpers ---------- */

// Text is always set with textContent, because titles and transcripts come from other people.
function make(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

function clock(seconds) {
  const s = Math.floor(seconds), hours = Math.floor(s / 3600), pad = (n) => String(n).padStart(2, "0");
  return hours ? `${hours}:${pad(Math.floor(s / 60) % 60)}:${pad(s % 60)}` : `${Math.floor(s / 60)}:${pad(s % 60)}`;
}

function setThumbnail(image, id) {
  // YouTube sends a 120px placeholder when a video has no large thumbnail.
  const fallback = () => { image.onload = image.onerror = null; image.src = `https://i.ytimg.com/vi/${id}/hqdefault.jpg`; };
  image.onload = () => { if (image.naturalWidth <= 120) fallback(); };
  image.onerror = fallback;
  image.src = `https://i.ytimg.com/vi/${id}/maxresdefault.jpg`;
}

async function api(path, body) {
  let response;
  try {
    response = await fetch(`/api${path}`, body && {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
  } catch {
    throw new Error("The app isn’t responding. Check that it’s still running, then try again.");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(typeof data.detail === "string" ? data.detail : "That didn’t work. Check what you typed and try again.");
    error.status = response.status;
    throw error;
  }
  return data;
}

function showNotice(message, link) {
  $("notice").replaceChildren(message || "");
  if (link) {
    const anchor = make("a", "", link.text);
    Object.assign(anchor, { href: link.href, target: "_blank", rel: "noopener" });
    $("notice").append(" ", anchor);
  }
  $("notice").hidden = !message;
}

/* ---------- Sound wave ---------- */

function drawWave(canvas, { levels, colourAt, cursor }) {
  const width = canvas.clientWidth, height = canvas.clientHeight, ratio = devicePixelRatio || 1;
  if (!width) return;
  canvas.width = width * ratio;
  canvas.height = height * ratio;
  const pen = canvas.getContext("2d");
  pen.scale(ratio, ratio);
  const count = Math.floor(width / 6);
  for (let i = 0; i < count; i++) {
    const place = i / count;
    const from = Math.floor(place * levels.length), to = Math.max(from + 1, Math.floor(((i + 1) / count) * levels.length));
    const part = levels.slice(from, to);
    const level = part.reduce((a, b) => a + b, 0) / (part.length || 1);
    const size = Math.max(4, level * (height - 28));
    pen.fillStyle = colourAt(place);
    pen.beginPath();
    pen.roundRect(i * 6, (height - size) / 2, 3.5, size, 2);
    pen.fill();
  }
  for (const [place, colour] of cursor || []) {
    pen.fillStyle = colour;
    pen.fillRect(Math.min(width - 2, place * width), 4, 2, height - 8);
  }
}

function momentAt(moments, duration, place) {
  return moments.find((m) => Math.abs(m.start / duration - place) < 0.01);
}

/* ---------- Home ---------- */

let examples = [], homeWave = null, homeFrame;

function drawHome() {
  if (!homeWave) return;
  const { example, levels } = homeWave;
  drawWave($("home-wave"), {
    levels,
    colourAt: (place) => colours[momentAt(example.moments, example.duration, place)?.kind] || "#7a5ca6",
  });
}

function morphHome(example) {
  if (homeWave?.example === example) return;
  const before = homeWave ? homeWave.levels : example.wave.map(() => 0), start = performance.now();
  cancelAnimationFrame(homeFrame);
  const frame = (now) => {
    const done = calm ? 1 : Math.min(1, Math.max(0, (now - start) / 500)), ease = 1 - (1 - done) ** 3;
    homeWave = { example, levels: example.wave.map((v, i) => before[i] + (v - before[i]) * ease) };
    drawHome();
    if (done < 1) homeFrame = requestAnimationFrame(frame);
  };
  frame(start);
}

async function showHome() {
  show("home", "Video Analyser");
  $("home-form").reset();
  try { examples = await api("/examples"); } catch (error) { showNotice(error.message); }
  $("examples").hidden = !examples.length;
  $("example-list").replaceChildren(...examples.map((example) => {
    const link = make("a", "example"), image = make("img"), words = make("div");
    link.href = `#/video/${example.id}`;
    image.alt = "";
    setThumbnail(image, example.id);
    words.append(make("b", "", example.title), make("span", "", example.questions[0]));
    link.append(image, words);
    link.onmouseenter = link.onfocus = () => morphHome(example);
    return link;
  }));
  if (examples.length) { homeWave = null; morphHome(examples[0]); }
}

async function submitLink(event) {
  event.preventDefault();
  const form = event.target, button = form.querySelector("button");
  showNotice();
  button.disabled = true;
  try {
    const { id } = await api("/videos", { url: form.url.value });
    form.reset();
    if (location.hash === `#/video/${id}`) route(); else location.hash = `#/video/${id}`;
  } catch (error) {
    showNotice(error.message);
  }
  button.disabled = false;
}

/* ---------- Progress ---------- */

const stages = ["Getting the audio", "Listening to the video", "Writing the summary", "Finding key moments", "Almost ready"];
let job = null, pollTimer;

function drawProgress() {
  if (!job) return;
  const heard = job.step > 1 ? 1 : job.step === 1 ? job.fraction : 0;
  const levels = (job.wave || [0]).map((v, i, all) => (i / all.length < heard ? v : 0));
  drawWave($("progress-wave"), {
    levels,
    colourAt: (place) => (place < heard ? "#d9c8f5" : "#5d4482"),
    cursor: heard > 0 && heard < 1 ? [[heard, "#ffb27d"]] : [],
  });
}

function showProgress(id, state) {
  const arriving = $("progress").hidden;
  if (arriving) { show("progress", "Analysing a video"); setThumbnail($("progress-thumb"), id); }
  job = state;
  const failed = state.status === "failed", waiting = state.status === "waiting";
  const heading = failed ? "This one didn’t work" : waiting ? "Waiting for another video to finish" : stages[state.step];
  if ($("progress-title").textContent !== heading) $("progress-title").textContent = heading;
  const minutes = Math.ceil((state.duration || 0) / 60);
  $("progress-detail").textContent = !failed && state.step === 1
    ? `${Math.min(minutes, Math.round(state.fraction * minutes))} of ${minutes} minutes heard` : state.title || "";
  const line = state.step === 1 && state.line;
  $("progress-time").textContent = line ? clock(line.start) : "";
  $("progress-line").textContent = line ? line.text : "";
  [...$("steps").children].forEach((item, i) => {
    const now = i === state.step && !waiting;
    item.className = i < state.step ? "finished" : now ? (i > 1 ? "now busy" : "now") : "";
    item.style.setProperty("--done", i < state.step ? 1 : now ? state.fraction : 0);
    if (now) item.setAttribute("aria-current", "step"); else item.removeAttribute("aria-current");
  });
  $("working").hidden = failed;
  $("failure").hidden = !failed;
  if (failed) { $("failure-heading").textContent = state.heading; $("failure-advice").textContent = state.advice; }
  drawProgress();
  $("retry").onclick = async () => {
    try { await api("/videos", { url: `https://youtu.be/${id}` }); route(); } catch (error) { showNotice(error.message); }
  };
  $("cancel").onclick = async () => {
    try { await api(`/videos/${id}/cancel`, {}); location.hash = "#/"; } catch (error) { showNotice(error.message); }
  };
}

/* ---------- Results ---------- */

let video = null, player = null, position = 0, preview = null, playerTimer;

function drawResults() {
  if (!video) return;
  const now = position / video.duration;
  drawWave($("result-wave"), {
    levels: video.wave,
    colourAt: (place) => colours[momentAt(video.moments, video.duration, place)?.kind] || (place < now ? "#d9c8f5" : "#5d4482"),
    cursor: [[now, "#ffffff"], ...(preview === null ? [] : [[preview / video.duration, "#ffb27d"]])],
  });
  const at = preview ?? position;
  let line = video.lines[0];
  for (const next of video.lines) { if (next.start > at + 0.3) break; line = next; }
  $("caption-time").textContent = clock(at);
  $("caption-line").textContent = line.text;
  $("wave").setAttribute("aria-valuenow", Math.round(position));
  $("wave").setAttribute("aria-valuetext", `${clock(position)}, ${line.text}`);
}

let youtube;
function loadYouTube() {
  youtube ??= new Promise((resolve, reject) => {
    window.onYouTubeIframeAPIReady = () => resolve(window.YT);
    const script = make("script");
    script.src = "https://www.youtube.com/iframe_api";
    script.onerror = () => { youtube = null; reject(new Error("The video player couldn’t load. Check your internet connection.")); };
    document.head.append(script);
  });
  return youtube;
}

async function jumpTo(seconds) {
  const current = video;
  position = Math.max(0, Math.min(video.duration, seconds));
  preview = null;
  drawResults();
  $("player").scrollIntoView({ block: "nearest", behavior: calm ? "auto" : "smooth" });
  if (player) { if (player.seekTo) { player.seekTo(position, true); player.playVideo(); } return; }
  try {
    const YT = await loadYouTube();
    if (video !== current || player) return;
    const place = make("div");
    $("player").append(place);
    $("play").hidden = true;
    player = new YT.Player(place, {
      videoId: video.id,
      playerVars: { autoplay: 1, start: Math.floor(position), playsinline: 1, rel: 0 },
      events: {
        onReady: (event) => { event.target.seekTo(position, true); event.target.playVideo(); },
        onError: () => {
          closePlayer();
          showNotice("This video can’t play on this page.", {
            text: `Watch it on YouTube from ${clock(position)}`,
            href: `https://www.youtube.com/watch?v=${current.id}&t=${Math.floor(position)}s`,
          });
          scrollTo({ top: 0, behavior: calm ? "auto" : "smooth" });
        },
      },
    });
    playerTimer = setInterval(() => {
      if (player?.getPlayerState?.() !== 1) return;
      position = player.getCurrentTime();
      drawResults();
    }, 250);
  } catch (error) { showNotice(error.message); }
}

function closePlayer() {
  clearInterval(playerTimer);
  player?.destroy?.();
  player = null;
  $("player").querySelectorAll(":scope > :not(button)").forEach((element) => element.remove());
  $("play").hidden = false;
}

function timedButton(className, start, text, kind) {
  const button = make("button", className);
  if (kind) button.style.setProperty("--c", colours[kind]);
  button.append(make("time", "", clock(start)), make("span", "", text));
  button.onclick = () => jumpTo(start);
  return button;
}

async function askQuestion(question) {
  const asked = video, item = make("div", "answer"), text = make("p", "", "Looking through the video…");
  item.append(make("b", "", question), text);
  $("answers").append(item);
  $("answers").scrollTop = $("answers").scrollHeight;
  const buttons = document.querySelectorAll(".ask form button, .suggestions button");
  buttons.forEach((b) => { b.disabled = true; });
  try {
    const result = await api(`/videos/${asked.id}/ask`, { question });
    text.textContent = result.answer;
    if (result.start !== null) {
      const button = make("button", "", `Hear it at ${clock(result.start)}`);
      button.onclick = () => jumpTo(result.start);
      item.append(button);
    }
  } catch (error) { text.textContent = error.message; }
  buttons.forEach((b) => { b.disabled = false; });
  $("answers").scrollTop = $("answers").scrollHeight;
}

function showResults(data) {
  video = data;
  position = 0;
  preview = null;
  show("results", data.title);
  $("title").textContent = data.title;
  $("blurb").textContent = data.blurb;
  setThumbnail($("thumb"), data.id);
  $("wave").setAttribute("aria-valuemax", Math.round(data.duration));
  $("key").replaceChildren(...Object.keys(kinds).filter((kind) => data.moments.some((m) => m.kind === kind)).map((kind) => {
    const item = make("li", "", kinds[kind]);
    item.style.setProperty("--c", colours[kind]);
    return item;
  }));
  $("moments").replaceChildren(...data.moments.map((m) => timedButton("moment", m.start, m.label, m.kind)));
  $("sections").replaceChildren(...data.sections.flatMap((section) => {
    const list = make("ul");
    list.append(...section.points.map((point) => make("li", "", point)));
    return [make("h3", "", section.heading), list];
  }));
  $("translated").hidden = !data.translated;
  $("lines").replaceChildren(...data.lines.map((line) => timedButton("line", line.start, line.text)));
  $("answers").replaceChildren();
  $("suggestions").replaceChildren(...data.questions.map((question) => {
    const button = make("button", "", question);
    button.onclick = () => { button.remove(); askQuestion(question); };
    return button;
  }));
  drawResults();
}

/* ---------- Moving between screens ---------- */

function show(name, title) {
  for (const id of ["home", "progress", "results"]) $(id).hidden = id !== name;
  $("header-form").hidden = name !== "results";
  document.title = name === "home" ? title : `${title} | Video Analyser`;
  scrollTo(0, 0);
}

let visit = 0;
async function route() {
  const current = ++visit;
  clearTimeout(pollTimer);
  closePlayer();
  showNotice();
  video = job = null;
  const id = location.hash.match(/^#\/video\/([\w-]{11})$/)?.[1];
  if (!id) return showHome();
  $("progress").hidden = true;

  const check = async () => {
    try {
      const state = await api(`/videos/${id}`);
      if (current !== visit) return;
      showNotice();
      if (state.status === "ready") return showResults(state.video);
      showProgress(id, state);
      if (state.status === "failed") return;
    } catch (error) {
      if (current !== visit) return;
      if (error.status === 404) { history.replaceState(null, "", "#/"); await showHome(); return showNotice(error.message); }
      showNotice(error.message);
    }
    pollTimer = setTimeout(check, 1000);
  };
  check();
}

$("home-form").onsubmit = $("header-form").onsubmit = submitLink;
$("ask-form").onsubmit = (event) => {
  event.preventDefault();
  const question = event.target.question.value.trim();
  if (!question || event.target.querySelector("button").disabled) return;
  event.target.reset();
  askQuestion(question);
};
$("play").onclick = () => jumpTo(position);

const wave = $("wave");
const secondsAt = (event) => {
  const box = wave.getBoundingClientRect();
  return Math.max(0, Math.min(1, (event.clientX - box.left) / box.width)) * video.duration;
};
wave.onpointermove = (event) => { if (video && event.pointerType === "mouse") { preview = secondsAt(event); drawResults(); } };
wave.onpointerleave = () => { preview = null; drawResults(); };
wave.onclick = (event) => { if (video) jumpTo(secondsAt(event)); };
wave.onkeydown = (event) => {
  const step = { ArrowRight: 5, ArrowLeft: -5, PageUp: 60, PageDown: -60 }[event.key];
  if (step) { event.preventDefault(); jumpTo(position + step); }
  if (event.key === "Home") { event.preventDefault(); jumpTo(0); }
};

addEventListener("hashchange", route);
addEventListener("resize", () => { drawHome(); drawProgress(); drawResults(); });
route();
