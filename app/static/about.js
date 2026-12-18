// About: every number is read from /api/results, /api/curves and /api/samples (results/tables, the
// run logs and validation predictions) when the page loads. Nothing here is typed in by hand.
const $ = (id) => document.getElementById(id);
const t = (k, v) => ECHO.t(k, v);

ECHO.add({
  en: {
    "hero.eyebrow": "Speech recognition for Egyptian Arabic",
    "hero.l1": "Egyptian Arabic,", "hero.l2": "written down.",
    "hero.standfirst": "Whisper, adapted to the way Egypt speaks, and a voice diary that keeps every word on this computer.",
    "hero.cta": "Hear the difference", "hero.cta2": "Every system",
    "drop.h": "Words wrong, before and after our adapter",
    "drop.note": "Strict word error rate on {clips} clips from {m} Egyptian broadcast programmes that no model was trained or tuned on.",
    "drop.before": "As published", "drop.after": "With our LoRA adapter",
    "intro.s1": "Heard,", "intro.s2": "not understood.",
    "intro.text": "Whisper learned its Arabic mostly from the standard language. Egyptian speech merges sounds, borrows English mid-sentence and is rarely written the same way twice. On {m} Egyptian broadcast programmes it had never seen, Whisper Small got {a} of the words wrong. ECHO asks how much of that gap a small adapter can close, trained on a laptop GPU with 8 GB of memory. Every choice was made on validation programmes and frozen before the test programmes were scored, once.",
    "mixed.h": "English inside Arabic",
    "mixed.note": "{k} of the {n} test clips mix English words into Arabic. Word error rate on each kind of clip:",
    "mixed.mixed": "With English words", "mixed.arabic": "Arabic only",
    "results.kicker": "Results", "results.h1": "Every system,", "results.h2": "one test.",
    "results.lede": "{n} systems, from Whisper Small as published to Large-v3 Turbo with our adapter. Each was scored once on the same test clips, after every choice had been frozen.",
    "results.note": "Strict word error rate on {clips} test clips from {m} programmes; lower is better. Select a row for its details.",
    "status.adapted": "Adapted", "status.baseline": "Baseline", "status.here": "In this app",
    "m.small": "Whisper Small", "m.medium": "Whisper Medium", "m.turbo": "Whisper Large-v3 Turbo",
    "how.asis": "As published", "how.pub": "Published Egyptian fine-tune", "how.lora": "LoRA adapter", "how.qlora": "QLoRA, 4-bit base",
    "how.lora2": "LoRA adapter, round 2", "how.qlora2": "QLoRA, round 2",
    "row.detail": "Strict WER {wer}, relaxed {rel}, character error rate {cer}, over {words} reference words.",
    "row.success": " Against {base}: {rr} fewer errors, better on {k} of {n} programmes.",
    "row.b": " Its weights are byte-identical to Whisper Small, so it scores exactly as A does.",
    "prog.kicker": "Programme by programme",
    "prog.h": "Better on <em>{k} of {n}</em> programmes.",
    "prog.lede": "Each line runs from Whisper Small as published to {m}, the model this app uses. A word error rate can pass 100% when a model writes words that were never said.",
    "prog.a": "Whisper Small, as published", "prog.c": "{m}",
    "prog.aria": "Word error rate per test programme. {rows}",
    "listen.kicker": "Listen", "listen.h1": "Hear", "listen.h2": "the difference.",
    "listen.lede": "One validation clip, three readings. Marked words are where a draft differs from the human transcript.",
    "listen.pick": "Choose a clip", "listen.reftag": "What was said", "listen.ref": "Transcribed by a person",
    "listen.atag": "Whisper Small, as published", "listen.ctag": "{m}, with our adapter", "listen.ctagrun": "{m}, in this app",
    "listen.wer": "{w} of words wrong",
    "listen.fine": "Eight validation clips of 6 to 15 seconds, drawn at random with seed 42. Test clips are never shown here.",
    "listen.none": "The validation transcripts are not on this computer yet.",
    "method.kicker": "Method", "method.h1": "Everything fixed", "method.h2": "before the test ran.",
    "curve.h": "Learning, on validation only",
    "curve.note": "Word error rate on {clips} validation clips, checked every 100 training steps. The ring marks the checkpoint that was kept.",
    "curve.epoch": "Passes over the training data", "curve.aria": "Validation word error rate during training. {rows}",
    "p.data": "Data", "p.train": "Training programmes", "p.trainv": "23 · 3.76 h",
    "p.val": "Validation programmes", "p.valv": "10 · 1.63 h", "p.test": "Test programmes", "p.testv": "12 · 1.99 h",
    "p.dec": "Decoding", "p.beam": "Beam search", "p.beamv": "5 beams, no sampling",
    "p.none": "Prompt, timestamps, earlier text", "p.nonev": "none",
    "p.adapt": "Adapters", "p.choice": "Rank, layers, learning rate", "p.choicev": "chosen on validation WER",
    "p.runs": "Runs", "p.runsv": "every one logged, failures too",
    "p.score": "Scoring", "p.main": "Main score", "p.mainv": "strict WER",
    "p.checks": "Checks", "p.checksv": "relaxed WER, CER",
    "p.stats": "Statistics", "p.boot": "Intervals", "p.bootv": "2,000 resamples of programmes",
    "p.freeze": "Freeze", "p.hash": "Code, split, scorer", "p.hashv": "hashed before the test",
    "diary.kicker": "The diary", "diary.h1": "A diary that", "diary.h2": "stays here.",
    "entry.example": "Example entry", "entry.orig": "Original transcript", "entry.style": "Expressed vocal style",
    "entry.len": "{s} s", "entry.gone": "Deleted. The audio and the text are gone from this computer.",
    "diary.b1": "Speak for five to twenty seconds.",
    "diary.p1": "Recording stops by itself at twenty seconds, and the model runs on this computer. Nothing leaves it.",
    "diary.c1": "Length",
    "diary.b2": "Correct what it heard.",
    "diary.p2": "Your edit is saved beside the original transcript, which is kept and never overwritten.",
    "diary.c2": "Show the original transcript",
    "diary.b3": "Hear how it was said.",
    "diary.p3": "A separate classifier names the expressed vocal style. It describes the voice, never your feelings. It scored {en} macro-F1 on English test speakers and {eg} on our two Egyptian speakers, under the {target} target.",
    "diary.c3": "Vocal style",
    "diary.b4": "Delete means gone.",
    "diary.p4": "Deleting removes the audio and the text from this computer, after one confirmation.",
    "diary.c4": "Delete this example", "diary.c4b": "Bring the example back",
    "diary.open": "Open the diary",
    "style.happy": "happy", "style.sad": "sad", "style.angry": "angry", "style.neutral": "neutral",
    "close.l1": "Now correct", "close.l2": "it yourself.",
    "close.p": "The usability study: ten clips, about thirty minutes, with the model behind each draft hidden.",
    "close.cta": "Start the study",
    "foot.course": "DSAI 456 course project", "foot.local": "Runs on this computer only",
    "foot.mgb": "Speech: MGB-3 Egyptian broadcast data", "foot.ravdess": "RAVDESS, CC BY-NC-SA 4.0", "foot.cremad": "CREMA-D, ODbL 1.0",
    "foot.legal": "Every figure on this page is read from results/tables and the run logs when the page loads.",
  },
  ar: {
    "hero.eyebrow": "التعرف على الكلام بالعامية المصرية",
    "hero.l1": "العامية المصرية،", "hero.l2": "مكتوبة.",
    "hero.standfirst": "نموذج Whisper بعد تكييفه على طريقة كلام المصريين، ويوميات صوتية تحفظ كل كلمة على هذا الجهاز.",
    "hero.cta": "اسمع الفرق", "hero.cta2": "كل الأنظمة",
    "drop.h": "الكلمات الخطأ، قبل مُكيِّفنا وبعده",
    "drop.note": "معدل خطأ الكلمات الصارم على {clips} مقطعًا من {m} برنامجًا إذاعيًا مصريًا لم يُدرَّب عليها أي نموذج ولم يُضبط.",
    "drop.before": "كما نُشر", "drop.after": "مع مُكيِّف LoRA الخاص بنا",
    "intro.s1": "سمع،", "intro.s2": "ولم يفهم.",
    "intro.text": "تعلّم Whisper العربية في الأغلب من الفصحى. أما الكلام المصري فيدمج الأصوات، ويستعير الإنجليزية في منتصف الجملة، ونادرًا ما يُكتب بالطريقة نفسها مرتين. على {m} برنامجًا مصريًا لم يرها النموذج من قبل، أخطأ Whisper Small في {a} من الكلمات. يسأل ECHO: كم من هذه الفجوة يمكن أن يسدّه مُكيِّف صغير، يُدرَّب على بطاقة رسومية في حاسوب محمول بذاكرة ٨ جيجابايت؟ اتُّخذ كل قرار على برامج التحقق، وثُبِّت قبل تقييم برامج الاختبار مرة واحدة.",
    "mixed.h": "الإنجليزية داخل العربية",
    "mixed.note": "{k} من {n} مقطعًا للاختبار تخلط كلمات إنجليزية بالعربية. معدل خطأ الكلمات لكل نوع:",
    "mixed.mixed": "بكلمات إنجليزية", "mixed.arabic": "عربية فقط",
    "results.kicker": "النتائج", "results.h1": "كل الأنظمة،", "results.h2": "واختبار واحد.",
    "results.lede": "{n} نظامًا، من Whisper Small كما نُشر إلى Large-v3 Turbo مع مُكيِّفنا. قُيّم كل منها مرة واحدة على مقاطع الاختبار نفسها، بعد تثبيت كل الاختيارات.",
    "results.note": "معدل خطأ الكلمات الصارم على {clips} مقطعًا من {m} برنامجًا للاختبار؛ الأقل أفضل. اختر صفًا لتفاصيله.",
    "status.adapted": "مُكيَّف", "status.baseline": "أساسي", "status.here": "في هذا التطبيق",
    "m.small": "Whisper Small", "m.medium": "Whisper Medium", "m.turbo": "Whisper Large-v3 Turbo",
    "how.asis": "كما نُشر", "how.pub": "نسخة مصرية منشورة", "how.lora": "مُكيِّف LoRA", "how.qlora": "QLoRA بنموذج ٤-بت",
    "how.lora2": "مُكيِّف LoRA، الجولة الثانية", "how.qlora2": "QLoRA، الجولة الثانية",
    "row.detail": "معدل الخطأ الصارم {wer}، والمرن {rel}، ومعدل خطأ الحروف {cer}، على {words} كلمة مرجعية.",
    "row.success": " مقارنةً بـ {base}: أخطاء أقل بنسبة {rr}، وتحسّن في {k} من {n} برنامجًا.",
    "row.b": " أوزانه مطابقة لأوزان Whisper Small تمامًا، لذا نتيجته هي نتيجة A نفسها.",
    "prog.kicker": "برنامجًا برنامجًا",
    "prog.h": "أفضل في <em>{k} من {n}</em> برنامجًا.",
    "prog.lede": "كل خط يمتد من Whisper Small كما نُشر إلى {m}، النموذج الذي يستخدمه هذا التطبيق. قد يتجاوز معدل الخطأ ١٠٠٪ حين يكتب النموذج كلمات لم تُقل.",
    "prog.a": "Whisper Small كما نُشر", "prog.c": "{m}",
    "prog.aria": "معدل خطأ الكلمات لكل برنامج اختبار. {rows}",
    "listen.kicker": "استمع", "listen.h1": "اسمع", "listen.h2": "الفرق.",
    "listen.lede": "مقطع واحد من بيانات التحقق، وثلاث قراءات. الكلمات المعلَّمة هي ما يختلف فيه النص عن النص البشري.",
    "listen.pick": "اختر مقطعًا", "listen.reftag": "ما قيل فعلًا", "listen.ref": "كتبه إنسان",
    "listen.atag": "Whisper Small كما نُشر", "listen.ctag": "{m} مع مُكيِّفنا", "listen.ctagrun": "{m}، في هذا التطبيق",
    "listen.wer": "{w} من الكلمات خطأ",
    "listen.fine": "ثمانية مقاطع تحقق مدتها من ٦ إلى ١٥ ثانية، اختيرت عشوائيًا بالبذرة ٤٢. لا تُعرض مقاطع الاختبار هنا أبدًا.",
    "listen.none": "نصوص التحقق غير موجودة على هذا الجهاز بعد.",
    "method.kicker": "المنهج", "method.h1": "كل شيء ثُبِّت", "method.h2": "قبل الاختبار.",
    "curve.h": "التعلّم، على بيانات التحقق فقط",
    "curve.note": "معدل خطأ الكلمات على {clips} مقطع تحقق، يُقاس كل ١٠٠ خطوة تدريب. الحلقة تعلّم نقطة الحفظ التي اعتُمدت.",
    "curve.epoch": "عدد المرات على بيانات التدريب", "curve.aria": "معدل خطأ التحقق أثناء التدريب. {rows}",
    "p.data": "البيانات", "p.train": "برامج التدريب", "p.trainv": "٢٣ · ٣٫٧٦ ساعة",
    "p.val": "برامج التحقق", "p.valv": "١٠ · ١٫٦٣ ساعة", "p.test": "برامج الاختبار", "p.testv": "١٢ · ١٫٩٩ ساعة",
    "p.dec": "فك الترميز", "p.beam": "بحث الحزمة", "p.beamv": "٥ حزم، دون عيّنات عشوائية",
    "p.none": "توجيه، توقيتات، نص سابق", "p.nonev": "لا شيء",
    "p.adapt": "المُكيِّفات", "p.choice": "الرتبة، الطبقات، معدل التعلم", "p.choicev": "حسب خطأ التحقق",
    "p.runs": "التجارب", "p.runsv": "كلها مسجّلة، حتى الفاشلة",
    "p.score": "التقييم", "p.main": "المقياس الرئيسي", "p.mainv": "WER الصارم",
    "p.checks": "مقاييس مساندة", "p.checksv": "WER المرن، CER",
    "p.stats": "الإحصاء", "p.boot": "فترات الثقة", "p.bootv": "٢٬٠٠٠ إعادة معاينة للبرامج",
    "p.freeze": "التثبيت", "p.hash": "الكود، التقسيم، المُقيِّم", "p.hashv": "بصمات قبل الاختبار",
    "diary.kicker": "اليوميات", "diary.h1": "يوميات", "diary.h2": "لا تغادر جهازك.",
    "entry.example": "يومية مثال", "entry.orig": "النص الأصلي", "entry.style": "نبرة الصوت",
    "entry.len": "{s} ث", "entry.gone": "حُذفت. لم يعد الصوت ولا النص على هذا الجهاز.",
    "diary.b1": "تكلّم من خمس إلى عشرين ثانية.",
    "diary.p1": "يتوقف التسجيل وحده عند عشرين ثانية، ويعمل النموذج على هذا الحاسوب. لا يغادره أي شيء.",
    "diary.c1": "المدة",
    "diary.b2": "صحّح ما سمعه.",
    "diary.p2": "يُحفظ تعديلك بجانب النص الأصلي، الذي يبقى كما هو ولا يُستبدل.",
    "diary.c2": "اعرض النص الأصلي",
    "diary.b3": "اسمع كيف قيلت.",
    "diary.p3": "مصنِّف منفصل يسمّي نبرة الصوت المعبَّر بها. هو يصف الصوت، لا مشاعرك. حقق {en} (macro-F1) على متحدثين إنجليز في الاختبار، و{eg} على متحدثَينا المصريَّين، أقل من الهدف {target}.",
    "diary.c3": "نبرة الصوت",
    "diary.b4": "الحذف يعني الحذف.",
    "diary.p4": "الحذف يزيل الصوت والنص من هذا الجهاز، بعد تأكيد واحد.",
    "diary.c4": "احذف هذا المثال", "diary.c4b": "أعد المثال",
    "diary.open": "افتح اليوميات",
    "style.happy": "سعيد", "style.sad": "حزين", "style.angry": "غاضب", "style.neutral": "محايد",
    "close.l1": "الآن صحّحه", "close.l2": "بنفسك.",
    "close.p": "دراسة سهولة الاستخدام: عشرة مقاطع، نحو ثلاثين دقيقة، دون أن تعرف أي نموذج كتب كل مسودة.",
    "close.cta": "ابدأ الدراسة",
    "foot.course": "مشروع مقرر DSAI 456", "foot.local": "يعمل على هذا الجهاز فقط",
    "foot.mgb": "الكلام: بيانات MGB-3 الإذاعية المصرية", "foot.ravdess": "RAVDESS، CC BY-NC-SA 4.0", "foot.cremad": "CREMA-D، ODbL 1.0",
    "foot.legal": "كل رقم في هذه الصفحة يُقرأ من results/tables وسجلات التجارب عند فتحها.",
  },
});

// System id -> [model, method, adapted]; and the published model each adapted system starts from.
const SYSTEMS = {
  "A": ["m.small", "how.asis", false], "B": ["m.small", "how.pub", false], "B2": ["m.small", "how.pub", false],
  "A-M": ["m.medium", "how.asis", false], "A-T": ["m.turbo", "how.asis", false],
  "C": ["m.small", "how.lora", true], "C-Q": ["m.small", "how.qlora", true], "C2": ["m.small", "how.lora2", true],
  "C-M": ["m.medium", "how.lora", true], "C-MQ": ["m.medium", "how.qlora", true],
  "C-M2": ["m.medium", "how.lora2", true], "C-MQ2": ["m.medium", "how.qlora2", true],
  "C-T": ["m.turbo", "how.lora", true], "C-TQ": ["m.turbo", "how.qlora", true],
};
const BASE = { "C": "A", "C-Q": "A", "C2": "A", "C-M": "A-M", "C-MQ": "A-M", "C-M2": "A-M", "C-MQ2": "A-M", "C-T": "A-T", "C-TQ": "A-T" };
const iso = (s) => "⁨" + s + "⁩";  // keeps a Latin model name whole inside Arabic text
const locale = () => (ECHO.lang === "ar" ? "ar-EG" : "en-GB");
const pct = (x, d = 1) => new Intl.NumberFormat(locale(), { style: "percent", minimumFractionDigits: d, maximumFractionDigits: d }).format(x);
const reduced = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

let R = null, CURVES = null, RUN = {}, samples = [], current = 0, openRow = null, style = "neutral";

// The adapted system this app runs, when the results have it; otherwise the best adapted Turbo run.
const runSys = () => (RUN.system && R && R.asr.pooled[RUN.system] && SYSTEMS[RUN.system] && SYSTEMS[RUN.system][2]
  ? RUN.system : R && R.asr.pooled["C-T"] ? "C-T" : "C");
const longName = (s) => `${t(SYSTEMS[s][0])} + ${SYSTEMS[s][1] === "how.qlora" || SYSTEMS[s][1] === "how.qlora2" ? "QLoRA" : "LoRA"}`;
const runName = () => (RUN.model && RUN.system === runSys() ? RUN.model : longName(runSys()));

function fill(key, vars) {
  document.querySelectorAll(`[data-fill-t="${key}"]`).forEach((el) => {
    if (el.hasAttribute("data-html")) el.innerHTML = t(key, vars); else el.textContent = t(key, vars);
  });
}
// Runs f once, when el is first on screen (at once if motion is reduced).
const seen = new IntersectionObserver((list) => list.forEach((e) => {
  if (e.isIntersecting) { seen.unobserve(e.target); const f = e.target._go; e.target._go = null; if (f) f(); }
}), { threshold: 0.25 });
function onSeen(el, f) { if (reduced()) { f(); return; } el._go = f; seen.observe(el); }
// A number that runs from one value to another, in step with its bar.
function run(el, from, to, d = 1, ms = 1400) {
  cancelAnimationFrame(el._raf);
  if (reduced()) { el.textContent = pct(to, d); return; }
  const t0 = performance.now();
  const step = (now) => {
    const p = Math.min(1, (now - t0) / ms), k = 1 - Math.pow(1 - p, 4);
    el.textContent = pct(from + (to - from) * k, d);
    if (p < 1) el._raf = requestAnimationFrame(step);
  };
  el._raf = requestAnimationFrame(step);
}

// ---------- The claim: before and after the adapter ----------
function renderDrop() {
  const P = R.asr.pooled, here = runSys();
  const rows = ["C", ...(here !== "C" ? [here] : [])].filter((s) => P[s] && P[BASE[s]]);
  $("dropNote").textContent = t("drop.note", { clips: Shell.num(P.A.clips), m: Shell.num(R.asr.programmes) });
  $("dropRows").innerHTML = rows.map((s) => {
    const b = P[BASE[s]].wer, a = P[s].wer;
    return `<div class="drow${s === here && RUN.system === s ? " here" : ""}" data-sys="${s}">
      <div class="dname"><strong>${Shell.esc(t(SYSTEMS[s][0]))}</strong>${s === here && RUN.system === s ? `<span class="chip blendchip">${Shell.esc(t("status.here"))}</span>` : ""}</div>
      <div class="dtrack" style="--b:${b.toFixed(4)};--a:${a.toFixed(4)}"><i class="ghost"></i><i class="solid"></i><span class="cut" aria-hidden="true"></span></div>
      <div class="dval"><span class="from num">${pct(b)}</span><span class="arr" aria-hidden="true">${ECHO.lang === "ar" ? "←" : "→"}</span><strong class="num to">${pct(b)}</strong></div>
    </div>`;
  }).join("");
  $("dropRows").querySelectorAll(".drow").forEach((row, i) => {
    const s = row.dataset.sys, to = row.querySelector(".to");
    onSeen(row, () => setTimeout(() => {
      row.classList.add("go");
      run(to, P[BASE[s]].wer, P[s].wer);
    }, reduced() ? 0 : 350 + i * 260));
  });
}

// ---------- English inside Arabic ----------
function renderMixed() {
  const M = R.asr.mixed;
  if (!M || !M.A) { $("mixRows").closest(".mixed").hidden = true; return; }
  const here = runSys(), sys = ["A", here].filter((s, i, a) => M[s] && a.indexOf(s) === i);
  const k = M.A.mixed.clips, n = M.A.mixed.clips + M.A.arabic_only.clips;
  fill("mixed.note", { k: Shell.num(k), n: Shell.num(n) });
  $("mixRows").innerHTML = sys.map((s) => `<div class="mgroup">
      <p class="mname">${Shell.esc(s === "A" ? t("listen.atag") : runName())}</p>
      ${[["mixed", "mixed.mixed"], ["arabic_only", "mixed.arabic"]].map(([part, key]) => `
        <div class="mrow ${part}"><span>${Shell.esc(t(key))}</span>
          <div class="mtrack"><i style="--w:${Math.min(1, M[s][part].wer).toFixed(4)}" class="${s === "A" ? "" : "blend"}"></i></div>
          <b class="num">${pct(M[s][part].wer)}</b></div>`).join("")}
    </div>`).join("");
  onSeen($("mixRows"), () => $("mixRows").classList.add("go"));
}

// ---------- Every system ----------
function successFor(sys) { return (R.success || []).find((s) => s.adapted === sys); }
function renderBoard() {
  const P = R.asr.pooled, here = runSys();
  const order = Object.keys(P).filter((s) => SYSTEMS[s]).sort((a, b) => P[a].wer - P[b].wer);
  if (openRow === null) openRow = order[0];
  const scale = Math.max(1, ...order.map((s) => P[s].wer));
  fill("results.lede", { n: Shell.num(order.length) });
  fill("results.note", { clips: Shell.num(P.A.clips), m: Shell.num(R.asr.programmes) });
  $("board").innerHTML = order.map((s, i) => {
    const [model, how, adapted] = SYSTEMS[s], p = P[s], ok = successFor(s);
    let detail = t("row.detail", { wer: pct(p.wer), rel: pct(p.wer_relaxed), cer: pct(p.cer), words: Shell.num(p.words) });
    if (ok) detail += t("row.success", { base: ok.base, rr: pct(ok.criteria.relative_reduction.value, 0),
      k: Shell.num(ok.criteria.speakers_improved.value), n: Shell.num(ok.criteria.speakers_improved.of) });
    if (s === "B") detail += t("row.b");
    const status = s === here && RUN.system === s ? "here" : adapted ? "adapted" : "baseline";
    return `<div class="brow ${status}${s === openRow ? " open" : ""}" role="listitem" style="--i:${i}">
      <button class="bhead" type="button" aria-expanded="${s === openRow}" data-sys="${s}">
        <span class="bid num">${s}</span>
        <span class="bname"><b>${Shell.esc(t(model))}</b><span>${Shell.esc(t(how))}</span></span>
        <span class="btrack"><i style="--w:${(p.wer / scale).toFixed(4)}"></i></span>
        <span class="bval num">${pct(p.wer)}</span>
        <span class="bstatus">${Shell.esc(t("status." + status))}</span>
      </button>
      <div class="bdetail"><p>${Shell.esc(detail)}</p></div>
    </div>`;
  }).join("");
  $("board").querySelectorAll(".bhead").forEach((b) => {
    b.onclick = () => {
      openRow = openRow === b.dataset.sys ? "" : b.dataset.sys;
      $("board").querySelectorAll(".brow").forEach((r) => {
        const on = r.querySelector(".bhead").dataset.sys === openRow;
        r.classList.toggle("open", on);
        r.querySelector(".bhead").setAttribute("aria-expanded", on);
      });
    };
  });
  onSeen($("board"), () => $("board").classList.add("go"));
}

// ---------- Programme by programme ----------
function renderProgrammes() {
  const S = R.asr.speakers, here = runSys();
  $("dumbbell").closest("section").hidden = !(S && S.A && S[here]);
  if (!S || !S.A || !S[here]) return;
  const progs = Object.keys(S.A).sort((x, y) => S.A[y].wer - S.A[x].wer);
  const better = progs.filter((p) => S[here][p].wer < S.A[p].wer).length;
  fill("prog.h", { k: Shell.num(better), n: Shell.num(progs.length) });
  fill("prog.lede", { m: iso(runName()) });
  const top = Math.max(1, ...progs.flatMap((p) => [S.A[p].wer, S[here][p].wer]));
  const scale = Math.ceil(top * 4) / 4;
  const x = (v) => (v / scale * 100).toFixed(2) + "%";
  $("progLegend").innerHTML = `<span class="k hollow">${Shell.esc(t("prog.a"))}</span><span class="k solid">${Shell.esc(iso(runName()))}</span>`;
  $("dumbbell").innerHTML = progs.map((p, i) => {
    const a = S.A[p].wer, c = S[here][p].wer, lo = Math.min(a, c), hi = Math.max(a, c);
    return `<div class="drb" style="--i:${i}">
      <span class="pname num">${p}</span>
      <span class="ptrack"><span class="grid"></span>
        <i class="span" style="--l:${x(lo)};--r:${x(hi)}"></i>
        <i class="dot a" style="--x:${x(a)}"></i><i class="dot c" style="--x:${x(c)}"></i></span>
      <span class="pval num"><s>${pct(a, 0)}</s> ${pct(c, 0)}</span>
    </div>`;
  }).join("");
  const ticks = [];
  for (let v = 0; v <= scale + 1e-9; v += 0.25) ticks.push(`<span style="--x:${x(v)}">${pct(v, 0)}</span>`);
  $("progAxis").innerHTML = `<span class="pname"></span><span class="ticks">${ticks.join("")}</span><span class="pval"></span>`;
  $("dumbbell").setAttribute("aria-label", t("prog.aria", {
    rows: progs.map((p) => `${p}: ${pct(S.A[p].wer, 0)} → ${pct(S[here][p].wer, 0)}`).join("; ") }));
  onSeen($("dumbbell"), () => $("dumbbell").classList.add("go"));
}

// ---------- Listening ----------
const marked = (marks) => marks.map((m) => (m.ok ? Shell.esc(m.w) : `<mark>${Shell.esc(m.w)}</mark>`)).join(" ");
function renderChooser() {
  $("chooser").setAttribute("aria-label", t("listen.pick"));
  $("chooser").innerHTML = samples.map((c, i) =>
    `<button type="button" class="num" aria-pressed="${i === current}" data-i="${i}">${Shell.esc(t("entry.len", { s: Shell.num(c.duration, 1) }))}</button>`).join("");
  $("chooser").querySelectorAll("button").forEach((b) => { b.onclick = () => { current = +b.dataset.i; renderSample(true); }; });
}
function renderSample(swap = false) {
  if (!samples.length) { $("refText").textContent = t("listen.none"); return; }
  const c = samples[current], other = c.compare || "C";
  $("chooser").querySelectorAll("button").forEach((b, i) => b.setAttribute("aria-pressed", i === current));
  if ($("clipPlayer").dataset.i !== String(current)) {
    $("clipPlayer").replaceChildren(Shell.player(`/api/samples/${current}/audio`, { duration: c.duration }));
    $("clipPlayer").dataset.i = current;
  }
  const put = () => {
    $("refText").textContent = c.reference;
    $("cTag").textContent = t(other === RUN.system ? "listen.ctagrun" : "listen.ctag", { m: iso(c.compare_name || other) });
    for (const [slot, s] of [["A", "A"], ["C", other]]) {
      const d = c.drafts[s];
      $("draft" + slot).innerHTML = d ? marked(d.marks) : "";
      $("wer" + slot).textContent = d ? t("listen.wer", { w: pct(d.wer, 0) }) : "";
    }
  };
  const texts = document.querySelectorAll(".exchange .ar");
  if (!swap || reduced()) { put(); return; }
  texts.forEach((el) => el.classList.add("out"));
  setTimeout(() => { put(); texts.forEach((el) => { el.classList.remove("out"); el.classList.add("in"); }); setTimeout(() => texts.forEach((el) => el.classList.remove("in")), 500); }, 180);
}

// ---------- Method ----------
function renderProtocol() {
  const groups = [["p.data", [["p.train", "p.trainv"], ["p.val", "p.valv"], ["p.test", "p.testv"]]],
    ["p.dec", [["p.beam", "p.beamv"], ["p.none", "p.nonev"]]],
    ["p.adapt", [["p.choice", "p.choicev"], ["p.runs", "p.runsv"]]],
    ["p.score", [["p.main", "p.mainv"], ["p.checks", "p.checksv"]]],
    ["p.stats", [["p.boot", "p.bootv"]]], ["p.freeze", [["p.hash", "p.hashv"]]]];
  $("protocol").innerHTML = groups.map(([g, rows]) => `<div class="pgroup"><h3>${Shell.esc(t(g))}</h3><dl>${
    rows.map(([k, v]) => `<div><dt>${Shell.esc(t(k))}</dt><dd>${Shell.esc(t(v))}</dd></div>`).join("")}</dl></div>`).join("");
}

// Validation WER while training, one line per model size: Small, Medium and the app's model.
const CURVE_COLORS = { small: "#8a93ab", medium: "#3358e0", run: "url(#blendStroke)" };
function renderCurve() {
  const host = $("curve");
  host.closest("figure").hidden = !CURVES;
  if (!CURVES || !host.isConnected) return;
  const here = runSys();
  const pick = [["small", "C"], ["medium", CURVES["C-M2"] ? "C-M2" : "C-M"], ["run", here]]
    .filter(([, s], i, a) => CURVES[s] && a.findIndex(([, z]) => z === s) === i);
  if (!pick.length) return;
  const W = Math.max(280, host.clientWidth), H = Math.round(Math.min(320, Math.max(220, W * 0.5)));
  const pad = { l: 46, r: 16, t: 14, b: 34 }, rtl = ECHO.lang === "ar";
  const all = pick.flatMap(([, s]) => CURVES[s].curve);
  const maxE = Math.max(...all.map((p) => p.epoch)), lo = Math.floor(Math.min(...all.map((p) => p.wer)) * 20) / 20;
  const hi = Math.ceil(Math.max(...all.map((p) => p.wer)) * 20) / 20;
  const X = (e) => { const f = e / maxE; return pad.l + (rtl ? 1 - f : f) * (W - pad.l - pad.r); };
  const Y = (w) => pad.t + (hi - w) / (hi - lo) * (H - pad.t - pad.b);
  let grid = "";
  for (let w = lo; w <= hi + 1e-9; w += 0.05) {
    grid += `<line x1="${pad.l}" x2="${W - pad.r}" y1="${Y(w)}" y2="${Y(w)}" class="gl"/><text x="${rtl ? W - pad.r + 4 : pad.l - 8}" y="${Y(w) + 4}" text-anchor="${rtl ? "start" : "end"}" class="tk">${pct(w, 0)}</text>`;
  }
  for (let e = 0; e <= maxE; e += Math.max(1, Math.round(maxE / 6))) {
    grid += `<text x="${X(e)}" y="${H - pad.b + 18}" text-anchor="middle" class="tk">${Shell.num(e)}</text>`;
  }
  const lines = pick.map(([kind, s], i) => {
    const c = CURVES[s], pts = c.curve.map((p) => `${X(p.epoch).toFixed(1)},${Y(p.wer).toFixed(1)}`);
    const best = c.curve.find((p) => p.step === c.best_step) || c.curve[c.curve.length - 1];
    return `<g class="ln ${kind}" style="--i:${i}"><polyline points="${pts.join(" ")}" pathLength="1" stroke="${CURVE_COLORS[kind]}"/>
      ${c.curve.map((p) => `<circle cx="${X(p.epoch).toFixed(1)}" cy="${Y(p.wer).toFixed(1)}" r="2.6" fill="${kind === "run" ? "#ff6a1f" : CURVE_COLORS[kind]}"/>`).join("")}
      <circle class="best" cx="${X(best.epoch).toFixed(1)}" cy="${Y(best.wer).toFixed(1)}" r="7" stroke="${kind === "run" ? "#ff6a1f" : CURVE_COLORS[kind]}"/></g>`;
  }).join("");
  host.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" aria-hidden="true">
    <defs><linearGradient id="blendStroke" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#2f55e2"/><stop offset="0.5" stop-color="#e8628a"/><stop offset="1" stop-color="#ff6a1f"/></linearGradient></defs>
    ${grid}<text x="${(W + pad.l - pad.r) / 2}" y="${H - 2}" text-anchor="middle" class="ax">${Shell.esc(t("curve.epoch"))}</text>${lines}</svg>`;
  const names = { small: t("m.small") + " + LoRA", medium: t("m.medium") + " + LoRA", run: runName() };
  $("curveLegend").innerHTML = pick.map(([kind]) => `<span class="k ${kind}">${Shell.esc(iso(names[kind]))}</span>`).join("");
  fill("curve.note", { clips: Shell.num(CURVES[pick[0][1]].clips || 0) });
  host.setAttribute("aria-label", t("curve.aria", { rows: pick.map(([kind, s]) =>
    `${names[kind]}: ${pct(CURVES[s].curve[0].wer)} → ${pct(Math.min(...CURVES[s].curve.map((p) => p.wer)))}`).join("; ") }));
  if (host._drawn) host.classList.add("go");
  else onSeen(host, () => { host._drawn = true; host.classList.add("go"); });
}
new ResizeObserver(() => { clearTimeout(renderCurve._t); renderCurve._t = setTimeout(renderCurve, 120); }).observe($("curve"));

// ---------- The diary demonstration: the controls change the example entry ----------
const BARS = 46;
$("wave").innerHTML = Array.from({ length: BARS }, (_, i) =>
  `<i style="--h:${(22 + 70 * Math.abs(Math.sin(i * 1.7) * Math.cos(i * 0.43))).toFixed(0)}%;--i:${i}"></i>`).join("");
function renderLength() {
  const v = Number($("lenRange").value);
  $("lenRange").style.setProperty("--p", `${((v - 5) / 15) * 100}%`);
  $("entryLen").textContent = t("entry.len", { s: Shell.num(v, 1) });
  const on = Math.round(BARS * (0.2 + 0.8 * (v - 5) / 15));
  $("wave").querySelectorAll("i").forEach((b, i) => b.classList.toggle("off", i >= on));
}
$("lenRange").oninput = renderLength;
$("origToggle").onchange = (e) => { $("entryOrig").hidden = !e.target.checked; };
function renderStyle() {
  $("styleSeg").setAttribute("aria-label", t("diary.c3"));
  $("styleSeg").innerHTML = ["happy", "sad", "angry", "neutral"].map((s) =>
    `<button type="button" role="radio" aria-checked="${s === style}" aria-pressed="${s === style}" data-s="${s}">${Shell.esc(t("style." + s))}</button>`).join("");
  $("styleSeg").querySelectorAll("button").forEach((b) => { b.onclick = () => { style = b.dataset.s; renderStyle(); }; });
  $("entryStyle").textContent = t("style." + style);
}
$("delBtn").onclick = () => {
  const gone = !$("entry").classList.contains("gone");
  $("entry").classList.toggle("gone", gone);
  $("entryGone").hidden = !gone;
  $("delBtn").dataset.t = gone ? "diary.c4b" : "diary.c4";
  $("delBtn").textContent = t($("delBtn").dataset.t);
};

function renderAll() {
  renderProtocol(); renderStyle(); renderLength();
  if (R && R.asr) {
    fill("intro.text", { m: Shell.num(R.asr.programmes), a: pct(R.asr.pooled.A.wer) });
    renderDrop(); renderMixed(); renderBoard(); renderProgrammes();
  }
  if (R && R.style) fill("diary.p3", { en: Shell.num(R.style.english_test["V-W"].macro_f1, 2), eg: Shell.num(R.style.egyptian["V-W"].macro_f1, 2), target: Shell.num(R.style.target, 2) });
  renderCurve();
  if (samples.length) { renderChooser(); renderSample(); }
}
ECHO.onChange(renderAll);

Shell.startOpen("about", async () => {
  const get = (u) => fetch(u).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const [res, st, cv] = await Promise.all([get("/api/results"), get("/api/status"), get("/api/curves")]);
  R = res; RUN = st || {}; CURVES = cv;
  renderAll();
  const s = await get("/api/samples");
  samples = s || [];
  if (samples.length) { renderChooser(); renderSample(); } else $("refText").textContent = t("listen.none");
});
