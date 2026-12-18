// The usability study, run start to finish on this page (proposal section 5.1, notebook 06).
// For each tester: consent, then the correction task (drafts from A and C in the order of
// study/plan.json, the system never shown), then the diary tasks, ticked by the person running
// the session. Correction timing is unchanged: seconds from showing a clip to pressing Done, and
// replays counted as plays after the first. The summary appears only once both testers are done,
// so no tester sees results before their own session.
const $ = (id) => document.getElementById(id);
const TASKS = [["edit", "edited"], ["save", "saved"], ["replay", "replayed"], ["delete", "deleted"]];
let people = [], code = null, index = 0, total = 0, shownAt = 0, replays = 0, since = 0, busy = false, seenTimer = 0;

ECHO.add({
  en: {
    "st.h": "Usability <em>study</em>", "st.sub": "Two testers, one at a time, about 30 minutes each. Everything is saved on this laptop.",
    "st.s1": "Consent", "st.s2": "Correct", "st.s3": "Diary tasks", "st.s4": "Done",
    "st.homeh": "Testers", "st.homehint": "Pick the next tester. A session that was stopped carries on where it left off.",
    "st.consent": "Consent", "st.corr": "Corrected {i} of {n}", "st.tasks": "Diary tasks", "st.start": "Start", "st.cont": "Continue",
    "st.redo": "Change ticks", "st.complete": "Complete",
    "st.waitsum": "The results appear here once both testers are done, so no tester sees them before their session.",
    "st.sumh": "Results", "st.c0": "Drafts by", "st.c1": "Clips", "st.c2": "Seconds of correction per audio minute", "st.c3": "Replays per clip",
    "st.sumtasks": "Diary tasks finished without help: edit {edit}, save {save}, replay {replay}, delete {delete} (of {n} testers).",
    "st.sumnext": "Next: run notebook 06 for the full analysis and the tables for the report.",
    "st.back": "Back to the testers",
    "st.consenth": "Before you start",
    "st.t1h": "What you will do", "st.t1": "Listen to 10 short Arabic clips from public broadcasts and correct the text a speech recognition system wrote for each. Then record one short diary entry, edit, save, replay and delete it. About 30 minutes.",
    "st.t2h": "What is recorded", "st.t2": "For each clip: the time you spent correcting it, how often you replayed it and your corrected text. For the diary tasks, only which ones you finished. Your diary recording is deleted during the test, and its text is never logged.",
    "st.t3h": "Your name", "st.t3": "You are identified by a code only. Your name is kept apart, only to link this consent to the code, and is never stored with the results.",
    "st.t4h": "Use and your choice", "st.t4": "The results are used only for this DSAI 456 course project, as group averages and short anonymous notes. Nothing leaves this laptop. Taking part is voluntary: you may stop at any time and ask for your results to be removed.",
    "st.name": "Your name", "st.agree": "I have read this and agree to take part.", "st.begin": "Start",
    "st.corrh": "Correct the text", "st.progress": "Clip {i} of {n}",
    "st.r1": "Listen, and replay as often as you like", "st.r2": "Fix the text until it matches exactly what was said",
    "st.r3": "Egyptian spelling; English words in English letters: <span dir=\"ltr\">meeting</span>", "st.r4": "Press Done when it is right. There is no going back",
    "st.label": "Text to correct", "st.done": "Done", "st.donehint": "<kbd>Ctrl</kbd> + <kbd>Enter</kbd> for Done, <kbd>Esc</kbd> plays or pauses",
    "st.tasksh": "Diary tasks",
    "st.k1": "Open the diary and make a diary named with your code (for example <b>U1</b>), no PIN.",
    "st.k2": "Record a short entry, 5 to 20 seconds about anything, fix its text and save it.",
    "st.k3": "Open Journal, replay the entry, then edit it.",
    "st.k4": "Delete the entry, then come back to this page.",
    "st.open": "Open the diary",
    "st.facilh": "For the person running the session",
    "st.facil": "Tick each task the tester finished without help. Afterwards delete the empty diary in Settings.",
    "st.t.edit": "Edit", "st.t.save": "Save", "st.t.replay": "Replay", "st.t.delete": "Delete",
    "st.seen": "Seen in the diary since this step began: {list}.", "st.seen0": "No diary actions seen yet since this step began.",
    "st.ev.saved": "saved", "st.ev.edited": "edited", "st.ev.replayed": "replayed", "st.ev.deleted": "deleted",
    "st.notes": "Notes: anything that confused them or went wrong", "st.savetasks": "Save and finish",
    "st.doneh": "That's everything. <em>Thank you.</em>", "st.donetext": "The session is saved. Please hand the laptop back to the person running it.",
    "st.next": "Back to the testers", "st.fail": "Could not save it: {e}", "st.noplan": "The study plan is missing. Run notebook 06, section 2.",
  },
  ar: {
    "st.h": "دراسة <em>الاستخدام</em>", "st.sub": "مختبران، واحد في كل مرة، نحو ٣٠ دقيقة لكل منهم. يُحفظ كل شيء على هذا الجهاز.",
    "st.s1": "الموافقة", "st.s2": "التصحيح", "st.s3": "مهام اليوميات", "st.s4": "تم",
    "st.homeh": "المختبرون", "st.homehint": "اختر المختبر التالي. الجلسة التي توقفت تكمل من حيث انتهت.",
    "st.consent": "الموافقة", "st.corr": "صُحّح {i} من {n}", "st.tasks": "مهام اليوميات", "st.start": "ابدأ", "st.cont": "أكمل",
    "st.redo": "غيّر العلامات", "st.complete": "اكتملت",
    "st.waitsum": "تظهر النتائج هنا بعد انتهاء المختبرَين، حتى لا يراها أي مختبر قبل جلسته.",
    "st.sumh": "النتائج", "st.c0": "المسودة من", "st.c1": "المقاطع", "st.c2": "ثواني التصحيح لكل دقيقة صوت", "st.c3": "مرات الإعادة لكل مقطع",
    "st.sumtasks": "مهام اليوميات المنجزة دون مساعدة: التعديل {edit}، الحفظ {save}، إعادة التشغيل {replay}، الحذف {delete} (عدد المختبرين: {n}).",
    "st.sumnext": "التالي: شغّل الدفتر ٠٦ للتحليل الكامل وجداول التقرير.",
    "st.back": "العودة إلى المختبرين",
    "st.consenth": "قبل أن تبدأ",
    "st.t1h": "ما الذي ستفعله", "st.t1": "ستستمع إلى ١٠ مقاطع عربية قصيرة من برامج عامة، وتصحح النص الذي كتبه نظام التعرف على الكلام لكل منها. بعد ذلك تسجل يومية قصيرة، ثم تعدّلها وتحفظها وتعيد تشغيلها وتحذفها. نحو ٣٠ دقيقة.",
    "st.t2h": "ما الذي يُسجَّل", "st.t2": "لكل مقطع: الوقت الذي قضيته في التصحيح، وعدد مرات إعادة التشغيل، والنص بعد تصحيحك. وفي مهام اليوميات: المهام التي أنجزتها فقط. يُحذف تسجيلك أثناء الاختبار، ولا يُحفظ نصه أبدًا.",
    "st.t3h": "اسمك", "st.t3": "يُشار إليك برمز فقط. يُحفظ اسمك منفصلًا، فقط لربط هذه الموافقة بالرمز، ولا يُحفظ أبدًا مع النتائج.",
    "st.t4h": "الاستخدام وحرية الاختيار", "st.t4": "تُستخدم النتائج فقط في مشروع مقرر DSAI 456، في صورة متوسطات للمجموعة وملاحظات قصيرة دون أسماء. لا يخرج شيء من هذا الجهاز. المشاركة تطوعية: يمكنك التوقف في أي وقت وأن تطلب حذف نتائجك.",
    "st.name": "اسمك", "st.agree": "قرأت ما سبق وأوافق على المشاركة.", "st.begin": "ابدأ",
    "st.corrh": "صحّح النص", "st.progress": "المقطع {i} من {n}",
    "st.r1": "استمع، وأعد التشغيل كما تشاء", "st.r2": "صحّح النص حتى يطابق ما قيل تمامًا",
    "st.r3": "كتابة مصرية، والكلمات الإنجليزية بحروف إنجليزية: <span dir=\"ltr\">meeting</span>", "st.r4": "اضغط «تم» عندما يصبح صحيحًا. لا يمكن الرجوع بعدها",
    "st.label": "النص المطلوب تصحيحه", "st.done": "تم", "st.donehint": "<kbd>Ctrl</kbd> + <kbd>Enter</kbd> لـ«تم»، و<kbd>Esc</kbd> للتشغيل أو الإيقاف",
    "st.tasksh": "مهام اليوميات",
    "st.k1": "افتح اليوميات وأنشئ يوميات باسم رمزك (مثل <b>U1</b>)، دون رقم سري.",
    "st.k2": "سجّل يومية قصيرة، من ٥ إلى ٢٠ ثانية عن أي شيء، وصحّح نصها واحفظها.",
    "st.k3": "افتح السجل، وأعد تشغيل اليومية، ثم عدّلها.",
    "st.k4": "احذف اليومية، ثم عُد إلى هذه الصفحة.",
    "st.open": "افتح اليوميات",
    "st.facilh": "للشخص المسؤول عن الجلسة",
    "st.facil": "ضع علامة على كل مهمة أنجزها المختبر دون مساعدة. بعد ذلك احذف اليوميات الفارغة من الإعدادات.",
    "st.t.edit": "التعديل", "st.t.save": "الحفظ", "st.t.replay": "إعادة التشغيل", "st.t.delete": "الحذف",
    "st.seen": "ما رُصد في اليوميات منذ بداية هذه الخطوة: {list}.", "st.seen0": "لم تُرصد أي إجراءات في اليوميات منذ بداية هذه الخطوة.",
    "st.ev.saved": "حفظ", "st.ev.edited": "تعديل", "st.ev.replayed": "إعادة تشغيل", "st.ev.deleted": "حذف",
    "st.notes": "ملاحظات: أي شيء أربكه أو لم يعمل", "st.savetasks": "احفظ وأنهِ",
    "st.doneh": "هذا كل شيء. <em>شكرًا لك.</em>", "st.donetext": "حُفظت الجلسة. من فضلك أعد الجهاز إلى الشخص المسؤول عنها.",
    "st.next": "العودة إلى المختبرين", "st.fail": "تعذّر الحفظ: {e}", "st.noplan": "خطة الدراسة غير موجودة. شغّل القسم ٢ من الدفتر ٠٦.",
  },
});
const t = (k, v) => ECHO.t(k, v);

// ---------- Steps ----------
function show(step) {
  for (const [id, name] of [["sHome", "home"], ["sConsent", "consent"], ["sCorrect", "correct"], ["sTasks", "tasks"], ["sDone", "done"]]) {
    const el = $(id), on = name === step;
    if (on && el.hidden) { el.hidden = false; el.classList.remove("enter"); void el.offsetWidth; el.classList.add("enter"); }
    else if (!on) el.hidden = true;
  }
  const order = ["consent", "correct", "tasks", "done"], now = order.indexOf(step);
  document.querySelectorAll("#steps li").forEach((li) => {
    const i = order.indexOf(li.dataset.step);
    li.classList.toggle("now", i === now);
    li.classList.toggle("past", now >= 0 && i < now);
    if (i === now) li.setAttribute("aria-current", "step"); else li.removeAttribute("aria-current");
  });
  $("steps").hidden = step === "home";
  document.querySelectorAll("[data-code]").forEach((el) => { el.textContent = code || ""; });
  clearInterval(seenTimer);
  if (step === "tasks") { seenTimer = setInterval(refreshSeen, 4000); refreshSeen(); }
  window.scrollTo({ top: 0, behavior: Shell.reduced() ? "auto" : "smooth" });
  history.replaceState(null, "", step === "home" || !code ? "/study" : `/study?p=${code}`);
}

// ---------- The testers ----------
async function load() {
  const r = await Shell.api("/api/study");
  people = r.participants;
  renderHome(r);
  return r;
}
function renderHome(r) {
  $("testers").innerHTML = people.map((p) => {
    const complete = p.consented && p.corrected >= p.total && p.tasks;
    const label = complete ? t("st.redo") : p.consented ? t("st.cont") : t("st.start");
    return `<li class="tester${complete ? " is-complete" : ""}">
      <strong class="tcode">${Shell.esc(p.code)}</strong>
      <span class="chip ${p.consented ? "sky" : "navy"}">${p.consented ? Shell.icons.check : ""}${Shell.esc(t("st.consent"))}</span>
      <span class="chip ${p.corrected >= p.total ? "sky" : "navy"} num">${Shell.esc(t("st.corr", { i: Shell.num(p.corrected), n: Shell.num(p.total) }))}</span>
      <span class="chip ${p.tasks ? "sky" : "navy"}">${p.tasks ? Shell.icons.check : ""}${Shell.esc(t("st.tasks"))}</span>
      <button class="btn small${complete ? " soft" : ""}" type="button" data-open="${Shell.esc(p.code)}">${Shell.esc(label)}</button></li>`;
  }).join("");
  const all = people.length && people.every((p) => p.consented && p.corrected >= p.total && p.tasks);
  $("summary").hidden = !all;
  $("waitSum").hidden = all;
  if (!all) return;
  const rows = Object.entries(r.summary).map(([s, v]) => `<tr><th scope="row">${Shell.esc(s)}</th><td class="num">${Shell.num(v.items)}</td>
    <td class="num">${Shell.num(v.sec_per_audio_min, 1)}</td><td class="num">${Shell.num(v.replays_per_item, 2)}</td></tr>`).join("");
  const d = r.tasks_done;
  $("summary").innerHTML = `<h3>${Shell.esc(t("st.sumh"))}</h3>
    <div class="tablewrap"><table><thead><tr>${[0, 1, 2, 3].map((i) => `<th scope="col">${Shell.esc(t("st.c" + i))}</th>`).join("")}</tr></thead><tbody>${rows}</tbody></table></div>
    <p>${Shell.esc(t("st.sumtasks", { edit: Shell.num(d.edit), save: Shell.num(d.save), replay: Shell.num(d.replay), delete: Shell.num(d.delete), n: Shell.num(r.tasks_recorded) }))}</p>
    <p class="hint">${Shell.esc(t("st.sumnext"))}</p>`;
}
$("testers").onclick = (e) => { const b = e.target.closest("[data-open]"); if (b) open(b.dataset.open); };
document.querySelectorAll("[data-home]").forEach((b) => { b.onclick = home; });
async function home() {
  if (!$("sTasks").hidden) await Shell.api("/api/study/observe", { method: "DELETE" });
  code = null;
  await load().catch(() => {});
  show("home");
}

// Each tester carries on from the first step not yet done.
function open(c) {
  const p = people.find((x) => x.code === c);
  if (!p) return home();
  code = c;
  if (!p.consented) { $("name").value = ""; $("agree").checked = false; $("begin").disabled = true; show("consent"); $("name").focus({ preventScroll: true }); }
  else if (p.corrected < p.total) { index = p.corrected; total = p.total; show("correct"); item(); }
  else openTasks(p.tasks);
}

// ---------- 1. Consent ----------
const consentOk = () => $("name").value.trim() && $("agree").checked;
["name", "agree"].forEach((id) => $(id).addEventListener("input", () => { $("begin").disabled = !consentOk(); }));
$("consentForm").onsubmit = async (e) => {
  e.preventDefault();
  if (!consentOk() || busy) return;
  busy = true;
  try {
    await Shell.send("/api/study/consent", { code, name: $("name").value.trim(), agree: true, lang: ECHO.lang });
    $("name").value = "";
    await load();
    open(code);
  } catch (x) { Shell.toast(t("st.fail", { e: x.message }), true); }
  finally { busy = false; }
};

// ---------- 2. Correction ----------
function renderProgress() {
  if (!total) return;
  $("progress").textContent = t("st.progress", { i: Shell.num(Math.min(index + 1, total)), n: Shell.num(total) });
  $("progressFill").style.transform = `scaleX(${index / total})`;
}
async function item() {
  renderProgress();
  const r = await Shell.api(`/api/study/${code}/${index}`).catch(() => null);
  if (!r) { await home(); Shell.toast(t("st.fail", { e: t("st.noplan") }), true); return; }
  total = r.total;
  renderProgress();
  $("player").firstChild?.stop();
  replays = 0;
  $("player").replaceChildren(Shell.player(r.audio, { duration: r.duration, onPlay: () => { replays += 1; } }));
  $("text").value = r.text;
  fitText();
  shownAt = performance.now();
  $("text").focus({ preventScroll: true });
}
function fitText() { const el = $("text"); el.style.height = "auto"; el.style.height = `${el.scrollHeight + 2}px`; }
$("text").addEventListener("input", fitText);
async function done() {
  if (busy || $("sCorrect").hidden) return;
  busy = true;
  $("done").disabled = true;
  try {
    await Shell.send(`/api/study/${code}/${index}`, { final_text: $("text").value, seconds: (performance.now() - shownAt) / 1000,
                                                     replays: Math.max(0, replays - 1) });
    index += 1;
    if (index >= total) { $("player").firstChild?.stop(); await load(); await openTasks(null); }
    else await item();
  } catch (x) { Shell.toast(t("st.fail", { e: x.message }), true); }
  finally { busy = false; $("done").disabled = false; }
}
$("done").onclick = done;
$("text").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); done(); }
  else if (e.key === "Escape") { e.preventDefault(); $("player").querySelector(".play")?.click(); }
});

// ---------- 3. Diary tasks ----------
async function openTasks(saved) {
  try {
    await Shell.send("/api/study/" + code + "/observe", {});
  } catch (x) {
    await home();
    Shell.toast(t("st.fail", { e: x.message }), true);
    return;
  }
  since = Date.now() / 1000;
  $("ticks").innerHTML = TASKS.map(([k]) => `<label class="check"><input type="checkbox" data-task="${k}"${saved && saved[k] ? " checked" : ""}><i aria-hidden="true"></i><span>${Shell.esc(t("st.t." + k))}</span></label>`).join("");
  $("notes").value = "";
  show("tasks");
}
// A hint from the diary's action log (actions only, no text), so the ticks rest on what happened.
async function refreshSeen() {
  const r = await Shell.api(`/api/study/events?code=${code}&since=${since}`).catch(() => null);
  if (!r) return;
  const list = TASKS.filter(([, ev]) => r[ev]).map(([, ev]) => `${t("st.ev." + ev)} ×${Shell.num(r[ev])}`);
  $("seen").textContent = list.length ? t("st.seen", { list: list.join(ECHO.lang === "ar" ? "، " : ", ") }) : t("st.seen0");
}
$("saveTasks").onclick = async () => {
  if (busy) return;
  busy = true;
  const body = $("notes").value.trim() ? { notes: $("notes").value } : {};
  $("ticks").querySelectorAll("[data-task]").forEach((c) => { body[c.dataset.task] = c.checked; });
  try {
    await Shell.send(`/api/study/${code}/tasks`, body);
    await load();
    show("done");
    Shell.burst(document.querySelector("#sDone .badge"));
  } catch (x) { Shell.toast(t("st.fail", { e: x.message }), true); }
  finally { busy = false; }
};

function applyText() {
  document.querySelectorAll("#steps i").forEach((el) => { el.dataset.n ||= el.textContent; el.textContent = Shell.num(+el.dataset.n); });
  renderProgress();
  if (!$("sHome").hidden) load().catch(() => {});
  if (!$("sTasks").hidden) {
    $("ticks").querySelectorAll("[data-task]").forEach((c) => { c.nextElementSibling.nextElementSibling.textContent = t("st.t." + c.dataset.task); });
    refreshSeen();
  }
}
ECHO.onChange(applyText);

Shell.startOpen("study", async () => {
  try { await load(); }
  catch { $("testers").innerHTML = `<li class="hint">${Shell.esc(t("st.noplan"))}</li>`; show("home"); return; }
  applyText();
  const p = new URLSearchParams(location.search).get("p");
  if (p && people.some((x) => x.code === p)) open(p); else show("home");
});
