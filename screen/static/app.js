"use strict";
// Participant screen: runs one session in the order of the study plan and
// reports playback/calibration events to perception.logger (Musab).

const LOGGER = "http://127.0.0.1:8765";
// Plan, "Kim hangi sırayla izliyor": [story, condition] for the 1st and 2nd video.
const GROUPS = {
  G1: [["A", "static"], ["B", "gesture"]],
  G2: [["A", "gesture"], ["B", "static"]],
  G3: [["B", "static"], ["A", "gesture"]],
  G4: [["B", "gesture"], ["A", "static"]],
};
const EXPERIMENTERS = ["Ebrar", "Musab", "Zümral"];
const CONDITION_TR = { gesture: "hareketli", static: "hareketsiz" };
// Ebrar's videos are named moving/static; the logger and analysis expect gesture/static.
const videoFile = (story, condition) => `${story}_${condition === "gesture" ? "moving" : "static"}.mp4`;

const app = document.getElementById("app");
let C; // content.json
const state = {
  version: 1,
  participant: "", group: "", experimenter: "", file_id: "",
  started_at: null, finished_at: null, aborted: false, last_stage: "",
  user_agent: navigator.userAgent,
  camera: { reachable_at_start: null, calibrated: false, calibration_attempts: 0, skipped: false },
  demographics: {}, sessions: [], preference: null, comment: "",
  events: [],
};
const rows = [];

// ---------- small helpers ----------
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const now = () => new Date().toISOString();

function h(tag, props, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2).toLowerCase(), v);
    else if (k === "class") el.className = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat()) {
    if (kid === null || kid === undefined || kid === false) continue;
    el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  }
  return el;
}
const show = (...nodes) => { app.replaceChildren(...nodes); window.scrollTo(0, 0); };
const paras = (list) => list.map((t) => h("p", {}, t));

function stamp() {
  const d = new Date(), p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}_${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`;
}

// Same order every time for the same participant and story, different across people.
function seeded(text) {
  let x = 2166136261;
  for (const ch of text) x = Math.imul(x ^ ch.charCodeAt(0), 16777619);
  return () => {
    x += 0x6d2b79f5;
    let t = x;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
function shuffle(list, random) {
  const a = list.slice();
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

function addRow(session, block, item, text, response, extra = {}) {
  rows.push({
    participant: state.participant, group: state.group, experimenter: state.experimenter,
    session: session ? session.session : "", story: session ? session.story : "",
    condition: session ? session.condition : "",
    block, item, text, response, time: now(), ...extra,
  });
}

// ---------- logger (Musab) ----------
async function sendEvent(event, info = {}) {
  const body = { event, ...info };
  const entry = { ...body, client_time: now(), ok: false };
  state.events.push(entry);
  try {
    const r = await fetch(`${LOGGER}/event`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    entry.ok = r.ok;
  } catch (e) {
    entry.error = String(e);
  }
  return entry.ok;
}

async function loggerStatus() {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 1500);
  try {
    const r = await fetch(`${LOGGER}/status`, { signal: ctl.signal });
    return await r.json();
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

// ---------- saving ----------
async function save(stage) {
  state.last_stage = stage;
  state.saved_at = now();
  const warn = document.getElementById("savewarn");
  try {
    const r = await fetch("/api/save", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ file_id: state.file_id, state, rows }),
    });
    if (!r.ok) throw new Error(await r.text());
    warn.hidden = true;
  } catch (e) {
    warn.textContent = `KAYIT YAPILAMADI (${stage}): ekran sunucusu açık mı? ${e}`;
    warn.hidden = false;
  }
}

// ---------- building blocks ----------
function page({ title, body = [], next = "Devam", experimenter = false, check, progress }) {
  return new Promise((resolve) => {
    const err = h("p", { class: "error" });
    const btn = h("button", { class: "primary" }, next);
    btn.addEventListener("click", () => {
      const problem = check ? check() : null;
      if (problem) { err.textContent = problem; return; }
      btn.disabled = true;
      resolve();
    });
    show(h("div", { class: "panel" + (experimenter ? " experimenter" : "") },
      experimenter ? h("div", { class: "badge" }, "DENEYCİ") : null,
      progress ? h("div", { class: "progress" }, progress) : null,
      title ? h("h1", {}, title) : null,
      ...body, err, h("div", { class: "actions" }, btn)));
  });
}

function choose({ title, body = [], options, experimenter = false }) {
  return new Promise((resolve) => {
    const buttons = options.map(([value, label], i) =>
      h("button", { class: i === 0 ? "primary" : "", onclick: () => resolve(value) }, label));
    show(h("div", { class: "panel" + (experimenter ? " experimenter" : "") },
      experimenter ? h("div", { class: "badge" }, "DENEYCİ") : null,
      h("h1", {}, title), ...body, h("div", { class: "actions" }, ...buttons)));
  });
}

function radios(name, options) {
  const el = h("div", { class: "choices" },
    options.map((text, i) => h("label", { class: "choice" },
      h("input", { type: "radio", name, value: String(i) }), h("span", {}, text))));
  return { el, get: () => { const c = el.querySelector("input:checked"); return c ? Number(c.value) : null; } };
}

function scale(name, left, right) {
  const points = h("div", { class: "points" },
    [1, 2, 3, 4, 5].map((v) => h("label", { class: "point" },
      h("input", { type: "radio", name, value: String(v) }), String(v))));
  const el = h("div", { class: "scale" }, h("div", { class: "left" }, left), points, h("div", { class: "right" }, right));
  return { el, get: () => { const c = el.querySelector("input:checked"); return c ? Number(c.value) : null; } };
}

// skipAfter: seconds after which a "Atla" button appears (null = cannot skip).
// Resolves with {skipped, watched_s}.
function playVideo(src, { onStart, onEnd, skipAfter = null } = {}) {
  return new Promise((resolve, reject) => {
    const video = h("video", { src, preload: "auto", playsinline: true });
    const stage = h("div", { class: "stage" }, video);
    let started = false, done = false;
    const finish = async (skipped) => {
      if (done) return;
      done = true;
      if (skipped) video.pause();
      if (onEnd) await onEnd();
      resolve({ skipped, watched_s: Math.round(video.currentTime * 10) / 10 });
    };
    video.addEventListener("playing", () => {
      if (started) return;
      started = true;
      if (onStart) onStart();
      if (skipAfter !== null) {
        setTimeout(() => {
          if (done) return;
          document.body.classList.remove("watching");
          stage.append(h("button", { class: "skip", onclick: () => finish(true) }, "Atla"));
        }, skipAfter * 1000);
      }
    });
    // No pausing: if anything pauses the video, keep playing.
    video.addEventListener("pause", () => { if (!video.ended && !done && !state.aborted) video.play().catch(() => {}); });
    video.addEventListener("ended", () => finish(false), { once: true });
    video.addEventListener("error", () => reject(new Error(`Video açılamadı: ${src}`)), { once: true });
    show(stage);
    document.body.classList.add("watching");
    video.play().catch(() => {
      // Autoplay refused: let the participant start it.
      document.body.classList.remove("watching");
      const b = h("button", { class: "primary overlay" }, "Videoyu başlat");
      b.addEventListener("click", () => { b.remove(); document.body.classList.add("watching"); video.play(); });
      stage.append(b);
    });
  }).finally(() => document.body.classList.remove("watching"));
}

// ---------- steps ----------
function setup() {
  return new Promise((resolve) => {
    const code = h("input", { placeholder: "P01", autocomplete: "off", spellcheck: "false" });
    const group = h("select", {}, h("option", { value: "" }, "Grup seçin"),
      Object.entries(GROUPS).map(([g, order]) => h("option", { value: g },
        `${g}: ${order.map(([s, c]) => `Hikâye ${s} ${CONDITION_TR[c]}`).join("  →  ")}`)));
    const who = h("select", {}, h("option", { value: "" }, "Deneyci seçin"),
      EXPERIMENTERS.map((e) => h("option", { value: e }, e)));
    const cmd = h("code", {});
    const cam = h("div", { class: "status" }, "Kamera programı kontrol ediliyor…");
    const err = h("p", { class: "error" });
    const start = h("button", { class: "primary" }, "Oturumu başlat");
    const updateCmd = () => {
      cmd.textContent = `.\\.venv\\Scripts\\python.exe -m perception.logger --participant ${code.value.trim() || "P01"}`;
    };
    code.addEventListener("input", updateCmd);
    updateCmd();

    let polling = true, reachable = false;
    (async () => {
      while (polling) {
        const s = await loggerStatus();
        reachable = !!s;
        cam.className = "status " + (!s ? "bad" : s.face_detected ? "ok" : "warn");
        cam.textContent = !s ? "Kamera programı kapalı ya da ulaşılamıyor."
          : s.face_detected ? "Kamera programı açık, yüz görünüyor."
          : "Kamera programı açık ama yüz görünmüyor. Katılımcı kameranın karşısına otursun.";
        await sleep(1000);
      }
    })();

    start.addEventListener("click", async () => {
      const p = code.value.trim();
      if (!/^[A-Za-z0-9_-]+$/.test(p)) { err.textContent = "Kod yalnızca harf ve rakam olmalı (isim yazmayın)."; return; }
      if (!group.value) { err.textContent = "Grup seçin."; return; }
      if (!who.value) { err.textContent = "Deneyci seçin."; return; }
      const existing = await (await fetch(`/api/exists?participant=${encodeURIComponent(p)}`)).json();
      if (existing.files.length && !confirm(`${p} için zaten kayıt var:\n${existing.files.join("\n")}\n\nYine de devam edilsin mi?`)) return;
      if (!reachable && !confirm("Kamera programı kapalı. Kamerasız devam edilsin mi? (Yalnızca deneme için)")) return;
      polling = false;
      Object.assign(state, {
        participant: p, group: group.value, experimenter: who.value,
        file_id: `${p}_${stamp()}`, started_at: now(),
      });
      state.camera.reachable_at_start = reachable;
      state.sessions = GROUPS[group.value].map(([story, condition], i) => ({
        session: i + 1, story, condition, video: videoFile(story, condition),
      }));
      try { await document.documentElement.requestFullscreen(); } catch { /* F11 also works */ }
      resolve();
    });

    show(h("div", { class: "panel experimenter setup" },
      h("div", { class: "badge" }, "DENEYCİ"),
      h("h1", {}, "Oturum ayarları"),
      h("label", {}, "Katılımcı kodu"), code,
      h("label", {}, "Grup"), group,
      h("label", {}, "Deneyci"), who,
      h("label", {}, "Kamera programını aynı kodla, ayrı bir terminalde başlatın:"), cmd,
      cam,
      h("p", { class: "hint" }, "Oturum sırasında katılımcı çekilmek isterse: Ctrl+Shift+Q."),
      err, h("div", { class: "actions" }, start)));
  });
}

async function consent() {
  const box = h("input", { type: "checkbox" });
  await page({
    title: C.texts.consent_title,
    body: [...paras(C.texts.consent_body), h("label", { class: "choice" }, box, h("span", {}, C.texts.consent_checkbox))],
    check: () => (box.checked ? null : "Devam etmek için onay kutusunu işaretleyin."),
  });
  state.consent_at = now();
  addRow(null, "consent", "consent", C.texts.consent_checkbox, "evet");
}

async function demographics() {
  const fields = C.demographics.map((q) => ({ q, r: radios(`demo_${q.id}`, q.options) }));
  await page({
    title: C.texts.demographics_title,
    body: fields.map(({ q, r }) => h("div", { class: "field" }, h("div", { class: "label" }, q.q), r.el)),
    check: () => (fields.some(({ r }) => r.get() === null) ? "Lütfen her soruyu yanıtlayın." : null),
  });
  for (const { q, r } of fields) {
    const i = r.get();
    state.demographics[q.id] = q.options[i];
    addRow(null, "demographics", q.id, q.q, q.options[i], { response_index: i });
  }
}

async function calibration() {
  for (let attempt = 1; ; attempt++) {
    await page({ title: C.texts.calibration_title, body: paras(C.texts.calibration_body), next: "Videoyu başlat" });
    state.camera.calibration_attempts = attempt;
    // Skipping early is fine: the logger calibrates on whatever it saw until the end event.
    const result = await playVideo("/media/calibration.mp4", {
      onStart: () => sendEvent("calibration_start"),
      onEnd: () => sendEvent("calibration_end"),
      skipAfter: 15,
    });
    state.camera.calibration_skipped = result.skipped;
    state.camera.calibration_watched_s = result.watched_s;
    // The logger applies the event at its next camera frame.
    let status = null;
    for (let i = 0; i < 8; i++) {
      await sleep(400);
      status = await loggerStatus();
      if (status && status.calibrated) break;
    }
    state.camera.calibrated = !!(status && status.calibrated);
    await save("calibration");
    if (state.camera.calibrated) return;
    const choice = await choose({
      experimenter: true,
      title: "Kalibrasyon başarısız",
      body: [h("p", {}, status
        ? "Kamera programı kalibrasyon sırasında yüzü göremedi. Katılımcının kameranın karşısında olduğundan emin olun."
        : "Kamera programına ulaşılamıyor. Terminalde açık olduğunu kontrol edin.")],
      options: [["retry", "Kalibrasyonu tekrarla"], ["skip", "Kamerasız devam et"]],
    });
    if (choice === "skip") { state.camera.skipped = true; await save("calibration_skipped"); return; }
  }
}

async function story(s, index) {
  await page({ title: C.texts.story_titles[index], body: paras(C.texts.story_body), next: "Videoyu başlat" });
  const info = { session: s.session, story: s.story, condition: s.condition };
  await playVideo(`/media/${s.video}`, {
    onStart: () => { s.video_started_at = now(); sendEvent("playback_start", info); },
    onEnd: async () => { s.video_ended_at = now(); await sendEvent("playback_end", info); },
  });
  await save(`video_${s.session}`);
}

async function quiz(s) {
  const data = await (await fetch(`/api/questions/${s.story}`)).json();
  const questions = data.questions.map((q, k) => ({ ...q, id: `${s.story}_q${k + 1}` }));
  const order = shuffle(questions, seeded(`${state.participant}|${s.story}`));
  s.quiz_order = order.map((q) => q.id);
  s.quiz = [];
  await page({ title: C.texts.quiz_title, body: paras(C.texts.quiz_body), next: "Başla" });
  for (const [k, q] of order.entries()) {
    const r = radios(`quiz_${q.id}`, q.options);
    const t0 = performance.now();
    await page({
      progress: `Soru ${k + 1} / ${order.length}`,
      body: [h("p", { class: "question" }, q.q), r.el],
      next: k + 1 < order.length ? "İleri" : "Bitir",
      check: () => (r.get() === null ? "Lütfen bir seçenek işaretleyin." : null),
    });
    const answer = r.get();
    const rt = Math.round(performance.now() - t0);
    const correct = answer === q.answer ? 1 : 0;
    s.quiz.push({ id: q.id, order: k + 1, answer, correct_answer: q.answer, correct, tip: q.tip, rt_ms: rt });
    addRow(s, "quiz", q.id, q.q, q.options[answer], {
      response_index: answer, correct, category: q.tip, order: k + 1, rt_ms: rt,
    });
  }
  s.quiz_correct = s.quiz.reduce((sum, x) => sum + x.correct, 0);
  await save(`quiz_${s.session}`);
}

async function survey(s) {
  const items = C.godspeed.items.map((it) => ({ it, r: scale(`gs_${s.session}_${it.id}`, it.left, it.right) }));
  const move = scale(`ctl_${s.session}_movement`, C.control.movement.left, C.control.movement.right);
  const fit = s.condition === "gesture" ? scale(`ctl_${s.session}_fit`, C.control.fit.left, C.control.fit.right) : null;
  await page({
    title: C.texts.survey_title,
    body: [
      h("p", {}, C.texts.survey_body),
      h("div", {}, items.map(({ r }) => r.el)),
      h("h2", {}, C.control.movement.q), move.el,
      fit ? h("h2", {}, C.control.fit.q) : null, fit ? fit.el : null,
    ],
    check: () => ([...items.map((x) => x.r), move, fit].filter(Boolean).some((r) => r.get() === null)
      ? "Lütfen her satırda bir seçim yapın." : null),
  });
  s.godspeed = {};
  for (const { it, r } of items) {
    s.godspeed[it.id] = r.get();
    addRow(s, "godspeed", it.id, `${it.left} – ${it.right}`, r.get(), { category: it.scale });
  }
  const mean = (name) => {
    const v = items.filter(({ it }) => it.scale === name).map(({ r }) => r.get());
    return v.reduce((a, b) => a + b, 0) / v.length;
  };
  s.animacy_mean = mean("animacy");
  s.likeability_mean = mean("likeability");
  s.control = { movement: move.get() };
  addRow(s, "control", "movement", C.control.movement.q, move.get());
  if (fit) {
    s.control.fit = fit.get();
    addRow(s, "control", "fit", C.control.fit.q, fit.get());
  }
  await save(`survey_${s.session}`);
}

// 60 s break; "Atla" becomes available after 15 s.
function rest() {
  return new Promise((resolve) => {
    const total = 60, skipAfter = 15;
    let left = total;
    const counter = h("div", { class: "countdown" }, "1:00");
    const btn = h("button", { class: "primary", disabled: true }, "Atla");
    btn.addEventListener("click", () => {
      clearInterval(timer);
      state.break_s = total - left;
      resolve();
    });
    const timer = setInterval(() => {
      left -= 1;
      counter.textContent = `0:${String(Math.max(left, 0)).padStart(2, "0")}`;
      if (total - left >= skipAfter) btn.disabled = false;
      if (left <= 0) { clearInterval(timer); btn.textContent = "Devam"; }
    }, 1000);
    show(h("div", { class: "panel" }, h("h1", {}, C.texts.break_title), ...paras(C.texts.break_body),
      counter, h("div", { class: "actions" }, btn)));
  });
}

async function preference() {
  const r = radios("preference", C.texts.preference_options);
  const comment = h("textarea", {});
  await page({
    title: C.texts.preference_title,
    body: [h("div", { class: "field" }, h("div", { class: "label" }, C.texts.preference_q), r.el),
      h("div", { class: "field" }, h("div", { class: "label" }, C.texts.comment_q), comment)],
    next: "Bitir",
    check: () => (r.get() === null ? "Lütfen bir seçenek işaretleyin." : null),
  });
  const i = r.get();
  const condition = i < 2 ? state.sessions[i].condition : "same";
  state.preference = { answer: C.texts.preference_options[i], condition };
  state.comment = comment.value.trim();
  addRow(null, "closing", "preference", C.texts.preference_q, C.texts.preference_options[i],
    { response_index: i, category: condition });
  addRow(null, "closing", "comment", C.texts.comment_q, state.comment);
  await save("preference");
}

async function finish() {
  state.finished_at = now();
  await save("done");
  ending();
}

// Last page: thanks + what the study was about (plan step 8).
function ending(aborted = false) {
  try { if (document.fullscreenElement) document.exitFullscreen(); } catch { /* ignore */ }
  show(h("div", { class: "panel" },
    h("h1", {}, aborted ? "Oturum durduruldu" : C.texts.end_title),
    ...paras(aborted ? ["Katılımınız için teşekkür ederiz."] : [...C.texts.debrief_body, ...C.texts.end_body]),
    h("p", { class: "hint" }, `Deneyci: kamera programını terminalde Ctrl+C ile kapatın. Kayıt: data/responses/${state.file_id}.json`),
    h("div", { class: "actions" }, h("button", { onclick: () => location.reload() }, "Yeni oturum"))));
}

// Participant withdraws: experimenter presses Ctrl+Shift+Q.
document.addEventListener("keydown", async (e) => {
  if (!(e.ctrlKey && e.shiftKey && e.key.toLowerCase() === "q")) return;
  if (!state.started_at || state.finished_at) return;
  if (!confirm("Oturum durdurulsun mu? Şu ana kadarki cevaplar 'aborted' olarak kaydedilir.")) return;
  state.aborted = true;
  state.finished_at = now();
  document.querySelectorAll("video").forEach((v) => v.pause());
  await save("aborted");
  ending(true);
});

window.addEventListener("beforeunload", (e) => {
  if (state.started_at && !state.finished_at) { e.preventDefault(); e.returnValue = ""; }
});

async function main() {
  C = await (await fetch("/content.json")).json();
  await setup();
  await save("setup");
  await consent();
  await demographics();
  await save("demographics");
  await calibration();
  for (const [i, s] of state.sessions.entries()) {
    if (state.aborted) return;
    await story(s, i);
    await quiz(s);
    await survey(s);
    if (i === 0) await rest();
  }
  await preference();
  await finish();
}

main().catch((e) => {
  show(h("div", { class: "panel experimenter" }, h("div", { class: "badge" }, "HATA"),
    h("h1", {}, "Bir sorun oluştu"), h("p", {}, String(e)),
    h("p", { class: "hint" }, "Ekran sunucusunun açık olduğunu kontrol edip sayfayı yenileyin.")));
  if (state.file_id) save("error");
});
