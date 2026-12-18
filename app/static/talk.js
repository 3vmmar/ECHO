// Free speech: a new speaker agrees, then talks about anything, up to 3 minutes per recording.
// The app cuts a submitted recording at its pauses into clips of 5 to 20 s, and the person running
// the session listens to each one and types what was said, from the audio alone (never from a
// model's output). A clip can wait for its transcript; clips waiting
// from any session are typed later from the queue on the first step. Nothing leaves this laptop.
const $ = (id) => document.getElementById(id);
const MIN_MS = 5000, MAX_MS = 180000, RING = 72;
// Speech cues in Egyptian Arabic, in both interface languages, so the answer comes in Egyptian too.
const IDEAS = [
  "عملت إيه النهارده الصبح؟", "احكي لنا عن مادة بتاخدها الترم ده.", "إيه أحسن مكان تاكل فيه جنب الجامعة؟",
  "احكي لنا الطريق بتاعك للجامعة النهارده.", "ناوي تعمل إيه آخر الأسبوع؟", "احكي لنا عن فيلم أو مسلسل شفته قريب.",
  "لو تقدر تغيّر حاجة في الكلية، هتغيّر إيه؟", "احكي لنا عن رحلة فاكرها.", "بتعمل إيه لما يكون عندك يوم فاضي؟",
  "مين شخص اتعلمت منه كتير، وليه؟",
];
// Exclusion reasons are stored in English whatever the interface language, so the log stays uniform.
const REASONS = ["unclear speech", "background noise", "overlapping voices", "not Egyptian Arabic", "private content"];
let clips = [], batch = [], open = null, where = "talk", queue = [], qi = 0, idea = Math.floor(Math.random() * IDEAS.length);
let mode = "idle", recorder = null, stream = null, audioCtx = null, analyser = null, buf = null;
let startedAt = 0, takeMs = 0, frame = 0, frac = 0, lvl = 0, take = null, takeUrl = null, busy = false;
const ring = new Float32Array(RING);

ECHO.add({
  en: {
    "tk.h": "Talk to us, <em>about anything.</em>", "tk.sub": "Your voice helps ECHO understand Egyptian Arabic. Talk freely for up to three minutes at a time.",
    "tk.s1": "Agree", "tk.s2": "Talk", "tk.s3": "Done",
    "tk.agreeh": "Before you start",
    "tk.t1h": "What you will do", "tk.t1": "Talk freely in Egyptian Arabic about anything you like, without reading, for up to 3 minutes per recording. Press the circle to start and to stop.",
    "tk.t2h": "What is kept", "tk.t2": "Your recordings, cut into short pieces, and what you said, typed by a member of the ECHO team who listens to it. Your name and student ID are kept apart, only to link this consent to your recordings.",
    "tk.t3h": "How it is used", "tk.t3": "Your audio will be used to train an ASR (speech recognition) model.",
    "tk.t4h": "Your choice", "tk.t4": "Taking part is voluntary. You can stop at any time, and you can ask for your recordings to be removed, also later.",
    "tk.private": "Please leave out anything you want to keep private, such as other people's full names or phone numbers.",
    "tk.name": "Your name", "tk.student": "Student ID", "tk.agree": "I agree to take part on these terms.",
    "tk.fresh": "I have not recorded diary or vocal-style audio for ECHO before.",
    "tk.begin": "Start", "tk.notyou": "Not you? End this session",
    "tk.ideah": "Need an idea?", "tk.another": "Another idea", "tk.count": "Recording {i}",
    "tk.of": "of {max}", "tk.idle": "Ready when you are", "tk.recording": "Listening", "tk.saving": "Saving",
    "tk.record": "Start recording", "tk.stop": "Stop recording",
    "tk.rechint": "Talk at your normal pace, up to 3 minutes, and pause for a moment between sentences. Press Space or the circle to start and to stop.",
    "tk.held": "Listen back, then submit it", "tk.again": "Record again",
    "tk.redoh": "Record again?", "tk.redo": "The recording you just made ({d}) will be deleted.", "tk.keep": "Submit recording",
    "tk.keyhint": "<kbd>Enter</kbd> submits it, <kbd>R</kbd> records again",
    "tk.tooshort": "That took {d} s. A recording needs at least 5 seconds: say a little more.",
    "tk.typeh": "Type what was said", "tk.piece": "{i} of {n}",
    "tk.r1": "Only what you hear, in Egyptian spelling", "tk.r2": "English words in English letters: <span dir=\"ltr\">meeting</span>",
    "tk.r3": "Numbers in words, not digits", "tk.r4": "Hesitations: <span dir=\"rtl\" lang=\"ar\">اا</span> or <span dir=\"rtl\" lang=\"ar\">امم</span>",
    "tk.later": "Type it later", "tk.laterall": "Type the rest later", "tk.cancel": "Cancel", "tk.bad": "Can't make it out",
    "tk.save": "Submit transcript", "tk.savehint": "<kbd>Ctrl</kbd> + <kbd>Enter</kbd> submits, <kbd>Esc</kbd> plays or pauses the clip",
    "tk.digits": "Write the numbers in words.",
    "tk.exhint": "Exclude the clip if the speech is unclear, overlaps, or holds something private. Pick a reason or type one.",
    "tk.reason": "Reason", "tk.exok": "Exclude this clip",
    "tk.st.pending": "Waiting for text", "tk.st.done": "Typed", "tk.st.excluded": "Excluded",
    "tk.none": "No transcript yet", "tk.sec": "s", "tk.check": "Check", "tk.checkt": "The text looks short or long for this clip. Open it to check.",
    "tk.clips": "Recorded pieces", "tk.tally0": "No recordings yet", "tk.tally": "Pieces: {n} · {s} of speech", "tk.tallyp": " · {p} waiting for text",
    "tk.finish": "Finish", "tk.end": "End this session? What was kept so far stays saved.", "tk.endok": "End session",
    "tk.qtext": "{n} pieces are waiting for a transcript.", "tk.qtext1": "One piece is waiting for a transcript.",
    "tk.qopen": "Type them now", "tk.queueh": "Waiting for a transcript", "tk.qback": "Back to the first step",
    "tk.qcount": "{i} of {n} · speaker {s}", "tk.qdone": "Every piece has a transcript now.",
    "tk.nomic": "Recording needs the microphone. Open this page on this laptop at http://127.0.0.1, then allow the microphone.",
    "tk.micfail": "The microphone is not available: {e}", "tk.fail": "Could not save it: {e}",
    "tk.doneh": "That's everything. <em>Thank you.</em>", "tk.donetext": "You recorded {s} of speech, saved as {n} short pieces.",
    "tk.donetext1": "You recorded {s} of speech.",
    "tk.donepending": "{n} of them still wait for a transcript: find them on the first step, under Type them now.",
    "tk.donepending1": "One of them still waits for a transcript: find it on the first step, under Type them now.",
    "tk.code": "Your code, if you ever want your recordings removed:", "tk.next": "Next person",
  },
  ar: {
    "tk.h": "تحدّث إلينا <em>عن أي شيء.</em>", "tk.sub": "صوتك يساعد ECHO على فهم العامية المصرية. تحدّث بحرية حتى ثلاث دقائق في كل مرة.",
    "tk.s1": "الموافقة", "tk.s2": "الحديث", "tk.s3": "تم",
    "tk.agreeh": "قبل أن تبدأ",
    "tk.t1h": "ما الذي ستفعله", "tk.t1": "تحدّث بحرية بالعامية المصرية عن أي شيء تحبه، من غير قراءة، حتى ٣ دقائق في كل تسجيل. اضغط الدائرة للبدء وللإيقاف.",
    "tk.t2h": "ما الذي يُحفظ", "tk.t2": "تسجيلاتك مقسّمة إلى مقاطع قصيرة، وما قلته مكتوبًا بيد أحد أعضاء فريق ECHO بعد الاستماع إليه. يُحفظ اسمك ورقمك الجامعي منفصلين، فقط لربط هذه الموافقة بتسجيلاتك.",
    "tk.t3h": "الاستخدام", "tk.t3": "سيُستخدم صوتك لتدريب نموذج للتعرف على الكلام (ASR).",
    "tk.t4h": "حرية الاختيار", "tk.t4": "المشاركة تطوعية. يمكنك التوقف في أي وقت، ويمكنك أن تطلب حذف تسجيلاتك ولو لاحقًا.",
    "tk.private": "من فضلك لا تذكر شيئًا تريد أن يبقى خاصًا، مثل الأسماء الكاملة لأشخاص آخرين أو أرقام الهواتف.",
    "tk.name": "اسمك", "tk.student": "الرقم الجامعي", "tk.agree": "أوافق على المشاركة بهذه الشروط.",
    "tk.fresh": "لم أسجّل من قبل يوميات أو نبرات صوتية لمشروع ECHO.",
    "tk.begin": "ابدأ", "tk.notyou": "لست أنت؟ أنهِ هذه الجلسة",
    "tk.ideah": "تحتاج فكرة؟", "tk.another": "فكرة أخرى", "tk.count": "التسجيل {i}",
    "tk.of": "من {max}", "tk.idle": "جاهز حين تكون جاهزًا", "tk.recording": "جارٍ الاستماع", "tk.saving": "جارٍ الحفظ",
    "tk.record": "ابدأ التسجيل", "tk.stop": "أوقف التسجيل",
    "tk.rechint": "تحدّث بسرعتك المعتادة حتى ٣ دقائق، وتوقّف لحظة بين الجمل. اضغط Space أو الدائرة للبدء وللإيقاف.",
    "tk.held": "استمع إليه، ثم أرسله", "tk.again": "سجّل مرة أخرى",
    "tk.redoh": "تسجيل من جديد؟", "tk.redo": "سيُحذف التسجيل الذي سجّلته الآن ({d}).", "tk.keep": "أرسل التسجيل",
    "tk.keyhint": "<kbd>Enter</kbd> لإرساله، و<kbd>R</kbd> للتسجيل مرة أخرى",
    "tk.tooshort": "استغرق {d} ث. التسجيل يحتاج ٥ ثوانٍ على الأقل: قل أكثر قليلًا.",
    "tk.typeh": "اكتب ما قيل", "tk.piece": "{i} من {n}",
    "tk.r1": "ما تسمعه فقط، بالكتابة المصرية", "tk.r2": "الكلمات الإنجليزية بحروف إنجليزية: <span dir=\"ltr\">meeting</span>",
    "tk.r3": "الأرقام بالحروف، لا بالأرقام", "tk.r4": "التردد: <span dir=\"rtl\" lang=\"ar\">اا</span> أو <span dir=\"rtl\" lang=\"ar\">امم</span>",
    "tk.later": "اكتبه لاحقًا", "tk.laterall": "اكتب الباقي لاحقًا", "tk.cancel": "إلغاء", "tk.bad": "لا أستطيع تمييزه",
    "tk.save": "أرسل النص", "tk.savehint": "<kbd>Ctrl</kbd> + <kbd>Enter</kbd> للإرسال، و<kbd>Esc</kbd> لتشغيل المقطع أو إيقافه",
    "tk.digits": "اكتب الأرقام بالحروف.",
    "tk.exhint": "استبعد المقطع إذا كان الكلام غير واضح أو متداخلًا أو فيه شيء خاص. اختر سببًا أو اكتبه.",
    "tk.reason": "السبب", "tk.exok": "استبعد هذا المقطع",
    "tk.st.pending": "ينتظر النص", "tk.st.done": "مكتوب", "tk.st.excluded": "مستبعد",
    "tk.none": "لا نص بعد", "tk.sec": "ث", "tk.check": "راجِع", "tk.checkt": "يبدو النص قصيرًا أو طويلًا على هذا المقطع. افتحه لمراجعته.",
    "tk.clips": "المقاطع المسجّلة", "tk.tally0": "لا تسجيلات بعد", "tk.tally": "المقاطع: {n} · مدة الكلام {s}", "tk.tallyp": " · {p} ينتظر النص",
    "tk.finish": "إنهاء", "tk.end": "إنهاء هذه الجلسة؟ ما حُفظ حتى الآن يبقى محفوظًا.", "tk.endok": "أنهِ الجلسة",
    "tk.qtext": "عدد المقاطع في انتظار النص: {n}.", "tk.qtext1": "مقطع واحد في انتظار النص.",
    "tk.qopen": "اكتبها الآن", "tk.queueh": "في انتظار النص", "tk.qback": "العودة إلى الخطوة الأولى",
    "tk.qcount": "{i} من {n} · المتحدث {s}", "tk.qdone": "كل المقاطع لها نص الآن.",
    "tk.nomic": "التسجيل يحتاج إلى الميكروفون. افتح هذه الصفحة على هذا الجهاز على العنوان http://127.0.0.1، ثم اسمح باستخدام الميكروفون.",
    "tk.micfail": "الميكروفون غير متاح: {e}", "tk.fail": "تعذّر الحفظ: {e}",
    "tk.doneh": "هذا كل شيء. <em>شكرًا لك.</em>", "tk.donetext": "مدة الكلام: {s}، محفوظة في مقاطع قصيرة عددها {n}.",
    "tk.donetext1": "مدة الكلام: {s}.",
    "tk.donepending": "ما زال منها في انتظار النص: {n}. تجدها في الخطوة الأولى تحت «اكتبها الآن».",
    "tk.donepending1": "ما زال واحد منها في انتظار النص. تجده في الخطوة الأولى تحت «اكتبها الآن».",
    "tk.code": "رمزك، إن أردت يومًا حذف تسجيلاتك:", "tk.next": "الشخص التالي",
  },
});

const t = (k, v) => ECHO.t(k, v);
const stage = $("stage"), orb = $("rec"), glyph = $("glyph"), canvas = $("ring"), g = canvas.getContext("2d");
const canRecord = () => window.isSecureContext && navigator.mediaDevices && window.MediaRecorder;
const digits = (s) => /[0-9٠-٩]/.test(s);
function fitText(el) { el.style.height = "auto"; el.style.height = `${el.scrollHeight + 2}px`; }

// ---------- Steps ----------
function show(step) {
  for (const [id, name] of [["sAgree", "agree"], ["sTalk", "talk"], ["sQueue", "queue"], ["sDone", "done"]]) {
    const el = $(id), on = name === step;
    if (on && el.hidden) { el.hidden = false; el.classList.remove("enter"); void el.offsetWidth; el.classList.add("enter"); }
    else if (!on) el.hidden = true;
  }
  // The queue is reached from the first step, so the first step stays lit.
  const order = ["agree", "talk", "done"], at = order.indexOf(step === "queue" ? "agree" : step);
  document.querySelectorAll("#steps li").forEach((li) => {
    const i = order.indexOf(li.dataset.step);
    li.classList.toggle("now", i === at);
    li.classList.toggle("past", i < at);
    if (i === at) li.setAttribute("aria-current", "step"); else li.removeAttribute("aria-current");
  });
  window.scrollTo({ top: 0, behavior: Shell.reduced() ? "auto" : "smooth" });
}

// ---------- 1. Consent, and the queue bar ----------
const agreeOk = () => $("name").value.trim() && $("student").value.trim() && $("agree").checked && $("fresh").checked;
["name", "student", "agree", "fresh"].forEach((id) => $(id).addEventListener("input", () => { $("begin").disabled = !agreeOk(); }));
$("agreeForm").onsubmit = async (e) => {
  e.preventDefault();
  if (!agreeOk() || busy) return;
  busy = true;
  try {
    await Shell.send("/api/talk/start", { name: $("name").value.trim(), student_id: $("student").value.trim(), agree: true, new_speaker: true, lang: ECHO.lang });
    ["name", "student"].forEach((id) => { $(id).value = ""; });
    $("agree").checked = false; $("fresh").checked = false; $("begin").disabled = true;
    clips = [];
    batch = [];
    closeText();
    show("talk");
    nextIdea();
  } catch (x) { Shell.toast(t("tk.fail", { e: x.message }), true); }
  finally { busy = false; }
};
let waiting = [];
function renderQueueBar() {
  $("qbar").hidden = !waiting.length;
  $("qText").textContent = waiting.length === 1 ? t("tk.qtext1") : t("tk.qtext", { n: Shell.num(waiting.length) });
}
async function refreshQueue() {
  const st = await Shell.api("/api/talk/state").catch(() => ({ waiting: [] }));
  waiting = st.waiting;
  renderQueueBar();
}

// ---------- 2. Talking ----------
function nextIdea() {
  idea = (idea + 1) % IDEAS.length;
  $("idea").textContent = IDEAS[idea];
}
$("nextIdea").onclick = nextIdea;

function renderClips() {
  $("clips").innerHTML = clips.map((c, i) => {
    const txt = c.status === "done" ? c.text : c.status === "excluded" ? c.reason : t("tk.none");
    const check = c.status === "done" && /rate/.test(c.notes || "");
    return `<li><button class="tclip is-${c.status}${open && open.clip_id === c.clip_id ? " open" : ""}" type="button" data-id="${c.clip_id}">
      <span class="n num">${Shell.num(i + 1)}</span>
      <span class="txt" dir="${c.status === "done" ? "rtl" : "auto"}">${Shell.esc(txt)}</span>
      ${check ? `<span class="chip warn" title="${Shell.esc(t("tk.checkt"))}">${Shell.esc(t("tk.check"))}</span>` : ""}
      <span class="dur num">${Shell.num(c.duration, 1)} ${Shell.esc(t("tk.sec"))}</span>
      <span class="chip st is-${c.status}">${Shell.esc(t("tk.st." + c.status))}</span></button></li>`;
  }).join("");
  const kept = clips.filter((c) => c.status !== "excluded"), pending = clips.filter((c) => c.status === "pending").length;
  $("tally").textContent = clips.length
    ? t("tk.tally", { n: Shell.num(kept.length), s: Shell.clock(kept.reduce((a, c) => a + c.duration, 0)) }) + (pending ? t("tk.tallyp", { p: Shell.num(pending) }) : "")
    : t("tk.tally0");
  const rec = (c, i) => c.recording || i + 1;
  const at = open && where === "talk" ? rec(open, clips.indexOf(open)) : 1 + Math.max(0, ...clips.map(rec));
  $("talkH").textContent = t("tk.count", { i: Shell.num(at) });
  $("finishBtn").disabled = !clips.length || mode !== "idle" || !!take;
}
$("clips").onclick = (e) => {
  const b = e.target.closest(".tclip");
  if (!b || busy || mode !== "idle" || take) return;
  const c = clips.find((x) => x.clip_id === b.dataset.id);
  if (!c) return;
  // From a waiting clip, the typing goes on through the waiting clips after it.
  batch = c.status === "pending" ? clips.slice(clips.indexOf(c)).filter((x) => x.status === "pending") : [];
  openText(c, "talk");
};

// The ring is a 3-minute clock, drawn as on the Record page, with a mark at the 5-second minimum.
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
  if ($("sTalk").hidden || $("recBox").hidden) return;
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
    $("secs").textContent = Shell.clock(Math.floor(Math.min(ms, MAX_MS) / 1000));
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
  $("stateText").textContent = t("tk." + next);
  orb.setAttribute("aria-label", t(next === "recording" ? "tk.stop" : "tk.record"));
  orb.disabled = next === "saving" || !canRecord();
  if (next !== "recording") { lvl = 0; orb.style.setProperty("--lvl", "1"); }
  glyph.innerHTML = next === "recording" ? Shell.icons.stop : next === "saving" ? '<span class="dots"><i></i><i></i><i></i></span>' : Shell.icons.record;
  $("finishBtn").disabled = !clips.length || next !== "idle" || !!take;
  kick();
}
async function start() {
  if (mode !== "idle" || take || busy || $("sTalk").hidden || $("recBox").hidden) return;
  busy = true;
  try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); }
  catch (e) { Shell.toast(t("tk.micfail", { e: e.message }), true); return; }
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
    if (ms < MIN_MS) { Shell.toast(t("tk.tooshort", { d: Shell.num(ms / 1000, 1) }), true); resetTake(); return; }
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
  takeMs = ms;
  takeUrl = URL.createObjectURL(blob);
  $("takePlayer").replaceChildren(Shell.player(takeUrl, { duration: ms / 1000 }));
  $("take").hidden = false;
  $("stateText").textContent = t("tk.held");
  stage.classList.add("held");
  orb.disabled = true;
  $("finishBtn").disabled = true;
  $("keep").focus();
}
function resetTake() {
  take = null;
  if (takeUrl) URL.revokeObjectURL(takeUrl);
  takeUrl = null;
  $("take").hidden = true;
  $("takePlayer").firstChild?.stop();
  $("takePlayer").replaceChildren();
  stage.classList.remove("held");
  ring.fill(0);
  frac = 0;
  $("secs").textContent = Shell.clock(0);
  $("secs").classList.remove("ok");
  setMode("idle");
}
// A submitted recording is saved at once as one or more clips waiting for their transcripts; the text
// box opens on the first, and goes on to the next after each.
async function keep() {
  if (!take || busy || $("sTalk").hidden) return;
  busy = true;
  setMode("saving");
  const form = new FormData();
  form.append("audio", take, "clip.webm");
  try {
    const r = await Shell.api("/api/talk/clip", { method: "POST", body: form });
    clips.push(...r.clips);
    batch = r.clips.slice();
    Shell.burst($("keep"));
    resetTake();
    openText(batch[0], "talk");
  } catch (x) {
    Shell.toast(t("tk.fail", { e: x.message }), true);
    setMode("idle");
    orb.disabled = true;
    $("finishBtn").disabled = true;
  } finally { busy = false; }
}
orb.onclick = () => (mode === "recording" ? stop() : start());
$("again").onclick = async () => {
  if (busy) return;
  // A long recording is not thrown away by one key press.
  if (takeMs > 20000 && !await Shell.confirm({ title: t("tk.redoh"), body: t("tk.redo", { d: Shell.clock(takeMs / 1000) }), ok: t("tk.again") })) return;
  resetTake();
  start();
};
$("keep").onclick = keep;

// ---------- The transcript box ----------
// Typed from the audio only. The box starts empty for a new clip and is never filled from a model.
function openText(clip, at) {
  where = at;
  open = clip;
  $(at === "queue" ? "tSlotQueue" : "tSlotTalk").append($("tbox"));
  $("tPlayer").firstChild?.stop();
  $("tPlayer").replaceChildren(Shell.player(`/api/talk/audio/${clip.clip_id}`, { duration: clip.duration }));
  $("tText").value = clip.status === "done" ? clip.text : "";
  $("exBox").hidden = true;
  $("exReason").value = "";
  $("tbox").hidden = false;
  $("recBox").hidden = at === "talk";
  renderBox();
  renderClips();
  fitText($("tText"));
  $("tText").focus({ preventScroll: true });
  $("tbox").scrollIntoView({ block: "nearest", behavior: Shell.reduced() ? "auto" : "smooth" });
}
function closeText() {
  open = null;
  $("tPlayer").firstChild?.stop();
  $("tPlayer").replaceChildren();
  $("tbox").hidden = true;
  $("tSlotTalk").append($("tbox"));
  $("recBox").hidden = false;
  renderClips();
  kick();
}
function renderBox() {
  if (!open) return;
  const v = $("tText").value, i = where === "talk" ? batch.indexOf(open) : -1;
  $("tClip").textContent = open.clip_id + (batch.length > 1 && i >= 0 ? ` · ${t("tk.piece", { i: Shell.num(i + 1), n: Shell.num(batch.length) })}` : "");
  $("tState").textContent = t("tk.st." + open.status);
  $("tState").className = `chip st is-${open.status}`;
  $("tLater").textContent = t(open.status !== "pending" ? "tk.cancel" : i >= 0 && i < batch.length - 1 ? "tk.laterall" : "tk.later");
  $("tFlag").textContent = digits(v) ? t("tk.digits") : "";
  $("tSave").disabled = !v.trim() || digits(v);
}
$("tText").addEventListener("input", () => { renderBox(); fitText($("tText")); });
$("tText").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); save("save"); }
  else if (e.key === "Escape") { e.preventDefault(); $("tPlayer").querySelector(".play")?.click(); }
});
async function save(action) {
  if (!open || busy) return;
  const body = { clip_id: open.clip_id, action };
  if (action === "save") {
    body.text = $("tText").value;
    if (!body.text.trim() || digits(body.text)) return;
  } else {
    body.reason = $("exReason").value.trim();
    if (!body.reason) return;
  }
  busy = true;
  try {
    const r = await Shell.send("/api/talk/text", body);
    Object.assign(open, r);
    if (action === "save") Shell.burst($("tSave"));
    after(false);
  } catch (x) { Shell.toast(t("tk.fail", { e: x.message }), true); }
  finally { busy = false; }
}
// After a transcript is saved or excluded: on to the next clip of the recording or the queue, else back
// to recording. Leaving a recording for later leaves all the clips that are left of it.
function after(later) {
  if (where === "queue") { qi += 1; nextQueued(); return; }
  const next = later ? null : batch[batch.indexOf(open) + 1];
  if (next) openText(next, "talk");
  else { batch = []; closeText(); }
}
$("tSave").onclick = () => save("save");
$("tLater").onclick = () => after(true);
$("tBad").onclick = () => {
  $("exBox").hidden = false;
  $("exReason").focus();
};
$("reasons").innerHTML = REASONS.map((r) => `<button class="chip pick" type="button" lang="en" dir="ltr">${Shell.esc(r)}</button>`).join("");
$("reasons").onclick = (e) => {
  const b = e.target.closest(".pick");
  if (!b) return;
  $("exReason").value = b.textContent;
  $("exOk").disabled = false;
  $("exOk").focus();
};
$("exReason").addEventListener("input", () => { $("exOk").disabled = !$("exReason").value.trim(); });
$("exReason").addEventListener("keydown", (e) => {
  if (e.key === "Enter") { e.preventDefault(); save("exclude"); }
  else if (e.key === "Escape") { e.preventDefault(); $("exCancel").click(); }
});
$("exCancel").onclick = () => { $("exBox").hidden = true; $("exReason").value = ""; $("exOk").disabled = true; $("tText").focus(); };
$("exOk").onclick = () => save("exclude");

// ---------- The queue: clips from any session still waiting for a transcript ----------
$("qOpen").onclick = async () => {
  await refreshQueue();
  queue = waiting.slice();
  qi = 0;
  if (!queue.length) return;
  show("queue");
  nextQueued();
};
function nextQueued() {
  if (qi >= queue.length) { leaveQueue(); return; }
  const c = queue[qi];
  $("qCount").textContent = t("tk.qcount", { i: Shell.num(qi + 1), n: Shell.num(queue.length), s: c.speaker_id });
  openText(c, "queue");
}
async function leaveQueue() {
  closeText();
  where = "talk";
  show("agree");
  await refreshQueue();
  if (!waiting.length) Shell.toast(t("tk.qdone"));
}
$("qBack").onclick = leaveQueue;

// ---------- 3. Done ----------
$("finishBtn").onclick = async () => {
  if (busy || mode !== "idle" || take || !clips.length) return;
  busy = true;
  try {
    const r = await Shell.send("/api/talk/finish", {});
    $("doneText").textContent = t(r.clips === 1 ? "tk.donetext1" : "tk.donetext", { n: Shell.num(r.clips), s: Shell.clock(r.seconds) });
    $("donePending").textContent = t(r.pending === 1 ? "tk.donepending1" : "tk.donepending", { n: Shell.num(r.pending) });
    $("donePending").hidden = !r.pending;
    $("doneCode").textContent = r.id;
    closeText();
    show("done");
    Shell.burst(document.querySelector("#sDone .badge"));
  } catch (x) { Shell.toast(t("tk.fail", { e: x.message }), true); }
  finally { busy = false; }
};
$("nextPerson").onclick = async () => { show("agree"); $("name").focus({ preventScroll: true }); await refreshQueue(); };
document.querySelectorAll("[data-end]").forEach((b) => {
  b.onclick = async () => {
    const ok = await Shell.confirm({ title: t("tk.notyou"), body: t("tk.end"), ok: t("tk.endok"), icon: "users" });
    if (!ok) return;
    if (mode === "recording") { recorder.onstop = () => { stream.getTracks().forEach((tr) => tr.stop()); audioCtx.close(); }; recorder.stop(); }
    resetTake();
    closeText();
    await Shell.send("/api/talk/finish", {}).catch(() => {});
    clips = [];
    show("agree");
    await refreshQueue();
  };
});

document.addEventListener("keydown", (e) => {
  if ($("sTalk").hidden || $("recBox").hidden || e.target.closest("input, textarea") || e.ctrlKey || e.metaKey || e.altKey) return;
  if (e.code === "Space" && !take) { e.preventDefault(); orb.click(); }
  else if (e.key === "Enter" && take) { e.preventDefault(); keep(); }
  else if ((e.key === "r" || e.key === "R") && take) { e.preventDefault(); $("again").click(); }
});

function applyText() {
  document.querySelectorAll("#steps i").forEach((el) => { el.dataset.n ||= el.textContent; el.textContent = Shell.num(+el.dataset.n); });
  $("of").textContent = t("tk.of", { max: Shell.clock(MAX_MS / 1000) });
  $("recHint").textContent = canRecord() ? t("tk.rechint") : t("tk.nomic");
  $("clips").setAttribute("aria-label", t("tk.clips"));
  renderQueueBar();
  renderClips();
  renderBox();
  if (!$("sQueue").hidden && open) $("qCount").textContent = t("tk.qcount", { i: Shell.num(qi + 1), n: Shell.num(queue.length), s: open.speaker_id });
  if (!$("sTalk").hidden) { setMode(mode); if (take) { $("stateText").textContent = t("tk.held"); orb.disabled = true; $("finishBtn").disabled = true; } }
}
ECHO.onChange(applyText);

// A session left open (a refresh, or a closed tab) carries on where it stopped.
Shell.startOpen("talk", async () => {
  Shell.paintOrb($("orbPaint"));
  nextIdea();
  setMode("idle");
  const st = await Shell.api("/api/talk/state").catch(() => ({ id: null, clips: [], waiting: [] }));
  waiting = st.waiting;
  clips = st.id ? st.clips : [];
  applyText();
  show(st.id ? "talk" : "agree");
  kick();
});
