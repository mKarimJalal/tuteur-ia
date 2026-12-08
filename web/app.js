// Client tablette du tuteur : NIP, texte en continu, push-to-talk, lecture audio.
// Aucun magasin d'applications : s'ouvre dans le navigateur (Safari, Chrome).
"use strict";

const $ = (id) => document.getElementById(id);
let token = sessionStorage.getItem("tuteur_token");
let history = []; // derniers échanges envoyés au serveur pour le contexte
let recorder = null;
let chunks = [];

// ---------- Écrans ----------
function showChat() { $("pin-screen").classList.add("hidden"); $("chat-screen").classList.remove("hidden"); }
function showPin(message = "") {
  token = null; sessionStorage.removeItem("tuteur_token");
  $("chat-screen").classList.add("hidden"); $("pin-screen").classList.remove("hidden");
  $("pin-error").textContent = message; $("pin").value = ""; $("pin").focus();
}
function setStatus(text) { $("status").textContent = text; }

function addMessage(role, text) {
  const div = document.createElement("div");
  div.className = "msg " + role;
  div.textContent = text; // textContent : jamais d'injection HTML
  $("messages").appendChild(div);
  $("messages").scrollTop = $("messages").scrollHeight;
  return div;
}
function remember(role, content) {
  history.push({ role, content: content.slice(0, 2000) });
  history = history.slice(-8);
}

// ---------- Appels à l'API ----------
async function api(path, options = {}) {
  const headers = Object.assign({}, options.headers || {});
  if (token) headers["Authorization"] = "Bearer " + token;
  const res = await fetch(path, Object.assign({}, options, { headers }));
  if (res.status === 401 && path !== "/api/auth") { showPin("Ta session est terminée. Entre ton NIP."); throw new Error("401"); }
  return res;
}

$("pin-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("pin-error").textContent = "";
  try {
    const res = await api("/api/auth", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pin: $("pin").value }),
    });
    const data = await res.json();
    if (!res.ok) { $("pin-error").textContent = data.detail || "NIP incorrect"; return; }
    token = data.token; sessionStorage.setItem("tuteur_token", token);
    showChat();
    if (!$("messages").children.length) addMessage("assistant", "Allô! Sur quoi est-ce qu'on travaille aujourd'hui?");
  } catch (err) { $("pin-error").textContent = "Le serveur ne répond pas."; }
});

$("logout").addEventListener("click", async () => {
  try { await api("/api/logout", { method: "POST" }); } catch (e) { /* déjà déconnecté */ }
  history = []; $("messages").innerHTML = ""; showPin();
});

// ---------- Texte : réponse en continu (Server-Sent Events via fetch) ----------
async function sendText(text) {
  addMessage("user", text);
  const bubble = addMessage("assistant", "…");
  setStatus("Hibou réfléchit…");
  let reply = "";
  try {
    const res = await api("/api/chat", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, history }),
    });
    if (!res.ok) { bubble.textContent = "Oups, je n'ai pas pu répondre."; return; }
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const events = buffer.split("\n\n");
      buffer = events.pop();
      for (const ev of events) {
        const isError = ev.startsWith("event: error");
        const line = ev.split("\n").find((l) => l.startsWith("data: "));
        if (!line) continue;
        const data = JSON.parse(line.slice(6));
        if (isError) { bubble.textContent = data.detail; return; }
        if (data.delta) { reply += data.delta; bubble.textContent = reply; }
      }
      $("messages").scrollTop = $("messages").scrollHeight;
    }
    remember("user", text); remember("assistant", reply);
    if ($("read-aloud").checked && reply.trim()) await readAloud(reply);
  } catch (err) {
    if (err.message !== "401") bubble.textContent = "Le serveur ne répond pas.";
  } finally { setStatus(""); }
}

$("chat-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const text = $("message").value.trim();
  if (!text) return;
  $("message").value = "";
  sendText(text);
});

// ---------- Audio : lecture ----------
async function playBlob(blob) {
  const audio = new Audio(URL.createObjectURL(blob));
  await audio.play().catch(() => setStatus("Touche l'écran pour activer le son."));
}
async function readAloud(text) {
  const res = await api("/api/tts", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  if (res.ok) await playBlob(await res.blob());
}
function b64ToBlob(b64, type) {
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new Blob([bytes], { type });
}

// ---------- Audio : enregistrement push-to-talk ----------
// Le navigateur n'autorise le micro qu'en HTTPS (contexte sécurisé).
async function startRecording() {
  if (!window.isSecureContext || !navigator.mediaDevices) {
    setStatus("Micro indisponible : la page doit être ouverte en https://"); return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true } });
    chunks = [];
    recorder = new MediaRecorder(stream);
    recorder.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
    recorder.onstop = () => { stream.getTracks().forEach((t) => t.stop()); sendVoice(new Blob(chunks, { type: recorder.mimeType })); };
    recorder.start();
    $("talk").classList.add("recording"); $("talk").textContent = "🔴 Je t'écoute… relâche pour envoyer";
  } catch (err) { setStatus("Accès au micro refusé."); }
}
function stopRecording() {
  if (recorder && recorder.state === "recording") recorder.stop();
  $("talk").classList.remove("recording"); $("talk").textContent = "🎤 Maintenir pour parler";
}
$("talk").addEventListener("pointerdown", (e) => { e.preventDefault(); startRecording(); });
$("talk").addEventListener("pointerup", stopRecording);
$("talk").addEventListener("pointerleave", stopRecording);
$("talk").addEventListener("pointercancel", stopRecording);

// Conversion en WAV 16 kHz mono 16 bits, le format attendu par whisper.cpp.
async function toWav16k(blob) {
  const ctx = new (window.AudioContext || window.webkitAudioContext)();
  const decoded = await ctx.decodeAudioData(await blob.arrayBuffer());
  ctx.close();
  const length = Math.ceil(decoded.duration * 16000);
  const offline = new OfflineAudioContext(1, length, 16000);
  const src = offline.createBufferSource();
  src.buffer = decoded; src.connect(offline.destination); src.start();
  const pcm = (await offline.startRendering()).getChannelData(0);
  const buf = new ArrayBuffer(44 + pcm.length * 2);
  const v = new DataView(buf);
  const w = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
  w(0, "RIFF"); v.setUint32(4, 36 + pcm.length * 2, true); w(8, "WAVE"); w(12, "fmt ");
  v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
  v.setUint32(24, 16000, true); v.setUint32(28, 32000, true); v.setUint16(32, 2, true);
  v.setUint16(34, 16, true); w(36, "data"); v.setUint32(40, pcm.length * 2, true);
  for (let i = 0; i < pcm.length; i++) {
    const s = Math.max(-1, Math.min(1, pcm[i]));
    v.setInt16(44 + i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return new Blob([buf], { type: "audio/wav" });
}

async function sendVoice(blob) {
  if (blob.size < 1000) { setStatus("C'était trop court. Garde le bouton enfoncé pendant que tu parles."); return; }
  setStatus("J'écoute ce que tu as dit…");
  $("talk").disabled = true;
  try {
    let wav;
    try { wav = await toWav16k(blob); } catch (e) { wav = blob; } // le serveur convertira avec ffmpeg
    const form = new FormData();
    form.append("audio", wav, "question.wav");
    const res = await api("/api/voice", { method: "POST", body: form });
    const data = await res.json();
    if (!res.ok) { addMessage("assistant", data.detail || "Oups, je n'ai pas compris."); return; }
    if (data.transcript) { addMessage("user", data.transcript); remember("user", data.transcript); }
    addMessage("assistant", data.reply); remember("assistant", data.reply);
    if (data.audio_b64 && $("read-aloud").checked) await playBlob(b64ToBlob(data.audio_b64, "audio/wav"));
  } catch (err) {
    if (err.message !== "401") addMessage("assistant", "Le serveur ne répond pas.");
  } finally { $("talk").disabled = false; setStatus(""); }
}

// ---------- Démarrage ----------
if (token) showChat(); else showPin();
