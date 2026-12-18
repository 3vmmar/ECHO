// English and Arabic for every page. Elements carry data-t="key"; the choice is kept in localStorage.
// A page adds its own strings with ECHO.add({en: {...}, ar: {...}}) before ECHO.apply().
window.ECHO = (() => {
  const strings = {
    en: {
      "nav.results": "Results", "nav.method": "Method", "nav.diary": "Diary", "nav.study": "Study",
      "nav.home": "Project", "nav.app": "Open the diary", "lang": "العربية",
    },
    ar: {
      "nav.results": "النتائج", "nav.method": "المنهج", "nav.diary": "اليوميات", "nav.study": "الدراسة",
      "nav.home": "المشروع", "nav.app": "افتح اليوميات", "lang": "English",
    },
  };
  let lang = localStorage.getItem("echo.lang") || "en";
  const listeners = [];

  function t(key, vars = {}) {
    const s = (strings[lang] && strings[lang][key]) ?? strings.en[key] ?? key;
    return s.replace(/\{(\w+)\}/g, (_, k) => (vars[k] ?? ""));
  }
  function apply() {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    document.querySelectorAll("[data-t]").forEach((el) => { el.textContent = t(el.dataset.t); });
    document.querySelectorAll("[data-t-html]").forEach((el) => { el.innerHTML = t(el.dataset.tHtml); });
    document.querySelectorAll("[data-t-label]").forEach((el) => { el.setAttribute("aria-label", t(el.dataset.tLabel)); });
    document.querySelectorAll("[data-t-alt]").forEach((el) => { el.alt = t(el.dataset.tAlt); });
    listeners.forEach((f) => f(lang));
  }
  // Switching language morphs the page from one to the other where the browser can.
  function set(next) {
    lang = next;
    localStorage.setItem("echo.lang", lang);
    const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (document.startViewTransition && !calm) document.startViewTransition(apply);
    else apply();
  }
  function add(more) { for (const l of Object.keys(more)) Object.assign(strings[l], more[l]); }
  function onChange(f) { listeners.push(f); }
  function fmt(x, digits = 1) {
    return new Intl.NumberFormat(lang === "ar" ? "ar-EG" : "en-GB",
      { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(x);
  }

  document.documentElement.classList.add("js");
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-lang-toggle]");
    if (b) set(lang === "en" ? "ar" : "en");
  });
  return { t, apply, set, add, onChange, fmt, get lang() { return lang; } };
})();

// Section entrances: each [data-reveal] block gets .in once it is on screen.
window.addEventListener("DOMContentLoaded", () => {
  const io = new IntersectionObserver((entries) => entries.forEach((e) => {
    if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
  }), { threshold: 0.15 });
  document.querySelectorAll("[data-reveal]").forEach((el) => io.observe(el));
  requestAnimationFrame(() => document.body.classList.add("ready"));
});
