// Settings: profile, language, export, the recognizer in use, and deleting the diary.
const $ = (id) => document.getElementById(id);
let info = null, entries = [];

ECHO.add({
  en: {
    "st.h": "<em>Settings.</em>", "st.sub": "Your profile, your language and your data.",
    "st.profile": "Profile", "st.pinon": "Protected with a PIN", "st.pinoff": "No PIN", "st.switch": "Switch person",
    "st.lang": "Language", "st.langh": "Interface language", "st.langlede": "The whole app, in English or Arabic. Arabic reads right to left.",
    "st.data": "Your data", "st.dl": "Download my diary",
    "st.datalede": "Every transcript as a text file. Your recordings and transcripts are stored only on this computer.",
    "st.download": "Download", "st.totals": "{n} entries, {m} minutes of speech", "st.totals0": "Nothing to download yet.",
    "st.engine": "Speech recognition", "st.enginelede": "Everything runs on this computer. Nothing is sent over the internet.",
    "st.system": "Recognizer", "st.systemv": "{m} (system {s})", "st.style": "Vocal style", "st.sentiment": "Text sentiment",
    "st.on": "On", "st.off": "Off",
    "st.dangerzone": "Delete", "st.danger": "Delete my diary",
    "st.dangerlede": "Removes your profile, every recording and every transcript from this computer. This cannot be undone.",
    "st.delete": "Delete my diary", "st.del.t": "Delete your diary?",
    "st.del.b": "Every recording and transcript of {name} is removed from this computer. This cannot be undone.",
    "st.toc": "On this page",
  },
  ar: {
    "st.h": "<em>الإعدادات.</em>", "st.sub": "ملفك الشخصي ولغتك وبياناتك.",
    "st.profile": "الملف الشخصي", "st.pinon": "محمي برمز PIN", "st.pinoff": "بدون رمز PIN", "st.switch": "تبديل الشخص",
    "st.lang": "اللغة", "st.langh": "لغة الواجهة", "st.langlede": "التطبيق كله بالعربية أو بالإنجليزية. العربية تُقرأ من اليمين إلى اليسار.",
    "st.data": "بياناتك", "st.dl": "نزّل يومياتي",
    "st.datalede": "كل النصوص في ملف نصي واحد. تسجيلاتك ونصوصك محفوظة على هذا الجهاز فقط.",
    "st.download": "تنزيل", "st.totals": "{n} يومية، {m} دقيقة من الكلام", "st.totals0": "لا يوجد ما يُنزَّل بعد.",
    "st.engine": "التعرف على الكلام", "st.enginelede": "كل شيء يعمل على هذا الجهاز. لا يُرسل أي شيء عبر الإنترنت.",
    "st.system": "نظام التعرف", "st.systemv": "{m} (النظام {s})", "st.style": "نبرة الصوت", "st.sentiment": "مشاعر النص",
    "st.on": "مفعّل", "st.off": "غير مفعّل",
    "st.dangerzone": "الحذف", "st.danger": "حذف يومياتي",
    "st.dangerlede": "يحذف ملفك الشخصي وكل تسجيلاتك ونصوصك من هذا الجهاز. لا يمكن التراجع.",
    "st.delete": "احذف يومياتي", "st.del.t": "هل تحذف يومياتك؟",
    "st.del.b": "ستُحذف كل تسجيلات ونصوص {name} من هذا الجهاز. لا يمكن التراجع.",
    "st.toc": "في هذه الصفحة",
  },
});

const seg = $("langSeg");
function render() {
  const p = info.profile;
  $("avatar").outerHTML = `<span id="avatar">${Shell.avatar(p.name, "lg")}</span>`;
  $("name").textContent = p.name;
  $("pin").textContent = ECHO.t(p.has_pin ? "st.pinon" : "st.pinoff");
  const m = entries.reduce((s, e) => s + (e.duration || 0), 0) / 60;
  $("totals").textContent = entries.length ? ECHO.t("st.totals", { n: Shell.num(entries.length), m: Shell.num(m, 1) }) : ECHO.t("st.totals0");
  $("download").hidden = !entries.length;
  $("system").textContent = ECHO.t("st.systemv", { s: info.system, m: "⁨" + (info.model || info.system) + "⁩" });
  $("style").textContent = ECHO.t(info.style ? "st.on" : "st.off");
  $("sentiment").textContent = ECHO.t(info.sentiment ? "st.on" : "st.off");
  $("styleDot").classList.toggle("on", !!info.style);
  $("sentDot").classList.toggle("on", !!info.sentiment);
  seg.querySelectorAll("[data-lang]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === ECHO.lang)));
  Shell.slide(seg, seg.querySelector('[aria-pressed="true"]'), true);
}

// The language pill slides first, then the page switches language once it has arrived.
seg.querySelectorAll("[data-lang]").forEach((b) => {
  b.onclick = () => {
    if (b.dataset.lang === ECHO.lang) return;
    seg.querySelectorAll("[data-lang]").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    Shell.slide(seg, b);
    setTimeout(() => ECHO.set(b.dataset.lang), Shell.reduced() ? 0 : 260);
  };
});
$("switch").onclick = async () => {
  try { await Shell.api("/api/session", { method: "DELETE" }); } finally { location.href = "/"; }
};
$("delete").onclick = async () => {
  const name = info.profile.name;
  const ok = await Shell.confirm({ title: ECHO.t("st.del.t"), body: ECHO.t("st.del.b", { name }), ok: ECHO.t("st.delete"), typed: name });
  if (!ok) return;
  try {
    await Shell.api("/api/profiles/me", { method: "DELETE" });
    location.href = "/";
  } catch (x) { Shell.toast(ECHO.t("e.generic", { e: x.message }), true); }
};

// The side index marks the section being read. A section counts once its top passes a line
// a third of the way down the window; at the very bottom of the page the last one counts.
// A section chosen from the index stays marked until the person scrolls by hand: the last
// sections are too short to reach the top, and the marker must not jump past the choice.
const links = [...document.querySelectorAll("#toc a")];
const sections = links.map((a) => document.querySelector(a.getAttribute("href")));
let spyFrame = 0, chosen = null;
function spy() {
  spyFrame = 0;
  let i = 0;
  if (chosen !== null) i = chosen;
  else {
    const line = innerHeight / 3;
    sections.forEach((s, k) => { if (s.getBoundingClientRect().top <= line) i = k; });
    if (innerHeight + scrollY >= document.documentElement.scrollHeight - 4) i = sections.length - 1;
  }
  links.forEach((a, k) => (k === i ? a.setAttribute("aria-current", "location") : a.removeAttribute("aria-current")));
}
const respy = () => { spyFrame ||= requestAnimationFrame(spy); };
const byHand = () => { if (chosen !== null) { chosen = null; respy(); } };
addEventListener("scroll", respy, { passive: true });
addEventListener("resize", respy);
addEventListener("wheel", byHand, { passive: true });
addEventListener("touchmove", byHand, { passive: true });
addEventListener("keydown", (ev) => { if (["ArrowUp", "ArrowDown", "PageUp", "PageDown", "Home", "End", " "].includes(ev.key)) byHand(); });
links.forEach((a, k) => {
  a.onclick = (ev) => {
    ev.preventDefault();
    const s = sections[k];
    chosen = k; spy();
    // Keyboard and screen-reader users continue from the chosen section, not from the index.
    s.tabIndex = -1;
    s.focus({ preventScroll: true });
    s.scrollIntoView({ behavior: Shell.reduced() ? "auto" : "smooth", block: "start" });
    history.replaceState(null, "", a.getAttribute("href"));
    // The card answers once the page has come to rest, so the eye lands on it.
    let done = false;
    const settle = () => {
      if (done) return;
      done = true;
      s.classList.remove("flash"); void s.offsetWidth; s.classList.add("flash");
    };
    const before = scrollY;
    setTimeout(() => { if (scrollY === before) settle(); }, 120);
    addEventListener("scrollend", settle, { once: true });
    setTimeout(settle, 1200);
  };
});

Shell.start("settings", async (session) => {
  info = session;
  entries = await Shell.api("/api/entries");
  render();
  spy();
});
ECHO.onChange(() => { if (info && info.profile) render(); });
