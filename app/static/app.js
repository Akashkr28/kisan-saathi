// Kisan Saathi – voice-first client.
// Speech-to-text: browser Web Speech API (SpeechRecognition). Text-to-speech: speechSynthesis.

const $ = (id) => document.getElementById(id);
const chat = $("chat"), micBtn = $("micBtn"), statusText = $("statusText"), liveText = $("liveText");

const UI = {
  idle: "माइक दबाकर बोलिए · Tap to speak",
  listening: "सुन रहा हूं… बोलिए · Listening…",
  thinking: "सोच रहा हूं… · Thinking…",
  speaking: "बोल रहा हूं… (रोकने के लिए दबाएं) · Tap to stop",
  noSpeech: "आवाज़ नहीं आई, फिर से दबाकर बोलिए · Didn't hear you, try again",
  micDenied: "माइक की अनुमति दीजिए · Please allow microphone access",
};

const store = {
  get(k, d) { try { return localStorage.getItem(k) ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch { /* storage unavailable */ } },
};

const state = {
  history: [],          // [{role: "farmer"|"saathi", text, intent?, asking_follow_up?}]
  language: store.get("ks_lang", "hi-IN"),
  mandi: store.get("ks_mandi", "lasalgaon"),
  phase: "idle",        // idle | listening | thinking | speaking
  recognition: null,
};

// ---------- Speech recognition ----------
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;

function startListening() {
  if (!SR) {
    showBanner("इस ब्राउज़र में आवाज़ पहचान नहीं है – Chrome में खोलें, या ⌨️ से लिखें. Voice input needs Chrome.");
    $("typeForm").hidden = false;
    return;
  }
  stopSpeaking();
  const rec = new SR();
  rec.lang = state.language;
  rec.interimResults = true;
  rec.continuous = false;
  rec.maxAlternatives = 1;
  let finalText = "";

  rec.onresult = (e) => {
    let interim = "";
    for (let i = e.resultIndex; i < e.results.length; i++) {
      const r = e.results[i];
      if (r.isFinal) finalText += r[0].transcript;
      else interim += r[0].transcript;
    }
    liveText.hidden = false;
    liveText.textContent = (finalText + " " + interim).trim();
  };
  let errorMsg = UI.noSpeech;
  rec.onerror = (e) => {
    if (e.error === "not-allowed" || e.error === "service-not-allowed") errorMsg = UI.micDenied;
  };
  rec.onend = () => {
    state.recognition = null;
    liveText.hidden = true;
    const text = finalText.trim() || liveText.textContent.trim();
    liveText.textContent = "";
    if (text) send(text);
    else if (state.phase === "listening") setPhase("idle", errorMsg);
  };

  state.recognition = rec;
  setPhase("listening");
  rec.start();
}

function stopListening() {
  if (state.recognition) state.recognition.stop();
}

// Discard whatever is being heard (used when the farmer taps or types instead).
function cancelListening() {
  const rec = state.recognition;
  if (!rec) return;
  rec.onresult = null;
  rec.onend = null;
  rec.abort();
  state.recognition = null;
  liveText.hidden = true;
  liveText.textContent = "";
  setPhase("idle");
}

// ---------- Speech synthesis ----------
let voices = [];
function loadVoices() { voices = window.speechSynthesis ? speechSynthesis.getVoices() : []; }
if (window.speechSynthesis) {
  loadVoices();
  speechSynthesis.onvoiceschanged = loadVoices;
}

function pickVoice(lang) {
  const base = lang.split("-")[0];
  return voices.find((v) => v.lang === lang && /google/i.test(v.name))
    || voices.find((v) => v.lang === lang)
    || voices.find((v) => v.lang.replace("_", "-").startsWith(base));
}

// Chrome cuts off long utterances, so speak sentence by sentence.
function speak(text, { rate = 0.95, onDone } = {}) {
  if (!window.speechSynthesis || !text) { onDone?.(); return; }
  stopSpeaking();
  const chunks = text.match(/[^।.!?\n]+[।.!?]*/g) || [text];
  const voice = pickVoice(state.language);
  setPhase("speaking");
  chunks.forEach((chunk, i) => {
    const u = new SpeechSynthesisUtterance(chunk.trim());
    u.lang = state.language;
    if (voice) u.voice = voice;
    u.rate = rate;
    if (i === chunks.length - 1) {
      u.onend = () => { if (state.phase === "speaking") { setPhase("idle"); onDone?.(); } };
      u.onerror = () => { if (state.phase === "speaking") setPhase("idle"); };
    }
    speechSynthesis.speak(u);
  });
}

function stopSpeaking() {
  if (window.speechSynthesis) speechSynthesis.cancel();
  if (state.phase === "speaking") setPhase("idle");
}

// ---------- Conversation ----------
async function send(text) {
  if (state.phase === "thinking") return;
  if (state.recognition) cancelListening();
  stopSpeaking();
  $("welcome")?.remove();
  addFarmer(text);
  state.history.push({ role: "farmer", text });
  setPhase("thinking");
  const typing = addThinking();

  try {
    const res = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ history: state.history, language: state.language, home_mandi: state.mandi }),
    });
    const data = await res.json().catch(() => ({}));
    typing.remove();
    if (!res.ok) throw new Error(data.detail || `Server error ${res.status}`);
    if (data.notice) showBanner(data.notice);

    state.history.push({
      role: "saathi", text: data.reply, intent: data.intent, asking_follow_up: data.asking_follow_up,
    });
    addSaathi(data);
    // Hands-free: if Saathi asked a follow-up question, listen again after speaking.
    speak(data.reply, { onDone: data.asking_follow_up ? () => setTimeout(startListening, 300) : null });
  } catch (err) {
    typing.remove();
    state.history.pop();
    addError("माफ़ कीजिए, जवाब नहीं मिल पाया। फिर से कोशिश करें। · " + err.message);
    setPhase("idle");
  }
}

function addFarmer(text) {
  const el = document.createElement("article");
  el.className = "msg farmer";
  el.innerHTML = `<div class="bubble"></div>`;
  el.querySelector(".bubble").textContent = text;
  append(el);
}

function addSaathi(data) {
  const el = $("saathiTpl").content.firstElementChild.cloneNode(true);
  el.querySelector(".reply").textContent = data.reply;
  const ul = el.querySelector(".points");
  if (data.key_points?.length) {
    ul.hidden = false;
    data.key_points.forEach((p) => { const li = document.createElement("li"); li.textContent = p; ul.append(li); });
  }
  el.querySelector(".replay").onclick = () => speak(data.reply);
  el.querySelector(".slow").onclick = () => speak(data.reply, { rate: 0.7 });
  if (data.see_expert) el.querySelector(".call").hidden = false;
  append(el);
}

function addThinking() {
  const el = document.createElement("article");
  el.className = "msg saathi thinking";
  el.innerHTML = `<div class="bubble"><span class="dot"></span><span class="dot"></span><span class="dot"></span></div>`;
  return append(el);
}

function addError(text) {
  const el = document.createElement("article");
  el.className = "msg saathi error";
  el.innerHTML = `<div class="bubble"></div>`;
  el.querySelector(".bubble").textContent = text;
  append(el);
}

function append(el) {
  chat.append(el);
  el.scrollIntoView({ behavior: "smooth", block: "end" });
  return el;
}

// ---------- UI state ----------
function setPhase(phase, message) {
  state.phase = phase;
  micBtn.classList.toggle("listening", phase === "listening");
  micBtn.classList.toggle("busy", phase === "thinking");
  micBtn.classList.toggle("speaking", phase === "speaking");
  setStatus(message || UI[phase]);
}
function setStatus(t) { statusText.textContent = t; }
function showBanner(t) { const b = $("banner"); b.textContent = t; b.hidden = false; }

micBtn.onclick = () => {
  if (state.phase === "listening") stopListening();
  else if (state.phase === "speaking") stopSpeaking();
  else if (state.phase === "idle") startListening();
};

document.querySelectorAll(".example").forEach((b) => { b.onclick = () => send(b.dataset.q); });

$("typeBtn").onclick = () => { const f = $("typeForm"); f.hidden = !f.hidden; if (!f.hidden) $("typeInput").focus(); };
$("typeForm").onsubmit = (e) => {
  e.preventDefault();
  const v = $("typeInput").value.trim();
  if (v && state.phase !== "thinking") { $("typeInput").value = ""; send(v); }
};
$("typeInput").onfocus = () => { if (state.recognition) cancelListening(); };

$("newBtn").onclick = () => {
  cancelListening(); stopSpeaking();
  state.history = [];
  chat.querySelectorAll(".msg").forEach((m) => m.remove());
  setPhase("idle");
};

// Settings
$("settingsBtn").onclick = () => $("settings").showModal();
$("langSelect").value = state.language;
$("langSelect").onchange = (e) => { state.language = e.target.value; store.set("ks_lang", state.language); };
$("mandiSelect").onchange = (e) => { state.mandi = e.target.value; store.set("ks_mandi", state.mandi); };

// Server status (AI vs demo mode) + mandi list
fetch("/api/status").then((r) => r.json()).then((s) => {
  const badge = $("modeBadge");
  badge.hidden = false;
  badge.textContent = s.mode === "ai" ? "AI" : "DEMO";
  badge.classList.toggle("demo", s.mode !== "ai");
  if (s.message) showBanner("डेमो मोड: " + s.message);
  const sel = $("mandiSelect");
  Object.entries(s.mandis).forEach(([id, m]) => sel.add(new Option(`${m.name_hi} · ${m.name_en}`, id)));
  sel.value = state.mandi;
}).catch(() => showBanner("Server not reachable."));

if (!SR) $("typeForm").hidden = false;
