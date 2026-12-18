// Shared shell for the diary pages: top bar, sign-in gate, audio player, dialogs, toasts and motion helpers.
// A page calls Shell.start("record", onReady); onReady gets the session once someone is signed in.
const svg = (inner, cls = "ic") =>
  `<svg class="${cls}" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">${inner}</svg>`;
const ICONS = {
  record: svg('<rect x="9" y="3" width="6" height="11.5" rx="3"/><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3"/>'),
  journal: svg('<path d="M12 6.5C10.6 5.3 8.6 4.7 4.5 4.7v13.6c4.1 0 6.1.6 7.5 1.8 1.4-1.2 3.4-1.8 7.5-1.8V4.7c-4.1 0-6.1.6-7.5 1.8zM12 6.5v13.6"/>'),
  settings: svg('<path d="M4 7.5h9M17.5 7.5H20M4 16.5h2.5M11 16.5h9"/><circle cx="15.25" cy="7.5" r="2.25"/><circle cx="8.75" cy="16.5" r="2.25"/>'),
  about: svg('<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5M12 8h.01"/>'),
  lock: svg('<rect x="5" y="10.5" width="14" height="9.5" rx="2.5"/><path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5"/>'),
  plus: svg('<path d="M12 5.5v13M5.5 12h13"/>'),
  play: svg('<path class="tri" d="M8 6.2v11.6a1 1 0 0 0 1.5.86l9.6-5.8a1 1 0 0 0 0-1.72L9.5 5.34A1 1 0 0 0 8 6.2z" fill="currentColor" stroke="none"/>'),
  pause: svg('<rect x="6.5" y="5.5" width="3.8" height="13" rx="1.2" fill="currentColor" stroke="none"/><rect x="13.7" y="5.5" width="3.8" height="13" rx="1.2" fill="currentColor" stroke="none"/>'),
  stop: svg('<rect x="6.5" y="6.5" width="11" height="11" rx="2.6" fill="currentColor" stroke="none"/>'),
  search: svg('<circle cx="11" cy="11" r="6.5"/><path d="M20 20l-4.3-4.3"/>'),
  download: svg('<path d="M12 4v11M7.5 10.5 12 15l4.5-4.5M5 19.5h14"/>'),
  trash: svg('<path d="M4.5 7h15M10 11v5.5M14 11v5.5M9 7V5.5A1.5 1.5 0 0 1 10.5 4h3A1.5 1.5 0 0 1 15 5.5V7M6.5 7l.8 11.2A2 2 0 0 0 9.3 20h5.4a2 2 0 0 0 2-1.8L17.5 7"/>'),
  edit: svg('<path d="M14.5 6.5l3 3M4.5 19.5l.9-3.6L15.6 5.7a2.1 2.1 0 0 1 3 3L8.4 18.9z"/>'),
  arrow: svg('<path d="M5 12h14M13 6l6 6-6 6"/>', "ic flip"),
  back: svg('<path d="M19 12H5M11 6l-6 6 6 6"/>', "ic flip"),
  out: svg('<path d="M14 4.5h3.5a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H14M10 16l-4-4 4-4M6 12h9.5"/>', "ic flip"),
  users: svg('<circle cx="9" cy="8.5" r="3.5"/><path d="M3 19.5a6 6 0 0 1 12 0M15.5 5.2a3.5 3.5 0 0 1 0 6.6M21 19.5a6 6 0 0 0-3.5-5.4"/>'),
  calendar: svg('<rect x="4" y="5.5" width="16" height="14.5" rx="3"/><path d="M4 10h16M8.5 3.5v4M15.5 3.5v4"/>'),
  shield: svg('<path d="M12 3.5 5 6.2v5.3c0 4.2 2.9 7.6 7 9 4.1-1.4 7-4.8 7-9V6.2z"/><path d="m9.2 12 2 2 3.8-3.8"/>'),
  check: svg('<path d="m5 12.5 4.5 4.5L19 7.5"/>'),
  alert: svg('<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5v5.5M12 16.2h.01"/>'),
  flame: svg('<path d="M12 20.5c3.6 0 6-2.4 6-5.7 0-3.1-2.1-5-3.3-7-.5 1.5-1.3 2.4-2.2 2.9C12.7 7.4 11.4 5 9.2 3.5c.3 2.8-1.5 4.8-2.7 6.5A6.2 6.2 0 0 0 6 14.8c0 3.3 2.4 5.7 6 5.7z"/>'),
  clock: svg('<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>'),
  stack: svg('<path d="m12 4 8 4-8 4-8-4z"/><path d="m4 12 8 4 8-4M4 16l8 4 8-4"/>'),
  globe: svg('<circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17M12 3.5c2.3 2.4 3.5 5.2 3.5 8.5s-1.2 6.1-3.5 8.5c-2.3-2.4-3.5-5.2-3.5-8.5S9.7 5.9 12 3.5z"/>'),
  wave: svg('<path d="M4 11v2M8 8v8M12 5v14M16 8v8M20 11v2"/>'),
  cpu: svg('<rect x="6" y="6" width="12" height="12" rx="2.5"/><path d="M10 10h4v4h-4zM9 3v3M15 3v3M9 18v3M15 18v3M3 9h3M3 15h3M18 9h3M18 15h3"/>'),
};
const MARK = `<svg class="mark" viewBox="0 0 28 28" aria-hidden="true"><rect width="28" height="28" rx="9" fill="currentColor"/><path d="M7.5 12.5v3M10.75 9.5v9M14 6.5v15M17.25 10v8M20.5 12.5v3" fill="none" style="stroke:var(--mark-ink,#faf7f0)" stroke-width="2.2" stroke-linecap="round"/></svg>`;

ECHO.add({
  en: {
    "nav.record": "Record", "nav.journal": "Journal", "nav.settings": "Settings", "nav.about": "About",
    "nav.aboutlong": "About ECHO", "sh.main": "Main",
    "sh.account": "Account menu for {name}", "sh.switch": "Switch person",
    "sh.pinon": "Protected with a PIN", "sh.pinoff": "No PIN",
    "sh.local": "{m}, running on this computer",
    "sh.play": "Play", "sh.pause": "Pause", "sh.seek": "Position in the recording",
    "g.label": "Open your diary",
    "g.h": "Speak. <em>ECHO writes it down.</em>",
    "g.lede": "A voice diary for Egyptian Arabic. It runs on this computer, and your recordings never leave it.",
    "g.private": "Private, on this computer",
    "g.who": "Who’s writing <em>today<span class=\"q\">?</span></em>", "g.whosub": "Choose your diary, or start a new one.",
    "g.none": "No one has a diary here yet. Make the first one.",
    "g.new": "New diary", "g.newh": "A new <em>diary.</em>", "g.newsub": "Give it your name. A PIN is optional.",
    "g.name": "Your name", "g.pin": "PIN", "g.optional": "optional",
    "g.pinhint": "4 to 8 digits. It keeps other people on this computer out of your diary.",
    "g.create": "Create my diary", "g.back": "Back",
    "g.welcome": "Welcome back, <em>{name}.</em>", "g.pinsub": "Enter your PIN to open your diary.",
    "g.open": "Open diary", "g.locked": "PIN",
    "g.privacy": "Recordings and transcripts stay on this computer. Nothing is sent over the internet.",
    "c.cancel": "Cancel", "c.typename": "Type <b>{name}</b> to confirm",
    "e.wrongpin": "That PIN is not right.", "e.toomany": "Too many tries. Wait a minute, then try again.",
    "e.generic": "Something went wrong: {e}",
    "e.name": "Write a name of 1 to 40 characters.", "e.pin": "A PIN is 4 to 8 digits.",
    "e.exists": "Someone here already uses this name. Pick another one.",
    "day.today": "Today", "day.yesterday": "Yesterday",
    "style.neutral": "Neutral", "style.happy": "Happy", "style.sad": "Sad", "style.angry": "Angry",
    "voice.neutral": "neutral", "voice.happy": "happy", "voice.sad": "sad", "voice.angry": "angry",
    "voice": "Voice sounded {v}", "voice.tip": "This describes how the voice sounded, not how you feel.",
    "mood.k": "Vocal style", "mood.note": "An estimate from the sound of the voice, not the words. On Egyptian speech it was right about 4 times in 10.",
    "senti": "Text sentiment, a demonstration: {v}",
  },
  ar: {
    "nav.record": "سجّل", "nav.journal": "اليوميات", "nav.settings": "الإعدادات", "nav.about": "عن ECHO",
    "nav.aboutlong": "عن ECHO", "sh.main": "التنقل الرئيسي",
    "sh.account": "قائمة حساب {name}", "sh.switch": "تبديل الشخص",
    "sh.pinon": "محمي برمز PIN", "sh.pinoff": "بدون رمز PIN",
    "sh.local": "{m}، يعمل على هذا الجهاز",
    "sh.play": "تشغيل", "sh.pause": "إيقاف مؤقت", "sh.seek": "الموضع في التسجيل",
    "g.label": "افتح يومياتك",
    "g.h": "تكلّم، <em>وECHO يكتب.</em>",
    "g.lede": "يوميات صوتية بالعامية المصرية. تعمل على هذا الجهاز، ولا تغادره تسجيلاتك أبدًا.",
    "g.private": "خاص، على هذا الجهاز",
    "g.who": "من يكتب <em>اليوم؟</em>", "g.whosub": "اختر يومياتك، أو ابدأ يوميات جديدة.",
    "g.none": "لا توجد يوميات هنا بعد. أنشئ أول يومية.",
    "g.new": "يوميات جديدة", "g.newh": "يوميات <em>جديدة.</em>", "g.newsub": "اكتب اسمك. رمز PIN اختياري.",
    "g.name": "اسمك", "g.pin": "رمز PIN", "g.optional": "اختياري",
    "g.pinhint": "من 4 إلى 8 أرقام. يمنع الآخرين على هذا الجهاز من فتح يومياتك.",
    "g.create": "أنشئ يومياتي", "g.back": "رجوع",
    "g.welcome": "أهلًا بعودتك يا <em>{name}</em>", "g.pinsub": "اكتب رمز PIN لفتح يومياتك.",
    "g.open": "افتح اليوميات", "g.locked": "PIN",
    "g.privacy": "التسجيلات والنصوص تبقى على هذا الجهاز. لا يُرسل أي شيء عبر الإنترنت.",
    "c.cancel": "إلغاء", "c.typename": "اكتب <b>{name}</b> للتأكيد",
    "e.wrongpin": "رمز PIN غير صحيح.", "e.toomany": "محاولات كثيرة. انتظر دقيقة ثم حاول مرة أخرى.",
    "e.generic": "حدث خطأ: {e}",
    "e.name": "اكتب اسمًا من حرف إلى 40 حرفًا.", "e.pin": "رمز PIN من 4 إلى 8 أرقام.",
    "e.exists": "هذا الاسم مستخدم بالفعل هنا. اختر اسمًا آخر.",
    "day.today": "اليوم", "day.yesterday": "أمس",
    "style.neutral": "محايد", "style.happy": "سعيد", "style.sad": "حزين", "style.angry": "غاضب",
    "voice.neutral": "محايدًا", "voice.happy": "سعيدًا", "voice.sad": "حزينًا", "voice.angry": "غاضبًا",
    "voice": "بدا الصوت {v}", "voice.tip": "هذا يصف نبرة الصوت، لا مشاعرك.",
    "mood.k": "نبرة الصوت", "mood.note": "تقدير من صوت الكلام لا من كلماته. مع اللهجة المصرية أصاب في نحو ٤ مرات من ١٠.",
    "senti": "مشاعر النص، عرض توضيحي: {v}",
  },
});

window.Shell = (() => {
  const t = (k, v) => ECHO.t(k, v);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const byId = (id) => document.getElementById(id);
  const reduced = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
  let info = null, page = "", onReady = null, gateStep = "pick", gateWho = null, closeMenu = () => {};

  // Requests. Flask errors arrive as an HTML page; keep only its message.
  async function api(path, options = {}) {
    const res = await fetch(path, options);
    if (!res.ok) {
      const body = await res.text();
      const m = body.match(/<p>([\s\S]*?)<\/p>/);
      const err = new Error((m ? m[1] : body).trim());
      err.status = res.status;
      if (res.status === 401) showGate();
      throw err;
    }
    return (res.headers.get("content-type") || "").includes("json") ? res.json() : res.text();
  }
  const send = (path, body, method = "POST") =>
    api(path, { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

  // Numbers and dates follow the interface language (Arabic-Indic digits in Arabic).
  const locale = () => (ECHO.lang === "ar" ? "ar-EG" : "en-GB");
  const num = (x, d = 0) => new Intl.NumberFormat(locale(), { minimumFractionDigits: d, maximumFractionDigits: d }).format(x);
  const date = (iso, opts) => new Date(iso).toLocaleDateString(locale(), opts);
  const time = (iso) => new Date(iso).toLocaleTimeString(locale(), { hour: "numeric", minute: "2-digit" });
  const dayKey = (iso) => { const d = new Date(iso); return `${d.getFullYear()}-${d.getMonth()}-${d.getDate()}`; };
  function dayLabel(iso) {
    const now = new Date(), y = new Date(now);
    y.setDate(now.getDate() - 1);
    if (dayKey(iso) === dayKey(now)) return t("day.today");
    if (dayKey(iso) === dayKey(y)) return t("day.yesterday");
    return date(iso, { weekday: "long", day: "numeric", month: "long" });
  }
  const clock = (s) => {
    const r = isFinite(s) ? Math.round(s) : 0;
    return `${num(Math.floor(r / 60))}:${num(Math.floor((r % 60) / 10))}${num(r % 10)}`;
  };
  // The vocal style is shown as a mood card with a face: large on the record page, a badge in the journal.
  const FACE = {
    neutral: '<path d="M8.5 14.5h7"/>',
    happy: '<path d="M8 13.5c1 2 2.4 3 4 3s3-1 4-3"/>',
    sad: '<path d="M8.2 16.5c1-1.8 2.3-2.7 3.8-2.7s2.8.9 3.8 2.7"/>',
    angry: '<path d="M7.5 8.2 10.4 9.6M16.5 8.2l-2.9 1.4M8.6 16c.9-1.4 2-2 3.4-2s2.5.6 3.4 2"/>',
  };
  const face = (s) => `<svg class="face" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9.2"/><circle class="eye" cx="9.2" cy="10.6" r="1.05"/><circle class="eye" cx="14.8" cy="10.6" r="1.05"/>${FACE[s] || FACE.neutral}</svg>`;
  function mood(e, big = false) {
    if (!e || !e.style) return "";
    const label = esc(t("voice", { v: t("voice." + e.style) }));
    return big
      ? `<div class="mood big is-${esc(e.style)}" role="status">${face(e.style)}<div><span class="k">${esc(t("mood.k"))}</span><strong>${label}</strong><small>${esc(t("mood.note"))}</small></div></div>`
      : `<span class="mood is-${esc(e.style)}" title="${esc(t("voice.tip"))}">${face(e.style)}<strong>${esc(t("style." + e.style))}</strong></span>`;
  }
  // Chips for an entry's text sentiment, when the app has it switched on.
  function chips(e) {
    let html = "";
    if (e.sentiment) html += `<span class="chip navy">${esc(t("senti", { v: e.sentiment.label }))}</span>`;
    return html;
  }

  // A soft colour per person, the same every time for the same name.
  const SWATCH = [["#dde5ff", "#1d3192"], ["#ffe5d6", "#a03a08"], ["#0f1a3d", "#f3f5fb"], ["#3358e0", "#ffffff"], ["#e1e4ee", "#27304a"]];
  function avatar(name, cls = "") {
    let h = 7;
    for (const c of name) h = (h * 31 + c.codePointAt(0)) >>> 0;
    const [bg, fg] = SWATCH[h % SWATCH.length];
    return `<span class="avatar ${cls}" style="--av-bg:${bg};--av-fg:${fg}" aria-hidden="true">${esc([...name.trim()][0] || "?")}</span>`;
  }
  const paintIcons = (root = document) =>
    root.querySelectorAll("[data-icon]").forEach((el) => { el.innerHTML = ICONS[el.dataset.icon] || ""; });

  // Motion helpers: entrances on first sight, sliding indicators, counting numbers.
  const riseIO = new IntersectionObserver((list) => list.forEach((e) => {
    if (e.isIntersecting) { e.target.classList.add("in"); riseIO.unobserve(e.target); }
  }), { threshold: 0.06, rootMargin: "0px 0px -3% 0px" });
  const rise = (root = document) => root.querySelectorAll("[data-rise]:not(.in)").forEach((el) => riseIO.observe(el));
  const seenIO = new IntersectionObserver((list) => list.forEach((e) => {
    if (e.isIntersecting) { seenIO.unobserve(e.target); const f = e.target._seen; e.target._seen = null; if (f) f(); }
  }), { threshold: 0.3 });
  function whenSeen(el, f) { el._seen = f; seenIO.observe(el); }
  function count(el, to, d = 0) {
    cancelAnimationFrame(el._raf);
    if (reduced() || !to) { el.textContent = num(to, d); return; }
    el.textContent = num(0, d);
    whenSeen(el, () => {
      const t0 = performance.now(), dur = 1200;
      const step = (now) => {
        const p = Math.min(1, (now - t0) / dur), k = 1 - Math.pow(1 - p, 4);
        el.textContent = num(to * k, d);
        if (p < 1) el._raf = requestAnimationFrame(step);
      };
      el._raf = requestAnimationFrame(step);
    });
  }
  const slides = new Map();
  function slide(box, el, instant = false) {
    const ind = box.querySelector(":scope > .ind");
    if (!ind) return;
    slides.set(box, el);
    if (!el) { ind.style.opacity = "0"; return; }
    ind.classList.toggle("instant", instant || reduced());
    ind.style.opacity = "1";
    ind.style.width = `${el.offsetWidth}px`;
    ind.style.transform = `translateX(${el.offsetLeft}px)`;
    if (instant) { void ind.offsetWidth; ind.classList.remove("instant"); }
  }
  window.addEventListener("resize", () => slides.forEach((el, box) => { if (box.isConnected) slide(box, el, true); }));

  // Top bar: brand, page tabs with a sliding indicator, About, language, and the person's menu.
  const TABS = [["record", "/"], ["journal", "/journal"], ["settings", "/settings"]];
  const langButton = (cls = "lang") =>
    `<button class="${cls}" type="button" data-lang-toggle lang="${ECHO.lang === "en" ? "ar" : "en"}">${esc(t("lang"))}</button>`;
  function renderTop(animate = false) {
    const top = byId("top"), bottom = byId("bottom");
    if (top && (page === "collect" || page === "talk" || page === "study")) {
      // The collection and study pages stand apart from the diary: the brand and the language only.
      top.innerHTML = `<span class="brand">${MARK}<b>ECHO</b></span><div class="navend">${langButton()}</div>`;
    } else if (top) {
      top.innerHTML = `
        <a class="brand" href="/">${MARK}<b>ECHO</b></a>
        <nav class="tabs" aria-label="${esc(t("sh.main"))}"><span class="ind" aria-hidden="true"></span>
          ${TABS.map(([id, href]) => `<a href="${href}" data-tab="${id}" ${page === id ? 'aria-current="page"' : ""}>${ICONS[id]}<span>${esc(t("nav." + id))}</span></a>`).join("")}
        </nav>
        <div class="navend"><a class="navlink" href="/about" ${page === "about" ? 'aria-current="page"' : ""}>${esc(t("nav.about"))}</a>${langButton()}<div class="me-slot"></div></div>`;
      const tabs = top.querySelector(".tabs"), cur = tabs.querySelector(`[data-tab="${page}"]`);
      const prevId = sessionStorage.getItem("echo.tab");
      const prev = animate && prevId && prevId !== page ? tabs.querySelector(`[data-tab="${prevId}"]`) : null;
      if (prev && cur && !reduced()) {
        slide(tabs, prev, true);
        requestAnimationFrame(() => requestAnimationFrame(() => slide(tabs, cur)));
      } else slide(tabs, cur, true);
      if (cur) sessionStorage.setItem("echo.tab", page);
    }
    if (bottom) {
      bottom.setAttribute("aria-label", t("sh.main"));
      bottom.innerHTML = [...TABS, ["about", "/about"]].map(([id, href]) =>
        `<a href="${href}" ${page === id ? 'aria-current="page"' : ""}>${ICONS[id]}<span>${esc(t("nav." + id))}</span></a>`).join("");
    }
    renderMe();
  }
  function renderMe() {
    const slot = document.querySelector(".topnav .me-slot");
    if (!slot) return;
    const me = info && info.profile;
    if (!me) { slot.innerHTML = ""; return; }
    slot.innerHTML = `
      <button class="me-btn" type="button" aria-haspopup="menu" aria-expanded="false" aria-label="${esc(t("sh.account", { name: me.name }))}">${avatar(me.name)}</button>
      <div class="menu" role="menu">
        <div class="who">${avatar(me.name)}<div><strong dir="auto">${esc(me.name)}</strong><span>${esc(t(me.has_pin ? "sh.pinon" : "sh.pinoff"))}</span></div></div>
        <hr>
        <a role="menuitem" href="/settings">${ICONS.settings}<span>${esc(t("nav.settings"))}</span></a>
        <button role="menuitem" type="button" data-lang-toggle lang="${ECHO.lang === "en" ? "ar" : "en"}">${ICONS.globe}<span>${esc(t("lang"))}</span></button>
        <a role="menuitem" href="/about">${ICONS.about}<span>${esc(t("nav.aboutlong"))}</span></a>
        <hr>
        <button role="menuitem" type="button" data-switch>${ICONS.users}<span>${esc(t("sh.switch"))}</span></button>
        ${info.system ? `<p class="sys"><i></i>${esc(t("sh.local", { m: "⁨" + (info.model || info.system) + "⁩" }))}</p>` : ""}
      </div>`;
    const btn = slot.querySelector(".me-btn"), menu = slot.querySelector(".menu");
    const items = () => [...menu.querySelectorAll('[role="menuitem"]')];
    const open = (focusFirst) => {
      menu.classList.add("open");
      btn.setAttribute("aria-expanded", "true");
      if (focusFirst) items()[0].focus();
    };
    const close = (refocus = false) => {
      if (!menu.classList.contains("open")) return;
      menu.classList.remove("open");
      btn.setAttribute("aria-expanded", "false");
      if (refocus) btn.focus();
    };
    btn.onclick = (e) => (menu.classList.contains("open") ? close() : open(e.detail === 0));
    btn.onkeydown = (e) => { if (e.key === "ArrowDown") { e.preventDefault(); open(true); } };
    menu.onkeydown = (e) => {
      const list = items(), i = list.indexOf(document.activeElement);
      if (e.key === "Escape") { e.preventDefault(); close(true); }
      else if (e.key === "ArrowDown") { e.preventDefault(); list[(i + 1) % list.length].focus(); }
      else if (e.key === "ArrowUp") { e.preventDefault(); list[(i - 1 + list.length) % list.length].focus(); }
      else if (e.key === "Tab") close();
    };
    menu.querySelector("[data-switch]").onclick = signOut;
    closeMenu = close;
  }
  document.addEventListener("pointerdown", (e) => { if (!e.target.closest(".me-slot")) closeMenu(); });

  async function signOut() {
    try { await api("/api/session", { method: "DELETE" }); } finally { location.href = "/"; }
  }
  const setInert = (on) => ["top", "bottom", "main"].forEach((id) => { const el = byId(id); if (el) el.inert = on; });

  // Sign-in gate. The left panel stays put while the right panel changes step.
  // It is a frosted card over coloured spheres; the card tilts toward the pointer and the spheres lean away.
  const gateEl = () => byId("gate");
  const gateOpen = () => !!gateEl() && !gateEl().hidden;
  function pitchHtml() {
    let bars = "";
    for (let i = 0; i < 22; i++) {
      const h = 8 + Math.round(22 * Math.abs(Math.sin(i * 0.9) * Math.cos(i * 0.37)));
      bars += `<i style="--h:${h}px;--d:${(-(i % 7) * 0.13).toFixed(2)}s"></i>`;
    }
    return `
        <div class="glass">
          <div class="top"><span class="brand">${MARK}<b>ECHO</b></span><span class="seal" aria-hidden="true">${ICONS.shield}</span></div>
          <h1>${t("g.h")}</h1>
          <p class="lede">${esc(t("g.lede"))}</p>
          <div class="voicepill" aria-hidden="true">${bars}</div>
        </div>`;
  }
  function tilt(g) {
    const pitch = g.querySelector(".pitch"), glass = g.querySelector(".glass");
    if (!pitch || reduced() || !matchMedia("(hover: hover) and (pointer: fine)").matches) return;
    pitch.onpointermove = (e) => {
      const r = pitch.getBoundingClientRect();
      const x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
      pitch.style.setProperty("--px", x.toFixed(3));
      pitch.style.setProperty("--py", y.toFixed(3));
      const c = glass.getBoundingClientRect();
      glass.style.setProperty("--ry", `${(x * 9).toFixed(2)}deg`);
      glass.style.setProperty("--rx", `${(-y * 7).toFixed(2)}deg`);
      glass.style.setProperty("--gx", `${(e.clientX - c.left).toFixed(0)}px`);
      glass.style.setProperty("--gy", `${(e.clientY - c.top).toFixed(0)}px`);
    };
    pitch.onpointerleave = () => {
      ["--px", "--py"].forEach((k) => pitch.style.setProperty(k, "0"));
      ["--rx", "--ry"].forEach((k) => glass.style.setProperty(k, "0deg"));
    };
  }
  const digits = (s) => s.replace(/[٠-٩]/g, (d) => d.charCodeAt(0) - 0x660)
    .replace(/[۰-۹]/g, (d) => d.charCodeAt(0) - 0x6f0).replace(/\D/g, "");
  function panelHtml(step, who, people, r) {
    const back = `<button class="icon-btn" type="button" data-back aria-label="${esc(t("g.back"))}">${ICONS.back}</button>`;
    if (step === "pick") return `
      <div class="top" ${r(0)}><span class="chip navy">${ICONS.shield}${esc(t("g.private"))}</span>${langButton()}</div>
      <div ${r(1)}><h2>${t("g.who")}</h2><p class="sub">${esc(t(people.length ? "g.whosub" : "g.none"))}</p></div>
      <div class="people" ${r(2)}>
        ${people.map((p) => `<button class="person" type="button" data-id="${esc(p.id)}">${avatar(p.name)}
          <span class="name" dir="auto">${esc(p.name)}</span>
          ${p.has_pin ? `<span class="lock">${ICONS.lock}${esc(t("g.locked"))}</span>` : ""}
          <span class="go">${ICONS.arrow}</span></button>`).join("")}
        <button class="person add" type="button" data-new><span class="avatar">${ICONS.plus}</span>
          <span class="name">${esc(t("g.new"))}</span><span class="go">${ICONS.arrow}</span></button>
      </div>`;
    if (step === "new") return `
      <div class="top" ${r(0)}>${back}${langButton()}</div>
      <div ${r(1)}><h2>${t("g.newh")}</h2><p class="sub">${esc(t("g.newsub"))}</p></div>
      <form class="form" novalidate ${r(2)}>
        <label class="field"><span>${esc(t("g.name"))}</span>
          <input class="input" type="text" name="name" maxlength="40" autocomplete="off" spellcheck="false" required dir="auto" enterkeyhint="next"></label>
        <label class="field"><span>${esc(t("g.pin"))}<span class="opt">${esc(t("g.optional"))}</span></span>
          <input class="input pin" type="password" name="pin" inputmode="numeric" maxlength="8" autocomplete="new-password" enterkeyhint="done" dir="ltr">
          <small>${esc(t("g.pinhint"))}</small></label>
        <p class="err" role="alert"></p>
        <button class="btn" type="submit"><span>${esc(t("g.create"))}</span><span class="ico">${ICONS.arrow}</span></button>
      </form>
      <p class="privacy" ${r(3)}>${ICONS.shield}<span>${esc(t("g.privacy"))}</span></p>`;
    return `
      <div class="top" ${r(0)}>${back}${langButton()}</div>
      <div class="pinwho" ${r(1)}>${avatar(who.name, "lg")}<h2>${t("g.welcome", { name: esc(who.name) })}</h2>
        <p class="sub">${esc(t("g.pinsub"))}</p></div>
      <form class="form" novalidate ${r(2)}>
        <label class="field"><span class="visually-hidden">${esc(t("g.pin"))}</span>
          <input class="input pin big" type="password" name="pin" inputmode="numeric" maxlength="8" autocomplete="current-password" enterkeyhint="go" dir="ltr"></label>
        <p class="err" role="alert"></p>
        <button class="btn" type="submit"><span>${esc(t("g.open"))}</span><span class="ico">${ICONS.arrow}</span></button>
      </form>`;
  }
  async function showGate(step = "pick", who = null) {
    let g = gateEl();
    if (!g) {
      g = document.createElement("div");
      g.id = "gate";
      g.className = "gate";
      g.hidden = true;
      g.setAttribute("role", "dialog");
      g.setAttribute("aria-modal", "true");
      document.body.appendChild(g);
    }
    const same = gateOpen() && step === gateStep && who === gateWho;   // a language change, not a new step
    const kept = same ? Object.fromEntries([...g.querySelectorAll("input[name]")].map((i) => [i.name, i.value])) : {};
    gateStep = step;
    gateWho = who;
    const people = step === "pick" ? await api("/api/profiles") : [];
    g.hidden = false;
    g.classList.remove("leaving");
    g.setAttribute("aria-label", t("g.label"));
    document.body.style.overflow = "hidden";
    setInert(true);
    if (!g.querySelector(".pitch")) {
      g.innerHTML = `<section class="pitch"><div class="paint" aria-hidden="true"></div>${pitchHtml()}</section><section class="picker"></section>`;
      g.dataset.lang = ECHO.lang;
      paintInto(g.querySelector(".paint"), GATE_SCENE);
      tilt(g);
    } else if (g.dataset.lang !== ECHO.lang) {
      // A new language: new words on the glass, and the light moves to the other side.
      g.querySelector(".glass").outerHTML = pitchHtml();
      g.dataset.lang = ECHO.lang;
      g.querySelector(".paint").repaint();
      tilt(g);
    }
    const picker = g.querySelector(".picker");
    picker.innerHTML = panelHtml(step, who, people, (d) => `data-rise style="--d:${d}"`);
    if (same) picker.querySelectorAll("[data-rise]").forEach((el) => el.classList.add("in"));
    else rise(picker);

    picker.querySelectorAll(".person[data-id]").forEach((b) => {
      const p = people.find((x) => x.id === b.dataset.id);
      b.onclick = () => (p.has_pin ? showGate("pin", p) : enter({ profile: p.id }, b));
    });
    const add = picker.querySelector("[data-new]");
    if (add) add.onclick = () => showGate("new");
    const backBtn = picker.querySelector("[data-back]");
    if (backBtn) backBtn.onclick = () => showGate("pick");
    const form = picker.querySelector("form");
    if (!form) return;
    for (const [k, v] of Object.entries(kept)) if (form[k]) form[k].value = v;
    const pin = form.pin, first = form.querySelector("input");
    pin.addEventListener("input", () => { const v = digits(pin.value); if (v !== pin.value) pin.value = v; });
    first.focus();
    const fail = (input, msg) => {
      const err = form.querySelector(".err");
      err.textContent = msg;
      form.querySelectorAll("input").forEach((i) => i.removeAttribute("aria-invalid"));
      input.setAttribute("aria-invalid", "true");
      input.classList.remove("shake");
      void input.offsetWidth;
      input.classList.add("shake");
      input.focus();
      input.select();
    };
    form.onsubmit = async (e) => {
      e.preventDefault();
      const submit = form.querySelector('[type="submit"]'), code = digits(pin.value);
      form.querySelector(".err").textContent = "";
      if (step === "new" && !form.name.value.trim()) return fail(form.name, t("e.name"));
      if ((step === "pin" || code) && (code.length < 4 || code.length > 8)) return fail(pin, t("e.pin"));
      submit.disabled = true;
      try {
        if (step === "new") info = await send("/api/profiles", { name: form.name.value.trim(), pin: code || null });
        else info = await send("/api/session", { profile: who.id, pin: code });
        done();
      } catch (x) {
        const known = { "name must be 1 to 40 characters": "e.name", "PIN must be 4 to 8 digits": "e.pin",
                        "a profile with this name exists": "e.exists" };
        const key = x.status === 403 ? "e.wrongpin" : x.status === 429 ? "e.toomany" : known[x.message];
        if (x.status === 403 || x.status === 429) pin.value = "";
        fail(key === "e.name" || key === "e.exists" ? form.name : pin, key ? t(key) : t("e.generic", { e: x.message }));
      } finally { submit.disabled = false; }
    };
  }
  async function enter(body, button) {
    button.disabled = true;
    try { info = await send("/api/session", body); done(); }
    catch (x) { toast(t("e.generic", { e: x.message }), true); button.disabled = false; }
  }
  function done() {
    const g = gateEl();
    g.classList.add("leaving");
    setTimeout(() => { g.hidden = true; g.classList.remove("leaving"); }, reduced() ? 0 : 460);
    document.body.style.overflow = "";
    setInert(false);
    renderMe();
    reveal();
  }
  function reveal() {
    const main = byId("main"), scene = document.querySelector("body > .scene");
    if (main) main.hidden = false;
    if (scene && !scene.repaint) {
      paintInto(scene, appScene);
      ECHO.onChange(() => scene.repaint && scene.repaint());
    }
    rise();
    Promise.resolve(onReady && onReady(info)).finally(() => rise());
  }

  // Audio player: a play button and a small waveform drawn from the recording itself.
  const N = 56, peakCache = new Map();
  let playing = null;
  const loadIO = new IntersectionObserver((list) => list.forEach((e) => {
    if (e.isIntersecting) { loadIO.unobserve(e.target); e.target._load(); }
  }), { rootMargin: "240px" });
  function peaks(src) {
    if (!peakCache.has(src)) {
      const job = (async () => {
        const buf = await (await fetch(src)).arrayBuffer();
        const audio = await new OfflineAudioContext(1, 1, 16000).decodeAudioData(buf);
        const data = audio.getChannelData(0), size = Math.max(1, Math.floor(data.length / N)), out = [];
        for (let i = 0; i < N; i++) {
          let s = 0;
          const a = i * size, b = Math.min(data.length, a + size);
          for (let j = a; j < b; j++) s += data[j] * data[j];
          out.push(Math.sqrt(s / Math.max(1, b - a)));
        }
        const max = Math.max(...out) || 1;
        return out.map((v) => Math.max(0.1, Math.pow(v / max, 0.7)));
      })();
      job.catch(() => peakCache.delete(src));
      peakCache.set(src, job);
    }
    return peakCache.get(src);
  }
  function player(src, { onPlay, duration = 0 } = {}) {
    const wrap = document.createElement("div");
    wrap.className = "player";
    const flat = Array.from({ length: N }, (_, i) => `<i style="--h:10%;--i:${i}"></i>`).join("");
    wrap.innerHTML = `<button class="play" type="button" aria-label="${esc(t("sh.play"))}">${ICONS.play}</button>
      <div class="bars" role="slider" tabindex="0" aria-label="${esc(t("sh.seek"))}" aria-valuemin="0"
        aria-valuemax="${Math.round(duration)}" aria-valuenow="0" aria-valuetext="${clock(0)}">
        <div class="layer">${flat}</div><div class="layer on" aria-hidden="true">${flat}</div></div>
      <span class="time num">${clock(duration)}</span>`;
    const audio = new Audio();
    audio.preload = "none";
    audio.src = src;
    const btn = wrap.querySelector(".play"), bars = wrap.querySelector(".bars"), on = bars.querySelector(".on");
    const label = wrap.querySelector(".time");
    let raf = 0;
    const total = () => (isFinite(audio.duration) && audio.duration > 0 ? audio.duration : duration || 0);
    const paint = () => {
      const p = total() ? Math.min(1, audio.currentTime / total()) : 0, cut = `${((1 - p) * 100).toFixed(2)}%`;
      on.style.clipPath = document.documentElement.dir === "rtl" ? `inset(0 0 0 ${cut})` : `inset(0 ${cut} 0 0)`;
      bars.setAttribute("aria-valuenow", String(Math.round(audio.currentTime)));
      bars.setAttribute("aria-valuetext", clock(audio.currentTime));
      label.textContent = audio.paused && !audio.currentTime ? clock(total()) : clock(audio.currentTime);
    };
    const loop = () => { paint(); raf = requestAnimationFrame(loop); };
    const icon = (p) => {
      btn.innerHTML = p ? ICONS.pause : ICONS.play;
      btn.setAttribute("aria-label", t(p ? "sh.pause" : "sh.play"));
      wrap.classList.toggle("playing", p);
    };
    btn.onclick = () => (audio.paused ? audio.play().catch(() => {}) : audio.pause());
    audio.onplay = () => {
      if (playing && playing !== audio) playing.pause();
      playing = audio;
      icon(true);
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(loop);
      if (onPlay) onPlay();
    };
    audio.onpause = () => { icon(false); cancelAnimationFrame(raf); paint(); };
    audio.onended = () => { icon(false); cancelAnimationFrame(raf); audio.currentTime = 0; paint(); };
    const seek = (to) => { if (!total()) return; audio.currentTime = Math.max(0, Math.min(total(), to)); paint(); };
    const seekX = (x) => {
      const r = bars.getBoundingClientRect();
      let f = (x - r.left) / r.width;
      if (document.documentElement.dir === "rtl") f = 1 - f;
      seek(Math.max(0, Math.min(1, f)) * total());
    };
    bars.addEventListener("pointerdown", (e) => { bars.setPointerCapture(e.pointerId); seekX(e.clientX); });
    bars.addEventListener("pointermove", (e) => { if (bars.hasPointerCapture(e.pointerId)) seekX(e.clientX); });
    bars.addEventListener("keydown", (e) => {
      const rtl = document.documentElement.dir === "rtl";
      const keys = { ArrowUp: 1, ArrowDown: -1, ArrowRight: rtl ? -1 : 1, ArrowLeft: rtl ? 1 : -1 };
      if (e.key in keys) seek(audio.currentTime + keys[e.key]);
      else if (e.key === "Home") seek(0);
      else if (e.key === "End") seek(total());
      else if (e.key === " " || e.key === "Enter") btn.click();
      else return;
      e.preventDefault();
      e.stopPropagation();
    });
    wrap._load = async () => {
      let hs;
      try { hs = await peaks(src); }
      catch { return; }
      wrap.querySelectorAll(".layer").forEach((layer) =>
        [...layer.children].forEach((b, i) => b.style.setProperty("--h", `${(hs[i] * 100).toFixed(1)}%`)));
    };
    requestAnimationFrame(() => loadIO.observe(wrap));
    wrap.stop = () => audio.pause();
    return wrap;
  }

  // Toast: one at a time, a check or an alert, then it slides away.
  let toastTimer = null;
  function toast(msg, bad = false) {
    let el = document.querySelector(".toast");
    if (!el) {
      el = document.createElement("div");
      el.className = "toast";
      el.setAttribute("role", "status");
      document.body.appendChild(el);
    }
    el.innerHTML = `<i>${bad ? ICONS.alert : ICONS.check}</i><span></span>`;
    el.querySelector("span").textContent = msg;
    el.classList.toggle("bad", bad);
    el.classList.remove("on");
    void el.offsetWidth;
    el.classList.add("on");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("on"), bad ? 5200 : 3200);
  }

  // Confirm dialog. With typed, the action stays disabled until that exact text is typed.
  function confirm({ title, body, ok, typed = null, icon = "trash" }) {
    return new Promise((resolve) => {
      const d = document.createElement("dialog");
      d.className = "sheet";
      d.innerHTML = `<form class="core" method="dialog">
        <span class="badge">${ICONS[icon]}</span>
        <h2>${esc(title)}</h2><p>${esc(body)}</p>
        ${typed ? `<label class="field"><span>${t("c.typename", { name: esc(typed) })}</span>
          <input class="input" type="text" name="typed" autocomplete="off" spellcheck="false" dir="auto"></label>` : ""}
        <div class="acts"><button class="btn soft" type="button" data-v="no">${esc(t("c.cancel"))}</button>
          <button class="btn danger-solid" type="button" data-v="yes" ${typed ? "disabled" : ""}>${esc(ok)}</button></div></form>`;
      document.body.appendChild(d);
      const yes = d.querySelector('[data-v="yes"]'), input = d.querySelector("input");
      let closing = false;
      const finish = (v) => {
        if (closing) return;
        closing = true;
        d.classList.add("closing");
        setTimeout(() => d.close(v), reduced() ? 0 : 150);
      };
      d.querySelectorAll("[data-v]").forEach((b) => { b.onclick = () => finish(b.dataset.v); });
      d.addEventListener("cancel", (e) => { e.preventDefault(); finish("no"); });
      d.addEventListener("click", (e) => { if (e.target === d) finish("no"); });
      if (input) {
        input.oninput = () => { yes.disabled = input.value.trim() !== typed; };
        input.onkeydown = (k) => { if (k.key === "Enter") { k.preventDefault(); if (!yes.disabled) finish("yes"); } };
      }
      d.addEventListener("close", () => { resolve(d.returnValue === "yes"); d.remove(); });
      d.showModal();
      (input || d.querySelector('[data-v="no"]')).focus();
    });
  }

  // ---------- Feel ----------
  // The scene of spheres behind the app pages, light that follows the pointer across glass,
  // a ripple from the exact point of every press, and a burst of sparks when something is saved.
  const SCENE = '<div class="scene" aria-hidden="true"></div>';
  const GLASS = ".tray, .stat, .recent, .group, .entry, .person";
  const PRESS = ".btn, .icon-btn, .tabs a, .seg button, .person, .row:not(.ghost), .toc a, .navlink, .lang, .bottomnav a, "
    + ".menu a, .menu button, .play, .code, .me-btn, .orb, .search .clear";
  function feel() {
    if (!document.querySelector(".scene")) document.body.insertAdjacentHTML("afterbegin", SCENE);
    const scene = document.querySelector(".scene");
    let frame = 0;
    addEventListener("scroll", () => {
      frame ||= requestAnimationFrame(() => { frame = 0; scene.style.setProperty("--sy", String(Math.round(scrollY))); });
    }, { passive: true });
    document.addEventListener("pointermove", (e) => {
      const el = e.target.closest && e.target.closest(GLASS);
      if (!el) return;
      const r = el.getBoundingClientRect();
      el.style.setProperty("--mx", `${Math.round(e.clientX - r.left)}px`);
      el.style.setProperty("--my", `${Math.round(e.clientY - r.top)}px`);
    }, { passive: true });
    document.addEventListener("pointerdown", (e) => {
      if (e.button !== 0 || reduced()) return;
      const el = e.target.closest && e.target.closest(PRESS);
      if (el && !el.disabled) ripple(el, e.clientX, e.clientY);
    });
    follow(scene);
  }

  // Three soft lights (orange, rose, blue) chase a mouse pointer on springs of different speeds, so they
  // trail apart when it moves fast and gather when it rests; the glass blurs them as they pass beneath.
  // The painted spheres lean a few pixels away from the pointer, and the orange buttons lean towards it.
  // Mouse only: nothing is added for touch, reduced motion or reduced transparency. The loop stops once
  // every spring has settled, so a still page costs nothing.
  const LIGHTS = [{ dx: 0, dy: 0, t: 0.2, z: 0.9 }, { dx: 70, dy: 50, t: 0.5, z: 0.72 }, { dx: -90, dy: 80, t: 0.95, z: 0.68 }];
  function spring(t, z) { const w = 2 * Math.PI / t; return { k: w * w, c: 2 * z * w }; }
  function follow(scene) {
    const fine = matchMedia("(hover: hover) and (pointer: fine)").matches;
    if (!fine || reduced() || matchMedia("(prefers-reduced-transparency: reduce)").matches) return;
    scene.insertAdjacentHTML("afterend", '<div class="light" aria-hidden="true"><i></i><i></i><i></i></div>');
    const light = scene.nextElementSibling;
    const parts = [...light.children].map((el, i) => ({ el, ...LIGHTS[i], ...spring(LIGHTS[i].t, LIGHTS[i].z), x: 0, y: 0, vx: 0, vy: 0 }));
    const lean = { ...spring(1.1, 1), x: 0, y: 0, vx: 0, vy: 0 };
    let tx = 0, ty = 0, raf = 0, last = 0, seen = false, pulled = null;
    const move = (p, gx, gy, dt) => {
      p.vx += (p.k * (gx - p.x) - p.c * p.vx) * dt; p.vy += (p.k * (gy - p.y) - p.c * p.vy) * dt;
      p.x += p.vx * dt; p.y += p.vy * dt;
      return Math.abs(gx - p.x) + Math.abs(gy - p.y) > 0.3 || Math.abs(p.vx) + Math.abs(p.vy) > 0.3;
    };
    const step = (now) => {
      const dt = last ? Math.min(0.034, (now - last) / 1000) : 1 / 60;
      last = now;
      let busy = false;
      for (const p of parts) {
        busy = move(p, tx + p.dx, ty + p.dy, dt) || busy;
        p.el.style.transform = `translate3d(${p.x.toFixed(1)}px, ${p.y.toFixed(1)}px, 0)`;
      }
      busy = move(lean, (0.5 - tx / innerWidth) * 22, (0.5 - ty / innerHeight) * 16, dt) || busy;
      scene.style.setProperty("--lx", `${lean.x.toFixed(2)}px`);
      scene.style.setProperty("--ly", `${lean.y.toFixed(2)}px`);
      raf = busy ? requestAnimationFrame(step) : 0;
      if (!busy) last = 0;
    };
    const pull = (el, x, y) => {
      if (pulled && pulled !== el) { pulled.style.translate = ""; pulled.querySelector(".ico")?.style.removeProperty("translate"); }
      pulled = el;
      if (!el) return;
      const r = el.getBoundingClientRect(), cap = (v, m) => Math.max(-m, Math.min(m, v));
      const dx = x - (r.left + r.width / 2), dy = y - (r.top + r.height / 2);
      el.style.translate = `${cap(dx * 0.16, 6).toFixed(1)}px ${cap(dy * 0.3, 4).toFixed(1)}px`;
      el.querySelector(".ico")?.style.setProperty("translate", `${cap(dx * 0.06, 3).toFixed(1)}px ${cap(dy * 0.12, 2).toFixed(1)}px`);
    };
    document.addEventListener("pointermove", (e) => {
      if (e.pointerType !== "mouse") return;
      tx = e.clientX; ty = e.clientY;
      if (!seen) { seen = true; parts.forEach((p) => { p.x = tx + p.dx; p.y = ty + p.dy; }); }
      light.classList.add("on");
      raf ||= requestAnimationFrame(step);
      const btn = e.target.closest && e.target.closest(".btn.accent:not([disabled])");
      if (btn || pulled) pull(btn, e.clientX, e.clientY);
    }, { passive: true });
    document.documentElement.addEventListener("pointerleave", () => { light.classList.remove("on"); pull(null); });
  }
  // ---------- Painted light ----------
  // The grainy spheres are painted by a worker (paint.js) so the page never waits for them:
  // a smooth preview arrives first, then the grain, and each fades in over the last.
  // Shapes are placed as fractions of the box; see paint.js for the units.
  const at = (x, y, r) => ({ x: x / 739, y: y / 918, r: r / 739 });
  const u739 = (v) => v / 739;
  const NAVY_SMUDGE = [[0, "#0f1730", 1], [0.45, "#1a2550", 0.9], [0.8, "#56699c", 0.32], [1, "#8ea2cf", 0]];
  const BLUE_HAZE = [[0, "#2c5cd0", 0.95], [0.4, "#4475dc", 0.75], [0.75, "#7f9fe6", 0.3], [1, "#9ab3ea", 0]];
  const ORANGE = [[0, "#ff9d5e"], [0.3, "#f6742f", 0.95], [0.6, "#e0521b", 0.7], [0.85, "#b83a17", 0.3], [1, "#b8360f", 0]];
  const EMBER = [[0, "#ff8a45", 0.95], [0.5, "#e5561c", 0.7], [1, "#b8360f", 0]];
  const PEACH = [[0, "#fff3e8", 0.95], [0.35, "#ffcfae", 0.8], [0.75, "#ff9a5c", 0.35], [1, "#ff8a45", 0]];
  const NAVY_LIT = [[0, "#bccff5"], [0.2, "#6990e0"], [0.45, "#2c4fa8", 0.95], [0.75, "#0f1730", 0.55], [1, "#090c17", 0]];
  const NAVY_BACK = [[0, "#79a0e6", 0.8], [0.5, "#2a3f7a", 0.4], [1, "#090c17", 0]];
  const DEEP_LIT = [[0, "#5b8cf0"], [0.45, "#2c52bb", 0.85], [1, "#141c3e", 0]];
  const DEEP_BACK = [[0, "#7f9fe8", 0.75], [1, "#141c3e", 0]];
  const FIRE_LIT = [[0, "#ffd7b8"], [0.16, "#ff9a5a"], [0.4, "#e8581c", 0.92], [0.7, "#3a1a2c", 0.5], [1, "#0b1130", 0]];
  const WHITE_RIM = "#f1f5ff", PEACH_RIM = "#ffe3cc";

  // The gate: laid out on a frame 739 wide and 918 tall. A near-black navy sphere at the top
  // with a white rim, orange light behind the card, and navy spheres at the foot rimmed in white and peach.
  const GATE_SCENE = {
    aspect: 739 / 918, scatter: 0.015, dust: 0.02, reach: 2.2, grain: 24, seed: 11,
    bg: [[0, "#dde1ec"], [0.5, "#d5dae8"], [1, "#c9cfe1"]],
    shapes: [
      { ...at(425, 80, 145), blur: u739(12), glow: NAVY_SMUDGE },
      { ...at(215, 790, 200), blur: u739(10), glow: BLUE_HAZE },
      { ...at(480, 790, 268), blur: u739(7), core: "#141c3e", haze: ["#5f80d2", 0.16, 0.55, 165, 0.12],
        lights: [{ a: 165, d: 1.05, spread: 1.15, stops: DEEP_LIT }, { a: -40, d: 1, spread: 0.35, stops: DEEP_BACK }],
        rims: [{ from: -54, to: 6, color: WHITE_RIM, width: u739(2.2), glow: u739(10), alpha: 0.95 }] },
      { ...at(420, 530, 185), blur: u739(10), glow: ORANGE },
      { ...at(600, 545, 140), blur: u739(10), glow: EMBER },
      { ...at(590, 425, 100), blur: u739(8), glow: PEACH },
      { ...at(265, 312, 220), blur: u739(7), core: "#090c17", haze: ["#a9bbe0", 0.32, 0.9, 140, 0.16],
        lights: [{ a: 145, d: 1.12, spread: 1.25, stops: NAVY_LIT }, { a: -70, d: 1, spread: 0.45, stops: NAVY_BACK }],
        rims: [{ from: -128, to: -16, color: WHITE_RIM, width: u739(2.4), glow: u739(12) }] },
      { ...at(600, 985, 262), blur: u739(7), core: "#0b1130",
        lights: [{ a: -150, d: 0.98, spread: 0.85, stops: FIRE_LIT }, { a: -20, d: 1, spread: 0.8, stops: [[0, "#3e6fd6", 0.8], [1, "#0b1130", 0]] }],
        rims: [{ from: -152, to: -80, color: PEACH_RIM, width: u739(2.8), glow: u739(16) }] },
    ],
  };

  // Behind the app pages the same light keeps to the corners, so the middle stays calm for reading:
  // the navy sphere at the top right, the orange glow and the rimmed spheres at the bottom left.
  const APP_SCENE = {
    aspect: 1.6, floor: 0.62, scatter: 0.01, dust: 0.016, reach: 2.2, grain: 22, seed: 5,
    bg: [[0, "#e2e5ee"], [0.5, "#dce0eb"], [1, "#d2d7e6"]],
    shapes: [
      { x: 0.9, y: 0.17, r: 0.075, blur: 0.007, glow: NAVY_SMUDGE },
      { x: 1.0, y: 0.38, r: 0.155, blur: 0.004, core: "#090c17", haze: ["#a9bbe0", 0.3, 0.9, 150, 0.16],
        lights: [{ a: 140, d: 1.12, spread: 1.25, stops: NAVY_LIT }, { a: -125, d: 1, spread: 0.45, stops: NAVY_BACK }],
        rims: [{ from: -176, to: -100, color: WHITE_RIM, width: 0.0017, glow: 0.008 }] },
      { x: 0.25, y: 1.02, r: 0.1, blur: 0.006, glow: BLUE_HAZE },
      { x: 0.0, y: 0.97, r: 0.17, blur: 0.004, core: "#141c3e", haze: ["#5f80d2", 0.16, 0.55, -60, 0.12],
        lights: [{ a: -100, d: 1.05, spread: 1.1, stops: DEEP_LIT }, { a: -10, d: 1, spread: 0.35, stops: DEEP_BACK }],
        rims: [{ from: -84, to: -30, color: WHITE_RIM, width: 0.0016, glow: 0.007, alpha: 0.95 }] },
      { x: 0.14, y: 0.75, r: 0.1, blur: 0.006, glow: ORANGE },
      { x: 0.205, y: 0.67, r: 0.048, blur: 0.005, glow: PEACH },
      { x: 0.2, y: 1.1, r: 0.12, blur: 0.004, core: "#0b1130",
        lights: [{ a: -150, d: 0.98, spread: 0.85, stops: FIRE_LIT }],
        rims: [{ from: -150, to: -76, color: PEACH_RIM, width: 0.0019, glow: 0.01 }] },
    ],
  };

  // On a phone the corners are too small for that, so the light is larger and fewer:
  // the navy sphere half off the right edge, and the warm group low down, behind the tab bar.
  const PHONE_SCENE = {
    scatter: 0.016, dust: 0.016, reach: 2.2, grain: 22, seed: 5,
    bg: APP_SCENE.bg,
    shapes: [
      { x: 1.16, y: 0.52, r: 0.34, blur: 0.006, core: "#090c17", haze: ["#a9bbe0", 0.3, 0.9, 150, 0.16],
        lights: [{ a: 140, d: 1.12, spread: 1.25, stops: NAVY_LIT }, { a: -125, d: 1, spread: 0.45, stops: NAVY_BACK }],
        rims: [{ from: -178, to: -104, color: WHITE_RIM, width: 0.005, glow: 0.024 }] },
      { x: 0.62, y: 1.03, r: 0.26, blur: 0.012, glow: BLUE_HAZE },
      { x: -0.08, y: 1.02, r: 0.4, blur: 0.006, core: "#141c3e", haze: ["#5f80d2", 0.16, 0.55, -60, 0.12],
        lights: [{ a: -100, d: 1.05, spread: 1.1, stops: DEEP_LIT }, { a: -10, d: 1, spread: 0.35, stops: DEEP_BACK }],
        rims: [{ from: -84, to: -30, color: WHITE_RIM, width: 0.005, glow: 0.02, alpha: 0.95 }] },
      { x: 0.2, y: 0.9, r: 0.26, blur: 0.012, glow: ORANGE },
      { x: 0.34, y: 0.85, r: 0.11, blur: 0.01, glow: PEACH },
      { x: 0.42, y: 1.09, r: 0.27, blur: 0.006, core: "#0b1130",
        lights: [{ a: -150, d: 0.98, spread: 0.85, stops: FIRE_LIT }],
        rims: [{ from: -150, to: -76, color: PEACH_RIM, width: 0.006, glow: 0.03 }] },
    ],
  };
  // The dark smudge above the navy sphere only has room on a wide screen.
  const TABLET_SCENE = { ...APP_SCENE, shapes: APP_SCENE.shapes.slice(1) };
  const appScene = (W) => (W < 640 ? PHONE_SCENE : W < 1000 ? TABLET_SCENE : APP_SCENE);

  // The record button: the same sphere, small. Near-black navy, blue on the shoulder the light reaches,
  // orange from below on the other side, a white rim on top and a peach one underneath.
  const ORB_SCENE = {
    scatter: 0.018, dust: 0.006, reach: 1.5, grain: 18, seed: 3,
    bg: [[0, "#0b1023"], [1, "#0b1023"]],
    shapes: [
      { x: 0.5, y: 0.5, r: 0.5, blur: 0.01, core: "#090c17",
        lights: [{ a: 140, d: 1.02, spread: 1.15, stops: NAVY_LIT }, { a: -62, d: 1, spread: 0.5, stops: NAVY_BACK },
                 { a: 42, d: 1.02, spread: 0.85, stops: [[0, "#ffb27e"], [0.22, "#f6742f", 0.95], [0.55, "#a83a1c", 0.55], [1, "#090c17", 0]] }],
        rims: [{ at: 0.965, from: -132, to: -14, color: WHITE_RIM, width: 0.011, glow: 0.05 },
               { at: 0.965, from: 18, to: 82, color: PEACH_RIM, width: 0.01, glow: 0.06, alpha: 0.85 }] },
    ],
  };

  let painter = null, jobs = 0;
  const waiting = new Map();
  function paintInto(host, spec) {
    if (!host || !("OffscreenCanvas" in window) || !window.Worker) return;
    if (!painter) {
      painter = new Worker("/static/paint.js");
      painter.onmessage = (e) => { const done = waiting.get(e.data.id); if (done) done(e.data); else e.data.bitmap.close(); };
    }
    let size = "", timer = 0;
    const run = () => {
      const W = Math.round(host.clientWidth), H = Math.round(host.clientHeight);
      if (!W || !H || `${W}x${H}` === size) return;
      size = `${W}x${H}`;
      const id = ++jobs;
      host.dataset.job = String(id);
      waiting.set(id, ({ kind, bitmap }) => {
        if (kind === "final") waiting.delete(id);
        if (host.dataset.job !== String(id) || !host.isConnected) bitmap.close();
        else show(host, bitmap, kind);
      });
      const chosen = typeof spec === "function" ? spec(W, H) : spec;
      painter.postMessage({ id, W, H, spec: { ...chosen, mirror: document.documentElement.dir === "rtl" } });
    };
    host.repaint = () => { size = ""; run(); };
    run();
    new ResizeObserver(() => { clearTimeout(timer); timer = setTimeout(run, 220); }).observe(host);
  }
  function show(host, bitmap, kind) {
    const cv = document.createElement("canvas");
    cv.width = bitmap.width;
    cv.height = bitmap.height;
    cv.className = kind;
    cv.getContext("bitmaprenderer").transferFromImageBitmap(bitmap);
    host.appendChild(cv);
    // Once this picture is in, the ones under it can go; a newer one above it stays.
    const tidy = () => { while (cv.previousElementSibling) cv.previousElementSibling.remove(); };
    if (reduced()) { cv.classList.add("in"); tidy(); return; }
    requestAnimationFrame(() => requestAnimationFrame(() => cv.classList.add("in")));
    cv.addEventListener("transitionend", tidy, { once: true });
  }

  function ripple(el, x, y) {
    const r = el.getBoundingClientRect();
    if (getComputedStyle(el).position === "static") el.style.position = "relative";
    const box = document.createElement("span"), dot = document.createElement("i");
    const size = 2 * Math.hypot(Math.max(x - r.left, r.right - x), Math.max(y - r.top, r.bottom - y));
    box.className = "ripple";
    dot.style.cssText = `width:${size}px;height:${size}px;left:${x - r.left - size / 2}px;top:${y - r.top - size / 2}px`;
    box.appendChild(dot);
    el.appendChild(box);
    dot.animate([{ transform: "scale(0.06)", opacity: 0.32 }, { transform: "scale(1)", opacity: 0 }],
      { duration: 700, easing: "cubic-bezier(0.23, 1, 0.32, 1)" }).onfinish = () => box.remove();
  }
  function burst(el) {
    if (reduced() || !el) return;
    const r = el.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    const colors = ["#f6742f", "#2c52bb", "#0f1730", "#ffcfae", "#6990e0", "#ffffff"];
    for (let i = 0; i < 22; i++) {
      const p = document.createElement("i"), a = (i / 22) * Math.PI * 2 + Math.random() * 0.3;
      const d = 46 + Math.random() * 70, size = 3 + Math.random() * 6;
      p.className = "spark";
      p.style.cssText = `left:${cx}px;top:${cy}px;width:${size}px;height:${size}px;background:${colors[i % colors.length]}`;
      document.body.appendChild(p);
      p.animate([
        { transform: "translate(-50%, -50%) scale(1)", opacity: 1 },
        { transform: `translate(calc(-50% + ${(Math.cos(a) * d).toFixed(1)}px), calc(-50% + ${(Math.sin(a) * d - 14).toFixed(1)}px)) scale(0.2)`, opacity: 0 },
      ], { duration: 650 + Math.random() * 350, easing: "cubic-bezier(0.23, 1, 0.32, 1)" }).onfinish = () => p.remove();
    }
  }

  async function start(name, ready) {
    page = name;
    onReady = ready;
    feel();
    ECHO.apply();
    paintIcons();
    renderTop(true);
    ECHO.onChange(() => { renderTop(); if (gateOpen()) showGate(gateStep, gateWho); });
    try { info = await api("/api/session"); }
    catch (x) { toast(t("e.generic", { e: x.message }), true); return; }
    renderMe();
    if (info.profile) reveal();
    else showGate();
  }

  // A page that needs no diary sign-in (About and the two collection pages). About still shows
  // the person's menu when someone is signed in.
  function startOpen(name, ready) {
    page = name;
    onReady = ready;
    feel();
    ECHO.apply();
    paintIcons();
    renderTop(true);
    ECHO.onChange(() => renderTop());
    reveal();
    if (name === "about") api("/api/session").then((i) => { info = i; renderMe(); }).catch(() => {});
  }

  return { start, startOpen, api, send, toast, confirm, player, esc, num, date, time, clock, dayKey, dayLabel, chips, mood, avatar,
           rise, slide, count, reduced, paintIcons, burst, paintOrb: (host) => { paintInto(host, ORB_SCENE); ECHO.onChange(() => host.repaint && host.repaint()); },
           icons: ICONS, get info() { return info; } };
})();
