// Scare Me: pick a photo, pick a look, POST /api/scare, poll /api/job/<id>.
const $ = (id) => document.getElementById(id);
const MSGS = ["Summoning…", "Lighting the candles…", "Digging you up…", "Something is waking…",
  "Don't look behind you…", "Sharpening fangs…", "Almost dead…", "The mirror is cracking…"];
let photo = null, look = null, cfg = null, timer = null;

function err(msg) {
  $("err").textContent = msg; $("err").hidden = !msg;
  if (msg) $("err").scrollIntoView({ behavior: "smooth", block: "center" });
}

function ready() { $("scare").disabled = !(photo && look); }

function quota() {
  const code = $("code").value.trim();
  if (code && cfg.code_left != null) $("quota").textContent = `Code: ${cfg.code_left} scare${cfg.code_left === 1 ? "" : "s"} left`;
  else $("quota").textContent = cfg.free_left > 0 ? `${cfg.free_left} free scare${cfg.free_left === 1 ? "" : "s"} left` : "No free scares left. Enter a code below.";
  if (!code && cfg.free_left <= 0) $("codeBox").open = true;
}

async function loadCfg() {
  const code = $("code").value.trim();
  const r = await fetch("/api/config" + (code ? "?code=" + encodeURIComponent(code) : ""));
  cfg = await r.json();
  $("ttl").textContent = cfg.ttl_hours;
  quota();
  return cfg;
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

// Downscale on the phone (fast upload, EXIF orientation applied, HEIC decoded by the browser where it can).
async function shrink(file) {
  try {
    const bmp = await createImageBitmap(file, { imageOrientation: "from-image" });
    const s = Math.min(1, 1280 / Math.max(bmp.width, bmp.height));
    const c = document.createElement("canvas");
    c.width = Math.round(bmp.width * s); c.height = Math.round(bmp.height * s);
    c.getContext("2d").drawImage(bmp, 0, 0, c.width, c.height);
    return await new Promise((res) => c.toBlob((b) => res(b || file), "image/jpeg", 0.9));
  } catch (e) {
    return file;
  }
}

async function onFile(e) {
  const f = e.target.files && e.target.files[0];
  if (!f) return;
  err("");
  photo = await shrink(f);
  $("preview").src = URL.createObjectURL(photo);
  $("preview").hidden = false; $("dropEmpty").hidden = true;
  ready();
  if (!look) $("looks").scrollIntoView({ behavior: "smooth", block: "center" });
}

function show(which) {
  for (const id of ["pick", "lookCard", "go", "wait", "result"]) $(id).hidden = !which.includes(id === "lookCard" ? "pick" : id);
}

async function scare() {
  err("");
  const fd = new FormData();
  fd.append("photo", photo, "selfie.jpg");
  fd.append("look", look);
  fd.append("code", $("code").value.trim());
  $("scare").disabled = true;
  let r;
  try {
    r = await fetch("/api/scare", { method: "POST", body: fd });
  } catch (e) {
    $("scare").disabled = false;
    return err("Couldn't reach the server. Check your connection and try again.");
  }
  const body = await r.json().catch(() => ({}));
  if (!r.ok) {
    $("scare").disabled = false;
    if (r.status === 402) $("codeBox").open = true;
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
  poll(body.id);
}

async function poll(id) {
  let j;
  try {
    j = await (await fetch("/api/job/" + id)).json();
  } catch (e) {
    return setTimeout(() => poll(id), 3000);
  }
  if (j.status === "done") return done(id, j.image);
  if (j.status === "error" || !j.status) {
    clearInterval(timer);
    show(["pick", "go"]);
    loadCfg();
    ready();
    return err(j.error || j.detail || "That one got away. Try again.");
  }
  setTimeout(() => poll(id), 2500);
}

function done(id, src) {
  clearInterval(timer);
  $("out").src = src;
  $("save").href = src;
  $("shareBtn").onclick = () => share(id, src);
  show(["result"]);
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
$("file").onchange = onFile;
$("scare").onclick = scare;
$("again").onclick = () => { show(["pick", "go"]); ready(); window.scrollTo({ top: 0, behavior: "smooth" }); };
$("codeCheck").onclick = async () => {
  await loadCfg();
  $("codeMsg").textContent = cfg.code_left == null ? "That code isn't valid." : `${cfg.code_left} scares left on this code.`;
};

try { $("code").value = localStorage.getItem("hw_code") || ""; } catch (e) {}
$("code").onchange = () => { try { localStorage.setItem("hw_code", $("code").value.trim()); } catch (e) {} };

loadCfg().then(() => {
  renderLooks();
  const b = document.querySelector(`.look`);
  if (b) b.click();
}).catch(() => err("The server is asleep. Refresh in a moment."));
