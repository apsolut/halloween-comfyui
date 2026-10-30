// Scare Me: pick a photo, pick a look, POST /api/scare, poll /api/job/<id>.
const STUB = { value: "", hidden: true, style: {}, set onclick(f) {}, set oninput(f) {}, get onclick() { return () => {}; } };
const $ = (id) => document.getElementById(id) || STUB;
const MSGS = ["Summoning…", "Lighting the candles…", "Digging you up…", "Something is waking…",
  "Don't look behind you…", "Sharpening fangs…", "Almost dead…", "The mirror is cracking…"];
const HIST_KEY = "hw_hist";
const ASK = `<a class="ask" href="mailto:halloween@apsolut.dev?subject=${encodeURIComponent("request for halloween apsolut")}">Request more scares</a>`;
let photo = null, look = null, cfg = null, timer = null, mode = "free", capSet = false;

function ls(k, v) {
  try { if (v === undefined) return localStorage.getItem(k) || ""; v ? localStorage.setItem(k, v) : localStorage.removeItem(k); } catch (e) {}
  return "";
}
const plural = (n) => `${n} scare${n === 1 ? "" : "s"}`;

function err(msg) {
  $("err").textContent = msg; $("err").hidden = !msg;
  if (msg) $("err").scrollIntoView({ behavior: "smooth", block: "center" });
}

// What still stops a scare, in words; "" when ready. The button stays tappable and says why instead of going dead.
function why() {
  if (!photo) return "Take a selfie or choose a photo first.";
  if (!look) return "Pick a look first.";
  if (mode === "free" && !(cfg && cfg.free_left > 0))
    return cfg && cfg.free_total_left <= 0 ? "All free scares are gone. Use a code." : "You've used your free scares. Use a code or request more above.";
  if (mode === "code" && !$("code").value.trim()) return "Enter a code first.";
  if (mode === "key" && !$("key").value.trim()) return "Paste your key first.";
  if (!$("consent").checked) return "Tick the box above to confirm it's your photo and you're 18+.";
  return "";
}
function ready() {
  const w = why();
  $("scare").classList.toggle("off", !!w);
  $("scare").disabled = false;
  $("why").textContent = w;
}

function setMode(m) {
  mode = m; ls("hw_mode", m);
  document.querySelectorAll("#access button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.a === m)));
  document.querySelectorAll(".pane").forEach((p) => (p.hidden = p.dataset.p !== m));
  quota(); ready();
}

function quota() {
  if (!cfg) return;
  $("poolLeft").textContent = cfg.free_total_left;
  $("poolTotal").textContent = cfg.free_total;
  $("poolBar").style.width = (100 * cfg.free_total_left / Math.max(1, cfg.free_total)) + "%";
  const more = cfg.own_key ? "Use a code or your own key." : "Got a code? Try the Code tab.";
  const out = cfg.free_left <= 0;
  $("freeMine").className = "meta" + (out ? " red" : "");
  $("freeMine").innerHTML = (cfg.free_total_left <= 0 ? "All free scares are gone. " + more
    : !out ? `Up to ${cfg.free_per_visitor} per person. You have ${cfg.free_left} left.` : "You've had your free scares. " + more)
    + (out ? " " + ASK : "");
  $("quota").textContent = mode === "free" ? ""
    : mode === "code" ? (cfg.code_left != null ? `Code: ${plural(cfg.code_left)} left` : "")
    : $("key").value.trim() ? "Runs on your own credits" : "";
}

async function loadCfg() {
  const code = $("code").value.trim();
  const r = await fetch("/api/config" + (code ? "?code=" + encodeURIComponent(code) : ""));
  cfg = await r.json();
  $("ttl").textContent = cfg.ttl_hours;
  if (!capSet) { $("caption").value = cfg.caption || ""; capSet = true; }
  quota(); ready();
  return cfg;
}

// History: this device only, results live on the server for ttl_hours
function histGet() {
  try { return JSON.parse(ls(HIST_KEY) || "[]").filter((h) => Date.now() - h.at < (cfg ? cfg.ttl_hours : 24) * 3600e3); } catch (e) { return []; }
}
function histAdd(id, lk) { ls(HIST_KEY, JSON.stringify([{ id, look: lk, at: Date.now() }, ...histGet().filter((h) => h.id !== id)].slice(0, 12))); histShow(); }
function histShow() {
  const list = histGet();
  $("hist").hidden = !list.length;
  $("histList").innerHTML = "";
  for (const h of list) {
    const a = document.createElement("a");
    a.href = "/s/" + h.id; a.title = h.look;
    a.style.backgroundImage = `url(/r/${h.id}.jpg)`;
    a.onclick = (e) => { e.preventDefault(); done(h.id, `/r/${h.id}.jpg`, true); };
    $("histList").appendChild(a);
  }
}

function renderLooks() {
  const box = $("looks");
  box.innerHTML = "";
  for (const l of cfg.looks) {
    const b = document.createElement("button");
    b.className = "look"; b.type = "button";
    b.style.backgroundImage = `url(/looks/${l.id}.jpg)`;
    b.setAttribute("aria-pressed", "false");
    b.innerHTML = `<i class="emo">${l.emoji}</i><span>${l.label}</span>`;
    b.onclick = () => {
      look = l.id;
      box.querySelectorAll(".look").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      ready();
    };
    box.appendChild(b);
  }
}

// Downscale on the phone (fast upload, EXIF orientation applied). Falls back to <img> decoding for older
// browsers, and to the original file (the server reads HEIC too) when the browser can't decode it.
async function decode(file) {
  try { return await createImageBitmap(file, { imageOrientation: "from-image" }); } catch (e) {}
  return await new Promise((res, rej) => {
    const img = new Image(), url = URL.createObjectURL(file);
    img.onload = () => res(img); img.onerror = rej; img.src = url;
  });
}
async function shrink(file) {
  try {
    const bmp = await decode(file);
    const w = bmp.naturalWidth || bmp.width, h = bmp.naturalHeight || bmp.height;
    const s = Math.min(1, 1280 / Math.max(w, h));
    const c = document.createElement("canvas");
    c.width = Math.round(w * s); c.height = Math.round(h * s);
    c.getContext("2d").drawImage(bmp, 0, 0, c.width, c.height);
    const b = await new Promise((res) => c.toBlob(res, "image/jpeg", 0.9));
    return b && b.size > 1000 ? b : file;
  } catch (e) {
    return file;
  }
}

async function onFile(e) {
  const f = e.target.files && e.target.files[0];
  e.target.value = "";  // so picking the same photo again still fires
  if (!f) return;
  err("");
  photo = await shrink(f);
  if (photo.size > 15 * 1024 * 1024) { photo = null; ready(); return err("That photo is over 15 MB. Try a smaller one or a screenshot of it."); }
  const canShow = photo !== f || !/hei[cf]/i.test(f.type + f.name);
  if (canShow) $("preview").src = URL.createObjectURL(photo);
  $("preview").hidden = !canShow; $("dropEmpty").hidden = canShow;
  if (!canShow) $("dropEmpty").textContent = "Photo ready (no preview on this phone, it will still work).";
  ready();
  if (!look) $("looks").scrollIntoView({ behavior: "smooth", block: "center" });
}

function show(which) {
  for (const id of ["pick", "lookCard", "go", "wait", "result"]) $(id).hidden = !which.includes(id === "lookCard" ? "pick" : id);
}

async function scare() {
  const w = why();
  if (w) {
    if (mode === "free" && photo && look && !(cfg && cfg.free_left > 0) && $("code").value.trim()) setMode("code");
    const el = $("why");
    el.classList.remove("nudge"); void el.offsetWidth; el.classList.add("nudge");
    return;
  }
  err("");
  const fd = new FormData();
  fd.append("photo", photo, "selfie.jpg");
  fd.append("look", look);
  fd.append("consent", $("consent").checked ? "yes" : "");
  fd.append("caption", $("caption").value.trim());
  if (mode === "code") fd.append("code", $("code").value.trim());
  const headers = mode === "key" ? { "X-Comfy-Key": $("key").value.trim() } : {};
  $("scare").disabled = true;
  let r;
  try {
    r = await fetch("/api/scare", { method: "POST", body: fd, headers });
  } catch (e) {
    $("scare").disabled = false;
    return err("Couldn't reach the server. Check your connection and try again.");
  }
  const body = await r.json().catch(() => ({}));
  if (!r.ok) {
    $("scare").disabled = false;
    if (r.status === 402 && mode === "free") { await loadCfg(); if ($("code").value.trim()) setMode("code"); }
    return err(body.detail || "Something went wrong.");
  }
  show(["wait"]);
  window.scrollTo({ top: 0, behavior: "smooth" });
  let i = 0;
  const t0 = Date.now();
  clearInterval(timer);
  timer = setInterval(() => {
    $("elapsed").textContent = Math.round((Date.now() - t0) / 1000);
    if (++i % 4 === 0) $("waitMsg").textContent = MSGS[(i / 4) % MSGS.length];
  }, 1000);
  poll(body.id, look);
}

async function poll(id, lk) {
  let j;
  try {
    j = await (await fetch("/api/job/" + id)).json();
  } catch (e) {
    return setTimeout(() => poll(id, lk), 3000);
  }
  if (j.status === "done") { histAdd(id, lk); return done(id, j.image); }
  if (j.status === "error" || !j.status) {
    clearInterval(timer);
    show(["pick", "go"]);
    loadCfg();
    ready();
    return err(j.error || j.detail || "That one got away. Try again.");
  }
  setTimeout(() => poll(id, lk), 2500);
}

function done(id, src, quiet) {
  clearInterval(timer);
  $("out").src = src;
  $("save").href = src;
  $("shareBtn").onclick = () => share(id, src);
  show(["result"]);
  $("shareBtn").textContent = "Share";
  if (quiet) return window.scrollTo({ top: 0, behavior: "smooth" });
  document.body.classList.add("shake");
  setTimeout(() => document.body.classList.remove("shake"), 600);
  if (navigator.vibrate) navigator.vibrate([80, 40, 160]);
  loadCfg();
}

async function share(id, src) {
  const url = location.origin + "/s/" + id;
  try {
    const blob = await (await fetch(src)).blob();
    const file = new File([blob], "scare-me.jpg", { type: "image/jpeg" });
    if (navigator.canShare && navigator.canShare({ files: [file] })) {
      return await navigator.share({ files: [file], title: "Scare Me", text: "Look what came out of me 👻 " + url });
    }
    if (navigator.share) return await navigator.share({ title: "Scare Me", url });
  } catch (e) {
    if (e && e.name === "AbortError") return;
  }
  try { await navigator.clipboard.writeText(url); $("shareBtn").textContent = "Link copied"; } catch (e) { prompt("Copy this link", url); }
}

$("cam").onchange = onFile;
// In-app browsers (Instagram, Facebook, LinkedIn, TikTok, Teams...) often can't open the camera from a web page.
const UA = navigator.userAgent;
const inApp = /Instagram|FBAN|FBAV|LinkedInApp|TikTok|musical_ly|Line\/|Snapchat|Teams|; wv\)/i.test(UA)
  || (/iPhone|iPad|iPod/.test(UA) && !/Safari\//.test(UA));  // iOS app web views leave out the Safari token
$("camHint").textContent = inApp ? "Camera not opening? Tap ⋯ and open this page in Safari or Chrome, or use Choose photo."
  : "Camera not opening? Use Choose photo and take a picture from there.";
$("camHint").hidden = false;
$("file").onchange = onFile;
$("scare").onclick = scare;
$("again").onclick = () => { show(["pick", "go"]); ready(); window.scrollTo({ top: 0, behavior: "smooth" }); };
$("codeCheck").onclick = async () => {
  ls("hw_code", $("code").value.trim());
  await loadCfg();
  const m = $("codeMsg");
  m.className = "meta " + (cfg.code_left ? "ok" : "red");
  m.innerHTML = cfg.code_left == null ? "That code isn't valid. " + ASK : cfg.code_left ? `You have ${plural(cfg.code_left)} left on this code.` : "You've used all your scares on this code. " + ASK;
};
$("code").oninput = () => { ready(); };
$("keyCheck").onclick = async () => {
  const k = $("key").value.trim(), m = $("keyMsg");
  if (!k) return;
  m.className = "meta"; m.textContent = "Checking…";
  try {
    const r = await fetch("/api/key/check", { method: "POST", headers: { "X-Comfy-Key": k } });
    const b = await r.json();
    if (!r.ok) throw new Error(b.detail || "Key rejected");
    ls("hw_key", k);
    m.className = "meta ok";
    m.textContent = "Key works" + (b.balance_usd != null ? `, balance $${b.balance_usd.toFixed(2)}` : "") + ". Saved in this browser only.";
  } catch (e) {
    m.className = "meta bad"; m.textContent = e.message;
  }
  quota(); ready();
};
$("key").oninput = () => { quota(); ready(); };
document.querySelectorAll("#access button").forEach((b) => (b.onclick = () => setMode(b.dataset.a)));

$("code").value = ls("hw_code");
$("consent").onchange = ready;
// "Have you been nice?" in the hero fills the public code
$("nice").onclick = async () => {
  $("code").value = "NiCE"; ls("hw_code", "NiCE");
  setMode("code"); await $("codeCheck").onclick();
  $("go").scrollIntoView({ behavior: "smooth", block: "center" });
};
$("key").value = ls("hw_key");

loadCfg().then(() => {
  if (!cfg.own_key) {
    const kb = document.querySelector('#access button[data-a="key"]');
    if (kb) kb.hidden = true;
    $("access").style.gridTemplateColumns = "repeat(2, 1fr)";
    ls("hw_key", "");
    $("key").value = "";
  }
  renderLooks();
  histShow();
  const saved = ls("hw_mode");
  setMode(saved === "key" && $("key").value ? "key" : saved === "code" && $("code").value ? "code"
    : cfg.free_left > 0 || !$("code").value ? "free" : "code");  // out of free and no code yet: stay on Free so the red note shows
  const b = document.querySelector(`.look`);
  if (b) b.click();
}).catch(() => err("The server is asleep. Refresh in a moment."));
