// Scenery behind the page: moon, dead trees, cobwebs, hanging spiders, a spider that crawls past, lightning.
// Carries its own CSS so a cached older style.css can never leave the drawings unsized.
(() => {
  const css = document.createElement("style");
  css.textContent = `.scene { position: fixed; inset: 0; pointer-events: none; z-index: 0; overflow: hidden;
  background: radial-gradient(120% 60% at 50% 0%, #2a1030 0%, #12081a 45%, var(--bg) 80%); }
.moon { position: absolute; top: 6vh; right: 8vw; width: 140px; height: 140px; border-radius: 50%;
  background: radial-gradient(circle at 38% 36%, #fff8e0, #f3d9a0 55%, #c79a52 100%);
  box-shadow: 0 0 60px 20px rgba(255, 196, 110, .25), 0 0 160px 60px rgba(255, 106, 19, .12); opacity: .85; }
.trees { position: absolute; left: 0; right: 0; bottom: 0; height: 32vh; }
.trees svg { width: 100%; height: 100%; display: block; }
.web { position: absolute; top: 0; width: 170px; height: 170px; }
.web svg { width: 100%; height: 100%; display: block; }
.web-l { left: 0; }
.web-r { right: 0; transform: scaleX(-1); }
.hang { position: absolute; top: 0; width: 34px; transform-origin: 50% 0; animation: swing 4.5s ease-in-out infinite; }
.hang i { display: block; width: 1px; margin: 0 auto; background: rgba(244, 239, 230, .35); }
.hang svg { display: block; width: 34px; height: 34px; margin-top: -4px; filter: drop-shadow(0 0 6px rgba(229, 50, 59, .35)); }
@keyframes swing { 0%, 100% { transform: rotate(4deg); } 50% { transform: rotate(-4deg) translateY(12px); } }
.crawl { position: absolute; left: -60px; width: 42px; height: 42px; opacity: 0; }
.crawl svg { width: 100%; height: 100%; transform: rotate(90deg); }
.crawl.go { animation: crawl 7s linear forwards; }
@keyframes crawl { 0% { left: -60px; opacity: 1; } 30% { left: 35vw; } 34% { left: 35vw; } 100% { left: 110vw; opacity: 1; } }
.flash { position: absolute; inset: 0; background: #dfe6ff; opacity: 0; }
.scene.strike .flash { animation: flash .9s ease-out; }
@keyframes flash { 0% { opacity: 0; } 8% { opacity: .28; } 16% { opacity: .03; } 24% { opacity: .18; } 100% { opacity: 0; } }
@media (max-width: 520px) { .moon { width: 80px; height: 80px; top: 2vh; right: 3vw; opacity: .55; } .web { width: 110px; height: 110px; } }
@media (prefers-reduced-motion: reduce) { .hang { animation: none; } }`;
  document.head.appendChild(css);
  const SPIDER = `<svg viewBox="0 0 64 64" width="34" height="34" aria-hidden="true"><g fill="#0b0a0d" stroke="#0b0a0d" stroke-width="2.6" stroke-linecap="round">
    <path d="M26 30 14 20 6 24M26 34 10 32 4 38M28 38 16 46 12 56M38 30 50 20 58 24M38 34 54 32 60 38M36 38 48 46 52 56" fill="none"/>
    <ellipse cx="32" cy="40" rx="10" ry="12"/><circle cx="32" cy="26" r="7"/></g>
    <circle cx="29" cy="25" r="1.6" fill="#e5323b"/><circle cx="35" cy="25" r="1.6" fill="#e5323b"/></svg>`;
  const WEB = `<svg viewBox="0 0 200 200" width="170" height="170" aria-hidden="true" fill="none" stroke="rgba(244,239,230,.22)" stroke-width="1.2">
    <path d="M0 0 200 200M0 0 200 70M0 0 70 200M0 0 200 130M0 0 130 200"/>
    <path d="M40 0Q34 18 0 40M80 0Q64 34 0 80M120 0Q96 52 0 120M160 0Q126 70 0 160M200 0Q160 92 0 200"/></svg>`;
  const TREES = `<svg viewBox="0 0 1200 260" preserveAspectRatio="xMidYMax slice" aria-hidden="true"><g fill="#050407">
    <path d="M0 260V200q60-20 120-6 80-40 170-10 70-30 150 0 90-36 190-6 80-26 160-4 90-30 170 2 70-18 140 4V260z"/>
    <path d="M150 210V120l-30-40 34 30V60l-24-30 30 26 6-40 4 46 26-24-24 40v80l30-30-26 50v42zM980 214V110l-40-50 44 36V40l-30-34 36 28 10-30v52l30-20-28 40v58l34-26-30 46v60z"/>
    <path d="M520 216v-50l-18-24 20 16v-34l14 28 16-22-12 34v52z"/></g></svg>`;
  const el = (cls, html) => { const d = document.createElement("div"); d.className = cls; d.innerHTML = html; return d; };
  const scene = el("scene", `<div class="moon"></div><div class="flash"></div>`);
  scene.appendChild(el("trees", TREES));
  scene.appendChild(el("web web-l", WEB));
  scene.appendChild(el("web web-r", WEB));
  [[8, 120, 0], [88, 190, 1.4], [70, 90, 2.6]].forEach(([left, drop, delay]) => {
    const s = el("hang", `<i style="height:${drop}px"></i>${SPIDER}`);
    s.style.left = left + "%"; s.style.animationDelay = `-${delay}s`;
    scene.appendChild(s);
  });
  const crawler = el("crawl", SPIDER);
  scene.appendChild(crawler);
  document.body.prepend(scene);
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const crawl = () => {
    crawler.style.top = (25 + Math.random() * 55) + "%";
    crawler.classList.remove("go"); void crawler.offsetWidth; crawler.classList.add("go");
    setTimeout(crawl, 14000 + Math.random() * 16000);
  };
  setTimeout(crawl, 5000);
  const strike = () => {
    scene.classList.add("strike");
    setTimeout(() => scene.classList.remove("strike"), 900);
    setTimeout(strike, 9000 + Math.random() * 14000);
  };
  setTimeout(strike, 2500);
})();
