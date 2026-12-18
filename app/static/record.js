// Record: the diary's home screen. Same endpoints and the same logged events as before
// (transcribe, then save with the edited text), so the usability study's log is unchanged.
const $ = (id) => document.getElementById(id);
const MAX_MS = 20000, RING = 72;
let me = null, entries = [], pending = null, draftPlayer = null, draftUrl = null;
let mode = "idle", recorder = null, stream = null, audioCtx = null, analyser = null, buf = null;
let startedAt = 0, frame = 0, frac = 0, lvl = 0, onScreen = true, starting = false, saving = false;
let firstStats = true, fresh = false, streamTimer = 0;
const ring = new Float32Array(RING);

ECHO.add({
  en: {
    "r.morning": "Good morning, {name}.", "r.afternoon": "Good afternoon, {name}.", "r.evening": "Good evening, {name}.",
    "r.ask": "What happened today?",
    "r.idle": "Ready when you are", "r.recording": "Listening", "r.working": "Writing it down on this computer",
    "r.of": "of {max} s", "r.record": "Start recording", "r.stop": "Stop recording",
    "r.hint": "Press <kbd>Space</kbd> to start and stop. Recording stops at {max} seconds.",
    "r.touch": "Tap the circle to start and stop. Recording stops at {max} seconds.",
    "r.nomic": "Recording needs the microphone. Open ECHO at http://127.0.0.1:5000 on the computer that runs it, then allow the microphone.",
    "r.micfail": "The microphone is not available: {e}",
    "r.check": "Check the <em>words.</em>", "r.checklede": "ECHO wrote this from your recording. Fix anything it got wrong, then save.",
    "r.nothing": "ECHO heard no words. Type your entry, or discard it.",
    "r.textlabel": "Transcript", "r.save": "Save entry", "r.discard": "Discard",
    "r.savehint": "<kbd>Ctrl</kbd> + <kbd>Enter</kbd> saves",
    "r.saved": "Saved to your journal.", "r.discarded": "Recording discarded.",
    "r.short": "This entry is {d} s long. Entries work best between 5 and 20 seconds.",
    "r.fail": "Could not write it down: {e}", "r.leave": "Your entry is not saved yet.",
    "r.yours": "Your diary, <em>so far.</em>", "r.all": "Open the journal",
    "r.streak": "Days in a row", "r.entries": "Entries", "r.minutes": "Minutes spoken",
    "r.streak0": "Record today to start a streak.", "r.streaktoday": "You wrote today. Come back tomorrow to keep it going.",
    "r.streakkeep": "Record today to keep it going.",
    "r.week": "{n} this week", "r.avg": "About {s} s an entry", "r.avg0": "Up to {max} s each",
    "r.recent": "Recent entries", "r.empty": "Nothing here yet.",
    "r.emptylede": "Press the circle above and talk for a few seconds. Your first entry appears here.",
    "r.len": "{d} s", "r.next": "Next", "r.nextlede": "Your next entry will appear here.",
    "r.cliplede": "No microphone? Transcribe a clip instead.", "r.cliplabel": "Clip",
    "r.clipgo": "Transcribe clip", "r.clipfile": "Choose audio file", "r.clipinput": "From /data: {name}",
  },
  ar: {
    "r.morning": "صباح الخير يا {name}.", "r.afternoon": "مساء الخير يا {name}.", "r.evening": "مساء الخير يا {name}.",
    "r.ask": "ماذا حدث اليوم؟",
    "r.idle": "جاهز حين تكون جاهزًا", "r.recording": "جارٍ الاستماع", "r.working": "جارٍ الكتابة على هذا الجهاز",
    "r.of": "من {max} ث", "r.record": "ابدأ التسجيل", "r.stop": "أوقف التسجيل",
    "r.hint": "اضغط <kbd>Space</kbd> للبدء والإيقاف. يتوقف التسجيل عند {max} ثانية.",
    "r.touch": "المس الدائرة للبدء والإيقاف. يتوقف التسجيل عند {max} ثانية.",
    "r.nomic": "التسجيل يحتاج إلى الميكروفون. افتح ECHO على العنوان http://127.0.0.1:5000 في الجهاز الذي يشغّله، ثم اسمح باستخدام الميكروفون.",
    "r.micfail": "الميكروفون غير متاح: {e}",
    "r.check": "راجع <em>الكلمات.</em>", "r.checklede": "كتب ECHO هذا من تسجيلك. صحّح أي خطأ، ثم احفظ.",
    "r.nothing": "لم يسمع ECHO أي كلمات. اكتب يوميتك، أو تجاهلها.",
    "r.textlabel": "النص", "r.save": "احفظ اليومية", "r.discard": "تجاهل",
    "r.savehint": "<kbd>Ctrl</kbd> + <kbd>Enter</kbd> للحفظ",
    "r.saved": "حُفظت في يومياتك.", "r.discarded": "تم تجاهل التسجيل.",
    "r.short": "مدة هذه اليومية {d} ث. الأفضل أن تكون من 5 إلى 20 ثانية.",
    "r.fail": "تعذّرت الكتابة: {e}", "r.leave": "يوميتك لم تُحفظ بعد.",
    "r.yours": "يومياتك <em>حتى الآن.</em>", "r.all": "افتح اليوميات",
    "r.streak": "أيام متتالية", "r.entries": "يوميات", "r.minutes": "دقائق من الكلام",
    "r.streak0": "سجّل اليوم لتبدأ سلسلة.", "r.streaktoday": "كتبت اليوم. عُد غدًا لتستمر السلسلة.",
    "r.streakkeep": "سجّل اليوم لتستمر السلسلة.",
    "r.week": "{n} هذا الأسبوع", "r.avg": "نحو {s} ث لكل يومية", "r.avg0": "حتى {max} ث لكل يومية",
    "r.recent": "أحدث اليوميات", "r.empty": "لا شيء هنا بعد.",
    "r.emptylede": "اضغط الدائرة في الأعلى وتكلّم بضع ثوانٍ. ستظهر أول يومية لك هنا.",
    "r.len": "{d} ث", "r.next": "التالية", "r.nextlede": "ستظهر يوميتك التالية هنا.",
    "r.cliplede": "لا يوجد ميكروفون؟ حوّل مقطعًا صوتيًا إلى نص بدلًا من ذلك.", "r.cliplabel": "المقطع",
    "r.clipgo": "حوّل المقطع إلى نص", "r.clipfile": "اختر ملفًا صوتيًا", "r.clipinput": "من ‎/data: {name}",
  },
});

const stage = $("stage"), orb = $("rec"), glyph = $("glyph"), canvas = $("ring"), g = canvas.getContext("2d");
Shell.paintOrb($("orbPaint"));
const DOTS = '<span class="dots"><i></i><i></i><i></i></span>';
const canRecord = () => window.isSecureContext && navigator.mediaDevices && window.MediaRecorder;
const replay = (el, cls) => { el.classList.remove(cls); void el.offsetWidth; el.classList.add(cls); };

// The ring around the orb is a 20-second clock: it fills clockwise from the top,
// each tick as tall as the voice was loud at that moment.
function fitCanvas() {
  const r = canvas.getBoundingClientRect(), d = devicePixelRatio || 1;
  canvas.width = Math.round(r.width * d);
  canvas.height = Math.round(r.height * d);
  draw(performance.now());
}
function draw(now) {
  const W = canvas.width;
  if (!W) return;
  const c = W / 2, r0 = W * 0.305, span = W * 0.15;
  const filled = mode === "idle" ? 0 : Math.min(RING, Math.ceil(frac * RING));
  g.clearRect(0, 0, W, W);
  g.lineCap = "round";
  g.lineWidth = Math.max(2, W * 0.0078);
  for (let i = 0; i < RING; i++) {
    const a = -Math.PI / 2 + (i / RING) * Math.PI * 2;
    let amp, color;
    if (i < filled) {
      amp = 0.08 + 0.92 * ring[i];
      // Recorded ticks run from royal blue at the start to hot orange at the 20-second limit.
      const k = i / (RING - 1);
      if (mode === "recording") color = `rgba(${Math.round(51 + 204 * k)},${Math.round(88 + 18 * k)},${Math.round(224 - 193 * k)},0.92)`;
      else color = `rgba(51,88,224,${(0.3 + 0.6 * (0.5 + 0.5 * Math.cos(a - now * 0.005))).toFixed(3)})`;
    } else if (mode === "idle") {
      const w = (0.5 + 0.5 * Math.sin(a * 4 + now * 0.0011)) * (0.7 + 0.3 * Math.sin(a * 3 - now * 0.0007));
      amp = 0.03 + 0.12 * w;
      color = `rgba(15,26,61,${(0.12 + 0.16 * w).toFixed(3)})`;
    } else {
      // The time still left on the 20-second clock: a faint, even track.
      amp = 0.04;
      color = "rgba(15,26,61,0.14)";
    }
    g.strokeStyle = color;
    g.beginPath();
    g.moveTo(c + Math.cos(a) * r0, c + Math.sin(a) * r0);
    g.lineTo(c + Math.cos(a) * (r0 + amp * span), c + Math.sin(a) * (r0 + amp * span));
    g.stroke();
  }
}
new ResizeObserver(fitCanvas).observe(canvas);
new IntersectionObserver(([e]) => { onScreen = e.isIntersecting; }).observe(stage);

function loop(now) {
  frame = 0;
  if ($("hero").hidden) return;
  if (mode === "recording") {
    analyser.getFloatTimeDomainData(buf);
    let sum = 0;
    for (const s of buf) sum += s * s;
    const level = Math.min(1, Math.pow(Math.sqrt(sum / buf.length) * 7, 0.75));
    const ms = Date.now() - startedAt;
    frac = Math.min(1, ms / MAX_MS);
    const k = Math.min(RING - 1, Math.floor(frac * RING));
    ring[k] = Math.max(ring[k], level);
    lvl += (level - lvl) * 0.25;
    orb.style.setProperty("--lvl", (1 + lvl * 0.07).toFixed(3));
    $("secs").textContent = Shell.num(Math.min(ms, MAX_MS) / 1000, 1);
    if (ms >= MAX_MS) stop();
  }
  if (onScreen) draw(now);
  if (mode !== "idle" || !Shell.reduced()) frame = requestAnimationFrame(loop);
}
const kick = () => { cancelAnimationFrame(frame); frame = requestAnimationFrame(loop); };

function swapGlyph(next) {
  if (glyph.dataset.k === next) return;
  const html = next === "recording" ? Shell.icons.stop : next === "working" ? DOTS : Shell.icons.record;
  const instant = !glyph.dataset.k || Shell.reduced();
  glyph.dataset.k = next;
  if (instant) { glyph.innerHTML = html; return; }
  glyph.classList.add("swap");
  setTimeout(() => { if (glyph.dataset.k === next) glyph.innerHTML = html; glyph.classList.remove("swap"); }, 130);
}

function setMode(next) {
  mode = next;
  stage.dataset.state = next;
  $("stateText").textContent = ECHO.t("r." + next);
  orb.setAttribute("aria-label", ECHO.t(next === "recording" ? "r.stop" : "r.record"));
  orb.disabled = next === "working" || !canRecord();
  if (next !== "recording") { lvl = 0; orb.style.setProperty("--lvl", "1"); }
  swapGlyph(next);
  kick();
}

async function start() {
  if (mode !== "idle" || starting || pending) return;
  starting = true;
  try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); }
  catch (e) { Shell.toast(ECHO.t("r.micfail", { e: e.message }), true); return; }
  finally { starting = false; }
  audioCtx = new AudioContext();
  analyser = audioCtx.createAnalyser();
  analyser.fftSize = 1024;
  buf = new Float32Array(analyser.fftSize);
  audioCtx.createMediaStreamSource(stream).connect(analyser);
  recorder = new MediaRecorder(stream);
  const chunks = [];
  recorder.ondataavailable = (e) => chunks.push(e.data);
  recorder.onstop = () => {
    stream.getTracks().forEach((tr) => tr.stop());
    audioCtx.close();
    send(new Blob(chunks, { type: recorder.mimeType }));
  };
  ring.fill(0);
  frac = 0;
  startedAt = Date.now();
  recorder.start();
  setMode("recording");
}
function stop() {
  if (recorder && recorder.state === "recording") {
    recorder.stop();
    setMode("working");
  }
}

async function send(blob) {
  const form = new FormData();
  form.append("audio", blob, "entry.webm");
  try {
    const r = await Shell.api("/api/transcribe", { method: "POST", body: form });
    pending = r;
    showDraft(blob, r);
    if (r.warning) Shell.toast(ECHO.t("r.short", { d: Shell.num(r.duration, 1) }));
  } catch (e) {
    Shell.toast(ECHO.t("r.fail", { e: e.message }), true);
    reset();
  }
}

// The draft: the transcript streams in word by word, then becomes an editable field.
function showDraft(blob, r) {
  $("hero").hidden = true;
  const d = $("draft");
  d.hidden = false;
  replay(d, "enter");
  if (draftUrl) URL.revokeObjectURL(draftUrl);
  draftUrl = URL.createObjectURL(blob);
  draftPlayer = Shell.player(draftUrl, { duration: r.duration });
  $("draftPlayer").replaceChildren(draftPlayer);
  $("draftChips").innerHTML = Shell.chips(r);
  $("draftMood").innerHTML = Shell.mood(r, true);
  const ta = $("draftText");
  ta.value = r.asr_text;
  ta.placeholder = ECHO.t("r.nothing");
  streamWords(r.asr_text);
  window.scrollTo({ top: 0, behavior: Shell.reduced() ? "auto" : "smooth" });
}
function fit(min = 0) {
  const ta = $("draftText");
  ta.style.height = "auto";
  ta.style.height = `${Math.max(min, ta.scrollHeight)}px`;
}
function streamWords(text) {
  const box = $("stream"), ta = $("draftText");
  clearTimeout(streamTimer);
  if (Shell.reduced() || !text.trim()) {
    box.hidden = true;
    ta.hidden = false;
    fit();
    ta.focus({ preventScroll: true });
    return;
  }
  const parts = text.split(/(\s+)/);
  const n = parts.filter((p) => p.trim()).length, step = Math.min(70, 1500 / n);
  let k = 0;
  box.innerHTML = parts.map((p) => (p.trim() ? `<span style="--d:${Math.round(k++ * step)}ms">${Shell.esc(p)}</span>` : Shell.esc(p))).join("");
  ta.hidden = true;
  box.hidden = false;
  streamTimer = setTimeout(endStream, k * step + 560);
}
function endStream() {
  const box = $("stream"), ta = $("draftText");
  clearTimeout(streamTimer);
  if (box.hidden) return;
  const h = box.offsetHeight;
  box.hidden = true;
  ta.hidden = false;
  fit(h);
  ta.focus({ preventScroll: true });
  ta.setSelectionRange(ta.value.length, ta.value.length);
}

function reset() {
  pending = null;
  clearTimeout(streamTimer);
  if (draftPlayer) draftPlayer.stop();
  if (draftUrl) { URL.revokeObjectURL(draftUrl); draftUrl = null; }
  $("draft").hidden = true;
  $("stream").hidden = true;
  const hero = $("hero");
  if (hero.hidden) { hero.hidden = false; replay(hero, "enter"); }
  ring.fill(0);
  frac = 0;
  $("secs").textContent = Shell.num(0, 1);
  setMode("idle");
}

async function save() {
  if (!pending || saving) return;
  endStream();
  saving = true;
  $("save").disabled = true;
  try {
    await Shell.send("/api/entries", { token: pending.token, transcript: $("draftText").value });
    Shell.burst($("save"));
    Shell.toast(ECHO.t("r.saved"));
    fresh = true;
    reset();
    await loadEntries();
  } catch (e) {
    Shell.toast(ECHO.t("e.generic", { e: e.message }), true);
  } finally {
    saving = false;
    $("save").disabled = false;
  }
}

// Clips: the bundled validation clips, any audio file in /data, or a file from this computer go
// through the same transcription and save steps as a recording.
let clips = [];
function renderClips() {
  const pick = $("clipPick");
  const keep = pick.value;
  pick.innerHTML = clips.map((c, i) => {
    const label = c.source === "input" ? ECHO.t("r.clipinput", { name: c.label }) : c.label;
    return `<option value="${i}">${Shell.esc(label)}</option>`;
  }).join("");
  if (keep) pick.value = keep;
  $("clipGo").disabled = !clips.length;
  pick.disabled = !clips.length;
}
async function loadClips() {
  try { clips = (await Shell.api("/api/clips")).clips || []; } catch { clips = []; }
  $("clipbox").hidden = false;
  renderClips();
}
async function useClip(getBlob) {
  if (mode !== "idle" || pending) return;
  setMode("working");
  try { send(await getBlob()); }
  catch (e) { Shell.toast(ECHO.t("r.fail", { e: e.message }), true); reset(); }
}
$("clipGo").onclick = () => {
  const c = clips[Number($("clipPick").value)];
  if (!c) return;
  useClip(async () => {
    const res = await fetch(c.url);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.blob();
  });
};
$("clipFile").onchange = (e) => {
  const f = e.target.files[0];
  e.target.value = "";
  if (f) useClip(async () => f);
};

orb.onclick = () => (mode === "recording" ? stop() : start());
$("save").onclick = save;
$("discard").onclick = () => { reset(); Shell.toast(ECHO.t("r.discarded")); };
$("stream").onclick = endStream;
$("draftText").addEventListener("input", () => fit());
$("draftText").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); save(); }
});
document.addEventListener("keydown", (e) => {
  if (!$("stream").hidden && !["Shift", "Control", "Alt", "Meta", "Tab"].includes(e.key)) { endStream(); return; }
  if (e.code !== "Space" || e.repeat || !me || pending) return;
  if (e.target.closest("input, textarea, button, a, select, dialog, [role=slider]")) return;
  e.preventDefault();
  if (mode === "recording") stop();
  else if (mode === "idle" && canRecord()) start();
});
window.addEventListener("beforeunload", (e) => {
  if (pending || mode === "recording") { e.preventDefault(); e.returnValue = ECHO.t("r.leave"); }
});

// Greeting, overview and recent entries
function greet() {
  const hour = new Date().getHours(), max = Shell.num(MAX_MS / 1000);
  const key = hour < 12 ? "r.morning" : hour < 17 ? "r.afternoon" : "r.evening";
  $("hello").innerHTML = `<span>${ECHO.t(key, { name: `<bdi>${Shell.esc(me.name)}</bdi>` })}</span> <em>${Shell.esc(ECHO.t("r.ask")).replace(/\?$/, '<span class="q">?</span>')}</em>`;
  $("today").textContent = new Date().toLocaleDateString(ECHO.lang === "ar" ? "ar-EG" : "en-GB",
    { weekday: "long", day: "numeric", month: "long", year: "numeric" });
  $("of").textContent = ECHO.t("r.of", { max });
  $("kbdHint").innerHTML = ECHO.t("r.hint", { max });
  $("touchHint").textContent = ECHO.t("r.touch", { max });
}

function streak() {
  const days = new Set(entries.map((e) => Shell.dayKey(e.created)));
  const d = new Date();
  if (!days.has(Shell.dayKey(d))) d.setDate(d.getDate() - 1);
  let n = 0;
  while (days.has(Shell.dayKey(d))) { n += 1; d.setDate(d.getDate() - 1); }
  return n;
}

function renderStats() {
  const esc = Shell.esc, t = ECHO.t;
  const seconds = entries.reduce((s, e) => s + (e.duration || 0), 0), minutes = seconds / 60;
  const n = streak(), today = entries.some((e) => Shell.dayKey(e.created) === Shell.dayKey(new Date()));
  const weekAgo = Date.now() - 7 * 864e5, week = entries.filter((e) => new Date(e.created).getTime() >= weekAgo).length;
  const md = minutes && minutes < 10 ? 1 : 0;
  if (firstStats) {
    Shell.count($("nStreak"), n);
    Shell.count($("nEntries"), entries.length);
    Shell.count($("nMinutes"), minutes, md);
    firstStats = false;
  } else {
    $("nStreak").textContent = Shell.num(n);
    $("nEntries").textContent = Shell.num(entries.length);
    $("nMinutes").textContent = Shell.num(minutes, md);
  }
  $("streakNote").textContent = t(!n ? "r.streak0" : today ? "r.streaktoday" : "r.streakkeep");
  $("weekNote").textContent = t("r.week", { n: Shell.num(week) });
  $("avgNote").textContent = entries.length ? t("r.avg", { s: Shell.num(seconds / entries.length) })
    : t("r.avg0", { max: Shell.num(MAX_MS / 1000) });
  const box = $("recent");
  if (!entries.length) {
    box.innerHTML = `<div class="empty"><span class="mini" aria-hidden="true"></span><strong>${esc(t("r.empty"))}</strong><p>${esc(t("r.emptylede"))}</p></div>`;
    return;
  }
  box.innerHTML = entries.slice(0, 5).map((e, i) => `
    <a class="row${i === 0 && fresh ? " new" : ""}" href="/journal#e-${esc(e.id)}">
      <span class="when"><strong>${esc(Shell.dayLabel(e.created))}</strong>
        <span class="num">${esc(Shell.time(e.created))} · ${esc(t("r.len", { d: Shell.num(e.duration, 0) }))}</span></span>
      <span class="excerpt" dir="auto">${esc(e.transcript)}</span>
      <span class="go">${Shell.icons.arrow}</span>
    </a>`).join("") + (entries.length < 5 ? `
    <div class="row ghost" aria-hidden="true"><span class="when"><strong>${esc(t("r.next"))}</strong></span>
      <span class="excerpt">${esc(t("r.nextlede"))}</span><span class="go">${Shell.icons.record}</span></div>` : "");
  fresh = false;
}

async function loadEntries() {
  entries = await Shell.api("/api/entries");
  renderStats();
}

Shell.start("record", async (info) => {
  me = info.profile;
  $("notice").hidden = !!canRecord();
  $("notice").textContent = ECHO.t("r.nomic");
  greet();
  setMode("idle");
  $("secs").textContent = Shell.num(0, 1);
  loadClips();
  await loadEntries();
});
ECHO.onChange(() => {
  if (!me) return;
  greet();
  setMode(mode);
  $("notice").textContent = ECHO.t("r.nomic");
  $("secs").textContent = Shell.num(mode === "recording" ? (Date.now() - startedAt) / 1000 : 0, 1);
  $("draftText").placeholder = ECHO.t("r.nothing");
  if (pending) { $("draftChips").innerHTML = Shell.chips(pending); $("draftMood").innerHTML = Shell.mood(pending, true); }
  renderStats();
  renderClips();
});
