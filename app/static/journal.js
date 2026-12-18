// Journal: every entry of the signed-in person, grouped by day, with search, edit, replay and delete.
// Edits, replays and deletes use the same endpoints as before, so the study's event log is unchanged.
const $ = (id) => document.getElementById(id);
let entries = [], query = "", style = "all", editing = null, open = new Set(), signedIn = false, first = true;
const players = new Map();   // one player per entry, kept across renders so playback survives filtering

ECHO.add({
  en: {
    "j.h": "Your <em>journal.</em>",
    "j.sum": "{n} entries, {m} minutes of speech", "j.sum1": "1 entry, {m} minutes of speech", "j.sum0": "No entries yet",
    "j.export": "Download", "j.new": "New entry", "j.search": "Search your entries", "j.all": "All",
    "j.found": "{n} found", "j.found1": "1 found", "j.clear": "Clear search", "j.clearall": "Show all entries",
    "j.edit": "Edit", "j.delete": "Delete", "j.save": "Save", "j.cancel": "Cancel", "j.edited": "Edited",
    "j.show": "Show what ECHO heard", "j.hide": "Hide what ECHO heard", "j.heard": "What ECHO heard",
    "j.del.t": "Delete this entry?", "j.del.b": "The recording and its text are removed from this computer. This cannot be undone.",
    "j.del.ok": "Delete entry", "j.deleted": "Entry deleted.", "j.updated": "Changes saved.",
    "j.none": "Your journal is empty.", "j.nonelede": "Record your first entry. It takes twenty seconds.",
    "j.start": "Record an entry", "j.nomatch": "No entries match “{q}”.", "j.nomatchlede": "Try another word, or clear the search.",
    "j.nostyle": "No entries match this filter.", "j.textlabel": "Edit the transcript",
    "j.edithint": "<kbd>Ctrl</kbd> + <kbd>Enter</kbd> saves, <kbd>Esc</kbd> cancels",
    "j.len": "{d} s",
  },
  ar: {
    "j.h": "<em>يومياتك.</em>",
    "j.sum": "{n} يومية، {m} دقيقة من الكلام", "j.sum1": "يومية واحدة، {m} دقيقة من الكلام", "j.sum0": "لا توجد يوميات بعد",
    "j.export": "تنزيل", "j.new": "يومية جديدة", "j.search": "ابحث في يومياتك", "j.all": "الكل",
    "j.found": "{n} نتيجة", "j.found1": "نتيجة واحدة", "j.clear": "امسح البحث", "j.clearall": "اعرض كل اليوميات",
    "j.edit": "تعديل", "j.delete": "حذف", "j.save": "احفظ", "j.cancel": "إلغاء", "j.edited": "معدّلة",
    "j.show": "اعرض ما سمعه ECHO", "j.hide": "أخفِ ما سمعه ECHO", "j.heard": "ما سمعه ECHO",
    "j.del.t": "حذف هذه اليومية؟", "j.del.b": "سيُحذف التسجيل ونصه من هذا الجهاز، ولا يمكن التراجع.",
    "j.del.ok": "احذف اليومية", "j.deleted": "حُذفت اليومية.", "j.updated": "حُفظت التعديلات.",
    "j.none": "يومياتك فارغة.", "j.nonelede": "سجّل أول يومية لك. تستغرق عشرين ثانية.",
    "j.start": "سجّل يومية", "j.nomatch": "لا توجد يوميات تطابق «{q}».", "j.nomatchlede": "جرّب كلمة أخرى، أو امسح البحث.",
    "j.nostyle": "لا توجد يوميات تطابق هذا الاختيار.", "j.textlabel": "عدّل النص",
    "j.edithint": "<kbd>Ctrl</kbd> + <kbd>Enter</kbd> للحفظ، و<kbd>Esc</kbd> للإلغاء",
    "j.len": "{d} ث",
  },
});

const t = (k, v) => ECHO.t(k, v), esc = Shell.esc;
const fold = (s) => (s || "").toLowerCase().replace(/[أإآ]/g, "ا").replace(/ى/g, "ي").replace(/ة/g, "ه").replace(/[ً-ْ]/g, "");

// Marks every match of the folded query in the original text, so a search for "اسكندريه" also marks "الإسكندرية".
function highlight(text, q) {
  if (!q) return esc(text);
  let folded = "";
  const map = [];
  for (let i = 0; i < text.length; i++) for (const ch of fold(text[i])) { folded += ch; map.push(i); }
  let out = "", last = 0, from = 0, at;
  while ((at = folded.indexOf(q, from)) !== -1) {
    const a = map[at], b = map[at + q.length - 1] + 1;
    out += `${esc(text.slice(last, a))}<mark>${esc(text.slice(a, b))}</mark>`;
    last = b;
    from = at + q.length;
  }
  return out + esc(text.slice(last));
}

function summary() {
  const m = Shell.num(entries.reduce((s, e) => s + (e.duration || 0), 0) / 60, 1);
  $("summary").textContent = !entries.length ? t("j.sum0")
    : entries.length === 1 ? t("j.sum1", { m }) : t("j.sum", { n: Shell.num(entries.length), m });
  $("export").hidden = !entries.length;
  $("toolbar").hidden = !entries.length;
}

function renderStyles() {
  const present = ["neutral", "happy", "sad", "angry"].filter((s) => entries.some((e) => e.style === s));
  if (!present.includes(style)) style = "all";
  const box = $("styles");
  box.hidden = present.length === 0;
  box.setAttribute("aria-label", t("voice.tip"));
  box.innerHTML = '<span class="ind" aria-hidden="true"></span>' + ["all", ...present].map((s) => {
    const n = s === "all" ? entries.length : entries.filter((e) => e.style === s).length;
    return `<button type="button" data-s="${s}" aria-pressed="${s === style}">${s === "all" ? "" : `<i class="mdot is-${s}" aria-hidden="true"></i>`}${esc(s === "all" ? t("j.all") : t("style." + s))}<span class="n">${esc(Shell.num(n))}</span></button>`;
  }).join("");
  box.querySelectorAll("button").forEach((b) => {
    b.onclick = () => {
      if (style === b.dataset.s) return;
      style = b.dataset.s;
      box.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      Shell.slide(box, b);
      render();
    };
  });
  if (!box.hidden) Shell.slide(box, box.querySelector('[aria-pressed="true"]'), true);
}

function playerFor(e) {
  if (!players.has(e.id)) players.set(e.id, Shell.player(`/api/entries/${e.id}/audio`, {
    duration: e.duration,
    onPlay: () => Shell.send(`/api/entries/${e.id}/event`, { event: "replayed" }).catch(() => {}),
  }));
  return players.get(e.id);
}

function fit(ta) { ta.style.height = "auto"; ta.style.height = `${ta.scrollHeight}px`; }

function card(e, q) {
  const el = document.createElement("article");
  el.className = "entry" + (e.style ? ` has-mood is-${e.style}` : "");
  el.id = "e-" + e.id;
  const edited = e.transcript !== e.asr_text, isEditing = editing === e.id, showing = open.has(e.id) && !isEditing;
  el.innerHTML = `
    <div class="meta">
      ${Shell.mood(e)}
      <strong class="num">${esc(Shell.time(e.created))}</strong><span class="sep"></span>
      <span class="num">${esc(t("j.len", { d: Shell.num(e.duration, 0) }))}</span>
      ${edited ? `<span class="sep"></span><span>${esc(t("j.edited"))}</span>` : ""}
      <span class="chips">${Shell.chips(e)}</span>
    </div>
    ${isEditing
      ? `<label class="visually-hidden" for="t-${esc(e.id)}">${esc(t("j.textlabel"))}</label>
         <textarea id="t-${esc(e.id)}" class="input transcript" dir="auto" rows="2"></textarea>`
      : `<p class="text transcript" dir="auto">${highlight(e.transcript, q)}</p>`}
    ${showing ? `<div class="heard"><b>${esc(t("j.heard"))}</b><span dir="auto">${highlight(e.asr_text, q)}</span></div>` : ""}
    <div class="foot">
      <span class="slot"></span>
      ${isEditing
        ? `<div class="editacts"><span class="hint kbd-hint">${t("j.edithint")}</span>
             <button class="btn soft small" type="button" data-act="cancel">${esc(t("j.cancel"))}</button>
             <button class="btn small" type="button" data-act="save">${esc(t("j.save"))}</button></div>`
        : `<div class="acts">
             ${edited ? `<button class="textbtn" type="button" data-act="orig" aria-expanded="${showing}">${esc(t(showing ? "j.hide" : "j.show"))}</button>` : ""}
             <button class="icon-btn" type="button" data-act="edit" aria-label="${esc(t("j.edit"))}" data-tip="${esc(t("j.edit"))}">${Shell.icons.edit}</button>
             <button class="icon-btn bad" type="button" data-act="delete" aria-label="${esc(t("j.delete"))}" data-tip="${esc(t("j.delete"))}">${Shell.icons.trash}</button>
           </div>`}
    </div>`;
  el.querySelector(".slot").replaceWith(playerFor(e));

  const act = (name, fn) => { const b = el.querySelector(`[data-act="${name}"]`); if (b) b.onclick = fn; };
  act("orig", () => { open.has(e.id) ? open.delete(e.id) : open.add(e.id); render(); });
  act("edit", () => {
    editing = e.id;
    render();
    const ta = $("t-" + e.id);
    ta.focus();
    ta.setSelectionRange(ta.value.length, ta.value.length);
  });
  act("cancel", () => { editing = null; render(); });
  act("save", () => saveEdit(e));
  act("delete", () => remove(e, el));
  const ta = el.querySelector("textarea");
  if (ta) {
    ta.value = e.transcript;
    requestAnimationFrame(() => fit(ta));
    ta.addEventListener("input", () => fit(ta));
    ta.addEventListener("keydown", (k) => {
      if (k.key === "Enter" && (k.ctrlKey || k.metaKey)) { k.preventDefault(); saveEdit(e); }
      if (k.key === "Escape") { k.preventDefault(); editing = null; render(); el.querySelector('[data-act="edit"]')?.focus(); }
    });
  }
  return el;
}

async function saveEdit(e) {
  const text = $("t-" + e.id).value;
  if (text === e.transcript) { editing = null; render(); return; }
  // The sparks leave from the Save button, so it is found before the card is redrawn.
  const area = $("t-" + e.id), from = area.closest(".entry")?.querySelector('[data-act="save"]') || area;
  try {
    const updated = await Shell.send(`/api/entries/${e.id}`, { transcript: text }, "PUT");
    Shell.burst(from);
    Object.assign(e, updated);
    editing = null;
    render();
    Shell.toast(t("j.updated"));
  } catch (x) { Shell.toast(t("e.generic", { e: x.message }), true); }
}

function collapse(el) {
  if (Shell.reduced()) return Promise.resolve();
  el.style.height = `${el.offsetHeight}px`;
  void el.offsetHeight;
  el.classList.add("leaving");
  return new Promise((r) => setTimeout(r, 360));
}

async function remove(e, el) {
  const ok = await Shell.confirm({ title: t("j.del.t"), body: t("j.del.b"), ok: t("j.del.ok") });
  if (!ok) return;
  try {
    await Shell.api(`/api/entries/${e.id}`, { method: "DELETE" });
    if (players.has(e.id)) { players.get(e.id).stop(); players.delete(e.id); }
    await collapse(el);
    entries = entries.filter((x) => x.id !== e.id);
    summary(); renderStyles(); render();
    Shell.toast(t("j.deleted"));
  } catch (x) { Shell.toast(t("e.generic", { e: x.message }), true); }
}

function clearAll() {
  query = "";
  $("q").value = "";
  style = "all";
  renderStyles();
  render();
  $("q").focus();
}

function render() {
  const list = $("list");
  $("clear").hidden = !query;
  if (!entries.length) {
    $("found").textContent = "";
    list.innerHTML = `<div class="empty big"><span class="mini" aria-hidden="true"></span><strong>${esc(t("j.none"))}</strong>
      <p>${esc(t("j.nonelede"))}</p>
      <a class="btn" href="/"><span>${esc(t("j.start"))}</span><span class="ico">${Shell.icons.arrow}</span></a></div>`;
    return;
  }
  const q = fold(query.trim());
  const shown = entries.filter((e) => (style === "all" || e.style === style) &&
    (!q || fold(e.transcript).includes(q) || fold(e.asr_text).includes(q)));
  $("found").textContent = q || style !== "all"
    ? (shown.length === 1 ? t("j.found1") : t("j.found", { n: Shell.num(shown.length) })) : "";
  if (!shown.length) {
    list.innerHTML = `<div class="empty"><strong>${esc(q ? t("j.nomatch", { q: query.trim() }) : t("j.nostyle"))}</strong>
      <p>${esc(t("j.nomatchlede"))}</p>
      <button class="btn soft small" type="button" data-clear>${esc(t(q ? "j.clear" : "j.clearall"))}</button></div>`;
    list.querySelector("[data-clear]").onclick = clearAll;
    return;
  }
  const groups = new Map();
  shown.forEach((e) => {
    const k = Shell.dayKey(e.created);
    if (!groups.has(k)) groups.set(k, []);
    groups.get(k).push(e);
  });
  const sections = [...groups.values()].map((items, i) => {
    const sec = document.createElement("section");
    sec.className = "day";
    if (first) { sec.setAttribute("data-rise", ""); sec.style.setProperty("--d", String(3 + Math.min(i, 4))); }
    sec.innerHTML = `<h2>${esc(Shell.dayLabel(items[0].created))}<span class="chip">${esc(Shell.num(items.length))}</span></h2>`;
    const box = document.createElement("div");
    box.className = "entries";
    items.forEach((e) => box.appendChild(card(e, q)));
    sec.appendChild(box);
    return sec;
  });
  list.replaceChildren(...sections);
  if (first) { first = false; Shell.rise(list); }
}

$("q").addEventListener("input", (e) => { query = e.target.value; render(); });
$("q").addEventListener("keydown", (e) => {
  if (e.key === "Escape" && query) { e.preventDefault(); query = ""; e.target.value = ""; render(); }
});
$("clear").onclick = () => { query = ""; $("q").value = ""; render(); $("q").focus(); };
document.addEventListener("keydown", (e) => {
  if (e.key !== "/" || e.ctrlKey || e.metaKey || e.altKey || !signedIn) return;
  if (e.target.closest("input, textarea, select, [contenteditable], dialog")) return;
  e.preventDefault();
  $("q").focus();
});

function labels() {
  $("q").placeholder = t("j.search");
  $("clear").setAttribute("aria-label", t("j.clear"));
}

Shell.start("journal", async () => {
  signedIn = true;
  labels();
  entries = await Shell.api("/api/entries");
  summary(); renderStyles(); render();
  const target = location.hash && document.getElementById(location.hash.slice(1));
  if (target) {
    target.closest("[data-rise]")?.classList.add("in");
    target.scrollIntoView({ block: "center", behavior: Shell.reduced() ? "auto" : "smooth" });
    target.classList.add("flash");
    setTimeout(() => target.classList.remove("flash"), 1800);
  }
});
ECHO.onChange(() => { if (signedIn) { labels(); summary(); renderStyles(); render(); } });
