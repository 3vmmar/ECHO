const $ = (id) => document.getElementById(id);
const MAX_MS = 20000;
let recorder = null, chunks = [], startedAt = 0, tick = null, pending = null;

const STYLE_NOTE = "Expressed vocal style (describes the voice, not how you feel): ";
const SENTIMENT_NOTE = "Text sentiment (unevaluated demonstration): ";

async function api(path, options = {}) {
  const res = await fetch(path, options);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

async function loadStatus() {
  const s = await api("/api/status");
  $("status").textContent = `Recognizer: system ${s.system}` +
    (s.style ? " · vocal style on" : "") + (s.sentiment ? " · text sentiment on" : "");
}

$("rec").onclick = async () => {
  if (recorder && recorder.state === "recording") { recorder.stop(); return; }
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  recorder = new MediaRecorder(stream);
  chunks = [];
  recorder.ondataavailable = (e) => chunks.push(e.data);
  recorder.onstop = async () => {
    clearInterval(tick);
    stream.getTracks().forEach((t) => t.stop());
    $("rec").textContent = "Record";
    await sendRecording(new Blob(chunks, { type: recorder.mimeType }));
  };
  recorder.start();
  startedAt = Date.now();
  $("rec").textContent = "Stop";
  $("draft").hidden = true;
  $("message").textContent = "Recording…";
  tick = setInterval(() => {
    const ms = Date.now() - startedAt;
    $("timer").textContent = (ms / 1000).toFixed(1) + " s";
    if (ms >= MAX_MS && recorder.state === "recording") recorder.stop();
  }, 100);
};

async function sendRecording(blob) {
  $("message").textContent = "Transcribing…";
  const form = new FormData();
  form.append("audio", blob, "entry.webm");
  try {
    const r = await api("/api/transcribe", { method: "POST", body: form });
    pending = r.token;
    $("draftAudio").src = URL.createObjectURL(blob);
    $("draftText").value = r.asr_text;
    $("draftStyle").textContent = r.style ? STYLE_NOTE + r.style : "";
    $("draftSentiment").textContent = r.sentiment ? SENTIMENT_NOTE + r.sentiment.label : "";
    $("message").textContent = r.warning || "";
    $("draft").hidden = false;
  } catch (e) {
    $("message").textContent = "Could not transcribe: " + e.message;
  }
}

$("save").onclick = async () => {
  await api("/api/entries", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token: pending, transcript: $("draftText").value }),
  });
  pending = null;
  $("draft").hidden = true;
  $("message").textContent = "Saved.";
  loadEntries();
};

$("discard").onclick = () => { pending = null; $("draft").hidden = true; $("message").textContent = ""; };

function entryCard(e) {
  const card = document.createElement("article");
  card.className = "card";
  const when = new Date(e.created).toLocaleString();
  card.innerHTML = `
    <p class="muted">${when} · ${e.duration} s · system ${e.system}</p>
    <audio controls src="/api/entries/${e.id}/audio"></audio>
    <textarea dir="auto" rows="3"></textarea>
    ${e.style ? `<p class="muted">${STYLE_NOTE}${e.style}</p>` : ""}
    ${e.sentiment ? `<p class="muted">${SENTIMENT_NOTE}${e.sentiment.label}</p>` : ""}
    <div class="row">
      <button class="update">Save edit</button>
      <button class="delete danger">Delete</button>
    </div>`;
  card.querySelector("textarea").value = e.transcript;
  card.querySelector("audio").onplay = () =>
    api(`/api/entries/${e.id}/event`, { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ event: "replayed" }) });
  card.querySelector(".update").onclick = async () => {
    await api(`/api/entries/${e.id}`, { method: "PUT", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ transcript: card.querySelector("textarea").value }) });
    loadEntries();
  };
  card.querySelector(".delete").onclick = async () => {
    if (!confirm("Delete this entry? The audio and text are removed permanently.")) return;
    await api(`/api/entries/${e.id}`, { method: "DELETE" });
    loadEntries();
  };
  return card;
}

async function loadEntries() {
  const list = await api("/api/entries");
  const box = $("entries");
  box.innerHTML = list.length ? "" : '<p class="muted">No entries yet.</p>';
  list.forEach((e) => box.appendChild(entryCard(e)));
}

loadStatus();
loadEntries();
