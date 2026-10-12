const DATA = JSON.parse(document.getElementById("payload").textContent);
const FILE = {};
DATA.files.forEach((f) => { FILE[f.path] = f; });

const ICO = {
  house: '<path d="M3 11 L12 3 L21 11"/><path d="M6 10.5 V21 H18 V10.5"/>',
  star: '<path d="M12 3.2 l2 5.8 h6.2 l-5 3.8 1.9 6 L12 16.2 6.9 18.8 8.8 12.8 3.8 9 h6.2z"/>',
  box: '<path d="M4 8 L12 4 L20 8 L12 12 Z"/><path d="M4 8 V16 L12 20 V12"/><path d="M20 8 V16 L12 20"/>',
  layers: '<path d="M12 3 L21 8 L12 13 L3 8 Z"/><path d="M3 12 L12 17 L21 12"/><path d="M3 16 L12 21 L21 16"/>',
  gear: '<circle cx="12" cy="12" r="3"/><path d="M12 2.5 v3.2 M12 18.3 v3.2 M2.5 12 h3.2 M18.3 12 h3.2 M5.2 5.2 l2.2 2.2 M16.6 16.6 l2.2 2.2 M18.8 5.2 l-2.2 2.2 M7.4 16.6 l-2.2 2.2"/>',
  wrench: '<path d="M14.5 6.2 a3.6 3.6 0 0 1 3.2 5.4 L9.2 20.2 4.6 15.6 13.2 7 a3.6 3.6 0 0 1 1.3-.8z"/>',
  book: '<path d="M5 4 h6 a3.5 3.5 0 0 1 3.5 3.5 V20 A3.5 3.5 0 0 0 11 17 H5 Z"/><path d="M19 4 h-6 a3.5 3.5 0 0 0-3.5 3.5"/>',
  db: '<ellipse cx="12" cy="6" rx="7" ry="3"/><path d="M5 6 v12 c0 1.7 3.1 3 7 3 s7-1.3 7-3 V6"/><path d="M5 12 c0 1.7 3.1 3 7 3 s7-1.3 7-3"/>',
  terminal: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 9 l3 3 l-3 3 M12 16 h5"/>',
  sliders: '<path d="M4 7 h16 M4 12 h16 M4 17 h16"/><circle cx="8" cy="7" r="2"/><circle cx="15" cy="12" r="2"/><circle cx="10" cy="17" r="2"/>',
  eye: '<path d="M2 12 s4-6 10-6 10 6 10 6 -4 6 -10 6 S2 12 2 12z"/><circle cx="12" cy="12" r="2.4"/>',
  lock: '<rect x="5" y="10" width="14" height="10"/><path d="M8 10 V7.5 a4 4 0 0 1 8 0 V10"/>',
  cloud: '<path d="M7 18 h10.2 a3.8 3.8 0 0 0 .2-7.6 5.2 5.2 0 0 0-9.8-.6 A3.4 3.4 0 0 0 7 18z"/>',
  spark: '<path d="M12 2.5 l1.1 6 L19 12 l-5.9 1.2 L12 20.5 l-1.1-7.3 L5 12 l5.9-1.5z"/>',
  check: '<path d="M4 12.5 l5 5 L20 6.5"/>',
  file: '<path d="M6 3 h8 l5 5 v13 H6 Z"/><path d="M14 3 v5 h5"/>',
  code: '<path d="M9 8 L4.5 12 L9 16 M15 8 l4.5 4 L15 16"/>',
};
const RULES = [
  [/test/, "check"],
  [/doc|readme|guide|note/, "book"],
  [/util|helper/, "wrench"],
  [/model|net|layer|block/, "layers"],
  [/data|db|store/, "db"],
  [/cli|command|term/, "terminal"],
  [/config|setting/, "sliders"],
  [/core|engine|build/, "gear"],
  [/view|html|css|render|visual/, "eye"],
  [/auth|security|crypt/, "lock"],
  [/api|server|http|cloud/, "cloud"],
  [/example|demo|sample/, "spark"],
  [/^root$/, "house"],
];

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
function hash(s) {
  let h = 2166136261;
  for (const c of String(s)) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  return h >>> 0;
}
function mulberry(seed) {
  let s = seed >>> 0 || 1;
  return function () {
    s = (Math.imul(1664525, s) + 1013904223) >>> 0;
    return s / 4294967296;
  };
}
function roughRect(x, y, w, h, seed, wobble) {
  const rnd = mulberry(seed);
  const pts = [];
  const edge = (x1, y1, x2, y2) => {
    const steps = Math.max(2, Math.round(Math.max(1, Math.hypot(x2 - x1, y2 - y1)) / 46));
    for (let i = 0; i < steps; i++) {
      const t = i / steps;
      pts.push([x1 + (x2 - x1) * t + (rnd() - 0.5) * wobble * 2, y1 + (y2 - y1) * t + (rnd() - 0.5) * wobble * 2]);
    }
  };
  edge(x, y, x + w, y);
  edge(x + w, y, x + w, y + h);
  edge(x + w, y + h, x, y + h);
  edge(x, y + h, x, y);
  const mid = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
  const f = (v) => v.toFixed(1);
  let m = mid(pts[pts.length - 1], pts[0]);
  let d = `M${f(m[0])} ${f(m[1])}`;
  for (let i = 0; i < pts.length; i++) {
    const q = pts[i];
    const n = pts[(i + 1) % pts.length];
    const m2 = mid(q, n);
    d += ` Q${f(q[0])} ${f(q[1])} ${f(m2[0])} ${f(m2[1])}`;
  }
  return d + " Z";
}
function iconFor(name) {
  const s = String(name).toLowerCase();
  for (const [re, key] of RULES) if (re.test(s)) return key;
  return "star";
}
function icon(name, size) {
  const key = iconFor(name);
  return `<span class="ico"><svg width="${size}" height="${size}" viewBox="0 0 24 24">${ICO[key] || ICO.star}</svg></span>`;
}
function rot(key) {
  return ((mulberry(hash(key))() - 0.5) * 2.2).toFixed(2);
}
function roughBg(key) {
  const w = 220;
  const h = 86;
  const d = roughRect(1.5, 1.5, w - 3, h - 3, hash(key), 1.7);
  return `<svg class="ddbg" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true"><path class="fill" d="${d}"></path><path class="s" d="${roughRect(1.5, 1.5, w - 3, h - 3, hash(key) + 11, 2.2)}"></path></svg>`;
}

let SRC = null;
let srcP = null;
function loadSrc() {
  if (srcP) return srcP;
  srcP = (async () => {
    const b64 = document.getElementById("srcb64").textContent.replace(/\s+/g, "");
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
    SRC = JSON.parse(await new Response(stream).text());
  })();
  return srcP;
}

let VIEW = "overview";
let CUR = null;
let CURFILE = null;
const STORE = `rr:${DATA.meta.name}:${DATA.meta.sha}`;

function show(view) {
  VIEW = view;
  document.querySelectorAll("nav button").forEach((b) => b.classList.toggle("on", b.dataset.v === view));
  document.querySelectorAll("main .view").forEach((s) => s.classList.toggle("on", s.id === view));
  if (view === "overview") requestAnimationFrame(drawTM);
  if (view === "graph") drawGraph();
  closeSearch();
}

function packageOf(path) {
  return DATA.packages.find((p) => p.files.includes(path)) || null;
}
function siblings() {
  const pkg = CURFILE ? packageOf(CURFILE) : CUR;
  const files = pkg ? pkg.files.slice() : DATA.files.map((f) => f.path);
  files.sort();
  return files;
}
function relName(path, pkg) {
  if (!pkg || pkg.id === "(root)") return path;
  const prefix = pkg.id + "/";
  return path.startsWith(prefix) ? path.slice(prefix.length) : path.split("/").pop();
}

function drawTM() {
  const el = document.getElementById("tm");
  const W = el.clientWidth;
  const H = el.clientHeight;
  if (!W || !H) return;
  const items = DATA.packages.map((p) => ({ ...p, w: Math.max(1, p.files.length) }));
  items.sort((a, b) => b.w - a.w || a.name.localeCompare(b.name));
  const out = [];
  (function treemap(list, x, y, w, h) {
    if (!list.length || w < 2 || h < 2) return;
    if (list.length === 1) { out.push([list[0], x, y, w, h]); return; }
    const tot = list.reduce((s, i) => s + i.w, 0) || 1;
    let acc = 0;
    let i = 0;
    while (i < list.length - 1 && acc + list[i].w < tot / 2) { acc += list[i].w; i++; }
    if (i === 0) { acc = list[0].w; i = 1; }
    const a = list.slice(0, i);
    const b = list.slice(i);
    const r = acc / tot;
    if (w >= h) { treemap(a, x, y, w * r, h); treemap(b, x + w * r, y, w * (1 - r), h); }
    else { treemap(a, x, y, w, h * r); treemap(b, x, y + h * r, w, h * (1 - r)); }
  })(items, 0, 0, W, H);
  const gap = 7;
  el.innerHTML = out.map(([it, x, y, w, h]) => {
    const tw = Math.max(8, w - gap);
    const th = Math.max(8, h - gap);
    const d1 = roughRect(1, 1, tw - 2, th - 2, hash(it.id), 1.8);
    const d2 = roughRect(1, 1, tw - 2, th - 2, hash(it.id) + 5, 2.3);
    const show = tw > 64 && th > 36;
    const ic = tw > 30 && th > 26;
    const size = Math.max(16, Math.min(42, Math.sqrt(tw * th) / 7));
    return `<button class="tmc" type="button" data-id="${esc(it.id)}" title="${esc(it.name)}" style="left:${x + gap / 2}px;top:${y + gap / 2}px;width:${tw}px;height:${th}px;--rot:${rot(it.id)}deg">
      <svg class="ddbg" viewBox="0 0 ${tw} ${th}" preserveAspectRatio="none" aria-hidden="true"><path class="fill" d="${d1}"></path><path class="s" d="${d2}"></path></svg>
      <span class="ddl">${ic ? icon(it.name, size) : ""}${show ? `<b style="font-size:${Math.max(13, Math.min(28, tw / Math.max(6, it.name.length)))}px">${esc(it.name)}</b>` : ""}</span>
    </button>`;
  }).join("");
}

function crumbs(pkg, file) {
  const home = `${icon("root", 16)}Overview`;
  const mid = pkg ? `${icon(pkg.name, 16)}${esc(pkg.name)}` : "";
  if (!file) {
    return `<div class="crumbs"><a data-go="ov">${home}</a><span class="sep">›</span><b>${mid}</b><span class="sp"></span><input id="mf" class="sk-in" placeholder="Find a file" autocomplete="off"><span class="kh"><kbd>/</kbd> find · <kbd>Esc</kbd> back</span></div>`;
  }
  const base = file.split("/").pop();
  return `<div class="crumbs"><a data-go="ov">${home}</a><span class="sep">›</span><a data-go="mod">${mid}</a><span class="sep">›</span><b>${esc(base)}</b><span class="sp"></span><button type="button" class="sk-btn" data-d="-1">‹ Prev</button><button type="button" class="sk-btn" data-d="1">Next ›</button></div>`;
}

function showModule(pkg) {
  CUR = pkg;
  CURFILE = null;
  const reader = document.getElementById("reader");
  reader.classList.add("modv");
  show("reader");
  const groups = {};
  pkg.files.forEach((path) => {
    const rel = relName(path, pkg);
    const g = rel.includes("/") ? rel.slice(0, rel.lastIndexOf("/")) : "";
    (groups[g] = groups[g] || []).push(path);
  });
  let i = 0;
  const body = Object.keys(groups).sort().map((g) => {
    const cards = groups[g].map((path) => {
      const f = FILE[path];
      const name = path.split("/").pop();
      const blurb = (f && (f.summary || f.doc)) || "";
      const n = i++;
      return `<button class="fcard" type="button" data-p="${esc(path)}" style="--rot:${rot(path)}deg">${roughBg(path + n)}<span class="ft">${icon(name, 18)}<span>${esc(name)}</span></span>${blurb ? `<span class="fd">${esc(blurb)}</span>` : ""}</button>`;
    }).join("");
    return `${g ? `<div class="mgrp">${esc(g)}/</div>` : ""}<div class="mgrid">${cards}</div>`;
  }).join("");
  document.getElementById("center").innerHTML = `${crumbs(pkg, null)}<div class="mh">${icon(pkg.name, 36)}<h2>${esc(pkg.name)}</h2></div>${body}<div class="mnone" hidden>Nothing matches.</div>`;
  const mf = document.getElementById("mf");
  mf.addEventListener("input", () => filterMod(mf.value));
  mf.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      const card = visibleCards()[0];
      if (card) openFile(card.dataset.p);
    }
  });
  markTree(pkg);
}

function visibleCards() {
  return [...document.querySelectorAll("#center .fcard")].filter((c) => !c.hidden);
}
function filterMod(value) {
  const q = value.trim().toLowerCase();
  document.querySelectorAll("#center .fcard").forEach((card) => {
    const f = FILE[card.dataset.p];
    const rel = relName(card.dataset.p, CUR).toLowerCase();
    const blob = `${rel} ${(f.doc || "")} ${(f.summary || "")}`.toLowerCase();
    card.hidden = Boolean(q) && !blob.includes(q) && !fuzzy(q, rel);
  });
  document.querySelectorAll("#center .mgrid").forEach((grid) => {
    const any = [...grid.children].some((c) => !c.hidden);
    grid.hidden = !any;
    const head = grid.previousElementSibling;
    if (head && head.classList.contains("mgrp")) head.hidden = !any;
  });
  const none = document.querySelector("#center .mnone");
  if (none) none.hidden = visibleCards().length > 0;
}

function ghUrl(path, line) {
  if (!DATA.meta.url) return "";
  const rev = DATA.meta.sha || DATA.meta.ref || "HEAD";
  return `${DATA.meta.url}/blob/${rev}/${path}${line ? "#L" + line : ""}`;
}

async function openFile(path, line) {
  const f = FILE[path];
  if (!f) return;
  await loadSrc();
  const pkg = packageOf(path) || CUR;
  CUR = pkg;
  CURFILE = path;
  document.getElementById("reader").classList.remove("modv");
  show("reader");
  const src = (SRC && SRC[path]) || "";
  const slash = path.lastIndexOf("/");
  const head = `<div class="filehead"><h2>${slash >= 0 ? `<span class="pp">${esc(path.slice(0, slash + 1))}</span>` : ""}${esc(path.slice(slash + 1))}</h2>${f.summary ? `<p class="sum">${esc(f.summary)}</p>` : ""}${f.doc ? `<p class="doc">${esc(f.doc)}</p>` : ""}${ghUrl(path) ? `<p class="gh"><a href="${esc(ghUrl(path))}" target="_blank" rel="noreferrer">GitHub</a></p>` : ""}${f.parseError ? `<p class="err">${esc(f.parseError)}</p>` : ""}</div>`;
  const diagrams = (f.diagrams || []).map((d) => `<div class="dblock"><h3 data-line="${d.line || ""}">${esc(d.title)}${d.caption ? `<span class="cap">${esc(d.caption)}</span>` : ""}</h3><div class="lsvgw"><button type="button" class="fbtn" title="Focus">Focus</button>${d.svg}</div></div>`).join("");
  const code = `<h3 class="sec">Source</h3><pre class="code" id="code">${renderCode(src, f.language)}</pre>`;
  document.getElementById("center").innerHTML = crumbs(pkg, path) + head + diagrams + code;
  document.getElementById("right").innerHTML = outlineHTML(f);
  const sibs = siblings();
  const idx = sibs.indexOf(path);
  document.querySelectorAll("#center button[data-d]").forEach((b) => {
    const dest = sibs[idx + Number(b.dataset.d)];
    b.disabled = !dest;
  });
  focusTree(path);
  try { localStorage.setItem(STORE, path); } catch (e) { /* private mode */ }
  if (line) requestAnimationFrame(() => goLine(line));
}

function outlineHTML(f) {
  const classes = f.symbols.filter((s) => s.kind === "class");
  const fns = f.symbols.filter((s) => s.kind === "function" || s.kind === "heading");
  const methods = f.symbols.filter((s) => s.kind === "method");
  const classBlock = classes.map((c) => {
    const kids = methods.filter((m) => m.parent === c.name).map((m) => `<div class="item meth" data-line="${m.line}" title="${esc(m.sig || "")}">${esc(m.name)}</div>`).join("");
    const bases = c.bases && c.bases.length ? ` <span class="cap">${esc(c.bases.join(", "))}</span>` : "";
    return `<div class="item" data-line="${c.line}">${esc(c.name)}${bases}</div>${kids}`;
  }).join("");
  const fnBlock = fns.map((s) => `<div class="item" data-line="${s.line}">${esc(s.name)}</div>`).join("");
  const imports = (f.imports || []).map((imp) => {
    if (imp.internal && imp.target) {
      const label = imp.names && imp.names.length ? `${imp.module} · ${imp.names.join(", ")}` : imp.module;
      return `<div class="li" data-p="${esc(imp.target)}">${esc(label)}</div>`;
    }
    const label = imp.names && imp.names.length ? `${imp.module} · ${imp.names.join(", ")}` : imp.module;
    return `<div class="li">${esc(label)}</div>`;
  }).join("");
  const inbound = (f.importedBy || []).map((p) => `<div class="li" data-p="${esc(p)}">${esc(p)}</div>`).join("");
  return `<h3>Outline</h3>${classBlock || fnBlock ? classBlock + fnBlock : '<div class="none">none</div>'}<h3>Imports</h3>${imports || '<div class="none">none</div>'}<h3>Imported by</h3>${inbound || '<div class="none">none</div>'}`;
}

function goLine(n) {
  const el = document.querySelector(`#code .L[data-n="${n}"]`);
  if (!el) return;
  document.querySelectorAll("#code .L.hl").forEach((row) => row.classList.remove("hl"));
  el.classList.add("hl");
  const center = document.getElementById("center");
  const top = el.getBoundingClientRect().top - center.getBoundingClientRect().top + center.scrollTop - center.clientHeight / 3;
  center.scrollTo({ top: Math.max(0, top), behavior: "smooth" });
}
function step(d) {
  if (!CURFILE) return;
  const files = siblings();
  const next = files[files.indexOf(CURFILE) + d];
  if (next) openFile(next);
}

const KW = new Set("and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield False None True".split(" "));
function tokenize(src, lang) {
  if (lang === "markdown") return mdTokens(src);
  if (lang === "python") return pyTokens(src);
  return genericTokens(src, lang);
}
function pyTokens(src) {
  const out = [];
  let i = 0;
  const n = src.length;
  while (i < n) {
    const c = src[i];
    if (c === "#") {
      let j = i + 1;
      while (j < n && src[j] !== "\n") j++;
      out.push(["cm", src.slice(i, j)]);
      i = j;
      continue;
    }
    if (c === "\n") { out.push(["txt", "\n"]); i++; continue; }
    let k = i;
    let prefix = "";
    if (/[rRbBuUfF]/.test(c)) {
      while (k < n && prefix.length < 3 && /[rRbBuUfF]/.test(src[k])) { prefix += src[k]; k++; }
      if (src[k] !== '"' && src[k] !== "'") prefix = "";
    }
    if (prefix || c === '"' || c === "'") {
      const start = prefix ? k : i;
      const qch = src[start];
      const triple = src.startsWith(qch + qch + qch, start);
      const q = triple ? qch + qch + qch : qch;
      let j = start + q.length;
      while (j < n) {
        if (src[j] === "\\") { j += 2; continue; }
        if (src.startsWith(q, j)) { j += q.length; break; }
        j++;
      }
      out.push(["st", src.slice(i, j)]);
      i = j;
      continue;
    }
    if (c >= "0" && c <= "9") {
      let j = i + 1;
      while (j < n && /[0-9a-fA-FxXoObB_.]/.test(src[j])) j++;
      out.push(["nu", src.slice(i, j)]);
      i = j;
      continue;
    }
    if (c === "@") {
      let j = i + 1;
      while (j < n && /[A-Za-z0-9_.]/.test(src[j])) j++;
      out.push(["dc", src.slice(i, j)]);
      i = j;
      continue;
    }
    if (/[A-Za-z_]/.test(c)) {
      let j = i + 1;
      while (j < n && /[A-Za-z0-9_]/.test(src[j])) j++;
      const word = src.slice(i, j);
      let kind = "txt";
      if (KW.has(word)) kind = "kw";
      else if (src[j] === "(") kind = "fn";
      out.push([kind, word]);
      i = j;
      continue;
    }
    out.push(["txt", c]);
    i++;
  }
  return out;
}
function genericTokens(src, lang) {
  const hash = lang === "shell" || lang === "yaml" || lang === "toml" || lang === "ruby" || lang === "r" || lang === "elixir";
  const out = [];
  let i = 0;
  const n = src.length;
  while (i < n) {
    const c = src[i];
    if ((hash && c === "#") || (!hash && c === "/" && src[i + 1] === "/")) {
      let j = i + 1;
      while (j < n && src[j] !== "\n") j++;
      out.push(["cm", src.slice(i, j)]);
      i = j;
      continue;
    }
    if (!hash && c === "/" && src[i + 1] === "*") {
      let j = src.indexOf("*/", i + 2);
      j = j < 0 ? n : j + 2;
      out.push(["cm", src.slice(i, j)]);
      i = j;
      continue;
    }
    if (c === '"' || c === "'" || c === "`") {
      let j = i + 1;
      while (j < n && src[j] !== "\n") {
        if (src[j] === "\\") { j += 2; continue; }
        if (src[j] === c) { j++; break; }
        j++;
      }
      out.push(["st", src.slice(i, j)]);
      i = j;
      continue;
    }
    if (c === "\n") { out.push(["txt", "\n"]); i++; continue; }
    out.push(["txt", c]);
    i++;
  }
  return out;
}
function mdTokens(src) {
  const out = [];
  src.split("\n").forEach((line, idx) => {
    if (idx) out.push(["txt", "\n"]);
    if (/^#{1,6}\s/.test(line)) out.push(["dc", line]);
    else if (/^\s*```/.test(line)) out.push(["kw", line]);
    else out.push(["txt", line]);
  });
  return out;
}
function renderCode(src, lang) {
  const tokens = tokenize(src, lang);
  let line = 1;
  let buf = [];
  const rows = [];
  const flush = () => {
    rows.push(`<span class="L" data-n="${line}"><span class="ln">${line}</span>${buf.join("") || " "}</span>`);
    buf = [];
  };
  tokens.forEach(([kind, text]) => {
    const parts = text.split("\n");
    parts.forEach((part, idx) => {
      if (part) buf.push(kind === "txt" ? esc(part) : `<span class="${kind}">${esc(part)}</span>`);
      if (idx < parts.length - 1) { flush(); line++; }
    });
  });
  flush();
  return rows.join("");
}

function buildTree() {
  const root = { children: {} };
  DATA.files.forEach((f) => {
    const parts = f.path.split("/");
    let node = root;
    parts.forEach((part, i) => {
      node.children[part] = node.children[part] || { children: {} };
      node = node.children[part];
      if (i === parts.length - 1) node.path = f.path;
    });
  });
  const html = (node, depth) => Object.keys(node.children).sort((a, b) => {
    const af = node.children[a].path && !Object.keys(node.children[a].children).length ? 1 : 0;
    const bf = node.children[b].path && !Object.keys(node.children[b].children).length ? 1 : 0;
    return af - bf || a.localeCompare(b);
  }).map((name) => {
    const child = node.children[name];
    const leaf = child.path && !Object.keys(child.children).length;
    if (leaf) return `<div class="tn" data-p="${esc(child.path)}" style="padding-left:${depth * 12 + 4}px">${esc(name)}</div>`;
    return `<details${depth < 1 ? " open" : ""}><summary class="dir" style="padding-left:${depth * 12}px">${esc(name)}</summary>${html(child, depth + 1)}</details>`;
  }).join("");
  document.getElementById("tree").innerHTML = `<div class="tfw"><input id="tf" class="sk-in" placeholder="Filter files" autocomplete="off"></div>` + html(root, 0);
  const tf = document.getElementById("tf");
  tf.addEventListener("input", () => filterTree(tf.value));
  tf.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      const hit = [...document.querySelectorAll("#tree .tn")].find((el) => !el.hidden);
      if (hit) openFile(hit.dataset.p);
    }
  });
}
function filterTree(value) {
  const q = value.trim().toLowerCase();
  document.querySelectorAll("#tree .tn").forEach((el) => {
    el.hidden = Boolean(q) && !fuzzy(q, el.dataset.p.toLowerCase());
  });
  [...document.querySelectorAll("#tree details")].reverse().forEach((d) => {
    const any = [...d.querySelectorAll(".tn")].some((el) => !el.hidden);
    d.hidden = !any;
    if (q && any) d.open = true;
  });
}
function fuzzy(q, s) {
  if (s.includes(q)) return true;
  let j = 0;
  for (const c of s) if (c === q[j]) j++;
  return j === q.length;
}
function focusTree(path) {
  const el = document.querySelector(`#tree .tn[data-p="${CSS.escape(path)}"]`);
  document.querySelectorAll("#tree .tn.sel").forEach((n) => n.classList.remove("sel"));
  if (!el) return;
  let p = el.parentElement;
  while (p && p.id !== "tree") {
    if (p.tagName === "DETAILS") p.open = true;
    p = p.parentElement;
  }
  el.classList.add("sel");
  el.scrollIntoView({ block: "nearest" });
}
function markTree(pkg) {
  document.querySelectorAll("#tree .tn.sel").forEach((n) => n.classList.remove("sel"));
  if (!pkg || !pkg.files.length) return;
  focusTree(pkg.files[0]);
  document.querySelectorAll("#tree .tn.sel").forEach((n) => n.classList.remove("sel"));
}

function score(q, text) {
  const s = text.toLowerCase();
  if (!s) return 0;
  if (s === q) return 100;
  if (s.startsWith(q)) return 80;
  const at = s.indexOf(q);
  if (at >= 0) return 60 - Math.min(at, 20);
  let j = 0;
  let gaps = 0;
  for (const c of s) {
    if (c === q[j]) j++;
    else if (j) gaps++;
  }
  return j === q.length ? Math.max(1, 30 - gaps) : 0;
}
function searchHits(raw) {
  const q = raw.trim().toLowerCase();
  if (!q) return [];
  const hits = [];
  DATA.files.forEach((f) => {
    const ps = score(q, f.path);
    const ds = score(q, f.doc || "") * 0.6;
    const best = Math.max(ps, ds);
    if (best) hits.push({ kind: "file", name: f.path.split("/").pop(), path: f.path, line: 1, where: f.path, score: best + 5 });
    f.symbols.forEach((s) => {
      const label = s.parent ? `${s.parent}.${s.name}` : s.name;
      const sc = Math.max(score(q, s.name), score(q, label), score(q, s.doc || "") * 0.5);
      if (sc) hits.push({ kind: s.kind === "heading" ? "note" : s.kind, name: label, path: f.path, line: s.line, where: f.path, score: sc });
    });
  });
  hits.sort((a, b) => b.score - a.score || a.path.localeCompare(b.path));
  return hits.slice(0, 40);
}
let searchIndex = -1;
function renderSearch(hits) {
  const box = document.getElementById("sr");
  if (!hits.length) { box.style.display = "none"; box.innerHTML = ""; searchIndex = -1; return; }
  box.style.display = "block";
  box.innerHTML = hits.map((h, i) => `<div class="hit${i === searchIndex ? " on" : ""}" data-i="${i}" data-p="${esc(h.path)}" data-line="${h.line}"><span class="k">${esc(h.kind)}</span>${esc(h.name)}<span class="where">${esc(h.where)}</span></div>`).join("");
  box._hits = hits;
}
function closeSearch() {
  const box = document.getElementById("sr");
  box.style.display = "none";
  searchIndex = -1;
}
document.getElementById("q").addEventListener("input", (e) => {
  searchIndex = 0;
  renderSearch(searchHits(e.target.value));
});
document.getElementById("q").addEventListener("keydown", (e) => {
  const box = document.getElementById("sr");
  const hits = box._hits || [];
  if (e.key === "ArrowDown" || e.key === "ArrowUp") {
    if (!hits.length) return;
    e.preventDefault();
    searchIndex = e.key === "ArrowDown" ? Math.min(hits.length - 1, searchIndex + 1) : Math.max(0, searchIndex - 1);
    renderSearch(hits);
  } else if (e.key === "Enter" && hits.length) {
    e.preventDefault();
    const h = hits[Math.max(0, searchIndex)];
    closeSearch();
    openFile(h.path, h.line);
  }
});
document.getElementById("sr").addEventListener("click", (e) => {
  const hit = e.target.closest(".hit");
  if (!hit) return;
  closeSearch();
  openFile(hit.dataset.p, Number(hit.dataset.line || 1));
});

function openPkg(id) {
  const pkg = DATA.packages.find((p) => p.id === id);
  if (!pkg) return;
  showModule(pkg);
}

document.getElementById("overview").addEventListener("click", (e) => {
  const cell = e.target.closest(".tmc");
  if (cell) openPkg(cell.dataset.id);
});
document.querySelectorAll("nav button").forEach((b) => b.addEventListener("click", () => {
  const v = b.dataset.v;
  if (v === "reader") {
    if (CURFILE) openFile(CURFILE);
    else if (CUR) showModule(CUR);
    else if (DATA.packages[0]) openPkg(DATA.packages[0].id);
    else show("reader");
    return;
  }
  if (v === "overview") { CURFILE = null; show("overview"); }
  else show(v);
}));
document.getElementById("tree").addEventListener("click", (e) => {
  const row = e.target.closest(".tn");
  if (row && row.dataset.p) openFile(row.dataset.p);
});
document.getElementById("center").addEventListener("click", (e) => {
  const card = e.target.closest(".fcard");
  if (card) { openFile(card.dataset.p); return; }
  const go = e.target.closest("[data-go]");
  if (go) {
    if (go.dataset.go === "ov") { CURFILE = null; show("overview"); }
    else if (CUR) showModule(CUR);
    return;
  }
  const move = e.target.closest("button[data-d]");
  if (move) { step(Number(move.dataset.d)); return; }
  const focusBtn = e.target.closest(".fbtn");
  if (focusBtn) {
    const svg = focusBtn.parentElement.querySelector("svg.diagram");
    const title = focusBtn.closest(".dblock").querySelector("h3").childNodes[0].textContent || "";
    openFocus(svg, title);
    return;
  }
  const node = e.target.closest("g.node");
  if (node && node.dataset.line) { goLine(Number(node.dataset.line)); return; }
  const head = e.target.closest("h3[data-line]");
  if (head && head.dataset.line) goLine(Number(head.dataset.line));
});
document.getElementById("right").addEventListener("click", (e) => {
  const line = e.target.closest("[data-line]");
  if (line && line.dataset.line) { goLine(Number(line.dataset.line)); return; }
  const link = e.target.closest("[data-p]");
  if (link && link.dataset.p) openFile(link.dataset.p);
});

function drawGraph() {
  const host = document.getElementById("graph");
  const files = DATA.files;
  const useFiles = files.length <= 40;
  let nodes;
  let edges = [];
  if (useFiles) {
    nodes = files.map((f) => ({ id: f.path, name: f.path.split("/").pop(), tip: f.path }));
    const ids = new Set(nodes.map((n) => n.id));
    files.forEach((f) => {
      const targets = new Set();
      (f.imports || []).forEach((imp) => {
        if (imp.target) targets.add(imp.target);
        (imp.nameTargets || []).forEach((pair) => targets.add(pair[1]));
      });
      targets.forEach((t) => { if (t !== f.path && ids.has(t)) edges.push([f.path, t]); });
    });
  } else {
    const owner = {};
    DATA.packages.forEach((p) => p.files.forEach((path) => { owner[path] = p.id; }));
    nodes = DATA.packages.map((p) => ({ id: p.id, name: p.name, tip: p.name }));
    const ids = new Set(nodes.map((n) => n.id));
    files.forEach((f) => {
      const from = owner[f.path];
      if (!from) return;
      (f.imports || []).forEach((imp) => {
        const t = imp.target && owner[imp.target];
        if (t && t !== from && ids.has(t)) edges.push([from, t]);
      });
    });
  }
  const seen = new Set();
  edges = edges.filter(([a, b]) => {
    const k = a + "→" + b;
    if (seen.has(k)) return false;
    seen.add(k);
    return true;
  });
  const n = Math.max(nodes.length, 1);
  const size = Math.max(640, 180 + n * 36);
  const cx = size / 2;
  const cy = size / 2;
  const radius = Math.max(120, size * 0.34);
  const pos = {};
  nodes.forEach((node, i) => {
    const a = (i / n) * Math.PI * 2 - Math.PI / 2;
    pos[node.id] = [cx + Math.cos(a) * radius, cy + Math.sin(a) * radius];
  });
  const parts = [`<svg class="diagram graph" viewBox="0 0 ${size} ${size}" width="${size}" height="${size}">`];
  edges.forEach(([a, b]) => {
    const [x1, y1] = pos[a];
    const [x2, y2] = pos[b];
    const mx = (x1 + x2) / 2;
    const my = (y1 + y2) / 2;
    parts.push(`<path class="edge" d="M${x1.toFixed(1)} ${y1.toFixed(1)} Q${(mx + (hash(a + b) % 30 - 15)).toFixed(1)} ${(my + (hash(b + a) % 30 - 15)).toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}"/>`);
  });
  nodes.forEach((node) => {
    const [x, y] = pos[node.id];
    const w = Math.max(96, Math.min(180, 24 + node.name.length * 9));
    const h = 42;
    const d = roughRect(x - w / 2, y - h / 2, w, h, hash(node.id), 1.6);
    parts.push(`<g class="node" data-path="${esc(node.id)}"><title>${esc(node.tip)}</title><path class="fill" d="${d}"></path><path class="stroke" d="${roughRect(x - w / 2, y - h / 2, w, h, hash(node.id) + 3, 2)}"></path><text class="nl" x="${x.toFixed(1)}" y="${(y + 5).toFixed(1)}" text-anchor="middle">${esc(node.name)}</text></g>`);
  });
  parts.push("</svg>");
  host.innerHTML = `<div id="gsvgwrap">${parts.join("")}</div><div id="ginfo"><h3>Imports</h3><div class="none">Click a module.</div></div>`;
}
document.getElementById("graph").addEventListener("click", (e) => {
  const g = e.target.closest("g.node");
  if (!g || !g.dataset.path) return;
  document.querySelectorAll("#graph g.node").forEach((n) => n.classList.remove("on"));
  g.classList.add("on");
  const id = g.dataset.path;
  const file = FILE[id];
  const info = document.getElementById("ginfo");
  if (file) {
    const out = (file.imports || []).filter((imp) => imp.internal && imp.target).map((imp) => `<div class="li" data-p="${esc(imp.target)}">${esc(imp.module || imp.target)}</div>`).join("");
    const inc = (file.importedBy || []).map((p) => `<div class="li" data-p="${esc(p)}">${esc(p.split("/").pop())}</div>`).join("");
    info.innerHTML = `<h3>${esc(file.path.split("/").pop())}</h3><div class="cap">${esc(file.path)}</div><h3>Out</h3>${out || '<div class="none">none</div>'}<h3>In</h3>${inc || '<div class="none">none</div>'}`;
  } else {
    const pkg = DATA.packages.find((p) => p.id === id);
    info.innerHTML = `<h3>${esc(pkg ? pkg.name : id)}</h3>` + (pkg ? pkg.files.map((p) => `<div class="li" data-p="${esc(p)}">${esc(p.split("/").pop())}</div>`).join("") : "");
  }
});
document.getElementById("graph").addEventListener("dblclick", (e) => {
  const row = e.target.closest("[data-p], g.node");
  const path = row && (row.dataset.p || row.dataset.path);
  if (path && FILE[path]) openFile(path);
});
document.getElementById("graph").addEventListener("click", (e) => {
  const row = e.target.closest("#ginfo [data-p]");
  if (row) openFile(row.dataset.p);
});

const fov = document.getElementById("fov");
const stage = fov.querySelector(".fst");
const inner = fov.querySelector(".fin");
const zoomLabel = fov.querySelector(".fz");
let scale = 1;
let panX = 0;
let panY = 0;
let natW = 1;
let natH = 1;
function applyFocus() {
  inner.style.transform = `translate(${panX}px, ${panY}px) scale(${scale})`;
  zoomLabel.textContent = Math.round(scale * 100) + "%";
}
function fitFocus() {
  const r = stage.getBoundingClientRect();
  const pad = 48;
  scale = Math.max(0.1, Math.min(4, Math.min((r.width - pad) / natW, (r.height - pad) / natH)));
  panX = (r.width - natW * scale) / 2;
  panY = (r.height - natH * scale) / 2;
  applyFocus();
}
function zoomAt(factor, cx, cy) {
  const next = Math.max(0.1, Math.min(12, scale * factor));
  const k = next / scale;
  panX = cx - (cx - panX) * k;
  panY = cy - (cy - panY) * k;
  scale = next;
  applyFocus();
}
function openFocus(svg, title) {
  if (!svg) return;
  const box = (svg.getAttribute("viewBox") || "").split(/[\s,]+/).map(Number);
  natW = box[2] || svg.getBoundingClientRect().width || 400;
  natH = box[3] || svg.getBoundingClientRect().height || 300;
  const clone = svg.cloneNode(true);
  clone.setAttribute("width", natW);
  clone.setAttribute("height", natH);
  inner.innerHTML = "";
  inner.appendChild(clone);
  fov.querySelector(".ft").textContent = title || "Diagram";
  fov.classList.add("on");
  requestAnimationFrame(fitFocus);
}
function closeFocus() {
  fov.classList.remove("on");
  inner.innerHTML = "";
}
fov.querySelector(".fbar").addEventListener("click", (e) => {
  const btn = e.target.closest("button");
  if (!btn) return;
  const act = btn.dataset.a;
  const r = stage.getBoundingClientRect();
  if (act === "close") closeFocus();
  else if (act === "fit") fitFocus();
  else if (act === "in") zoomAt(1.25, r.width / 2, r.height / 2);
  else if (act === "out") zoomAt(0.8, r.width / 2, r.height / 2);
});
stage.addEventListener("wheel", (e) => {
  if (!fov.classList.contains("on")) return;
  e.preventDefault();
  const r = stage.getBoundingClientRect();
  zoomAt(Math.exp(-e.deltaY * 0.0015), e.clientX - r.left, e.clientY - r.top);
}, { passive: false });
let drag = null;
stage.addEventListener("pointerdown", (e) => {
  if (e.target.closest("g.node")) return;
  drag = { x: e.clientX, y: e.clientY, panX, panY, id: e.pointerId };
  stage.classList.add("drag");
  stage.setPointerCapture(e.pointerId);
});
stage.addEventListener("pointermove", (e) => {
  if (!drag || drag.id !== e.pointerId) return;
  panX = drag.panX + (e.clientX - drag.x);
  panY = drag.panY + (e.clientY - drag.y);
  applyFocus();
});
function endDrag(e) {
  if (drag && drag.id === e.pointerId) { drag = null; stage.classList.remove("drag"); }
}
stage.addEventListener("pointerup", endDrag);
stage.addEventListener("pointercancel", endDrag);
inner.addEventListener("click", (e) => {
  const node = e.target.closest("g.node");
  if (!node || !node.dataset.line) return;
  const line = Number(node.dataset.line);
  closeFocus();
  if (line) goLine(line);
});
window.addEventListener("keydown", (e) => {
  if (!fov.classList.contains("on")) return;
  if (e.key === "Escape") closeFocus();
  else if (e.key === "+" || e.key === "=") zoomAt(1.25, stage.clientWidth / 2, stage.clientHeight / 2);
  else if (e.key === "-" || e.key === "_") zoomAt(0.8, stage.clientWidth / 2, stage.clientHeight / 2);
  else if (e.key === "0") fitFocus();
  else return;
  e.preventDefault();
  e.stopImmediatePropagation();
}, true);

document.addEventListener("keydown", (e) => {
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  const t = e.target;
  const typing = t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.isContentEditable);
  if (e.key === "Escape") {
    if (document.getElementById("sr").style.display === "block") { closeSearch(); return; }
    if (typing) {
      if (t.value) { t.value = ""; t.dispatchEvent(new Event("input")); }
      else t.blur();
      return;
    }
    if (VIEW === "reader" && CURFILE && CUR) showModule(CUR);
    else if (VIEW !== "overview") show("overview");
    return;
  }
  if (typing) return;
  if (e.key === "/") {
    e.preventDefault();
    const box = VIEW === "reader" && !CURFILE ? document.getElementById("mf") : VIEW === "reader" ? document.getElementById("tf") : document.getElementById("q");
    if (box) { box.focus(); box.select && box.select(); }
    return;
  }
  if (VIEW === "reader" && CURFILE && (e.key === "[" || e.key === "]" || e.key === "ArrowLeft" || e.key === "ArrowRight")) {
    e.preventDefault();
    step(e.key === "[" || e.key === "ArrowLeft" ? -1 : 1);
  } else if (VIEW === "reader" && !CURFILE && /^Arrow/.test(e.key)) {
    const cards = visibleCards();
    if (!cards.length) return;
    e.preventDefault();
    const i = cards.indexOf(document.activeElement);
    const d = e.key === "ArrowRight" || e.key === "ArrowDown" ? 1 : -1;
    const next = cards[i < 0 ? 0 : Math.max(0, Math.min(cards.length - 1, i + d))];
    if (next) next.focus();
  }
});

document.getElementById("theme").addEventListener("click", () => {
  const root = document.documentElement;
  const next = root.dataset.theme === "light" ? "dark" : "light";
  root.dataset.theme = next;
  document.getElementById("theme").textContent = next === "light" ? "Dark" : "Light";
  try { localStorage.setItem("rr-theme", next); } catch (e) { /* ignore */ }
});
(function initTheme() {
  let saved = null;
  try { saved = localStorage.getItem("rr-theme"); } catch (e) { /* ignore */ }
  if (saved === "light" || saved === "dark") document.documentElement.dataset.theme = saved;
  document.getElementById("theme").textContent = document.documentElement.dataset.theme === "light" ? "Dark" : "Light";
})();

function metaLine() {
  const m = DATA.meta;
  const bits = [];
  if (m.url) bits.push(`<a href="${esc(m.url)}">${esc(m.url.replace(/^https:\/\/github.com\//, ""))}</a>`);
  if (m.ref) bits.push(esc(m.ref));
  if (m.sha) bits.push(`<span title="${esc(m.sha)}">${esc(m.sha.slice(0, 7))}</span>`);
  if (m.omitted) bits.push(`${DATA.files.length} shown, ${m.omitted} left out`);
  let cont = "";
  try { cont = localStorage.getItem(STORE) || ""; } catch (e) { /* ignore */ }
  if (cont && FILE[cont]) bits.push(`<a href="#" id="cont">Continue ${esc(cont.split("/").pop())}</a>`);
  document.getElementById("meta").innerHTML = bits.join(" · ");
  const link = document.getElementById("cont");
  if (link) link.addEventListener("click", (e) => { e.preventDefault(); openFile(cont); });
}

document.addEventListener("click", (e) => {
  if (!e.target.closest("#sr") && e.target.id !== "q") closeSearch();
});

buildTree();
metaLine();
loadSrc();
drawTM();
addEventListener("resize", drawTM);
