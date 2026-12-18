// Collection: a new speaker agrees, writes about their day, then reads it aloud one sentence at
// a time. Each kept sentence is saved at once as its own 5 to 20 s clip with its text, so the
// text and the audio line up by construction. Nothing is sent anywhere but this laptop's app.
const $ = (id) => document.getElementById(id);
const MIN_MS = 5000, MAX_MS = 20000, RING = 72, WPS = 2.2;
let sentences = [], kept = [], idx = 0, speaker = null;
let mode = "idle", recorder = null, stream = null, audioCtx = null, analyser = null, buf = null;
let startedAt = 0, frame = 0, frac = 0, lvl = 0, take = null, takeUrl = null, busy = false, saveTimer = 0;
const ring = new Float32Array(RING);

ECHO.add({
  en: {
    "k.h": "Tell us about <em>your day.</em>", "k.sub": "Your voice helps ECHO understand Egyptian Arabic. It takes about ten minutes.",
    "k.s1": "Agree", "k.s2": "Write", "k.s3": "Read", "k.s4": "Done",
    "k.agreeh": "Before you start",
    "k.t1h": "What you will do", "k.t1": "Write a few lines about your day in Egyptian Arabic, then read them aloud one sentence at a time.",
    "k.t2h": "What is kept", "k.t2": "The recording of each sentence and the text you wrote. Your name is kept apart, only to link this consent to your recordings.",
    "k.t3h": "How it is used", "k.t3": "To train the speech recognition of ECHO, a DSAI 456 course project. Everything stays on this laptop and is deleted within 90 days after the course is graded.",
    "k.t4h": "Your choice", "k.t4": "Taking part is voluntary. You can stop at any time, and you can ask for your recordings to be removed, also later.",
    "k.private": "Please leave out anything you want to keep private, such as other people's full names or phone numbers.",
    "k.name": "Your name", "k.agree": "I agree to take part on these terms.",
    "k.fresh": "I have not recorded diary or vocal-style audio for ECHO before.",
    "k.begin": "Start", "k.notyou": "Not you? End this session",
    "k.writeh": "Write it down <em>first.</em>",
    "k.r1": "Write the way you talk: Egyptian Arabic, not formal Arabic.",
    "k.r2": "One sentence per line, about 12 to 35 words. Each line takes 5 to 20 seconds to read.",
    "k.r3": "English words in English letters: <span dir=\"ltr\">meeting, laptop, deadline</span>.",
    "k.r4": "Numbers in words: <span dir=\"rtl\" lang=\"ar\">تلاتة</span>, not 3.",
    "k.textlabel": "Your day", "k.placeholder": "صحيت النهارده بدري عشان عندي محاضرة الساعة تمانية ونزلت من البيت من غير فطار\nركبت المترو وكان زحمة جدا بس الحمد لله وصلت في الميعاد",
    "k.words": "{n} words", "k.ok": "Good", "k.short": "Short: add a few words, or join it with the next line",
    "k.long": "Long: split it into two lines", "k.digits": "Write the numbers in words",
    "k.tally": "{n} sentences · about {m} min to read", "k.tally0": "Start with your morning. Each new line is one sentence.",
    "k.toread": "Start reading",
    "k.count": "Sentence {i} of {n}", "k.edit": "Edit the text",
    "k.edithint": "Change the text so it matches exactly what you will say.", "k.cancel": "Cancel", "k.editsave": "Use this text",
    "k.of": "of {max} s", "k.idle": "Ready when you are", "k.recording": "Listening", "k.saving": "Saving",
    "k.record": "Start recording", "k.stop": "Stop recording",
    "k.rechint": "Read the sentence at your normal pace. Press Space or the circle to start and to stop.",
    "k.held": "Listen back, then keep it", "k.again": "Record again", "k.keep": "Keep it",
    "k.keyhint": "<kbd>Enter</kbd> keeps it, <kbd>R</kbd> records again",
    "k.tooshort": "That took {d} s. A sentence needs at least 5 seconds: read a little slower, or add words with Edit the text.",
    "k.kept": "{n} of {total} kept", "k.kept0": "Nothing kept yet", "k.undo": "Take back the last one",
    "k.nomic": "Recording needs the microphone. Open this page on this laptop at http://127.0.0.1, then allow the microphone.",
    "k.micfail": "The microphone is not available: {e}", "k.fail": "Could not save it: {e}",
    "k.doneh": "That's everything. <em>Thank you.</em>",
    "k.donetext": "You recorded {n} sentences, {s} seconds of speech.",
    "k.code": "Your code, if you ever want your recordings removed:", "k.next": "Next person",
    "k.end": "End this session? What was kept so far stays saved.", "k.endok": "End session",
  },
  ar: {
    "k.h": "احكِ لنا عن <em>يومك.</em>", "k.sub": "صوتك يساعد ECHO على فهم العامية المصرية. يستغرق ذلك نحو عشر دقائق.",
    "k.s1": "الموافقة", "k.s2": "الكتابة", "k.s3": "القراءة", "k.s4": "تم",
    "k.agreeh": "قبل أن تبدأ",
    "k.t1h": "ما الذي ستفعله", "k.t1": "اكتب بضعة أسطر عن يومك بالعامية المصرية، ثم اقرأها بصوت عالٍ جملةً جملة.",
    "k.t2h": "ما الذي يُحفظ", "k.t2": "تسجيل كل جملة والنص الذي كتبته. يُحفظ اسمك منفصلًا، فقط لربط هذه الموافقة بتسجيلاتك.",
    "k.t3h": "الاستخدام", "k.t3": "لتدريب نظام التعرف على الكلام في ECHO، وهو مشروع مقرر DSAI 456. يبقى كل شيء على هذا الجهاز، ويُحذف خلال 90 يومًا بعد رصد درجات المقرر.",
    "k.t4h": "حرية الاختيار", "k.t4": "المشاركة تطوعية. يمكنك التوقف في أي وقت، ويمكنك أن تطلب حذف تسجيلاتك ولو لاحقًا.",
    "k.private": "من فضلك لا تكتب شيئًا تريد أن يبقى خاصًا، مثل الأسماء الكاملة لأشخاص آخرين أو أرقام الهواتف.",
    "k.name": "اسمك", "k.agree": "أوافق على المشاركة بهذه الشروط.",
    "k.fresh": "لم أسجّل من قبل يوميات أو نبرات صوتية لمشروع ECHO.",
    "k.begin": "ابدأ", "k.notyou": "لست أنت؟ أنهِ هذه الجلسة",
    "k.writeh": "اكتبه <em>أولًا.</em>",
    "k.r1": "اكتب كما تتكلم: بالعامية المصرية، وليس بالفصحى.",
    "k.r2": "جملة في كل سطر، من 12 إلى 35 كلمة تقريبًا. كل سطر يستغرق من 5 إلى 20 ثانية في القراءة.",
    "k.r3": "الكلمات الإنجليزية بحروف إنجليزية: <span dir=\"ltr\">meeting, laptop, deadline</span>.",
    "k.r4": "الأرقام بالحروف: تلاتة، وليس 3.",
    "k.textlabel": "يومك", "k.placeholder": "صحيت النهارده بدري عشان عندي محاضرة الساعة تمانية ونزلت من البيت من غير فطار\nركبت المترو وكان زحمة جدا بس الحمد لله وصلت في الميعاد",
    "k.words": "{n} كلمة", "k.ok": "جيد", "k.short": "قصيرة: أضف بضع كلمات، أو اضمّها إلى السطر التالي",
    "k.long": "طويلة: قسّمها إلى سطرين", "k.digits": "اكتب الأرقام بالحروف",
    "k.tally": "{n} جمل · نحو {m} دقيقة من القراءة", "k.tally0": "ابدأ بصباحك. كل سطر جديد جملة واحدة.",
    "k.toread": "ابدأ القراءة",
    "k.count": "الجملة {i} من {n}", "k.edit": "عدّل النص",
    "k.edithint": "غيّر النص ليطابق تمامًا ما ستقوله.", "k.cancel": "إلغاء", "k.editsave": "استخدم هذا النص",
    "k.of": "من {max} ث", "k.idle": "جاهز حين تكون جاهزًا", "k.recording": "جارٍ الاستماع", "k.saving": "جارٍ الحفظ",
    "k.record": "ابدأ التسجيل", "k.stop": "أوقف التسجيل",
    "k.rechint": "اقرأ الجملة بسرعتك المعتادة. اضغط Space أو الدائرة للبدء وللإيقاف.",
    "k.held": "استمع إليها، ثم احتفظ بها", "k.again": "سجّل مرة أخرى", "k.keep": "احتفظ بها",
    "k.keyhint": "<kbd>Enter</kbd> للاحتفاظ بها، و<kbd>R</kbd> للتسجيل مرة أخرى",
    "k.tooshort": "استغرقت {d} ث. الجملة تحتاج 5 ثوانٍ على الأقل: اقرأ أبطأ قليلًا، أو أضف كلمات من «عدّل النص».",
    "k.kept": "حُفظت {n} من {total}", "k.kept0": "لم يُحفظ شيء بعد", "k.undo": "استرجع الأخيرة",
    "k.nomic": "التسجيل يحتاج إلى الميكروفون. افتح هذه الصفحة على هذا الجهاز على العنوان http://127.0.0.1، ثم اسمح باستخدام الميكروفون.",
    "k.micfail": "الميكروفون غير متاح: {e}", "k.fail": "تعذّر الحفظ: {e}",
    "k.doneh": "هذا كل شيء. <em>شكرًا لك.</em>",
    "k.donetext": "سجّلت {n} جمل، {s} ثانية من الكلام.",
    "k.code": "رمزك، إن أردت يومًا حذف تسجيلاتك:", "k.next": "الشخص التالي",
    "k.end": "إنهاء هذه الجلسة؟ ما حُفظ حتى الآن يبقى محفوظًا.", "k.endok": "أنهِ الجلسة",
  },
});

const t = (k, v) => ECHO.t(k, v);
const stage = $("stage"), orb = $("rec"), glyph = $("glyph"), canvas = $("ring"), g = canvas.getContext("2d");
const canRecord = () => window.isSecureContext && navigator.mediaDevices && window.MediaRecorder;
const words = (s) => s.trim().split(/\s+/).filter(Boolean).length;

// ---------- Steps ----------
function show(step) {
  for (const [id, name] of [["sAgree", "agree"], ["sWrite", "write"], ["sRead", "read"], ["sDone", "done"]]) {
    const el = $(id), on = name === step;
    if (on && el.hidden) { el.hidden = false; el.classList.remove("enter"); void el.offsetWidth; el.classList.add("enter"); }
    else if (!on) el.hidden = true;
  }
  const order = ["agree", "write", "read", "done"], at = order.indexOf(step);
  document.querySelectorAll("#steps li").forEach((li) => {
    const i = order.indexOf(li.dataset.step);
    li.classList.toggle("now", i === at);
    li.classList.toggle("past", i < at);
    if (i === at) li.setAttribute("aria-current", "step"); else li.removeAttribute("aria-current");
  });
  window.scrollTo({ top: 0, behavior: Shell.reduced() ? "auto" : "smooth" });
}

// ---------- 1. Consent ----------
const agreeOk = () => $("name").value.trim() && $("agree").checked && $("fresh").checked;
["name", "agree", "fresh"].forEach((id) => $(id).addEventListener("input", () => { $("begin").disabled = !agreeOk(); }));
$("agreeForm").onsubmit = async (e) => {
  e.preventDefault();
  if (!agreeOk() || busy) return;
  busy = true;
  try {
    const r = await Shell.send("/api/collect/start", { name: $("name").value.trim(), agree: true, new_speaker: true, lang: ECHO.lang });
    speaker = r.id;
    $("name").value = ""; $("agree").checked = false; $("fresh").checked = false; $("begin").disabled = true;
    sentences = []; kept = []; idx = 0;
    $("text").value = "";
    renderLines();
    show("write");
    $("text").focus();
  } catch (x) { Shell.toast(t("k.fail", { e: x.message }), true); }
  finally { busy = false; }
};

// ---------- 2. Writing ----------
// A line is one sentence; a long paragraph is also split after . ! ? or ؟ so nothing is too long by accident.
const split = (text) => text.split(/\n+/).flatMap((l) => l.split(/(?<=[.!?؟])\s+/)).map((l) => l.trim()).filter(Boolean);
function verdict(s) {
  if (/[0-9٠-٩]/.test(s)) return "digits";
  const n = words(s);
  return n < 6 ? "short" : n > 50 ? "long" : "ok";
}
function renderLines() {
  const list = split($("text").value);
  $("lines").innerHTML = list.map((s, i) => {
    const v = verdict(s), n = words(s), soft = v === "ok" && (n < 12 || n > 35);
    return `<div class="line ${v}${soft ? " soft" : ""}"><span class="n num">${Shell.num(i + 1)}</span>
      <span class="txt" dir="rtl">${Shell.esc(s)}</span>
      <span class="chip ${v === "ok" ? "sky" : ""}">${v === "ok" ? Shell.esc(t("k.words", { n: Shell.num(n) })) : Shell.esc(t("k." + v))}</span></div>`;
  }).join("");
  const total = list.reduce((a, s) => a + words(s), 0);
  $("tally").textContent = list.length ? t("k.tally", { n: Shell.num(list.length), m: Shell.num(Math.max(1, Math.round(total / WPS / 60))) }) : t("k.tally0");
  $("toRead").disabled = list.length < 3 || list.some((s) => verdict(s) !== "ok");
  return list;
}
$("text").addEventListener("input", () => {
  renderLines();
  fitText($("text"));
  clearTimeout(saveTimer);
  saveTimer = setTimeout(() => Shell.send("/api/collect/text", { text: $("text").value }).catch(() => {}), 700);
});
function fitText(el) { el.style.height = "auto"; el.style.height = `${el.scrollHeight + 2}px`; }
$("toRead").onclick = async () => {
  sentences = renderLines();
  await Shell.send("/api/collect/text", { text: sentences.join("\n") }).catch(() => {});
  idx = kept.length;
  show("read");
  renderSentence(true);
};

// ---------- 3. Reading ----------
function renderSentence(first = false) {
  const say = $("say");
  const put = () => {
    say.textContent = sentences[idx] || "";
    $("readH").textContent = t("k.count", { i: Shell.num(idx + 1), n: Shell.num(sentences.length) });
    $("meter").style.transform = `scaleX(${(kept.length / Math.max(1, sentences.length)).toFixed(3)})`;
    $("keptText").textContent = kept.length ? t("k.kept", { n: Shell.num(kept.length), total: Shell.num(sentences.length) }) : t("k.kept0");
    $("undo").hidden = !kept.length;
  };
  if (first || Shell.reduced()) { put(); return; }
  say.classList.add("out");
  setTimeout(() => { put(); say.classList.remove("out"); say.classList.add("in"); setTimeout(() => say.classList.remove("in"), 500); }, 220);
}
$("editBtn").onclick = () => {
  $("editText").value = sentences[idx] || "";
  $("editBox").hidden = false;
  $("say").hidden = true;
  fitText($("editText"));
  $("editText").focus();
};
$("editText").addEventListener("input", () => fitText($("editText")));
$("editCancel").onclick = () => { $("editBox").hidden = true; $("say").hidden = false; };
$("editSave").onclick = () => {
  const v = $("editText").value.trim().replace(/\s+/g, " ");
  if (!v) return;
  if (verdict(v) === "digits") { Shell.toast(t("k.digits"), true); return; }
  sentences[idx] = v;
  Shell.send("/api/collect/text", { text: sentences.join("\n") }).catch(() => {});
  $("editBox").hidden = true; $("say").hidden = false;
  renderSentence(true);
};

// The ring is a 20-second clock, as on the Record page, with a mark at the 5-second minimum.
function fitCanvas() {
  const r = canvas.getBoundingClientRect(), d = devicePixelRatio || 1;
  canvas.width = Math.round(r.width * d);
  canvas.height = Math.round(r.height * d);
  draw(performance.now());
}
function draw(now) {
  const W = canvas.width;
  if (!W) return;
  const c = W / 2, r0 = W * 0.305, span = W * 0.15, filled = mode === "idle" ? 0 : Math.min(RING, Math.ceil(frac * RING));
  const minTick = Math.round((MIN_MS / MAX_MS) * RING);
  g.clearRect(0, 0, W, W);
  g.lineCap = "round";
  g.lineWidth = Math.max(2, W * 0.0085);
  for (let i = 0; i < RING; i++) {
    const a = -Math.PI / 2 + (i / RING) * Math.PI * 2;
    let amp, color;
    if (i < filled) {
      amp = 0.08 + 0.92 * ring[i];
      const k = i / (RING - 1);
      color = `rgba(${Math.round(51 + 204 * k)},${Math.round(88 + 18 * k)},${Math.round(224 - 193 * k)},0.92)`;
    } else if (mode === "idle") {
      const w = (0.5 + 0.5 * Math.sin(a * 4 + now * 0.0011)) * (0.7 + 0.3 * Math.sin(a * 3 - now * 0.0007));
      amp = 0.03 + 0.12 * w;
      color = `rgba(15,26,61,${(0.12 + 0.16 * w).toFixed(3)})`;
    } else {
      amp = i === minTick ? 0.3 : 0.04;
      color = i === minTick ? "rgba(255,106,31,0.8)" : "rgba(15,26,61,0.14)";
    }
    g.strokeStyle = color;
    g.beginPath();
    g.moveTo(c + Math.cos(a) * r0, c + Math.sin(a) * r0);
    g.lineTo(c + Math.cos(a) * (r0 + amp * span), c + Math.sin(a) * (r0 + amp * span));
    g.stroke();
  }
}
new ResizeObserver(fitCanvas).observe(canvas);
function loop(now) {
  frame = 0;
  if ($("sRead").hidden) return;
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
    $("secs").classList.toggle("ok", ms >= MIN_MS);
    if (ms >= MAX_MS) stop();
  }
  draw(now);
  if (mode !== "idle" || !Shell.reduced()) frame = requestAnimationFrame(loop);
}
const kick = () => { cancelAnimationFrame(frame); frame = requestAnimationFrame(loop); };
function setMode(next) {
  mode = next;
  stage.dataset.state = next === "saving" ? "working" : next;
  $("stateText").textContent = t("k." + next);
  orb.setAttribute("aria-label", t(next === "recording" ? "k.stop" : "k.record"));
  orb.disabled = next === "saving" || !canRecord();
  if (next !== "recording") { lvl = 0; orb.style.setProperty("--lvl", "1"); }
  glyph.innerHTML = next === "recording" ? Shell.icons.stop : next === "saving" ? '<span class="dots"><i></i><i></i><i></i></span>' : Shell.icons.record;
  kick();
}
async function start() {
  if (mode !== "idle" || take || busy || $("sRead").hidden || !$("editBox").hidden) return;
  busy = true;
  try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); }
  catch (e) { Shell.toast(t("k.micfail", { e: e.message }), true); return; }
  finally { busy = false; }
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
    const ms = Date.now() - startedAt;
    if (ms < MIN_MS) { Shell.toast(t("k.tooshort", { d: Shell.num(ms / 1000, 1) }), true); resetTake(); return; }
    showTake(new Blob(chunks, { type: recorder.mimeType }), ms);
  };
  ring.fill(0);
  frac = 0;
  startedAt = Date.now();
  recorder.start();
  setMode("recording");
}
function stop() {
  if (recorder && recorder.state === "recording") { recorder.stop(); setMode("idle"); }
}
function showTake(blob, ms) {
  take = blob;
  takeUrl = URL.createObjectURL(blob);
  const p = Shell.player(takeUrl, { duration: ms / 1000 });
  $("takePlayer").replaceChildren(p);
  $("take").hidden = false;
  $("stateText").textContent = t("k.held");
  stage.classList.add("held");
  orb.disabled = true;
  $("keep").focus();
}
function resetTake() {
  take = null;
  if (takeUrl) URL.revokeObjectURL(takeUrl);
  takeUrl = null;
  $("take").hidden = true;
  $("takePlayer").replaceChildren();
  stage.classList.remove("held");
  ring.fill(0);
  frac = 0;
  $("secs").textContent = Shell.num(0, 1);
  $("secs").classList.remove("ok");
  setMode("idle");
}
async function keep() {
  if (!take || busy || $("sRead").hidden || !sentences[idx]) return;
  busy = true;
  setMode("saving");
  const form = new FormData();
  form.append("audio", take, "sentence.webm");
  form.append("text", sentences[idx]);
  try {
    const r = await Shell.api("/api/collect/clip", { method: "POST", body: form });
    kept.push({ clip_id: r.clip_id, text: sentences[idx], duration: r.duration });
    Shell.burst($("keep"));
    resetTake();
    idx += 1;
    if (idx >= sentences.length) finish(); else renderSentence();
  } catch (x) {
    Shell.toast(t("k.fail", { e: x.message }), true);
    setMode("idle");
    orb.disabled = true;
  } finally { busy = false; }
}
orb.onclick = () => (mode === "recording" ? stop() : start());
$("again").onclick = () => { resetTake(); start(); };
$("keep").onclick = keep;
$("undo").onclick = async () => {
  const last = kept[kept.length - 1];
  if (!last || busy || mode !== "idle") return;
  await Shell.send("/api/collect/drop", { clip_id: last.clip_id }).catch(() => {});
  kept.pop();
  resetTake();
  idx = kept.length;
  renderSentence();
};
document.addEventListener("keydown", (e) => {
  if ($("sRead").hidden || e.target.closest("input, textarea") || e.ctrlKey || e.metaKey || e.altKey) return;
  if (e.code === "Space" && !take) { e.preventDefault(); orb.click(); }
  else if (e.key === "Enter" && take) { e.preventDefault(); keep(); }
  else if ((e.key === "r" || e.key === "R") && take) { e.preventDefault(); $("again").click(); }
});

// ---------- 4. Done ----------
async function finish() {
  try {
    const r = await Shell.send("/api/collect/finish", {});
    $("doneText").textContent = t("k.donetext", { n: Shell.num(r.clips), s: Shell.num(Math.round(r.seconds)) });
    $("doneCode").textContent = r.id;
  } catch (x) { Shell.toast(t("k.fail", { e: x.message }), true); }
  speaker = null;
  show("done");
  Shell.burst(document.querySelector("#sDone .badge"));
}
$("nextPerson").onclick = () => { show("agree"); $("name").focus(); };
document.querySelectorAll("[data-end]").forEach((b) => {
  b.onclick = async () => {
    const ok = await Shell.confirm({ title: t("k.notyou"), body: t("k.end"), ok: t("k.endok"), icon: "users" });
    if (!ok) return;
    resetTake();
    await Shell.send("/api/collect/finish", {}).catch(() => {});
    speaker = null;
    show("agree");
  };
});

function applyText() {
  document.querySelectorAll("#steps i, .krules i").forEach((el) => { el.dataset.n ||= el.textContent; el.textContent = Shell.num(+el.dataset.n); });
  $("text").placeholder = t("k.placeholder");
  $("of").textContent = t("k.of", { max: Shell.num(MAX_MS / 1000) });
  $("recHint").textContent = canRecord() ? t("k.rechint") : t("k.nomic");
  if (!$("sWrite").hidden) renderLines();
  if (!$("sRead").hidden) { renderSentence(true); setMode(mode); if (take) { $("stateText").textContent = t("k.held"); orb.disabled = true; } }
}
ECHO.onChange(applyText);

// A session left open (a refresh, or a closed tab) carries on where it stopped.
Shell.startOpen("collect", async () => {
  Shell.paintOrb($("orbPaint"));
  applyText();
  setMode("idle");
  const st = await Shell.api("/api/collect/state").catch(() => ({ id: null }));
  if (!st.id) { show("agree"); return; }
  speaker = st.id;
  kept = st.clips;
  $("text").value = st.written || "";
  sentences = split(st.written || "");
  renderLines();
  if (kept.length && kept.length < sentences.length) { idx = kept.length; show("read"); renderSentence(true); }
  else { show("write"); fitText($("text")); }
});
