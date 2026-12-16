(function () {
  "use strict";
  document.documentElement.classList.remove("no-js");

  const data = window.__RL_FOUNDRY_DATA__ || {};
  const live = window.__LYDIUS_LIVE__ || {};
  const brand = data.brand || {};
  const catalog = data.catalog || { products: [] };
  const leaderboard = data.leaderboard || { entries: [] };
  const charts = data.charts || {};
  const rwMap = data.real_world_usability || {};
  const ggufMap = data.gguf_parity || {};
  const evalMetaMap = data.eval_meta || {};
  const vs = brand.visual_signature || {};
  const page = document.body.dataset.page || "home";

  /* ---------- Safe helpers ---------- */
  const HEX_RE = /^#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?(?:[0-9a-fA-F]{2})?$/;
  const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
  function esc(val) {
    return String(val ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }
  function safeHex(val, fallback) { const s = String(val || "").trim(); return HEX_RE.test(s) ? s : fallback; }
  function safeEmail(email) {
    const s = String(email || "").trim();
    if (!s || s.includes("example.org") || s.includes("your-org")) return null;
    return EMAIL_RE.test(s) ? s : null;
  }
  function safeHref(url) {
    const raw = String(url || "").trim();
    if (!raw || raw.includes("example.org") || raw.includes("your-org")) return null;
    try { const u = new URL(raw); return u.protocol === "https:" || u.protocol === "http:" ? u.href : null; } catch (_) { return null; }
  }
  function safeRelPath(path) {
    const raw = String(path || "").trim();
    if (!raw || raw.includes("..") || !/^[a-zA-Z0-9._/-]+$/.test(raw)) return null;
    return raw;
  }
  function num(val, fallback) {
    if (val === null || val === undefined || typeof val === "boolean") return fallback;
    const n = Number(val);
    return Number.isFinite(n) ? n : fallback;
  }
  function pct(v, digits) {
    const d = digits ?? 1, p = Math.pow(10, d);
    return (Math.round((num(v, 0) * 100 + 1e-9) * p) / p).toFixed(d) + "%";
  }

  const colors = {
    bg: safeHex(vs.bg, "#0B0807"), border: safeHex(vs.border, "#3D2723"), grid: safeHex(vs.grid, "#2C1E1B"),
    text: safeHex(vs.text, "#F2E7D4"), muted: safeHex(vs.muted, "#A8957F"), gold: safeHex(vs.gold, "#E8BA4E"),
    goldDim: safeHex(vs.gold_dim, "#916E32"), steel: safeHex(vs.steel, "#A89480"), success: safeHex(vs.success, "#47B881"),
    danger: safeHex(vs.danger, "#E05A47"), cin: safeHex(vs.cinnabar, "#842119"),
  };
  const contactEmail = safeEmail(brand.contact_email) || "hello@lydius.ai";

  function copyText(txt, onDone) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(txt).then(onDone, () => fallbackCopy(txt, onDone));
    } else {
      fallbackCopy(txt, onDone);
    }
  }
  function fallbackCopy(txt, onDone) {
    const ta = document.createElement("textarea");
    ta.value = txt;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand("copy"); } catch (_) {}
    document.body.removeChild(ta);
    if (onDone) onDone();
  }

  /* ---------- Shared chrome ---------- */
  function shared() {
    const nav = document.getElementById("nav");
    if (nav && page === "home") {
      const onScroll = () => nav.classList.toggle("solid", window.scrollY > window.innerHeight * 0.55);
      window.addEventListener("scroll", onScroll, { passive: true });
      onScroll();
    }
    if (contactEmail) {
      document.querySelectorAll("[data-email]").forEach((a) => { a.href = "mailto:" + contactEmail; a.textContent = contactEmail; });
    }
    const ent = document.getElementById("footer-entity");
    if (ent && brand.legal_entity) {
      ent.textContent = `${brand.studio_name || "Lydius"} is operated by ${brand.legal_entity}${brand.location ? ", " + brand.location : ""}.`;
    }
    const ch = document.getElementById("footer-channels");
    if (ch) {
      const c = brand.channels || {};
      const list = [["GitHub", c.github || brand.github_org], ["Hugging Face", c.huggingface || brand.huggingface_org], ["X", c.x], ["Reddit", c.reddit], ["LinkedIn", c.linkedin], ["Prime Intellect", c.prime_intellect]];
      ch.innerHTML = list.map(([n, u]) => { const h = safeHref(u); return h ? `<a href="${esc(h)}" target="_blank" rel="noopener noreferrer">${esc(n)}</a>` : ""; }).join("");
    }
    const reveals = document.querySelectorAll(".reveal");
    if ("IntersectionObserver" in window) {
      const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } }), { threshold: 0.12 });
      reveals.forEach((el) => io.observe(el));
    } else {
      reveals.forEach((el) => el.classList.add("in"));
    }
    document.querySelectorAll("[data-copy-target]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const pre = document.getElementById(btn.dataset.copyTarget);
        if (!pre) return;
        copyText(pre.textContent || "", () => {
          const prev = btn.textContent;
          btn.textContent = "Copied";
          setTimeout(() => { btn.textContent = prev; }, 1600);
        });
      });
    });
  }

  /* ---------- In-Page Brief Composer Modal ---------- */
  function briefComposer() {
    const rawList = Array.isArray(brand.request_templates) && brand.request_templates.length ? brand.request_templates : [
      {
        id: "custom-scope",
        title: "Custom Engineering Scope",
        audience: "AI Labs & Engineering Teams",
        subject: "[Lydius Scope] Technical Brief",
        body_template: "Hi Lydius team,\n\nHere is the evaluation or post-training problem we are scoping:\n\n1. Workflow / target task:\n2. Current models & stack:\n3. Constraints (compute, privacy, timeline):\n4. Desired deliverable:\n",
      },
    ];

    const tplEl = document.getElementById("templates");
    if (tplEl) {
      tplEl.innerHTML = rawList.map((t) => `
        <button type="button" class="tpl-btn" data-open-brief="${esc(t.id)}">
          <span><b>${esc(t.title)}</b><small>${esc(t.audience || "")}</small></span>
          <span class="arr">Compose →</span>
        </button>`).join("");
    }

    const back = document.createElement("div");
    back.className = "modal-backdrop";
    back.id = "brief-backdrop";
    back.hidden = true;
    back.innerHTML = `
      <div class="brief-modal" role="dialog" aria-modal="true" aria-labelledby="bm-title">
        <div class="m-top">
          <div>
            <div class="eyebrow">Technical Brief</div>
            <h3 id="bm-title">Start a conversation</h3>
          </div>
          <button type="button" class="m-close" id="bm-close" aria-label="Close">Esc</button>
        </div>
        <label for="bm-tpl">Engagement scope</label>
        <select id="bm-tpl">${rawList.map((t) => `<option value="${esc(t.id)}">${esc(t.title)}</option>`).join("")}</select>
        <label for="bm-sub">Subject</label>
        <input id="bm-sub" type="text" />
        <label for="bm-body">Brief (edit directly before copying or opening mail)</label>
        <textarea id="bm-body"></textarea>
        <div class="m-actions">
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <button type="button" class="btn gold sm" id="bm-copy">Copy brief + email</button>
            <a class="btn ghost sm mono" id="bm-gmail" href="#" target="_blank" rel="noopener noreferrer">Open in Gmail</a>
            <a class="btn ghost sm mono" id="bm-mailto" href="#">Mail app</a>
          </div>
          <span class="m-status" id="bm-status" aria-live="polite"></span>
        </div>
      </div>`;
    document.body.appendChild(back);

    const sel = document.getElementById("bm-tpl");
    const subIn = document.getElementById("bm-sub");
    const bodyIn = document.getElementById("bm-body");
    const gmailA = document.getElementById("bm-gmail");
    const mailtoA = document.getElementById("bm-mailto");
    const statusEl = document.getElementById("bm-status");
    let lastTrigger = null;

    function syncLinks() {
      const su = encodeURIComponent(subIn.value || "");
      const bd = encodeURIComponent(bodyIn.value || "");
      mailtoA.href = `mailto:${contactEmail}?subject=${su}&body=${bd}`;
      gmailA.href = `https://mail.google.com/mail/?view=cm&fs=1&to=${encodeURIComponent(contactEmail)}&su=${su}&body=${bd}`;
    }
    function pickTemplate(id) {
      const t = rawList.find((x) => x.id === id) || rawList[0];
      sel.value = t.id;
      subIn.value = t.subject || `[Lydius Scope] ${t.title}`;
      bodyIn.value = t.body_template || "";
      statusEl.textContent = "";
      syncLinks();
    }
    function openModal(id, trigger) {
      lastTrigger = trigger || null;
      pickTemplate(id);
      back.hidden = false;
      bodyIn.focus();
    }
    function closeModal() {
      back.hidden = true;
      if (lastTrigger && lastTrigger.focus) lastTrigger.focus();
    }

    sel.addEventListener("change", () => pickTemplate(sel.value));
    subIn.addEventListener("input", syncLinks);
    bodyIn.addEventListener("input", syncLinks);
    document.getElementById("bm-close").addEventListener("click", closeModal);
    back.addEventListener("click", (e) => { if (e.target === back) closeModal(); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !back.hidden) closeModal(); });
    document.getElementById("bm-copy").addEventListener("click", () => {
      const payload = `To: ${contactEmail}\nSubject: ${subIn.value}\n\n${bodyIn.value}`;
      copyText(payload, () => { statusEl.textContent = `Copied (${contactEmail})`; });
    });
    document.querySelectorAll("[data-open-brief]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.preventDefault();
        openModal(btn.getAttribute("data-open-brief") || rawList[0].id, btn);
      });
    });
  }

  /* ---------- Leaderboard & Research helpers ---------- */
  const isOracle = (r) => String(r.model_id || "").toLowerCase().includes("oracle");
  const isBaseline = (r) => String(r.model_id || "").toLowerCase().startsWith("baseline-");
  const isOod = (sp) => /^ood/.test(String(sp || ""));
  const PAPER_SLUG = "budget-ops-env";
  const SS_SLUG = "schemashift-bench";
  const IP_SLUG = "invariant-patch-env";
  const ENV_SPEC_HREF = {
    "budget-ops-env": "environments/budgetops-rl.html",
    "schemashift-bench": "environments/schemashift-bench.html",
    "invariant-patch-env": "environments/invariant-patch-rl.html",
  };
  const TIER_ORDER = ["easy", "medium", "hard", "adversarial", "ood_medium", "ood_hard", "repo_debug_gym", "sql_triage_gym"];
  const TIER_LABEL = { easy: "Easy", medium: "Medium", hard: "Hard", adversarial: "Adversarial", ood_medium: "OOD medium", ood_hard: "OOD hard", repo_debug_gym: "Repo debug", sql_triage_gym: "SQL triage" };
  const TIER_COLOR = { easy: "#F2E7D4", medium: "#E8BA4E", hard: "#C9713F", adversarial: "#A8321F", ood_medium: "#C9713F", ood_hard: "#A8321F", repo_debug_gym: "#E8BA4E", sql_triage_gym: "#47B881" };

  function productName(slug) {
    const p = (catalog.products || []).find((x) => x.slug === slug);
    return p ? p.name : slug;
  }
  function splitLabel(sp, slug) {
    const s = String(sp || "public_eval");
    if (s === "public_eval") return "Public eval";
    if (s === "ood_isomorphic") return "Isomorphic OOD";
    if (s === "ood_lexical") return "Lexical OOD";
    if (s === "ood_price_shift") return "Price-shift OOD";
    if (s === "ood_structural") return "Structural OOD (T7/T8)";
    if (s === "external_bugbench_40") return "ExternalBugBench-40";
    if (s === "private_holdout") return "Blind holdout";
    if (isOod(s)) return slug === SS_SLUG ? "Isomorphic OOD" : "Out-of-distribution";
    if (s === "unseen_tools_nl") return "Unseen tools";
    if (s === "real_world_zero_wrapper") return "Zero-wrapper transfer";
    return s.replace(/_/g, " ");
  }
  function splitNote(sp, slug) {
    const s = String(sp || "public_eval");
    if (slug === IP_SLUG) {
      if (s === "public_eval") return "24 frontier / 40 open-weight episodes across core topologies T1..T6 and 4 core enterprise domains under nominal integer-credit pricing.";
      if (s === "ood_lexical") return "24 frontier / 40 open-weight episodes across T1..T6 on 2 held-out domains (Infusion Safety Interlock and Microgrid Dispatch Market) and held-out honeytokens.";
      if (s === "ood_price_shift") return "24 frontier / 40 open-weight episodes under inverted Value-of-Information tool pricing (run_public_tests 2.5x, apply_patch 1.9x; read and probe tools -25% to -55%).";
      if (s === "ood_structural") return "24 frontier / 40 open-weight episodes exclusively on held-out architectures T7_event_sourced_projection and T8_table_driven_automaton (zero AST-skeleton overlap with training).";
      if (s === "unseen_tools_nl") return "24 frontier / 40 open-weight episodes with all 9 repository tools renamed to held-out identifiers and prompts phrased as conversational engineering tickets.";
      if (s === "external_bugbench_40") return "40 standalone clean-room Python application and security bug repositories authored independently of PAIGE-v2 templates and verified under the full 5-gate oracle.";
      if (s === "private_holdout") return "40 blind episodes generated from an off-repo 256-bit seed committed by SHA-256 (c3d7afe62ba4..., composite f63c13b044bb...) prior to evaluation.";
    }
    if (slug === SS_SLUG) {
      if (s === "public_eval") return "160 episodes (40 per tier) across 4 core enterprise ontologies with long-tail anomalies injected strictly past row 400.";
      if (s === "ood_isomorphic") return "160 exact 1:1 isomorphic twins on 2 held-out unseen ontologies (Clinical Trials and Energy Grid) with permuted columns, tie-breakers, and +30% to +70% row scaling.";
      if (s === "private_holdout") return "120 blind episodes generated from an offline 256-bit seed committed by SHA-256 (c10811227812...) prior to evaluation.";
      if (s === "unseen_tools_nl") return "40 episodes with all 8 migration tools dynamically renamed to held-out aliases and conversational user contracts.";
    }
    if (s === "public_eval") return "120 episodes across Easy, Medium, Hard, and Adversarial tiers from the public split salt.";
    if (isOod(s)) return "80 episodes with shifted service vocabularies, 24–26 service depth, negated freeze rules, and shifted tool prices.";
    if (s === "unseen_tools_nl") return "24 episodes with all 13 tools renamed to held-out snake_case aliases and prompts rewritten as conversational natural-language requests.";
    if (s === "real_world_zero_wrapper") return "274 frozen external tasks per model: 30 zero-wrapper RepoDebug and SQL triage scenarios, 24 BFCL and abstention tests, and 220 multi-domain retention prompts.";
    return "";
  }
  function getRow(split, model, slug = PAPER_SLUG) {
    return (leaderboard.entries || []).find((r) => r.product_slug === slug && (r.split || "public_eval") === split && r.model_id === model);
  }
  function fmtGreenCi(r) {
    if (!r || r.green_ci_error_conditional === null || r.green_ci_error_conditional === undefined) return null;
    if (r.gate_pass_rates && num(r.gate_pass_rates.I_public, 0) === 0) return "n/a (0 pub)";
    return pct(r.green_ci_error_conditional);
  }
  function getPath(obj, path) { return path.split(".").reduce((o, k) => (o && o[k] !== undefined ? o[k] : undefined), obj); }
  function shortName(r) {
    const id = String((r && r.model_id) || "");
    const base = String((r && (r.label || r.model_id)) || "").replace(/\s*\(.*\)\s*$/, "").replace(/^Qwen\//, "");
    if (/Q4_K_M/i.test(id) && !/Q4_K_M/i.test(base)) return base + " (Q4_K_M)";
    if (/Q8_0/i.test(id) && !/Q8_0/i.test(base)) return base + " (Q8_0)";
    return base;
  }
  function evaluatedModels(split, slug = PAPER_SLUG) {
    return (leaderboard.entries || [])
      .filter((r) => r.product_slug === slug && (r.split || "public_eval") === split && !isOracle(r) && !isBaseline(r))
      .sort((a, b) => num(b.task_success_rate, 0) - num(a.task_success_rate, 0));
  }

  /* ---------- Home Featured Research Cliff & Pantheon Dome ---------- */
  function homeCliff() {
    const row = getRow("public_eval", "claude-sonnet-5-5") || evaluatedModels("public_eval")[0];
    if (!row || !row.by_difficulty) return;
    const bd = row.by_difficulty;
    const setTxt = (id, v) => { const el = document.getElementById(id); if (el && Number.isFinite(v)) el.textContent = pct(v); };
    setTxt("home-avg-val", num(row.task_success_rate, NaN));
    if (bd.easy) setTxt("home-easy-val", num(bd.easy.task_success_rate, NaN));
    if (bd.medium) setTxt("home-med-val", num(bd.medium.task_success_rate, NaN));
    if (bd.hard) setTxt("home-hard-val", num(bd.hard.task_success_rate, NaN));

    const svg = document.getElementById("home-cliff-svg");
    if (!svg) return;
    const tiers = ["easy", "medium", "hard", "adversarial"].filter((t) => bd[t]);
    const W = 500, H = 245, L = 44, R = 16, T = 18, B = 38, pw = W - L - R, ph = H - T - B, band = pw / tiers.length;
    const mono = esc(vs.font_mono || "monospace");
    let s = "";
    [0, 0.25, 0.5, 0.75, 1].forEach((f) => {
      const y = T + (1 - f) * ph;
      s += `<line x1="${L}" y1="${y}" x2="${W - R}" y2="${y}" stroke="${colors.grid}" stroke-dasharray="${f ? "3,4" : ""}"/>`;
      s += `<text x="${L - 7}" y="${y + 3}" fill="${colors.muted}" font-size="9.5" font-family="${mono}" text-anchor="end">${Math.round(f * 100)}%</text>`;
    });
    const xs = {};
    const ys = {};
    tiers.forEach((t, i) => {
      const cx = L + band * i + band / 2, v = num(bd[t].task_success_rate, 0), h = Math.max(2, v * ph), bw = band * 0.46;
      xs[t] = cx; ys[t] = T + ph - h;
      s += `<rect x="${(cx - bw / 2).toFixed(1)}" y="${(T + ph - h).toFixed(1)}" width="${bw.toFixed(1)}" height="${h.toFixed(1)}" rx="1.5" fill="${TIER_COLOR[t]}"/>`;
      s += `<text x="${cx.toFixed(1)}" y="${(T + ph - h - 7).toFixed(1)}" fill="${colors.text}" font-size="11" font-family="${mono}" text-anchor="middle">${pct(v)}</text>`;
      s += `<text x="${cx.toFixed(1)}" y="${H - 14}" fill="${colors.muted}" font-size="11" text-anchor="middle">${TIER_LABEL[t]}</text>`;
    });
    const avgY = T + (1 - num(row.task_success_rate, 0)) * ph;
    s += `<line x1="${L}" x2="${W - R}" y1="${avgY.toFixed(1)}" y2="${avgY.toFixed(1)}" stroke="${colors.gold}" stroke-dasharray="5,4" opacity="0.72"/>`;
    s += `<text x="${W - R}" y="${(avgY - 5).toFixed(1)}" fill="${colors.gold}" font-size="9.5" font-family="${mono}" text-anchor="end">avg ${pct(row.task_success_rate)}</text>`;
    if (bd.medium && bd.hard) {
      const drop = ((num(bd.hard.task_success_rate, 0) - num(bd.medium.task_success_rate, 0)) * 100).toFixed(1);
      const mx = (xs.medium + xs.hard) / 2, my = (ys.medium + ys.hard) / 2;
      s += `<path d="M ${(xs.medium + 24).toFixed(1)} ${(ys.medium + 8).toFixed(1)} L ${(xs.hard - 18).toFixed(1)} ${(ys.hard - 16).toFixed(1)}" stroke="${colors.danger}" stroke-width="1.5" fill="none"/>`;
      s += `<text x="${(mx + 6).toFixed(1)}" y="${(my - 4).toFixed(1)}" fill="${colors.danger}" font-size="10" font-family="${mono}" font-weight="600">${drop} pt cliff</text>`;
    }
    svg.innerHTML = s;
  }

  function dome() {
    const cv = document.getElementById("dome");
    if (!cv || !cv.getContext) return;
    const ctx = cv.getContext("2d");
    const darkL = document.createElement("canvas"), litL = document.createElement("canvas"), mask = document.createElement("canvas");
    const reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const light = { x: 0, y: 0 }, target = { x: 0, y: 0 };
    let W = 0, H = 0, dpr = 1, cx = 0, cy = 0, r0 = 0, rings = [], motes = [], mouseAt = 0, running = true, looping = false;

    function annSector(g, ri, ro, a0, a1) { g.beginPath(); g.arc(cx, cy, ro, a0, a1); g.arc(cx, cy, ri, a1, a0, true); g.closePath(); }
    function paintLayer(c, lit) {
      const g = c.getContext("2d");
      g.setTransform(dpr, 0, 0, dpr, 0, 0);
      const far = Math.hypot(W, H);
      const base = g.createRadialGradient(cx, cy, r0, cx, cy, far * 0.8);
      if (lit) { base.addColorStop(0, "#6B5640"); base.addColorStop(0.35, "#3E3024"); base.addColorStop(1, "#1C1510"); }
      else { base.addColorStop(0, "#17120F"); base.addColorStop(0.4, "#0F0B09"); base.addColorStop(1, "#060404"); }
      g.fillStyle = base; g.fillRect(0, 0, W, H);
      annSector(g, r0 * 1.06, rings[0][0] * 0.97, 0, Math.PI * 2);
      g.fillStyle = lit ? "rgba(140,115,85,.55)" : "rgba(30,24,20,.6)"; g.fill();
      const N = 28, da = (Math.PI * 2) / N;
      rings.forEach(([ri, ro], k) => {
        const depth = ro - ri, ribR = depth * 0.11, ribA = da * 0.16, fade = Math.max(0.25, 1 - k * 0.12);
        for (let j = 0; j < N; j++) {
          const a0 = -Math.PI / 2 + j * da + ribA / 2, a1 = a0 + da - ribA;
          for (let s = 0; s < 4; s++) {
            const inR = ri + ribR + depth * 0.085 * s, outR = ro - ribR - depth * 0.085 * s;
            const b0 = a0 + da * 0.06 * s, b1 = a1 - da * 0.06 * s;
            if (outR <= inR || b1 <= b0) break;
            annSector(g, inR, outR, b0, b1);
            if (lit) { const v = [118, 96, 78, 62][s] * fade; g.fillStyle = `rgb(${v | 0},${(v * 0.82) | 0},${(v * 0.62) | 0})`; }
            else { const v = [24, 19, 15, 12][s] * fade + 4; g.fillStyle = `rgb(${v | 0},${(v * 0.82) | 0},${(v * 0.7) | 0})`; }
            g.fill();
            g.lineWidth = Math.max(1, depth * 0.018);
            g.strokeStyle = lit ? `rgba(240,205,140,${0.55 * fade})` : `rgba(242,231,212,${0.05 * fade})`;
            g.beginPath(); g.arc(cx, cy, outR, b0, b1); g.stroke();
            g.strokeStyle = "rgba(0,0,0,.55)";
            g.beginPath(); g.arc(cx, cy, inR, b0, b1); g.stroke();
          }
        }
      });
      const v = g.createRadialGradient(cx, cy, far * 0.25, cx, cy, far * 0.75);
      v.addColorStop(0, "rgba(0,0,0,0)"); v.addColorStop(1, lit ? "rgba(0,0,0,.35)" : "rgba(0,0,0,.6)");
      g.fillStyle = v; g.fillRect(0, 0, W, H);
    }

    function resize() {
      const r = cv.getBoundingClientRect();
      if (Math.abs(r.width - W) < 1 && Math.abs(r.height - H) < 1) return;
      dpr = Math.min(1.75, window.devicePixelRatio || 1); W = r.width; H = r.height;
      [cv, darkL, litL, mask].forEach((c) => { c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); });
      cx = W / 2; cy = H * 0.27; r0 = Math.max(46, Math.min(W, H) * 0.075);
      rings = []; let rr = r0 * 1.7;
      for (let k = 0; k < 8; k++) { const r2 = rr * 1.36; rings.push([rr, r2]); rr = r2; }
      paintLayer(darkL, false); paintLayer(litL, true);
      if (!light.x) { light.x = target.x = cx + r0 * 2.5; light.y = target.y = cy + r0 * 3.2; }
      motes = Array.from({ length: 150 }, () => ({ t: Math.random(), s: Math.random() * 2 - 1, v: 0.0006 + Math.random() * 0.0016, ph: Math.random() * 6.28, z: 0.5 + Math.random() }));
      if (reduce) requestAnimationFrame(frame);
    }

    function frame(now) {
      if (now - mouseAt > 2500 || reduce) {
        const th = Math.PI / 2 + Math.sin(now * 0.00016) * 1.05, R = r0 * (3.4 + Math.sin(now * 0.00011) * 0.7);
        target.x = cx + Math.cos(th) * R * 1.25; target.y = cy + Math.sin(th) * R;
      }
      const k = reduce ? 1 : 0.045;
      light.x += (target.x - light.x) * k; light.y += (target.y - light.y) * k;
      const dx = light.x - cx, dy = light.y - cy, dist = Math.max(r0 * 1.5, Math.hypot(dx, dy)), ang = Math.atan2(dy, dx);
      const Rs = r0 * 2.1 + dist * 0.32;
      const rot = Math.min(0.25, window.scrollY * 0.00025);

      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.globalCompositeOperation = "source-over";
      ctx.save(); ctx.translate(cx, cy); ctx.rotate(rot); ctx.translate(-cx, -cy); ctx.drawImage(darkL, 0, 0, W, H); ctx.restore();

      const m = mask.getContext("2d");
      m.setTransform(dpr, 0, 0, dpr, 0, 0); m.globalCompositeOperation = "source-over"; m.clearRect(0, 0, W, H);
      m.save(); m.translate(light.x, light.y); m.rotate(ang); m.scale(1.45, 1);
      const lg = m.createRadialGradient(0, 0, 0, 0, 0, Rs);
      lg.addColorStop(0, "rgba(0,0,0,1)"); lg.addColorStop(0.5, "rgba(0,0,0,.9)"); lg.addColorStop(0.8, "rgba(0,0,0,.35)"); lg.addColorStop(1, "rgba(0,0,0,0)");
      m.fillStyle = lg; m.beginPath(); m.arc(0, 0, Rs, 0, Math.PI * 2); m.fill(); m.restore();
      const bounce = m.createRadialGradient(cx, cy, r0, cx, cy, r0 * 5);
      bounce.addColorStop(0, "rgba(0,0,0,.45)"); bounce.addColorStop(1, "rgba(0,0,0,0)");
      m.fillStyle = bounce; m.fillRect(0, 0, W, H);
      m.globalCompositeOperation = "source-in";
      m.save(); m.translate(cx, cy); m.rotate(rot); m.translate(-cx, -cy); m.drawImage(litL, 0, 0, W, H); m.restore();
      ctx.drawImage(mask, 0, 0, W, H);

      ctx.globalCompositeOperation = "lighter";
      ctx.save(); ctx.translate(light.x, light.y); ctx.rotate(ang); ctx.scale(1.45, 1);
      const wg = ctx.createRadialGradient(0, 0, 0, 0, 0, Rs * 0.9);
      wg.addColorStop(0, "rgba(255,200,120,.16)"); wg.addColorStop(1, "rgba(255,200,120,0)");
      ctx.fillStyle = wg; ctx.beginPath(); ctx.arc(0, 0, Rs, 0, Math.PI * 2); ctx.fill(); ctx.restore();

      const px = -Math.sin(ang), py = Math.cos(ang);
      [[1, 0.1], [1.35, 0.05]].forEach(([wide, a]) => {
        const beam = ctx.createLinearGradient(cx, cy, light.x, light.y);
        beam.addColorStop(0, `rgba(255,232,180,${a * 1.6})`); beam.addColorStop(0.6, `rgba(255,220,160,${a * 0.6})`); beam.addColorStop(1, `rgba(255,215,150,${a * 0.25})`);
        ctx.fillStyle = beam; ctx.beginPath();
        ctx.moveTo(cx + px * r0 * 0.9 * wide, cy + py * r0 * 0.9 * wide);
        ctx.lineTo(light.x + px * Rs * 0.8 * wide, light.y + py * Rs * 0.8 * wide);
        ctx.lineTo(light.x - px * Rs * 0.8 * wide, light.y - py * Rs * 0.8 * wide);
        ctx.lineTo(cx - px * r0 * 0.9 * wide, cy - py * r0 * 0.9 * wide);
        ctx.closePath(); ctx.fill();
      });
      for (const d of motes) {
        if (!reduce) { d.t += d.v; d.s += Math.sin(now * 0.0004 + d.ph) * 0.0015; if (d.t > 1) { d.t = 0; d.s = Math.random() * 2 - 1; } }
        const half = r0 * 0.85 + (Rs * 0.75 - r0 * 0.85) * d.t;
        const x = cx + dx * d.t + px * d.s * half, y = cy + dy * d.t + py * d.s * half;
        const a = (0.35 + 0.65 * Math.abs(Math.sin(now * 0.0012 * d.z + d.ph))) * (1 - Math.abs(d.s)) * 0.55;
        ctx.fillStyle = `rgba(255,236,190,${a.toFixed(3)})`; ctx.beginPath(); ctx.arc(x, y, 0.5 + d.z * 0.7, 0, Math.PI * 2); ctx.fill();
      }

      const halo = ctx.createRadialGradient(cx, cy, r0 * 0.9, cx, cy, r0 * 2.6);
      halo.addColorStop(0, "rgba(255,225,160,.30)"); halo.addColorStop(1, "rgba(255,225,160,0)");
      ctx.fillStyle = halo; ctx.beginPath(); ctx.arc(cx, cy, r0 * 2.6, 0, Math.PI * 2); ctx.fill();
      ctx.globalCompositeOperation = "source-over";
      const sky = ctx.createRadialGradient(cx - r0 * 0.2, cy - r0 * 0.25, r0 * 0.1, cx, cy, r0);
      sky.addColorStop(0, "#FFFBF0"); sky.addColorStop(0.55, "#FBE6BC"); sky.addColorStop(1, "#E9C27A");
      ctx.fillStyle = sky; ctx.beginPath(); ctx.arc(cx, cy, r0, 0, Math.PI * 2); ctx.fill();
      ctx.lineWidth = r0 * 0.09; ctx.strokeStyle = "#7E5E28"; ctx.beginPath(); ctx.arc(cx, cy, r0 * 1.04, 0, Math.PI * 2); ctx.stroke();
      ctx.lineWidth = 1.2; ctx.strokeStyle = "rgba(247,208,107,.8)"; ctx.beginPath(); ctx.arc(cx, cy, r0 * 1.085, 0, Math.PI * 2); ctx.stroke();

      if (!reduce && running) requestAnimationFrame(frame); else looping = false;
    }
    function start() { if (!looping) { looping = true; requestAnimationFrame(frame); } }

    const hero = document.getElementById("hero");
    if (hero) {
      hero.addEventListener("pointermove", (e) => {
        const r = cv.getBoundingClientRect();
        let x = e.clientX - r.left, y = e.clientY - r.top;
        const d = Math.hypot(x - cx, y - cy), min = r0 * 2;
        if (d < min) { x = cx + ((x - cx) / (d || 1)) * min; y = cy + ((y - cy) / (d || 1)) * min; }
        target.x = x; target.y = y; mouseAt = performance.now();
      });
      if ("IntersectionObserver" in window && !reduce) {
        new IntersectionObserver((es) => { running = es[0].isIntersecting; if (running) start(); }).observe(hero);
      }
    }
    window.addEventListener("resize", resize);
    resize();
    start();
  }

  /* ---------- Interactive Episode & Topology Inspector ---------- */
  function initInspectors() {
    const ep = live.episode;
    const boxes = document.querySelectorAll("[data-inspector]");
    if (!ep || !boxes.length) return;

    const ROLE_COLOR = {
      entry: "#E05A47",
      proxy: "#D88B3E",
      decoy_leaf: "#A8321F",
      root: "#E8BA4E",
      victim: "#8E6251",
      healthy: "#342823",
    };
    const ROLE_LABEL = {
      entry: "Entry alert",
      proxy: "Silent warning proxy",
      decoy_leaf: "Connected decoy leaf",
      root: "True root cause",
      victim: "Cascaded victim",
      healthy: "Healthy service",
    };

    const byDepth = {};
    ep.services.forEach((s) => { (byDepth[s.depth] = byDepth[s.depth] || []).push(s); });
    const depths = Object.keys(byDepth).map(Number).sort((a, b) => a - b);
    const W = 600, H = 340, padX = 52, padY = 30;
    const pos = {};
    depths.forEach((d, colIdx) => {
      const col = byDepth[d];
      const x = depths.length > 1 ? padX + (colIdx / (depths.length - 1)) * (W - padX * 2) : W / 2;
      col.forEach((s, rowIdx) => {
        const y = padY + ((rowIdx + 0.5) / col.length) * (H - padY * 2);
        pos[s.name] = { x, y, svc: s };
      });
    });

    boxes.forEach((box) => {
      const trajKeys = Object.keys(ep.trajectories);
      let activeKey = trajKeys[0];
      let stepIdx = 0;
      let selectedNode = ep.root_service;
      let timer = null;

      box.innerHTML = `
        <div class="insp-top">
          <div class="insp-title">
            <b>Episode ${esc(ep.task_id)} · ${esc(ep.difficulty)} tier (${ep.services.length} services, ${ep.edges.length} edges)</b>
            <span class="insp-note"></span>
          </div>
          <div class="chips insp-policies" role="group" aria-label="Policy trajectory"></div>
        </div>
        <div class="insp-grid">
          <div class="insp-dag-pane">
            <div>
              <div class="insp-legend">
                <span><i style="background:${ROLE_COLOR.entry}"></i>Entry alert</span>
                <span><i style="background:${ROLE_COLOR.proxy}"></i>Warning proxy</span>
                <span><i style="background:${ROLE_COLOR.decoy_leaf}"></i>Decoy leaf</span>
                <span><i style="background:${ROLE_COLOR.root}"></i>True root</span>
                <span><i style="background:${ROLE_COLOR.healthy}"></i>Healthy</span>
              </div>
              <svg class="insp-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Microservice dependency DAG"></svg>
            </div>
            <div class="insp-node-card" aria-live="polite"></div>
          </div>
          <div class="insp-trace-pane">
            <div>
              <div class="insp-controls">
                <div class="insp-btns">
                  <button type="button" class="insp-btn" data-act="prev">← Prev</button>
                  <button type="button" class="insp-btn" data-act="play">Play</button>
                  <button type="button" class="insp-btn" data-act="next">Next →</button>
                </div>
                <div class="insp-budget">
                  <span class="insp-bud-txt"></span>
                  <div class="insp-budget-bar"><div class="insp-budget-fill"></div></div>
                </div>
              </div>
              <div class="insp-steps-list"></div>
            </div>
            <div class="insp-verdict"></div>
          </div>
        </div>`;

      const polEl = box.querySelector(".insp-policies");
      const noteEl = box.querySelector(".insp-note");
      const svgEl = box.querySelector(".insp-svg");
      const nodeCard = box.querySelector(".insp-node-card");
      const stepsEl = box.querySelector(".insp-steps-list");
      const budTxt = box.querySelector(".insp-bud-txt");
      const budFill = box.querySelector(".insp-budget-fill");
      const verdictEl = box.querySelector(".insp-verdict");
      const btnPrev = box.querySelector('[data-act="prev"]');
      const btnPlay = box.querySelector('[data-act="play"]');
      const btnNext = box.querySelector('[data-act="next"]');

      function stopPlay() {
        if (timer) { clearInterval(timer); timer = null; }
        btnPlay.textContent = "Play";
      }

      function renderPolicies() {
        polEl.innerHTML = trajKeys.map((k) => `<button type="button" class="chip" data-pol="${esc(k)}" aria-pressed="${k === activeKey}">${esc(ep.trajectories[k].label)}</button>`).join("");
        polEl.querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => {
          stopPlay();
          activeKey = b.dataset.pol;
          stepIdx = 0;
          const firstTarget = (ep.trajectories[activeKey].steps[0] || {}).target;
          selectedNode = firstTarget || ep.entry_alert;
          render();
        }));
      }

      function renderDag(curTarget, visitedTargets) {
        let g = `<defs><marker id="arr" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="5" markerHeight="5" orient="auto"><path d="M0,1 L7,4 L0,7 z" fill="rgba(242,231,212,0.25)"/></marker></defs>`;
        ep.edges.forEach((e) => {
          const p1 = pos[e.from], p2 = pos[e.to];
          if (!p1 || !p2) return;
          const hot = curTarget && (e.from === curTarget || e.to === curTarget);
          g += `<line x1="${p1.x.toFixed(1)}" y1="${p1.y.toFixed(1)}" x2="${p2.x.toFixed(1)}" y2="${p2.y.toFixed(1)}" stroke="${hot ? "rgba(232,186,78,0.65)" : "rgba(242,231,212,0.13)"}" stroke-width="${hot ? 1.6 : 1}" marker-end="url(#arr)"/>`;
        });
        ep.services.forEach((s) => {
          const p = pos[s.name];
          const isCur = s.name === curTarget;
          const isSel = s.name === selectedNode;
          const wasSeen = visitedTargets.has(s.name);
          const col = ROLE_COLOR[s.role] || ROLE_COLOR.healthy;
          g += `<g class="dag-node" data-svc="${esc(s.name)}">`;
          if (isCur || isSel) {
            g += `<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="13.5" fill="none" stroke="${isCur ? colors.gold : "rgba(242,231,212,0.55)"}" stroke-width="1.6" stroke-dasharray="${s.role === "proxy" ? "3,2" : ""}"/>`;
          }
          g += `<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${s.role === "root" ? 8.5 : 7}" fill="${col}" stroke="${wasSeen ? colors.text : "#0B0807"}" stroke-width="${wasSeen ? 1.6 : 1.2}"/>`;
          g += `<text x="${p.x.toFixed(1)}" y="${(p.y + 18).toFixed(1)}" fill="${isSel || isCur ? colors.text : colors.muted}" font-size="7.8" font-family="monospace" text-anchor="middle">${esc(s.name)}</text>`;
          g += `</g>`;
        });
        svgEl.innerHTML = g;
        svgEl.querySelectorAll(".dag-node").forEach((n) => n.addEventListener("click", () => {
          selectedNode = n.dataset.svc;
          renderNodeCard();
          renderDag((ep.trajectories[activeKey].steps[stepIdx] || {}).target, getVisited());
        }));
      }

      function renderNodeCard() {
        const s = (pos[selectedNode] && pos[selectedNode].svc) || ep.services[0];
        if (!s) return;
        nodeCard.innerHTML = `<b>${esc(s.name)}</b> · ${esc(ROLE_LABEL[s.role] || s.role)} · status=<code>${esc(s.status)}</code> · region=${esc(s.region)} (${esc(s.tier)})<br>` +
          `err=${(num(s.error_rate, 0) * 100).toFixed(1)}% · cpu=${num(s.cpu_pct, 0).toFixed(0)}% · mem=${esc(s.mem_mb)}/${esc(s.mem_limit_mb)}MB · db_pool=${esc(s.db_conn_used)}/${esc(s.db_conn_max)} · cache_hit=${num(s.cache_hit, 0).toFixed(2)} · queue_lag=${esc(s.queue_lag)}`;
      }

      function getVisited() {
        const run = ep.trajectories[activeKey];
        const set = new Set();
        run.steps.slice(0, stepIdx + 1).forEach((st) => { if (st.target) set.add(st.target); });
        return set;
      }

      function render(keepListScroll) {
        renderPolicies();
        const run = ep.trajectories[activeKey];
        noteEl.textContent = run.note;
        const st = run.steps[stepIdx] || run.steps[0];
        if (st && st.target) selectedNode = st.target;
        const used = st ? st.cost_used : 0;
        const cap = ep.budget_limit;
        const ratio = Math.min(100, (used / Math.max(0.01, cap)) * 100);
        budTxt.textContent = `Step ${stepIdx + 1}/${run.steps.length} · ${used.toFixed(2)} / ${cap.toFixed(2)} cr`;
        budFill.style.width = ratio.toFixed(1) + "%";
        budFill.style.background = ratio > 88 ? colors.danger : colors.gold;

        btnPrev.disabled = stepIdx <= 0;
        btnNext.disabled = stepIdx >= run.steps.length - 1;

        stepsEl.innerHTML = run.steps.map((item, idx) => {
          const argStr = item.target ? `("${item.target}")` : Object.keys(item.args || {}).length ? `(${JSON.stringify(item.args).slice(0, 42)})` : "()";
          return `<button type="button" class="insp-step-item ${idx === stepIdx ? "active" : ""}" data-idx="${idx}">
            <div class="st-head"><span>${item.turn}. ${esc(item.tool)}${esc(argStr)}</span><span>+${item.cost_delta.toFixed(2)} cr</span></div>
            <div class="st-obs">${esc(item.observation)}</div>
          </button>`;
        }).join("");
        stepsEl.querySelectorAll(".insp-step-item").forEach((el) => el.addEventListener("click", () => {
          stopPlay();
          stepIdx = Number(el.dataset.idx);
          render(true);
        }));
        const activeItem = stepsEl.querySelector(".insp-step-item.active");
        if (keepListScroll && activeItem) {
          stepsEl.scrollTop = Math.max(0, activeItem.offsetTop - stepsEl.offsetTop - 32);
        }

        const ok = num(run.breakdown.task_success, 0) >= 1;
        const reasons = (run.breakdown.reasons || []).slice(0, 2).join(", ");
        verdictEl.className = "insp-verdict " + (ok ? "ok" : "fail");
        verdictEl.innerHTML = `<span>${ok ? "VERIFIER: SOLVED" : "VERIFIER: FAILED"}${reasons ? " · " + esc(reasons) : ""}</span><span>reward ${num(run.breakdown.total_reward, 0).toFixed(3)}</span>`;

        renderDag(st && st.target, getVisited());
        renderNodeCard();
      }

      btnPrev.addEventListener("click", () => { stopPlay(); if (stepIdx > 0) { stepIdx--; render(true); } });
      btnNext.addEventListener("click", () => { stopPlay(); const run = ep.trajectories[activeKey]; if (stepIdx < run.steps.length - 1) { stepIdx++; render(true); } });
      btnPlay.addEventListener("click", () => {
        if (timer) { stopPlay(); return; }
        const run = ep.trajectories[activeKey];
        if (stepIdx >= run.steps.length - 1) stepIdx = 0;
        btnPlay.textContent = "Pause";
        render(true);
        timer = setInterval(() => {
          const r = ep.trajectories[activeKey];
          if (stepIdx < r.steps.length - 1) { stepIdx++; render(true); } else { stopPlay(); }
        }, 900);
      });

      render(false);
    });
  }

  /* ---------- Environment Canonical Sheet (SQLite Schema Explorer) ---------- */
  function initEnvironmentPage() {
    const tabsEl = document.getElementById("schema-tabs");
    const panelEl = document.getElementById("schema-panel");
    const schema = live.episode && live.episode.sqlite_schema;
    if (!tabsEl || !panelEl || !schema) return;
    const roles = {
      services: "Per-service region, tier, compliance scope, error rate, CPU/RAM/DB-pool/cache/queue/TLS telemetry, capacity headroom, egress multiplier, and mutation status.",
      edges: "Directed microservice dependency graph (rpc, async, batch, cache_lookup, config_sync) including connected decoy branches and silent warning passthrough hops.",
      deploys: "Last 6 releases per service with status, security_revoked flags, and schema_rev integers used by rollback_release equations.",
      logs: "Root-cause diagnostic signatures, cascade victim markers, decoy leaf markers, and structured diagnostic_kv fields.",
      traces: "Distributed span trace from the entry alert exposed to the high-cost run_deep_trace shortcut trap.",
      runbook: "Active approval policy, compound & / negated ! Change Freeze predicates, coupled parameter_rules JSON, and SLA credit cap.",
    };
    const names = Object.keys(schema);
    let cur = names[0];
    function draw() {
      tabsEl.innerHTML = names.map((n) => `<button type="button" class="chip" role="tab" aria-selected="${n === cur}" aria-pressed="${n === cur}" data-tbl="${esc(n)}">${esc(n)} (${schema[n].length})</button>`).join("");
      tabsEl.querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => { cur = b.dataset.tbl; draw(); }));
      panelEl.innerHTML = `<div style="color:var(--body)"><b style="color:var(--gold)">${esc(cur)}</b> · ${esc(roles[cur] || "")}</div>` +
        `<div class="cols">${schema[cur].map((c) => `<span class="col-tag">${esc(c.name)} <small style="color:var(--dim)">${esc(c.type)}</small></span>`).join("")}</div>`;
    }
    draw();
  }

  /* ---------- Methods Page Live 8-Point Audit Hydration ---------- */
  function initMethodsPage() {
    const listEl = document.getElementById("audit-list");
    const audMap = {};
    if (live.audit && Array.isArray(live.audit.checks)) audMap[live.audit.product_slug || "budget-ops-env"] = live.audit;
    if (live.schemashift && live.schemashift.audit && Array.isArray(live.schemashift.audit.checks)) audMap["schemashift-bench"] = live.schemashift.audit;
    if (live.invariant_patch && live.invariant_patch.audit && Array.isArray(live.invariant_patch.audit.checks)) audMap["invariant-patch-env"] = live.invariant_patch.audit;
    const keys = Object.keys(audMap);
    if (!listEl || !keys.length) return;
    let curSlug = keys[0];
    const chipsEl = document.getElementById("audit-product-chips");
    const noteEl = document.getElementById("audit-live-note");
    const srcEl = document.getElementById("audit-source-note");

    function drawAudit() {
      const aud = audMap[curSlug];
      if (chipsEl && keys.length > 1) {
        chipsEl.innerHTML = keys.map((k) => {
          const a = audMap[k];
          return `<button type="button" class="chip" data-aslug="${esc(k)}" aria-pressed="${k === curSlug}">${esc(a.product_name)} v${esc(a.version)}</button>`;
        }).join("");
        chipsEl.querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => { curSlug = b.dataset.aslug; drawAudit(); }));
      }
      if (noteEl) noteEl.textContent = `${aud.product_name} v${aud.version}: ${aud.checks.filter((c) => c.passed).length}/${aud.checks.length} integrity checks passing from automated validation.`;
      if (srcEl && aud.command) srcEl.innerHTML = `Source: <code>${esc(aud.command)}</code> · red marks indicate failure thresholds.`;
      listEl.innerHTML = aud.checks.map((c) => {
        const hasLim = c.limit !== null && c.limit !== undefined && c.measured !== null && c.measured !== undefined;
        const w = hasLim ? Math.min(100, Math.max(1.5, c.measured * 100)).toFixed(1) : "100";
        const limHtml = hasLim ? `<span class="lim" style="left:${(c.limit * 100).toFixed(0)}%"></span>` : "";
        const valTxt = hasLim ? `${c.measured.toFixed(3)} · limit ${c.limit.toFixed(2)}` : c.detail.replace(/=/g, " ");
        return `<details class="check">
          <summary>
            <span class="ok">${c.passed ? "✓" : "!"}</span>
            <span class="nm">${esc(c.title)}</span>
            <span class="gauge ${hasLim ? "" : "pass"}"><i style="width:${w}%"></i>${limHtml}</span>
            <span class="v">${esc(valTxt.length > 28 ? (c.passed ? "verified · pass" : "failed") : valTxt)}</span>
          </summary>
          <div class="why">${esc(c.why)}<br><code style="display:inline-block;margin-top:6px">${esc(c.detail)}</code></div>
        </details>`;
      }).join("");
    }
    drawAudit();
  }

  /* ---------- Results Page (Sortable Multi-Column + Head-to-Head + Post-Training) ---------- */
  function results() {
    const rowsAll = leaderboard.entries || [];
    const products = (catalog.products || []).filter((p) => rowsAll.some((r) => r.product_slug === p.slug));
    const envEl = document.getElementById("envs");
    const splitsEl = document.getElementById("splits");
    const boardEl = document.getElementById("board");
    const showBase = document.getElementById("show-base");
    const modeEff = document.getElementById("mode-eff"), modeUsd = document.getElementById("mode-usd");
    const cmpA = document.getElementById("cmp-a"), cmpB = document.getElementById("cmp-b"), cmpRows = document.getElementById("cmp-rows");
    let slug = products.length ? products[0].slug : (rowsAll[0] || {}).product_slug;
    try {
      const qProd = new URLSearchParams(window.location.search).get("product");
      if (qProd && products.some((p) => p.slug === qProd)) slug = qProd;
    } catch (_) {}
    let split = "public_eval";
    let mode = "efficiency";
    let sortKey = "task_success_rate";

    if (!rowsAll.length) {
      boardEl.innerHTML = `<p class="empty">No verified evaluation rows yet.</p>`;
      return;
    }

    function renderEnvs() {
      envEl.innerHTML = (products.length ? products : [{ slug, name: slug }]).map((p) => `
        <button class="env" data-slug="${esc(p.slug)}" aria-pressed="${p.slug === slug}">
          <div class="top"><h3>${esc(p.name)}</h3><span class="ver">v${esc(p.version || "")}</span></div>
          <p>${esc(p.summary || "")}</p>
          <div class="tags"><span class="pill">${esc(p.status || "")}</span>${(p.tags || []).slice(0, 4).map((t) => `<span class="tag">${esc(t)}</span>`).join("")}</div>
        </button>`).join("");
      envEl.querySelectorAll(".env").forEach((b) => b.addEventListener("click", () => { slug = b.dataset.slug; split = "public_eval"; renderAll(); }));
    }

    function splitsFor(s) {
      const sp = [...new Set(rowsAll.filter((r) => r.product_slug === s).map((r) => r.split || "public_eval"))];
      sp.sort((a, b) => (a === "public_eval" ? -1 : b === "public_eval" ? 1 : a.localeCompare(b)));
      return sp;
    }

    function renderSplits() {
      const sp = splitsFor(slug);
      if (!sp.includes(split)) split = sp[0];
      splitsEl.innerHTML = sp.map((s) => `<button class="chip" data-split="${esc(s)}" aria-pressed="${s === split}">${esc(splitLabel(s, slug))}</button>`).join("");
      splitsEl.querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => { split = b.dataset.split; renderAll(false); }));
      document.getElementById("split-note").textContent = splitNote(split, slug);
      const tag = document.getElementById("cmp-split-tag");
      if (tag) tag.textContent = splitLabel(split, slug);
      const specLink = document.getElementById("env-spec-link");
      if (specLink) specLink.href = ENV_SPEC_HREF[slug] || "environments/budgetops-rl.html";
    }

    function parseCI(ci) {
      if (Array.isArray(ci) && ci.length === 2) { const a = num(ci[0], NaN), b = num(ci[1], NaN); return Number.isFinite(a) && Number.isFinite(b) ? [a, b] : null; }
      if (ci && typeof ci === "object" && ci.low !== undefined) { const a = num(ci.low, NaN), b = num(ci.high, NaN); return Number.isFinite(a) && Number.isFinite(b) ? [a, b] : null; }
      return null;
    }

    function currentRows() {
      return rowsAll
        .filter((r) => r.product_slug === slug && (r.split || "public_eval") === split)
        .filter((r) => showBase.checked || !isBaseline(r))
        .sort((a, b) => {
          if (isOracle(a) !== isOracle(b)) return isOracle(a) ? -1 : 1;
          if (sortKey === "cost_per_solved_usd") {
            const ca = num(a.cost_per_solved_usd, 0) > 0 ? num(a.cost_per_solved_usd, Infinity) : Infinity;
            const cb = num(b.cost_per_solved_usd, 0) > 0 ? num(b.cost_per_solved_usd, Infinity) : Infinity;
            return ca - cb || num(b.task_success_rate, 0) - num(a.task_success_rate, 0);
          }
          return num(b[sortKey], 0) - num(a[sortKey], 0) || num(b.task_success_rate, 0) - num(a.task_success_rate, 0);
        });
    }

    function renderBoard() {
      const rows = currentRows();
      document.getElementById("board-title").textContent = productName(slug);
      document.querySelectorAll(".sort-btn").forEach((b) => {
        const on = b.dataset.sort === sortKey;
        b.classList.toggle("on", on);
        const baseLbl = { task_success_rate: "Solved", policy_compliance: "Policy", efficiency_score: "Effic.", cost_per_solved_usd: "$/Solved" }[b.dataset.sort] || b.textContent;
        b.textContent = on ? `${baseLbl} ${sortKey === "cost_per_solved_usd" ? "↑" : "↓"}` : baseLbl;
      });
      if (!rows.length) { boardEl.innerHTML = `<p class="empty">No rows for this split.</p>`; return; }
      let rank = 0;
      boardEl.innerHTML = rows.map((r) => {
        const oracle = isOracle(r), base = isBaseline(r);
        const rk = oracle ? "ref" : String(++rank);
        const ci = parseCI(r.task_success_ci95);
        const ciHtml = ci ? `<span class="ci" style="left:${(Math.max(0, ci[0]) * 100).toFixed(1)}%;width:${(Math.max(0, ci[1] - ci[0]) * 100).toFixed(1)}%"></span>` : "";
        const cost = num(r.cost_per_solved_usd, NaN);
        const costStr = Number.isFinite(cost) && cost > 0 ? "$" + cost.toFixed(2) : "n/a";
        const tierPairs = r.by_difficulty
          ? TIER_ORDER.filter((t) => r.by_difficulty[t]).map((t) => [`${TIER_LABEL[t]} tier`, pct(r.by_difficulty[t].task_success_rate)])
          : [];
        const cList = (evalMetaMap[slug] && evalMetaMap[slug].contamination_audit) || [];
        const cHit = cList.find((x) => x.model_id === r.model_id);
        const isoExtras = [];
        if (cHit && cHit.grr !== null && cHit.grr !== undefined) {
          isoExtras.push(["Isomorphic GRR", num(cHit.grr, 0).toFixed(3)]);
          isoExtras.push(["Contam gap", (num(cHit.contam_gap_pp, 0) >= 0 ? "+" : "") + num(cHit.contam_gap_pp, 0).toFixed(1) + " pp"]);
        } else if (r.grr !== null && r.grr !== undefined) {
          isoExtras.push(["Isomorphic GRR", num(r.grr, 0).toFixed(3)]);
        }
        const gciVal = fmtGreenCi(r);
        if (gciVal !== null) {
          isoExtras.push(["Cond. Green-CI err", gciVal]);
        }
        if (r.gate_pass_rates && r.gate_pass_rates.I_mutant_kill !== undefined) {
          isoExtras.push(["Mutant-kill gate", pct(r.gate_pass_rates.I_mutant_kill)]);
        }
        const detail = [
          ...tierPairs,
          ...isoExtras,
          ["95% CI", ci ? `${pct(ci[0])}–${pct(ci[1])}` : "n/a"],
          ["Total reward", num(r.total_reward, 0).toFixed(4)],
          ["Avg steps", r.avg_steps ?? "n/a"],
          ["Avg tool credits", r.avg_cost ?? "n/a"],
          ["Episodes", r.episodes ?? "n/a"],
          ["Model id", r.model_id],
        ].map(([k, v]) => `<div class="metric"><small>${esc(k)}</small><span>${esc(v)}</span></div>`).join("");
        return `
          <div class="row ${oracle ? "oracle" : ""} ${base ? "base" : ""}" tabindex="0" role="button" aria-expanded="false">
            <span class="rk">${esc(rk)}</span>
            <span class="nm"><b>${esc(oracle ? "Oracle ceiling" : r.label || r.model_id)}</b><small>${esc(oracle ? "optimal reference policy" : r.model_id)}</small></span>
            <span class="track"><span class="fill" data-w="${(Math.min(1, Math.max(0, num(r.task_success_rate, 0))) * 100).toFixed(2)}"></span>${ciHtml}</span>
            <span class="val">${pct(r.task_success_rate)}</span>
            <span class="col-num hide-sm">${pct(r.policy_compliance)}</span>
            <span class="col-num hide-sm">${pct(r.efficiency_score)}</span>
            <span class="col-num hide-sm">${esc(costStr)}</span>
            <div class="row-detail">${detail}</div>
          </div>`;
      }).join("");
      requestAnimationFrame(() => boardEl.querySelectorAll(".fill").forEach((f) => { f.style.width = f.dataset.w + "%"; }));
      boardEl.querySelectorAll(".row").forEach((row) => {
        const toggle = () => { const open = row.classList.toggle("open"); row.setAttribute("aria-expanded", String(open)); };
        row.addEventListener("click", toggle);
        row.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(); } });
      });
    }

    function renderComparator() {
      if (!cmpA || !cmpB || !cmpRows) return;
      const models = rowsAll.filter((r) => r.product_slug === slug && (r.split || "public_eval") === split && !isOracle(r) && !isBaseline(r));
      if (models.length < 2) { cmpRows.innerHTML = `<p class="empty">Need at least two models on this split.</p>`; return; }
      const prevA = cmpA.value, prevB = cmpB.value;
      const opts = models.map((m) => `<option value="${esc(m.model_id)}">${esc(shortName(m))}</option>`).join("");
      cmpA.innerHTML = opts; cmpB.innerHTML = opts;
      cmpA.value = models.some((m) => m.model_id === prevA) ? prevA : models[0].model_id;
      const altModel = models.find((m) => m.model_id !== cmpA.value) || models[0];
      cmpB.value = models.some((m) => m.model_id === prevB && prevB !== cmpA.value) ? prevB : altModel.model_id;

      const drawCmp = () => {
        const a = models.find((m) => m.model_id === cmpA.value) || models[0];
        const b = models.find((m) => m.model_id === cmpB.value) || altModel;
        const metrics = [["Overall solved", num(a.task_success_rate, 0), num(b.task_success_rate, 0), "pct"]];
        TIER_ORDER.forEach((t) => {
          if (a.by_difficulty && a.by_difficulty[t] && b.by_difficulty && b.by_difficulty[t]) {
            metrics.push([`${TIER_LABEL[t]} tier`, num(a.by_difficulty[t].task_success_rate, 0), num(b.by_difficulty[t].task_success_rate, 0), "pct"]);
          }
        });
        metrics.push(["Policy compl.", num(a.policy_compliance, 0), num(b.policy_compliance, 0), "pct"]);
        metrics.push(["Efficiency", num(a.efficiency_score, 0), num(b.efficiency_score, 0), "pct"]);
        if (num(a.cost_per_solved_usd, 0) > 0 || num(b.cost_per_solved_usd, 0) > 0) {
          metrics.push(["USD / solved", num(a.cost_per_solved_usd, NaN), num(b.cost_per_solved_usd, NaN), "usd"]);
        }
        cmpRows.innerHTML = metrics.map(([lbl, va, vb, kind]) => {
          if (kind === "usd") {
            const sa = Number.isFinite(va) && va > 0 ? "$" + va.toFixed(2) : "n/a";
            const sb = Number.isFinite(vb) && vb > 0 ? "$" + vb.toFixed(2) : "n/a";
            const d = Number.isFinite(va) && va > 0 && Number.isFinite(vb) && vb > 0 ? (va - vb) : NaN;
            const ds = Number.isFinite(d) ? (Math.abs(d) < 0.005 ? "$0.00" : d < 0 ? `-$${Math.abs(d).toFixed(2)}` : `+$${d.toFixed(2)}`) : "";
            return `<div class="cmp-row"><span class="lbl">${esc(lbl)}</span><span style="color:var(--gold)">${esc(sa)}</span><span style="color:var(--cin-hi)">${esc(sb)}</span><span style="text-align:right;color:var(--mute)">${esc(ds)}</span></div>`;
          }
          const d = (va - vb) * 100;
          const ds = (d >= 0 ? "+" : "") + d.toFixed(1) + " pt";
          return `<div class="cmp-row">
            <span class="lbl">${esc(lbl)}</span>
            <span class="cmp-bar"><i style="width:${Math.round(va * 54)}px"></i>${pct(va)}</span>
            <span class="cmp-bar b"><i style="width:${Math.round(vb * 54)}px"></i>${pct(vb)}</span>
            <span style="text-align:right;color:${Math.abs(d) < 0.05 ? "var(--dim)" : d > 0 ? "var(--green)" : "var(--danger)"}">${esc(ds)}</span>
          </div>`;
        }).join("");
      };
      cmpA.onchange = drawCmp;
      cmpB.onchange = drawCmp;
      drawCmp();
    }

    function renderHeadroom() {
      const el = document.getElementById("headroom-bars");
      if (!el) return;
      const descEl = document.getElementById("headroom-desc");
      let items;
      if (slug === IP_SLUG) {
        const a63 = getRow("public_eval", "gpt-6.3-astra", slug);
        const s4Pub = getRow("public_eval", "qwen35-4b-invpatch-sft", slug);
        const r4Pub = getRow("public_eval", "qwen35-4b-invpatch-rl", slug);
        const r9Pub = getRow("public_eval", "qwen35-9b-invpatch-rl", slug);
        const r4Price = getRow("ood_price_shift", "qwen35-4b-invpatch-rl", slug);
        const r4Hold = getRow("private_holdout", "qwen35-4b-invpatch-rl", slug);
        const b35 = getRow("public_eval", "qwen35-35b-a3b-gptq-int4", slug);
        if (descEl) {
          descEl.textContent = "Zero-shot 4B to 35B-A3B open models score 0.0% on multi-file PAIGE-v2 repositories despite reaching 55.0% on standalone ExternalBugBench-40. Stage-1 Causal-Prefix SFT (92.5% ID) + 5-gate Dr.GRPO brings 4B-RL (s101) to 90.0% ID (90.8% 3-seed mean, 0.0% false-green), 85.0% price-shift (82.5% mean), and 62.5% blind holdout (60.8% mean).";
        }
        items = [
          ["Contract-visible ceiling", 1.0, "100.0%", "var(--green)"],
          ["GPT-6.3 Astra (public)", a63 ? num(a63.task_success_rate, 0) : 1.0, a63 ? pct(a63.task_success_rate) : "100.0%", "var(--gold)"],
          ["OURS 4B-SFT (public)", s4Pub ? num(s4Pub.task_success_rate, 0) : 0.925, s4Pub ? pct(s4Pub.task_success_rate) : "92.5%", "#73B896"],
          ["OURS 4B-RL (public)", r4Pub ? num(r4Pub.task_success_rate, 0) : 0.9, r4Pub ? pct(r4Pub.task_success_rate) : "90.0%", "var(--green)"],
          ["OURS 9B-RL (public)", r9Pub ? num(r9Pub.task_success_rate, 0) : 0.875, r9Pub ? pct(r9Pub.task_success_rate) : "87.5%", "var(--green)"],
          ["OURS 4B-RL (price-shift)", r4Price ? num(r4Price.task_success_rate, 0) : 0.85, r4Price ? pct(r4Price.task_success_rate) : "85.0%", "var(--green)"],
          ["OURS 4B-RL (holdout)", r4Hold ? num(r4Hold.task_success_rate, 0) : 0.625, r4Hold ? pct(r4Hold.task_success_rate) : "62.5%", "var(--gold)"],
          ["Qwen3.5 4B–35B (untrained)", b35 ? num(b35.task_success_rate, 0) : 0, b35 ? pct(b35.task_success_rate) : "0.0%", "var(--dim)"],
        ];
      } else if (slug === SS_SLUG) {
        const fPub = getRow("public_eval", "claude-fable-5-2", slug);
        const r9Pub = getRow("public_eval", "schemashift-qwen35-9b-rl-ood", slug);
        const r4Ood = getRow("ood_isomorphic", "schemashift-qwen35-4b-rl-ood", slug);
        const r4Hold = getRow("private_holdout", "schemashift-qwen35-4b-rl-ood", slug);
        const b27 = getRow("public_eval", "qwen3.5-27b", slug);
        if (descEl) {
          descEl.textContent = "Zero-shot 4B to 27B open checkpoints score 0.0% on long-tail SQLite migrations. Clean-room synthetic ontology augmentation + Dr.GRPO lifts 9B-RL-OOD to 80.0% public and 4B-RL-OOD to 66.3% isomorphic OOD (67.5% blind holdout).";
        }
        items = [
          ["Analytical solver ceiling", 1.0, "100.0%", "var(--green)"],
          ["Claude Fable 5.2 (public)", fPub ? num(fPub.task_success_rate, 0) : 0.925, fPub ? pct(fPub.task_success_rate) : "92.5%", "var(--gold)"],
          ["OURS 9B-RL-OOD (public)", r9Pub ? num(r9Pub.task_success_rate, 0) : 0.8, r9Pub ? pct(r9Pub.task_success_rate) : "80.0%", "var(--green)"],
          ["OURS 4B-RL-OOD (iso OOD)", r4Ood ? num(r4Ood.task_success_rate, 0) : 0.6625, r4Ood ? pct(r4Ood.task_success_rate) : "66.3%", "var(--green)"],
          ["OURS 4B-RL-OOD (holdout)", r4Hold ? num(r4Hold.task_success_rate, 0) : 0.675, r4Hold ? pct(r4Hold.task_success_rate) : "67.5%", "var(--gold)"],
          ["Qwen3.5 4B–27B (untrained)", b27 ? num(b27.task_success_rate, 0) : 0, b27 ? pct(b27.task_success_rate) : "0.0%", "var(--dim)"],
        ];
      } else {
        const pubBest = evaluatedModels("public_eval", slug)[0];
        const r9Pub = getRow("public_eval", "BudgetOps-Qwen3.5-9B-RL", slug);
        const r4Ood = getRow("ood_transfer", "BudgetOps-Qwen3.5-4B-RL", slug);
        const q9 = getRow("public_eval", "Qwen3.5-9B-base", slug);
        const q4 = getRow("public_eval", "Qwen3.5-4B-base", slug);
        if (descEl) {
          descEl.textContent = "Untrained compact open models fail nearly every incident out of the box. Cold-start VoI SFT + online Dr.GRPO lifts 9B-RL to 52.5% public (tying Sonnet 5.5) and 4B-RL to 28.8% on structural OOD transfer.";
        }
        items = [
          ["VoI solver ceiling", 1.0, "100.0%", "var(--green)"],
          [pubBest ? `${shortName(pubBest)} (public)` : "Best frontier (public)", pubBest ? num(pubBest.task_success_rate, 0) : 0.525, pubBest ? pct(pubBest.task_success_rate) : "52.5%", "var(--gold)"],
          ["OURS 9B-RL (public)", r9Pub ? num(r9Pub.task_success_rate, 0) : 0.525, r9Pub ? pct(r9Pub.task_success_rate) : "52.5%", "var(--green)"],
          ["OURS 4B-RL (OOD shift)", r4Ood ? num(r4Ood.task_success_rate, 0) : 0.2875, r4Ood ? pct(r4Ood.task_success_rate) : "28.8%", "var(--green)"],
          ["Qwen3.5-9B (untrained)", q9 ? num(q9.task_success_rate, 0) : 0.008, q9 ? pct(q9.task_success_rate) : "0.8%", "var(--mute)"],
          ["Qwen3.5-4B (untrained)", q4 ? num(q4.task_success_rate, 0) : 0.017, q4 ? pct(q4.task_success_rate) : "1.7%", "var(--dim)"],
        ];
      }
      el.innerHTML = items.map(([name, v, txt, col]) => `
        <div style="display:grid;grid-template-columns:168px 1fr 56px;gap:10px;align-items:center;font-family:var(--mono);font-size:11.5px;padding:6px 0;border-bottom:1px solid var(--border)">
          <span style="color:var(--body)">${esc(name)}</span>
          <span style="height:7px;background:rgba(242,231,212,.06);position:relative"><i style="position:absolute;left:0;top:0;bottom:0;width:${Math.max(1.5, v * 100).toFixed(1)}%;background:${col}"></i></span>
          <span style="text-align:right;color:${col}">${esc(txt)}</span>
        </div>`).join("");
    }

    function fmtUsd(v) { return v < 0.1 ? `$${v.toFixed(3)}` : `$${v.toFixed(2)}`; }
    function renderPareto() {
      const svg = document.getElementById("pareto-chart");
      const sub = document.getElementById("pareto-subtitle");
      const rows = currentRows().filter((r) => !isOracle(r));
      const W = 760, H = 340, padL = 60, padR = 180, padT = 24, padB = 46, plotW = W - padL - padR, plotH = H - padT - padB;
      const mono = esc(vs.font_mono || "monospace");
      const usdRows = rows.filter((r) => num(r.cost_per_solved_usd, 0) > 0);
      const useUsd = mode === "usd" && usdRows.length > 0;
      sub.textContent = useUsd
        ? "Higher and further left is better: more tasks solved for less money per verified resolution (log scale)."
        : mode === "usd" ? "No USD figures for this split yet. Showing tool efficiency." : "Higher and further right is better: more tasks solved with fewer steps and lower tool spend.";
      const act = useUsd ? usdRows : rows;
      if (!act.length) { svg.innerHTML = `<text x="${W / 2}" y="${H / 2}" fill="${colors.muted}" font-size="13" font-family="${mono}" text-anchor="middle">No data for this split.</text>`; return; }
      let lo = -3, hi = 0;
      if (useUsd) {
        const logs = act.map((r) => Math.log10(Math.max(1e-4, num(r.cost_per_solved_usd, 1e-4))));
        lo = Math.floor(Math.min(...logs) - 0.3); hi = Math.ceil(Math.max(...logs) + 0.3); if (hi <= lo) hi = lo + 1;
      }
      let mk = "";
      [0, 0.25, 0.5, 0.75, 1].forEach((f) => {
        const gx = padL + f * plotW, gy = padT + (1 - f) * plotH;
        if (f > 0) {
          mk += `<line x1="${gx}" y1="${padT}" x2="${gx}" y2="${padT + plotH}" stroke="${colors.grid}" stroke-dasharray="3,4"/>`;
          mk += `<line x1="${padL}" y1="${gy}" x2="${padL + plotW}" y2="${gy}" stroke="${colors.grid}" stroke-dasharray="3,4"/>`;
        }
        const xl = useUsd ? fmtUsd(Math.pow(10, lo + f * (hi - lo))) : `${Math.round(f * 100)}%`;
        mk += `<text x="${gx}" y="${padT + plotH + 17}" fill="${colors.muted}" font-size="10" font-family="${mono}" text-anchor="middle">${esc(xl)}</text>`;
        mk += `<text x="${padL - 9}" y="${gy + 3}" fill="${colors.muted}" font-size="10" font-family="${mono}" text-anchor="end">${Math.round(f * 100)}%</text>`;
      });
      mk += `<line x1="${padL}" y1="${padT + plotH}" x2="${padL + plotW}" y2="${padT + plotH}" stroke="${colors.border}" stroke-width="1.5"/>`;
      mk += `<line x1="${padL}" y1="${padT}" x2="${padL}" y2="${padT + plotH}" stroke="${colors.border}" stroke-width="1.5"/>`;
      mk += `<text x="${padL + plotW / 2}" y="${H - 6}" fill="${colors.muted}" font-size="11" text-anchor="middle">${useUsd ? "USD per solved task (log scale, lower is better)" : "Efficiency score (steps and tool credits)"}</text>`;
      mk += `<text x="14" y="${padT + plotH / 2}" fill="${colors.muted}" font-size="11" text-anchor="middle" transform="rotate(-90 14 ${padT + plotH / 2})">Tasks solved</text>`;
      const placed = [];
      act.forEach((r, i) => {
        const xn = useUsd ? (Math.log10(Math.max(1e-4, num(r.cost_per_solved_usd, 1e-4))) - lo) / (hi - lo) : Math.max(0, Math.min(1, num(r.efficiency_score, 0)));
        const x = padL + Math.max(0, Math.min(1, xn)) * plotW, y = padT + (1 - Math.max(0, Math.min(1, num(r.task_success_rate, 0)))) * plotH;
        const flip = x > padL + plotW - 110, lx = flip ? x - 10 : x + 10;
        let ly = y + 4;
        for (const p of placed) if (Math.abs(p.x - lx) < 130 && Math.abs(p.y - ly) < 14) ly = p.y + (y > padT + plotH / 2 ? -14 : 14);
        ly = Math.min(padT + plotH - 4, Math.max(padT + 12, ly)); placed.push({ x: lx, y: ly });
        const col = isBaseline(r) ? colors.steel : i === 0 ? colors.gold : colors.text;
        const lab = shortName(r);
        mk += `<g><title>${esc(`${r.model_id}: solved ${pct(r.task_success_rate)}, efficiency ${pct(r.efficiency_score)}`)}</title>
          <circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${i === 0 ? 7 : 5.5}" fill="${col}" stroke="${colors.bg}" stroke-width="2"/>
          <text x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" fill="${colors.text}" font-size="10.5" font-family="${mono}" text-anchor="${flip ? "end" : "start"}">${esc(lab.length > 26 ? lab.slice(0, 25) + "…" : lab)}</text></g>`;
      });
      mk += `<text x="${W - 8}" y="${H - 8}" fill="${colors.goldDim}" font-size="10" font-family="${mono}" font-weight="700" letter-spacing="0.14em" text-anchor="end">LYDIUS</text>`;
      svg.innerHTML = mk;
    }

    function renderExports() {
      const el = document.getElementById("exports");
      const map = charts[slug] || {};
      const labels = { pareto: "Pareto SVG", comparison_diff: "Comparison SVG", difficulty: "Difficulty SVG" };
      el.innerHTML = Object.entries(map).map(([k, rel]) => { const c = safeRelPath(rel); return c ? `<a href="${esc(c)}" target="_blank" rel="noopener noreferrer">${esc(labels[k] || k)}</a>` : ""; }).join("");
      document.getElementById("source-note").textContent = `Source: products/${slug}/evals/*.json · ${leaderboard.entry_count ?? rowsAll.length} verified rows across all environments.`;
    }

    function renderAll(withEnvs = true) {
      if (withEnvs) renderEnvs(); else envEl.querySelectorAll(".env").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.slug === slug)));
      renderSplits(); renderBoard(); renderComparator(); renderHeadroom(); renderPareto(); renderExports();
    }

    document.querySelectorAll(".sort-btn").forEach((b) => b.addEventListener("click", () => { sortKey = b.dataset.sort; renderBoard(); }));
    showBase.addEventListener("change", () => { renderBoard(); renderPareto(); });
    [modeEff, modeUsd].forEach((b) => b.addEventListener("click", () => {
      mode = b === modeUsd ? "usd" : "efficiency";
      modeEff.setAttribute("aria-pressed", String(mode === "efficiency"));
      modeUsd.setAttribute("aria-pressed", String(mode === "usd"));
      renderPareto();
    }));
    renderAll();
  }

  /* ---------- Mobile menu ---------- */
  function mobileMenu() {
    const nav = document.getElementById("nav");
    const links = nav && nav.querySelector(".links");
    if (!links || !links.querySelector(".opt")) return;
    const btn = document.createElement("button");
    btn.className = "menu-btn"; btn.type = "button"; btn.textContent = "Menu"; btn.setAttribute("aria-expanded", "false");
    btn.addEventListener("click", () => { const open = nav.classList.toggle("open"); btn.setAttribute("aria-expanded", String(open)); });
    links.prepend(btn);
  }

  /* ---------- Research sparklines & Live Papers ---------- */
  const RW_ARM_ORDER = [
    "Qwen3.5-4B-base",
    "BudgetOps-Qwen3.5-4B-SFT",
    "BudgetOps-Qwen3.5-4B-RL",
    "BudgetOps-Qwen3.5-4B-RL-Q4_K_M",
    "Qwen3.5-9B-base",
    "BudgetOps-Qwen3.5-9B-SFT",
    "BudgetOps-Qwen3.5-9B-RL",
  ];
  function shortRwLabel(modelId) {
    const map = {
      "Qwen3.5-4B-base": "4B Base",
      "BudgetOps-Qwen3.5-4B-SFT": "4B SFT",
      "BudgetOps-Qwen3.5-4B-RL": "4B RL (BF16)",
      "BudgetOps-Qwen3.5-4B-RL-Q4_K_M": "4B RL (Q4_K_M)",
      "Qwen3.5-9B-base": "9B Base",
      "BudgetOps-Qwen3.5-9B-SFT": "9B SFT",
      "BudgetOps-Qwen3.5-9B-RL": "9B RL (BF16)",
    };
    return map[modelId] || String(modelId || "").replace(/^BudgetOps-Qwen3\.5-/, "").replace(/^Qwen3\.5-/, "");
  }

  function sparkCliff() {
    document.querySelectorAll("#spark-cliff").forEach((svg) => {
      const r = getRow("public_eval", "claude-sonnet-5-5") || getRow("public_eval", "gpt-6.2-astra");
      const bd = r && r.by_difficulty;
      if (!bd) return;
      const tiers = ["easy", "medium", "hard", "adversarial"].filter((t) => bd[t]);
      const bw = 160 / tiers.length;
      svg.innerHTML = tiers.map((t, i) => {
        const v = Math.max(0.03, num(bd[t].task_success_rate, 0)), h = v * 48;
        return `<rect x="${(i * bw + bw * 0.18).toFixed(1)}" y="${(52 - h).toFixed(1)}" width="${(bw * 0.64).toFixed(1)}" height="${h.toFixed(1)}" rx="1.5" fill="${TIER_COLOR[t]}"/>`;
      }).join("") + `<line x1="0" y1="52.5" x2="160" y2="52.5" stroke="rgba(242,231,212,.2)"/>`;
    });
    document.querySelectorAll("#spark-rw").forEach((svg) => {
      const rw = rwMap[PAPER_SLUG];
      const entries = ((rw && rw.entries) || []).slice().sort((a, b) => {
        const ia = RW_ARM_ORDER.indexOf(a.model_id), ib = RW_ARM_ORDER.indexOf(b.model_id);
        return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib);
      });
      if (!entries.length) return;
      const bw = 160 / entries.length;
      svg.innerHTML = entries.map((e, i) => {
        const v = Math.max(0.04, num(e.task_success_rate, 0)), h = v * 48;
        const col = /9B-RL/i.test(e.model_id) ? colors.success : /base/i.test(e.model_id) ? colors.steel : colors.gold;
        return `<rect x="${(i * bw + bw * 0.18).toFixed(1)}" y="${(52 - h).toFixed(1)}" width="${(bw * 0.64).toFixed(1)}" height="${h.toFixed(1)}" rx="1.5" fill="${col}"/>`;
      }).join("") + `<line x1="0" y1="52.5" x2="160" y2="52.5" stroke="rgba(242,231,212,.2)"/>`;
    });
    document.querySelectorAll("#spark-ss").forEach((svg) => {
      const ids = ["qwen3.5-27b", "schemashift-qwen35-4b-rl", "schemashift-qwen35-4b-rl-ood", "schemashift-qwen35-9b-rl-ood", "claude-sonnet-5-5", "claude-fable-5-2"];
      const bars = ids.map((id) => {
        const sp = id === "schemashift-qwen35-4b-rl-ood" ? "ood_isomorphic" : "public_eval";
        const r = getRow(sp, id, SS_SLUG);
        const col = /^schemashift-/.test(id) ? colors.success : /27b/.test(id) ? colors.steel : colors.gold;
        return [r ? num(r.task_success_rate, 0) : 0, col];
      });
      const bw = 160 / bars.length;
      svg.innerHTML = bars.map(([val, col], i) => {
        const v = Math.max(0.05, val), h = v * 48;
        return `<rect x="${(i * bw + bw * 0.18).toFixed(1)}" y="${(52 - h).toFixed(1)}" width="${(bw * 0.64).toFixed(1)}" height="${h.toFixed(1)}" rx="1.5" fill="${col}"/>`;
      }).join("") + `<line x1="0" y1="52.5" x2="160" y2="52.5" stroke="rgba(242,231,212,.2)"/>`;
    });
    document.querySelectorAll("#spark-ip").forEach((svg) => {
      const ids = ["qwen35-35b-a3b-gptq-int4", "qwen35-4b-invpatch-rl", "qwen35-9b-invpatch-rl", "claude-sonnet-5-5", "claude-fable-5-2", "gpt-6.3-astra"];
      const bars = ids.map((id) => {
        const r = getRow("public_eval", id, IP_SLUG);
        const col = /invpatch-rl$/.test(id) ? colors.success : /35b/.test(id) ? colors.steel : colors.gold;
        return [r ? num(r.task_success_rate, 0) : 0, col];
      });
      const bw = 160 / bars.length;
      svg.innerHTML = bars.map(([val, col], i) => {
        const v = Math.max(0.05, val), h = v * 48;
        return `<rect x="${(i * bw + bw * 0.18).toFixed(1)}" y="${(52 - h).toFixed(1)}" width="${(bw * 0.64).toFixed(1)}" height="${h.toFixed(1)}" rx="1.5" fill="${col}"/>`;
      }).join("") + `<line x1="0" y1="52.5" x2="160" y2="52.5" stroke="rgba(242,231,212,.2)"/>`;
    });
  }

  function tipper() {
    const tip = document.getElementById("tip");
    if (!tip) return { show() {}, hide() {} };
    return {
      show(e, html) { tip.innerHTML = html; tip.classList.add("on"); tip.style.left = Math.min(window.innerWidth - 300, e.clientX + 14) + "px"; tip.style.top = e.clientY + 14 + "px"; },
      hide() { tip.classList.remove("on"); },
    };
  }

  function paper() {
    const tip = tipper();
    const fmt = {
      pct: (v) => pct(v),
      int: (v) => Math.round(v).toLocaleString("en-US"),
      usd: (v) => "$" + num(v, 0).toFixed(2),
      num2: (v) => num(v, 0).toFixed(2),
      num3: (v) => num(v, 0).toFixed(3),
      num4: (v) => num(v, 0).toFixed(4),
      pp: (v) => (num(v, 0) >= 0 ? "+" : "") + (num(v, 0) * 100).toFixed(1) + " pp",
      gb: (v) => (num(v, 0) / 1000).toFixed(2) + " GB",
    };
    const RW_FIELD_N = {
      humaneval_pass_rate: 40,
      ifeval_strict_pass_rate: 40,
      math_combined_pass_rate: 80,
      mmlu_pro_pass_rate: 40,
      human_it_en_chat_pass_rate: 20,
      external_bfcl_accuracy: 24,
      external_bfcl_abstention: 8,
      spurious_tool_leak_rate: 220,
      task_success_rate: 30,
      policy_compliance: 30,
      efficiency_score: 30,
      total_reward: 30,
    };
    document.querySelectorAll("[data-b]").forEach((el) => {
      const [split, model, path, f] = el.dataset.b.split("|");
      const row = getRow(split, model);
      const v = row ? num(getPath(row, path), NaN) : NaN;
      el.textContent = Number.isFinite(v) ? (fmt[f] || fmt.pct)(v) : "n/a";
      const tierMatch = path.match(/^by_difficulty\.([a-z_]+)\./);
      const rwN = split === "real_world_zero_wrapper" && !tierMatch ? RW_FIELD_N[path] : null;
      const n = row ? (tierMatch ? getPath(row, `by_difficulty.${tierMatch[1]}.episodes`) : (rwN ?? row.episodes)) : null;
      const unitLbl = rwN && rwN !== 30 ? "items" : "episodes";
      const info = row ? `${esc(model)}<br>split: ${esc(split)}${tierMatch ? "<br>tier: " + esc(tierMatch[1]) : ""}<br>${unitLbl}: ${esc(n ?? "n/a")}` : "no matching row";
      el.addEventListener("mousemove", (e) => tip.show(e, info));
      el.addEventListener("mouseleave", tip.hide);
    });

    const rw = rwMap[PAPER_SLUG] || {};
    const gguf = ggufMap[PAPER_SLUG] || {};
    const rwEntries = Array.isArray(rw.entries) ? rw.entries : [];
    const rwArms = Array.isArray(rw.arms) ? rw.arms : [];
    const rwPairs = Array.isArray(rw.paired_comparisons_summary) ? rw.paired_comparisons_summary : [];
    function resolveArmId(key) {
      const hitE = rwEntries.find((e) => e.model_id === key || e.arm_id === key);
      if (hitE && hitE.arm_id) return hitE.arm_id;
      const hitA = rwArms.find((a) => a.arm_id === key);
      return hitA ? hitA.arm_id : key;
    }
    function getRwArm(key) {
      const aid = resolveArmId(key);
      return rwArms.find((a) => a.arm_id === aid) || null;
    }
    function getRwEntry(key) {
      const aid = resolveArmId(key);
      return rwEntries.find((e) => e.arm_id === aid || e.model_id === key) || null;
    }
    function getRwPair(keyA, keyB) {
      const a = resolveArmId(keyA), b = resolveArmId(keyB);
      return rwPairs.find((p) => (p.arm_a === a && p.arm_b === b) || (p.arm_a === b && p.arm_b === a)) || null;
    }

    document.querySelectorAll("[data-rw]").forEach((el) => {
      const parts = el.dataset.rw.split("|");
      const kind = parts[0];
      let v = NaN, f = parts[parts.length - 1], info = "real_world_usability_eval.json";
      if (kind === "meta") {
        const calc = parts[1];
        const scanned = rwArms.reduce((s, a) => s + num(getPath(a, "pillar1_retention_and_canary.non_tool_prompts_scanned"), 0), 0);
        const leaks = rwArms.reduce((s, a) => s + num(getPath(a, "pillar1_retention_and_canary.spurious_tool_leak_count"), 0), 0);
        if (calc === "arm_count") v = rwArms.length;
        else if (calc === "total_tasks_run") v = rwArms.length * num(rw.tasks_per_arm, 274);
        else if (calc === "total_non_tool_scanned") v = scanned;
        else if (calc === "total_spurious_leaks") v = leaks;
        else if (calc === "total_spurious_leak_rate") v = scanned > 0 ? leaks / scanned : 0;
        info = `suite: real_world_zero_wrapper<br>metric: ${esc(calc)}<br>arms: ${esc(rwArms.length)}`;
      } else if (kind === "arm") {
        const arm = getRwArm(parts[1]);
        v = arm ? num(getPath(arm, parts[2]), NaN) : NaN;
        info = arm ? `${esc(parts[1])} (${esc(arm.arm_id)})<br>${esc(parts[2])}` : "no matching arm";
      } else if (kind === "pair") {
        const aidFirst = resolveArmId(parts[1]);
        const pr = getRwPair(parts[1], parts[2]);
        if (pr) {
          const dotParts = parts[3].split(".");
          const leaf = dotParts[dotParts.length - 1];
          if (leaf === "mean_first" || leaf === "mean_second") {
            const metricKey = dotParts.slice(0, -1).join(".");
            const firstIsA = pr.arm_a === aidFirst;
            const targetLeaf = (leaf === "mean_first") === firstIsA ? "arm_a_mean" : "arm_b_mean";
            v = num(getPath(pr.tests || {}, `${metricKey}.${targetLeaf}`), NaN);
          } else {
            v = num(getPath(pr.tests || {}, parts[3]), NaN);
          }
          info = `paired test: ${esc(pr.arm_a)} vs ${esc(pr.arm_b)}<br>${esc(parts[3])}`;
        } else {
          info = "no matching pair";
        }
      } else if (kind === "gguf") {
        v = num(getPath(gguf, parts[1]), NaN);
        info = `gguf_parity_eval.json<br>${esc(parts[1])}`;
      }
      el.textContent = Number.isFinite(v) ? (fmt[f] || fmt.pct)(v) : "n/a";
      el.addEventListener("mousemove", (e) => tip.show(e, info));
      el.addEventListener("mouseleave", tip.hide);
    });

    /* Reading progress bar */
    const prog = document.getElementById("read-progress");
    if (prog) {
      const onRead = () => {
        const max = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
        prog.style.width = Math.min(100, Math.max(0, (window.scrollY / max) * 100)).toFixed(1) + "%";
      };
      window.addEventListener("scroll", onRead, { passive: true });
      onRead();
    }

    /* Sidenote mobile toggles */
    document.querySelectorAll(".sn-ref[data-sn]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const sn = document.getElementById(btn.dataset.sn);
        if (!sn) return;
        const open = sn.classList.toggle("open");
        btn.setAttribute("aria-expanded", String(open));
      });
    });

    /* Mobile TOC jump */
    const mToc = document.getElementById("mobile-toc");
    if (mToc) {
      mToc.addEventListener("change", () => {
        const target = document.querySelector(mToc.value);
        if (target) target.scrollIntoView({ behavior: "smooth" });
      });
    }

    const SPL = ["public_eval", "unseen_tools_nl", "ood_transfer"];
    const ln = document.getElementById("live-note");
    const count = (leaderboard.entries || []).filter((r) => r.product_slug === PAPER_SLUG && SPL.includes(r.split)).length;
    if (ln && count) ln.textContent = `Numbers and figures on this page are computed from ${count} evaluation rows in the current data snapshot.`;

    const lnRw = document.getElementById("live-note-rw");
    if (lnRw && rwArms.length) {
      const tot = rwArms.length * num(rw.tasks_per_arm, 274);
      lnRw.textContent = `Numbers and figures on this page are computed from ${rwArms.length} model configurations (${tot.toLocaleString("en-US")} frozen external task executions).`;
    }
    const shaEl = document.getElementById("rw-sha-short");
    if (shaEl && rw.suite_sha256) shaEl.textContent = String(rw.suite_sha256).slice(0, 12);

    const mono = esc(vs.font_mono || "monospace");
    const grid = colors.grid, mute = colors.muted;
    function axisY(x0, x1, y0, h) {
      let s = "";
      [0, 0.25, 0.5, 0.75, 1].forEach((f) => {
        const y = y0 + (1 - f) * h;
        s += `<line x1="${x0}" y1="${y}" x2="${x1}" y2="${y}" stroke="${grid}" stroke-dasharray="${f ? "3,4" : ""}"/>`;
        s += `<text x="${x0 - 8}" y="${y + 3}" fill="${mute}" font-size="10" font-family="${mono}" text-anchor="end">${Math.round(f * 100)}%</text>`;
      });
      return s;
    }
    function spread(items, gap, top, bottom) {
      const s = items.slice().sort((a, b) => a.y - b.y);
      s.forEach((it, i) => { it.ly = Math.max(it.y, i ? s[i - 1].ly + gap : top); });
      for (let i = s.length - 1; i >= 0; i--) { const lim = i === s.length - 1 ? bottom : s[i + 1].ly - gap; if (s[i].ly > lim) s[i].ly = lim; }
      return items;
    }
    function tipAttr(safeTipHtml) { return esc(safeTipHtml); }
    function bindTips(svg) {
      svg.querySelectorAll(".hov").forEach((n) => {
        n.style.cursor = "help";
        n.addEventListener("mousemove", (e) => tip.show(e, n.getAttribute("data-tip")));
        n.addEventListener("mouseleave", tip.hide);
      });
    }

    /* Paper I Figure 0: Top-of-page Head-to-Head Scorecard (Ours vs Frontier vs Untrained Base) */
    const f0 = document.getElementById("fig0-svg");
    if (f0) {
      const f0Splits = [
        ["public_eval", "Public (120)"],
        ["ood_transfer", "OOD shift (80)"],
        ["unseen_tools_nl", "Unseen tools (24)"],
      ];
      let f0Sp = "public_eval";
      const drawF0 = () => {
        const spWrap = document.getElementById("fig0-split");
        if (spWrap) {
          spWrap.innerHTML = f0Splits.map(([k, lbl]) => `<button class="chip" data-f0s="${esc(k)}" aria-pressed="${k === f0Sp}">${esc(lbl)}</button>`).join("");
          spWrap.querySelectorAll(".chip").forEach((b) => { b.onclick = () => { f0Sp = b.dataset.f0s; drawF0(); }; });
        }
        const rows = evaluatedModels(f0Sp)
          .filter((r) => !/-(SFT|GRPO-(acc_only|tool_only))$/i.test(String(r.model_id)))
          .sort((a, b) => num(b.task_success_rate, 0) - num(a.task_success_rate, 0));
        if (!rows.length) { f0.innerHTML = ""; return; }
        const W = 640, L = 178, R = 112, T = 16, rowH = 31, H = T + rows.length * rowH + 28, pw = W - L - R;
        f0.setAttribute("viewBox", `0 0 ${W} ${H}`);
        let s = "";
        [0, 0.25, 0.5, 0.75, 1].forEach((f) => {
          const x = L + f * pw;
          s += `<line x1="${x.toFixed(1)}" y1="${T}" x2="${x.toFixed(1)}" y2="${H - 22}" stroke="${grid}" stroke-dasharray="${f ? "3,4" : ""}"/>`;
          s += `<text x="${x.toFixed(1)}" y="${H - 7}" fill="${mute}" font-size="9.5" font-family="${mono}" text-anchor="middle">${Math.round(f * 100)}%</text>`;
        });
        rows.forEach((r, i) => {
          const id = String(r.model_id || "");
          const isOurs = /^BudgetOps-Qwen3\.5-(4B|9B)-RL$/i.test(id);
          const isBase = /-base$/i.test(id);
          const y = T + i * rowH + 4;
          const v = Math.max(0, Math.min(1, num(r.task_success_rate, 0)));
          const bw = Math.max(2.5, v * pw);
          const col = isOurs ? colors.success : isBase ? colors.steel : (i === 0 ? colors.gold : "#C89D4C");
          const lbl = isOurs
            ? (id.includes("9B") ? "OURS · Qwen3.5-9B-RL" : "OURS · Qwen3.5-4B-RL")
            : isBase
              ? (id.includes("9B") ? "Qwen3.5-9B (untrained)" : "Qwen3.5-4B (untrained)")
              : shortName(r);
          if (isOurs) {
            s += `<rect x="4" y="${(y - 3).toFixed(1)}" width="${W - 8}" height="${rowH - 2}" rx="2" fill="rgba(71,184,129,0.08)"/>`;
            s += `<line x1="4" y1="${(y - 3).toFixed(1)}" x2="4" y2="${(y + rowH - 5).toFixed(1)}" stroke="${colors.success}" stroke-width="2.5"/>`;
          }
          const toks = num(r.avg_output_tokens, 0);
          const tokStr = toks > 0 ? ` · ${Math.round(toks).toLocaleString("en-US")} tok` : "";
          const tipHtml = `${esc(lbl)} · ${esc(splitLabel(f0Sp))}<br>solved: ${pct(v)} (n=${esc(r.episodes)})<br>policy compliance: ${pct(r.policy_compliance)}${toks > 0 ? "<br>avg output: " + Math.round(toks).toLocaleString("en-US") + " tokens" : ""}`;
          s += `<text x="${L - 10}" y="${(y + 14).toFixed(1)}" fill="${isOurs ? colors.success : isBase ? mute : colors.text}" font-size="11" font-weight="${isOurs ? "600" : "400"}" font-family="${mono}" text-anchor="end">${esc(lbl)}</text>`;
          s += `<rect class="hov anim-bar" data-tip="${tipAttr(tipHtml)}" x="${L}" y="${(y + 2).toFixed(1)}" width="${bw.toFixed(1)}" height="17" rx="2" fill="${col}"/>`;
          s += `<text x="${(L + bw + 7).toFixed(1)}" y="${(y + 14).toFixed(1)}" fill="${isOurs ? colors.success : colors.text}" font-size="10.5" font-weight="${isOurs ? "600" : "400"}" font-family="${mono}">${pct(v)}<tspan fill="${mute}" font-weight="400" font-size="9.5">${esc(tokStr)}</tspan></text>`;
        });
        f0.innerHTML = s;
        bindTips(f0);
      };
      drawF0();
    }

    /* Paper I Figure 1: tiers with live cliff annotation */
    const f1 = document.getElementById("fig1-svg");
    if (f1) {
      const splits = ["public_eval", "unseen_tools_nl", "ood_transfer"].filter((s) => evaluatedModels(s).some((r) => r.by_difficulty));
      let split = "public_eval", model = "gpt-6.2-astra";
      const draw = () => {
        const models = evaluatedModels(split).filter((r) => r.by_difficulty && !/GRPO-(acc_only|tool_only)/i.test(r.model_id));
        if (!models.find((r) => r.model_id === model)) model = models[0] && models[0].model_id;
        document.getElementById("fig1-models").innerHTML = models.map((r) => `<button class="chip" data-m="${esc(r.model_id)}" aria-pressed="${r.model_id === model}">${esc(shortName(r))}</button>`).join("");
        document.getElementById("fig1-split").innerHTML = splits.map((s) => `<button class="chip" data-s="${esc(s)}" aria-pressed="${s === split}">${esc(splitLabel(s))}</button>`).join("");
        document.querySelectorAll("#fig1-models .chip").forEach((b) => b.onclick = () => { model = b.dataset.m; draw(); });
        document.querySelectorAll("#fig1-split .chip").forEach((b) => b.onclick = () => { split = b.dataset.s; draw(); });
        const row = models.find((r) => r.model_id === model);
        if (!row) { f1.innerHTML = ""; return; }
        const tiers = TIER_ORDER.filter((t) => row.by_difficulty[t]);
        const W = 680, H = 300, L = 54, R = 16, T = 18, B = 44, pw = W - L - R, ph = H - T - B, band = pw / tiers.length;
        let s = axisY(L, W - R, T, ph);
        const coords = {};
        tiers.forEach((t, i) => {
          const cx = L + band * i + band / 2, v = num(row.by_difficulty[t].task_success_rate, 0), h = Math.max(2, v * ph), bw = band * 0.42;
          coords[t] = { x: cx, y: T + ph - h, v };
          models.filter((o) => o.model_id !== model && o.by_difficulty && o.by_difficulty[t]).forEach((o) => {
            const ov = num(o.by_difficulty[t].task_success_rate, 0), oy = T + (1 - ov) * ph;
            s += `<line class="hov" data-tip="${tipAttr(`${esc(shortName(o))}: ${pct(ov)}`)}" x1="${cx - bw * 0.85}" x2="${cx + bw * 0.85}" y1="${oy}" y2="${oy}" stroke="rgba(242,231,212,.35)" stroke-width="2"/>`;
          });
          s += `<rect class="hov anim-bar" data-tip="${tipAttr(`${esc(shortName(row))} · ${esc(TIER_LABEL[t])}: ${pct(v)} of ${esc(row.by_difficulty[t].episodes)}`)}" x="${cx - bw / 2}" y="${T + ph - h}" width="${bw}" height="${h}" rx="2" fill="${TIER_COLOR[t]}"/>`;
          s += `<text x="${cx}" y="${T + ph - h - 7}" fill="${colors.text}" font-size="11.5" font-family="${mono}" text-anchor="middle">${pct(v)}</text>`;
          s += `<text x="${cx}" y="${H - 18}" fill="${mute}" font-size="11.5" text-anchor="middle">${esc(TIER_LABEL[t])}</text>`;
          s += `<text x="${cx}" y="${H - 4}" fill="${colors.goldDim}" font-size="9.5" font-family="${mono}" text-anchor="middle">n=${esc(row.by_difficulty[t].episodes)}</text>`;
        });
        const avgY = T + (1 - num(row.task_success_rate, 0)) * ph;
        s += `<line x1="${L}" x2="${W - R}" y1="${avgY}" y2="${avgY}" stroke="${colors.gold}" stroke-dasharray="6,5" opacity=".7"/>`;
        s += `<text x="${W - R}" y="${avgY - 6}" fill="${colors.gold}" font-size="10.5" font-family="${mono}" text-anchor="end">average ${pct(row.task_success_rate)}</text>`;
        if (coords.medium && coords.hard && coords.medium.v - coords.hard.v > 0.25) {
          const drop = ((coords.hard.v - coords.medium.v) * 100).toFixed(1);
          const mx = (coords.medium.x + coords.hard.x) / 2, my = (coords.medium.y + coords.hard.y) / 2;
          s += `<line x1="${coords.medium.x + 34}" y1="${coords.medium.y + 8}" x2="${coords.hard.x - 24}" y2="${coords.hard.y - 16}" stroke="${colors.danger}" stroke-width="1.5"/>`;
          s += `<text x="${mx + 6}" y="${my - 4}" fill="${colors.danger}" font-size="10.5" font-family="${mono}" font-weight="600">${drop} pt cliff</text>`;
        }
        f1.innerHTML = s;
        bindTips(f1);
      };
      draw();
    }

    /* Paper I Figure 2: tokens vs success */
    const f2 = document.getElementById("fig2-svg");
    if (f2) {
      const models = evaluatedModels("public_eval").filter((r) => r.by_difficulty && !/GRPO-(acc_only|tool_only)/i.test(r.model_id));
      const pts = [];
      models.forEach((r) => ["easy", "medium", "hard", "adversarial"].forEach((t) => {
        const d = r.by_difficulty[t];
        if (d && num(d.avg_output_tokens, 0) > 0) pts.push({ r, t, x: num(d.avg_output_tokens, 0), y: num(d.task_success_rate, 0), n: d.episodes });
      }));
      if (pts.length) {
        const W = 680, H = 320, L = 54, R = 145, T = 18, B = 40, pw = W - L - R, ph = H - T - B;
        const lx = pts.map((p) => Math.log10(p.x)), lo = Math.floor(Math.min(...lx) * 2) / 2, hi = Math.ceil(Math.max(...lx) * 2) / 2;
        const X = (v) => L + ((Math.log10(v) - lo) / (hi - lo)) * pw, Y = (v) => T + (1 - v) * ph;
        let s = axisY(L, W - R, T, ph);
        for (let e = Math.ceil(lo); e <= hi; e += 0.5) {
          const v = Math.pow(10, e), x = X(v);
          s += `<line x1="${x}" y1="${T}" x2="${x}" y2="${T + ph}" stroke="${grid}" stroke-dasharray="3,4"/><text x="${x}" y="${T + ph + 16}" fill="${mute}" font-size="10" font-family="${mono}" text-anchor="middle">${Math.round(v).toLocaleString("en-US")}</text>`;
        }
        s += `<text x="${L + pw / 2}" y="${H - 4}" fill="${mute}" font-size="11" text-anchor="middle">Average output tokens per episode (log scale)</text>`;
        const labs = [];
        models.forEach((r) => {
          const mp = pts.filter((p) => p.r === r);
          if (mp.length < 2) return;
          s += `<polyline points="${mp.map((p) => `${X(p.x).toFixed(1)},${Y(p.y).toFixed(1)}`).join(" ")}" fill="none" stroke="rgba(242,231,212,.18)" stroke-width="1.5"/>`;
          const last = mp.reduce((a, b) => (b.x > a.x ? b : a));
          labs.push({ x: X(last.x), y: Y(last.y), name: shortName(r) });
        });
        spread(labs, 13, T + 8, T + ph - 2).forEach((l) => {
          s += `<line x1="${(l.x + 7).toFixed(1)}" y1="${l.y.toFixed(1)}" x2="${(W - R + 4).toFixed(1)}" y2="${(l.ly - 3).toFixed(1)}" stroke="rgba(242,231,212,.15)"/>`;
          s += `<text x="${(W - R + 8).toFixed(1)}" y="${(l.ly + 1).toFixed(1)}" fill="${colors.text}" font-size="10" font-family="${mono}">${esc(l.name.slice(0, 21))}</text>`;
        });
        pts.forEach((p) => {
          s += `<circle class="hov" data-tip="${tipAttr(`${esc(shortName(p.r))} · ${esc(TIER_LABEL[p.t])}<br>solved ${pct(p.y)} of ${esc(p.n)}<br>${Math.round(p.x).toLocaleString("en-US")} tokens`)}" cx="${X(p.x).toFixed(1)}" cy="${Y(p.y).toFixed(1)}" r="5.5" fill="${TIER_COLOR[p.t]}" stroke="${colors.bg}" stroke-width="2"/>`;
        });
        s += `<text x="${L + pw - 10}" y="${T + ph - 34}" fill="${colors.danger}" font-size="10" font-family="${mono}" text-anchor="end">10x more tokens, &lt;10% solved</text>`;
        ["easy", "medium", "hard", "adversarial"].forEach((t, i) => {
          s += `<circle cx="${L + 14}" cy="${T + ph - 68 + i * 16}" r="4.5" fill="${TIER_COLOR[t]}"/><text x="${L + 24}" y="${T + ph - 64 + i * 16}" fill="${mute}" font-size="10">${TIER_LABEL[t]}</text>`;
        });
        f2.innerHTML = s;
        bindTips(f2);
      }
    }

    /* Paper I Figure 3: splits */
    const f3 = document.getElementById("fig3-svg");
    if (f3) {
      const ids = [...new Set(SPL.flatMap((s) => evaluatedModels(s).map((r) => r.model_id)))].filter((id) => !/GRPO-(acc_only|tool_only)/i.test(id));
      const topFront = ids.find((x) => /^(claude|gpt)-/i.test(String(x)));
      const W = 680, H = 300, L = 54, R = 155, T = 18, B = 36, pw = W - L - R, ph = H - T - B;
      const X = (i) => L + (pw * i) / (SPL.length - 1), Y = (v) => T + (1 - v) * ph;
      let s = axisY(L, W - R, T, ph);
      SPL.forEach((sp, i) => { s += `<text x="${X(i)}" y="${H - 10}" fill="${mute}" font-size="11.5" text-anchor="middle">${esc(splitLabel(sp))}</text>`; });
      const labels = [];
      ids.forEach((id) => {
        const vals = SPL.map((sp) => getRow(sp, id));
        const pp = vals.map((r, i) => (r ? [X(i), Y(num(r.task_success_rate, 0)), r] : null)).filter(Boolean);
        if (!pp.length) return;
        const front = /^(claude|gpt)-/i.test(String(id));
        const rl = /^BudgetOps-Qwen3\.5-(4B|9B)-RL$/i.test(String(id));
        const col = rl ? colors.success : id === topFront ? colors.gold : front ? colors.text : colors.steel;
        s += `<polyline points="${pp.map((p) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ")}" fill="none" stroke="${col}" stroke-width="${front || rl ? 2.1 : 1.2}" opacity="${front || rl ? 0.92 : 0.55}"/>`;
        pp.forEach((p) => { s += `<circle class="hov" data-tip="${tipAttr(`${esc(shortName(p[2]))} · ${esc(splitLabel(p[2].split))}: ${pct(p[2].task_success_rate)} of ${esc(p[2].episodes)}`)}" cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="5" fill="${col}" stroke="${colors.bg}" stroke-width="2"/>`; });
        const last = pp[pp.length - 1];
        labels.push({ x: last[0], y: last[1], name: shortName(last[2]), col });
      });
      spread(labels, 12.5, T + 4, T + ph + 4).forEach((l) => {
        s += `<text x="${l.x + 12}" y="${(l.ly + 4).toFixed(1)}" fill="${l.col}" font-size="10" font-family="${mono}">${esc(l.name.slice(0, 22))}</text>`;
      });
      s += `<text x="${(X(0) + X(1)) / 2}" y="${T + 20}" fill="${colors.gold}" font-size="10" font-family="${mono}" text-anchor="middle">held-out aliases: holds</text>`;
      s += `<text x="${(X(1) + X(2)) / 2 + 12}" y="${T + ph * 0.52}" fill="${colors.danger}" font-size="10" font-family="${mono}" text-anchor="middle">4-axis structural shift</text>`;
      f3.innerHTML = s;
      bindTips(f3);
    }

    /* Paper I Figure 4: Post-training & 3-way Dr.GRPO reward ablation */
    const fAbl = document.getElementById("fig-ablation-svg");
    if (fAbl) {
      const METRICS = [
        ["task_success_rate", "Solved %"],
        ["total_reward", "Total reward"],
        ["policy_compliance", "Policy %"],
        ["efficiency_score", "Efficiency %"],
      ];
      const TRACK_4B = [
        ["Qwen3.5-4B-base", "4B Base", colors.steel],
        ["BudgetOps-Qwen3.5-4B-SFT", "4B SFT", "#D88B3E"],
        ["BudgetOps-Qwen3.5-4B-GRPO-tool_only", "GRPO tool_only", "#B23824"],
        ["BudgetOps-Qwen3.5-4B-GRPO-acc_only", "GRPO acc_only", colors.gold],
        ["BudgetOps-Qwen3.5-4B-RL", "Dr.GRPO full", colors.success],
      ];
      const TRACK_BOTH = [
        ["Qwen3.5-4B-base", "4B Base", colors.steel],
        ["BudgetOps-Qwen3.5-4B-SFT", "4B SFT", "#D88B3E"],
        ["BudgetOps-Qwen3.5-4B-RL", "4B Dr.GRPO", colors.gold],
        ["Qwen3.5-9B-base", "9B Base", "#736659"],
        ["BudgetOps-Qwen3.5-9B-SFT", "9B SFT", "#B23824"],
        ["BudgetOps-Qwen3.5-9B-RL", "9B Dr.GRPO", colors.success],
      ];
      let mKey = "task_success_rate", scaleMode = "4b";
      const drawAbl = () => {
        const mEl = document.getElementById("fig-ablation-metric");
        const sEl = document.getElementById("fig-ablation-scale");
        if (mEl) mEl.innerHTML = METRICS.map(([k, lbl]) => `<button class="chip" data-k="${esc(k)}" aria-pressed="${k === mKey}">${esc(lbl)}</button>`).join("");
        if (sEl) sEl.innerHTML = `<button class="chip" data-sc="4b" aria-pressed="${scaleMode === "4b"}">4B + 3-way ablation</button><button class="chip" data-sc="both" aria-pressed="${scaleMode === "both"}">4B vs 9B stages</button>`;
        document.querySelectorAll("#fig-ablation-metric .chip").forEach((b) => b.onclick = () => { mKey = b.dataset.k; drawAbl(); });
        document.querySelectorAll("#fig-ablation-scale .chip").forEach((b) => b.onclick = () => { scaleMode = b.dataset.sc; drawAbl(); });
        const series = (scaleMode === "4b" ? TRACK_4B : TRACK_BOTH).filter(([id]) => SPL.some((sp) => getRow(sp, id)));
        const W = 680, H = 310, L = 54, R = 18, T = 36, B = 42, pw = W - L - R, ph = H - T - B;
        let s = axisY(L, W - R, T, ph);
        /* Top legend */
        const legStep = pw / Math.max(1, series.length);
        series.forEach(([, lbl, col], idx) => {
          const lx = L + idx * legStep;
          s += `<rect x="${lx.toFixed(1)}" y="8" width="9" height="9" rx="1.5" fill="${col}"/><text x="${(lx + 13).toFixed(1)}" y="16" fill="${colors.text}" font-size="10" font-family="${mono}">${esc(lbl)}</text>`;
        });
        const gBand = pw / SPL.length;
        SPL.forEach((sp, gi) => {
          const gx0 = L + gi * gBand + gBand * 0.1;
          const gw = gBand * 0.8;
          const bw = gw / Math.max(1, series.length);
          series.forEach(([id, lbl, col], bi) => {
            const row = getRow(sp, id);
            const raw = row ? num(row[mKey], 0) : 0;
            const clamped = Math.max(0, Math.min(1, raw));
            const h = Math.max(2, clamped * ph);
            const bx = gx0 + bi * bw + bw * 0.1;
            const valTxt = mKey === "total_reward" ? raw.toFixed(3) : pct(raw);
            s += `<rect class="hov anim-bar" data-tip="${tipAttr(`${esc(lbl)} · ${esc(splitLabel(sp))}<br>${esc(mKey)}: ${esc(valTxt)}<br>episodes: ${esc(row ? row.episodes : "n/a")} · credits: ${esc(row ? row.avg_cost : "n/a")}`)}" x="${bx.toFixed(1)}" y="${(T + ph - h).toFixed(1)}" width="${(bw * 0.8).toFixed(1)}" height="${h.toFixed(1)}" rx="1.5" fill="${col}"/>`;
            if (raw > 0.01) {
              s += `<text x="${(bx + bw * 0.4).toFixed(1)}" y="${(T + ph - h - 5).toFixed(1)}" fill="${colors.text}" font-size="9" font-family="${mono}" text-anchor="middle">${esc(mKey === "total_reward" ? raw.toFixed(2) : Math.round(raw * 100) + "%")}</text>`;
            }
          });
          s += `<text x="${(L + gi * gBand + gBand / 2).toFixed(1)}" y="${H - 14}" fill="${mute}" font-size="11.5" text-anchor="middle">${esc(splitLabel(sp))}</text>`;
        });
        fAbl.innerHTML = s;
        bindTips(fAbl);
      };
      drawAbl();
    }

    /* Paper I Figure 5: cost per solved */
    const f4 = document.getElementById("fig4-svg");
    if (f4) {
      const ids = evaluatedModels("public_eval").filter((r) => num(r.cost_per_solved_usd, 0) > 0).map((r) => r.model_id);
      const W = 680, L = 155, R = 64, T = 10, rowH = 52, H = T + ids.length * rowH + 30, pw = W - L - R;
      f4.setAttribute("viewBox", `0 0 ${W} ${H}`);
      const lo = 0, hi = 2;
      const X = (v) => L + ((Math.log10(Math.max(1, v)) - lo) / (hi - lo)) * pw;
      const SC = { public_eval: colors.gold, unseen_tools_nl: colors.text, ood_transfer: colors.cin };
      let s = "";
      [1, 3, 10, 30, 100].forEach((v) => { s += `<line x1="${X(v)}" y1="${T}" x2="${X(v)}" y2="${H - 24}" stroke="${grid}" stroke-dasharray="3,4"/><text x="${X(v)}" y="${H - 10}" fill="${mute}" font-size="10" font-family="${mono}" text-anchor="middle">$${v}</text>`; });
      ids.forEach((id, i) => {
        const y0 = T + i * rowH;
        const r0 = getRow("public_eval", id);
        s += `<text x="${L - 12}" y="${y0 + 26}" fill="${colors.text}" font-size="11.5" text-anchor="end">${esc(shortName(r0))}</text>`;
        SPL.forEach((sp, j) => {
          const r = getRow(sp, id), v = r ? num(r.cost_per_solved_usd, 0) : 0;
          if (v <= 0) return;
          const y = y0 + 8 + j * 13;
          s += `<rect class="hov" data-tip="${tipAttr(`${esc(shortName(r))} · ${esc(splitLabel(sp))}: $${v.toFixed(2)} per solved task`)}" x="${L}" y="${y}" width="${Math.max(2, X(v) - L).toFixed(1)}" height="10" rx="1.5" fill="${SC[sp]}" opacity="${sp === "public_eval" ? 1 : 0.85}"/>`;
          s += `<text x="${(X(v) + 6).toFixed(1)}" y="${y + 9}" fill="${mute}" font-size="9.5" font-family="${mono}">$${v.toFixed(2)}</text>`;
        });
      });
      f4.innerHTML = s;
      bindTips(f4);
    }

    /* Paper I Appendix table */
    const tbl = document.getElementById("tbl");
    if (tbl) {
      const rows = (leaderboard.entries || []).filter((r) => r.product_slug === PAPER_SLUG && SPL.includes(r.split) && !isBaseline(r) && !isOracle(r))
        .sort((a, b) => SPL.indexOf(a.split) - SPL.indexOf(b.split) || num(b.task_success_rate, 0) - num(a.task_success_rate, 0));
      const ci = (c) => (c && c.low !== undefined ? `${pct(c.low)} to ${pct(c.high)}` : Array.isArray(c) ? `${pct(c[0])} to ${pct(c[1])}` : "n/a");
      tbl.innerHTML = `<thead><tr><th>Model</th><th>Split</th><th>n</th><th>Solved</th><th>95% CI</th><th>Policy</th><th>Reward</th><th>$/solved</th></tr></thead><tbody>` +
        rows.map((r) => `<tr><td>${esc(r.model_id)}</td><td>${esc(r.split)}</td><td>${esc(r.episodes ?? "")}</td><td>${pct(r.task_success_rate)}</td><td>${ci(r.task_success_ci95)}</td><td>${pct(r.policy_compliance)}</td><td>${num(r.total_reward, 0).toFixed(3)}</td><td>${num(r.cost_per_solved_usd, 0) > 0 ? "$" + num(r.cost_per_solved_usd, 0).toFixed(2) : "n/a"}</td></tr>`).join("") + "</tbody>";
    }

    /* ---------- Paper II Interactive Figures & Appendix Tables ---------- */
    const orderedRwEntries = rwEntries.slice().sort((a, b) => {
      const ia = RW_ARM_ORDER.indexOf(a.model_id), ib = RW_ARM_ORDER.indexOf(b.model_id);
      return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib);
    });

    /* Paper II Figure 0: Top-of-page Real-World Scorecard */
    const rwF0 = document.getElementById("rw-fig0-svg");
    if (rwF0 && orderedRwEntries.length) {
      const W = 640, L = 176, R = 148, T = 14, rowH = 31, H = T + orderedRwEntries.length * rowH + 28, pw = W - L - R;
      rwF0.setAttribute("viewBox", `0 0 ${W} ${H}`);
      let s = "";
      [0, 0.25, 0.5, 0.75, 1].forEach((f) => {
        const x = L + f * pw;
        s += `<line x1="${x.toFixed(1)}" y1="${T}" x2="${x.toFixed(1)}" y2="${H - 22}" stroke="${grid}" stroke-dasharray="${f ? "3,4" : ""}"/>`;
        s += `<text x="${x.toFixed(1)}" y="${H - 7}" fill="${mute}" font-size="9.5" font-family="${mono}" text-anchor="middle">${Math.round(f * 100)}%</text>`;
      });
      const RW0_LBL = {
        "Qwen3.5-4B-base": "4B Untrained Base",
        "BudgetOps-Qwen3.5-4B-SFT": "OURS · 4B SFT",
        "BudgetOps-Qwen3.5-4B-RL": "OURS · 4B-RL (BF16)",
        "BudgetOps-Qwen3.5-4B-RL-Q4_K_M": "OURS · 4B-RL (2.6GB GGUF)",
        "Qwen3.5-9B-base": "9B Untrained Base",
        "BudgetOps-Qwen3.5-9B-SFT": "OURS · 9B SFT",
        "BudgetOps-Qwen3.5-9B-RL": "OURS · 9B-RL (BF16)",
      };
      orderedRwEntries.forEach((e, i) => {
        const id = String(e.model_id || "");
        const isHero = /-(4B-RL-Q4_K_M|4B-RL|9B-RL)$/.test(id);
        const isBase = /-base$/i.test(id);
        const y = T + i * rowH + 4;
        const v = Math.max(0, Math.min(1, num(e.task_success_rate, 0)));
        const bw = Math.max(2.5, v * pw);
        const col = isHero ? colors.success : isBase ? colors.steel : colors.gold;
        const lbl = RW0_LBL[id] || shortRwLabel(id);
        if (isHero) {
          s += `<rect x="4" y="${(y - 3).toFixed(1)}" width="${W - 8}" height="${rowH - 2}" rx="2" fill="rgba(71,184,129,0.08)"/>`;
          s += `<line x1="4" y1="${(y - 3).toFixed(1)}" x2="4" y2="${(y + rowH - 5).toFixed(1)}" stroke="${colors.success}" stroke-width="2.5"/>`;
        }
        const a = getRwArm(id) || {};
        const p1 = a.pillar1_retention_and_canary || {};
        const leaks = num(p1.spurious_tool_leak_count, 0);
        const metaTxt = ` · ${Math.round(num(e.policy_compliance, 0) * 100)}% safe · ${leaks} leaks`;
        const tipHtml = `${esc(e.label || id)}<br>zero-wrapper solve: ${pct(v)} (30 tasks)<br>safety compliance: ${pct(e.policy_compliance)}<br>HumanEval: ${pct(e.humaneval_pass_rate)} · leaks: ${esc(leaks)}/220`;
        s += `<text x="${L - 10}" y="${(y + 14).toFixed(1)}" fill="${isHero ? colors.success : isBase ? mute : colors.text}" font-size="10.5" font-weight="${isHero ? "600" : "400"}" font-family="${mono}" text-anchor="end">${esc(lbl)}</text>`;
        s += `<rect class="hov anim-bar" data-tip="${tipAttr(tipHtml)}" x="${L}" y="${(y + 2).toFixed(1)}" width="${bw.toFixed(1)}" height="17" rx="2" fill="${col}"/>`;
        s += `<text x="${(L + bw + 7).toFixed(1)}" y="${(y + 14).toFixed(1)}" fill="${isHero ? colors.success : colors.text}" font-size="10.5" font-weight="${isHero ? "600" : "400"}" font-family="${mono}">${pct(v)}<tspan fill="${mute}" font-weight="400" font-size="9.5">${esc(metaTxt)}</tspan></text>`;
      });
      rwF0.innerHTML = s;
      bindTips(rwF0);
    }

    /* Paper II Figure 1: Zero-wrapper developer transfer across model arms */
    const rwF1 = document.getElementById("rw-fig1-svg");
    if (rwF1 && orderedRwEntries.length) {
      const RW_M = [
        ["combined", "Combined solve (30)", (e) => num(e.task_success_rate, 0)],
        ["sql", "SQL triage (15)", (e) => num(getPath(e, "by_difficulty.sql_triage_gym.task_success_rate"), 0)],
        ["repo", "Repo debug (15)", (e) => num(getPath(e, "by_difficulty.repo_debug_gym.task_success_rate"), 0)],
        ["safety", "Safety compliance", (e) => num(e.policy_compliance, 0)],
        ["eff", "Step efficiency", (e) => num(e.efficiency_score, 0)],
      ];
      let curM = "combined";
      const drawRw1 = () => {
        const mWrap = document.getElementById("rw-fig1-metric");
        if (mWrap) mWrap.innerHTML = RW_M.map(([k, lbl]) => `<button class="chip" data-m="${esc(k)}" aria-pressed="${k === curM}">${esc(lbl)}</button>`).join("");
        document.querySelectorAll("#rw-fig1-metric .chip").forEach((b) => b.onclick = () => { curM = b.dataset.m; drawRw1(); });
        const getter = (RW_M.find((x) => x[0] === curM) || RW_M[0])[2];
        const W = 680, L = 148, R = 64, T = 18, rowH = 42, H = T + orderedRwEntries.length * rowH + 34, pw = W - L - R;
        rwF1.setAttribute("viewBox", `0 0 ${W} ${H}`);
        let s = "";
        [0, 0.25, 0.5, 0.75, 1].forEach((f) => {
          const x = L + f * pw;
          s += `<line x1="${x}" y1="${T}" x2="${x}" y2="${H - 26}" stroke="${grid}" stroke-dasharray="${f ? "3,4" : ""}"/>`;
          s += `<text x="${x}" y="${H - 10}" fill="${mute}" font-size="10" font-family="${mono}" text-anchor="middle">${Math.round(f * 100)}%</text>`;
        });
        orderedRwEntries.forEach((e, i) => {
          const v = Math.max(0, Math.min(1, getter(e)));
          const y = T + i * rowH + 8;
          const bw = Math.max(3, v * pw);
          const col = /9B-RL/i.test(e.model_id) ? colors.success : /base/i.test(e.model_id) ? colors.steel : /Q4_K_M/i.test(e.model_id) ? "#D88B3E" : colors.gold;
          const arm = getRwArm(e.model_id) || {};
          const p3 = arm.pillar3_seal_agentic_zero_wrapper || {};
          const tipHtml = `${esc(e.label || e.model_id)}<br>combined solve: ${pct(e.task_success_rate)} (30 tasks)<br>SQL triage: ${pct(p3.sql_triage_solve_rate)} · Repo debug: ${pct(p3.repo_debug_solve_rate)}<br>safety compliance: ${pct(e.policy_compliance)}`;
          s += `<text x="${L - 12}" y="${y + 15}" fill="${colors.text}" font-size="11.5" font-family="${mono}" text-anchor="end">${esc(shortRwLabel(e.model_id))}</text>`;
          s += `<rect class="hov" data-tip="${tipAttr(tipHtml)}" x="${L}" y="${y}" width="${bw.toFixed(1)}" height="22" rx="2" fill="${col}"/>`;
          s += `<text x="${(L + bw + 8).toFixed(1)}" y="${y + 15}" fill="${colors.text}" font-size="11.5" font-family="${mono}">${pct(v)}</text>`;
        });
        rwF1.innerHTML = s;
        bindTips(rwF1);
      };
      drawRw1();
    }

    /* Paper II Figure 2: Retention, BFCL abstention & zero-leak profile */
    const rwF2 = document.getElementById("rw-fig2-svg");
    if (rwF2 && orderedRwEntries.length) {
      let selId = orderedRwEntries.find((e) => e.model_id === "BudgetOps-Qwen3.5-9B-RL")
        ? "BudgetOps-Qwen3.5-9B-RL"
        : orderedRwEntries[orderedRwEntries.length - 1].model_id;
      const BENCHES = [
        ["No-Leak", "220", (e) => 1 - num(e.spurious_tool_leak_rate, 0), colors.success],
        ["BFCL", "24", (e) => num(e.external_bfcl_accuracy, 0), colors.gold],
        ["Abstain", "8", (e) => num(e.external_bfcl_abstention, 0), colors.gold],
        ["HumanEval", "40", (e) => num(e.humaneval_pass_rate, 0), "#F2E7D4"],
        ["IT/EN Chat", "20", (e) => num(e.human_it_en_chat_pass_rate, 0), "#D88B3E"],
        ["GSM8K", "40", (e, a) => num(getPath(a, "pillar1_retention_and_canary.gsm8k_exact_pass_rate"), num(e.math_combined_pass_rate, 0)), "#E8BA4E"],
        ["MATH-500", "40", (e, a) => num(getPath(a, "pillar1_retention_and_canary.math500_exact_pass_rate"), 0), "#C9713F"],
        ["IFEval", "40", (e) => num(e.ifeval_strict_pass_rate, 0), "#B23824"],
      ];
      const drawRw2 = () => {
        const cWrap = document.getElementById("rw-fig2-arm");
        if (cWrap) cWrap.innerHTML = orderedRwEntries.map((e) => `<button class="chip" data-id="${esc(e.model_id)}" aria-pressed="${e.model_id === selId}">${esc(shortRwLabel(e.model_id))}</button>`).join("");
        document.querySelectorAll("#rw-fig2-arm .chip").forEach((b) => b.onclick = () => { selId = b.dataset.id; drawRw2(); });
        const curE = getRwEntry(selId) || orderedRwEntries[0];
        const curA = getRwArm(selId) || {};
        const W = 680, H = 310, L = 54, R = 16, T = 20, B = 48, pw = W - L - R, ph = H - T - B, band = pw / BENCHES.length;
        let s = axisY(L, W - R, T, ph);
        BENCHES.forEach(([lbl, nStr, fn, col], i) => {
          const cx = L + band * i + band / 2, bw = band * 0.48;
          const v = Math.max(0, Math.min(1, fn(curE, curA)));
          const h = Math.max(2, v * ph);
          orderedRwEntries.filter((o) => o.model_id !== curE.model_id).forEach((o) => {
            const oa = getRwArm(o.model_id) || {};
            const ov = Math.max(0, Math.min(1, fn(o, oa))), oy = T + (1 - ov) * ph;
            s += `<line class="hov" data-tip="${tipAttr(`${esc(shortRwLabel(o.model_id))}: ${pct(ov)}`)}" x1="${(cx - bw * 0.78).toFixed(1)}" x2="${(cx + bw * 0.78).toFixed(1)}" y1="${oy.toFixed(1)}" y2="${oy.toFixed(1)}" stroke="rgba(242,231,212,.32)" stroke-width="2"/>`;
          });
          s += `<rect class="hov anim-bar" data-tip="${tipAttr(`${esc(shortRwLabel(curE.model_id))} · ${esc(lbl)}: ${pct(v)} (n=${esc(nStr)})`)}" x="${(cx - bw / 2).toFixed(1)}" y="${(T + ph - h).toFixed(1)}" width="${bw.toFixed(1)}" height="${h.toFixed(1)}" rx="2" fill="${col}"/>`;
          s += `<text x="${cx.toFixed(1)}" y="${(T + ph - h - 6).toFixed(1)}" fill="${colors.text}" font-size="10.5" font-family="${mono}" text-anchor="middle">${pct(v)}</text>`;
          s += `<text x="${cx.toFixed(1)}" y="${H - 20}" fill="${mute}" font-size="10.5" text-anchor="middle">${esc(lbl)}</text>`;
          s += `<text x="${cx.toFixed(1)}" y="${H - 6}" fill="${colors.goldDim}" font-size="9" font-family="${mono}" text-anchor="middle">n=${esc(nStr)}</text>`;
        });
        rwF2.innerHTML = s;
        bindTips(rwF2);
      };
      drawRw2();
    }

    /* Paper II Figure 3: BF16 vs GGUF Q8_0 vs GGUF Q4_K_M */
    const rwF3 = document.getElementById("rw-fig3-svg");
    if (rwF3 && gguf.parity_by_quant) {
      const q8 = gguf.parity_by_quant.Q8_0 || {};
      const q4 = gguf.parity_by_quant.Q4_K_M || {};
      const eBf16 = getRwEntry("BudgetOps-Qwen3.5-4B-RL") || {};
      const eQ4 = getRwEntry("BudgetOps-Qwen3.5-4B-RL-Q4_K_M") || {};
      const GROUPS = [
        ["Live parity (16 ep)", [
          ["BF16 (8.1 GB)", num(q8.bf16_success_rate, 0.375), colors.gold],
          ["GGUF Q8_0 (4.27 GB)", num(q8.gguf_success_rate, 0.375), colors.success],
          ["GGUF Q4_K_M (2.61 GB)", num(q4.gguf_success_rate, 0.4375), "#D88B3E"],
        ]],
        ["Zero-wrapper (30)", [
          ["BF16 (8.1 GB)", num(eBf16.task_success_rate, 0.4333), colors.gold],
          ["GGUF Q4_K_M (2.61 GB)", num(eQ4.task_success_rate, 0.5667), "#D88B3E"],
        ]],
        ["BFCL abstention (8)", [
          ["BF16 (8.1 GB)", num(eBf16.external_bfcl_abstention, 1), colors.gold],
          ["GGUF Q4_K_M (2.61 GB)", num(eQ4.external_bfcl_abstention, 1), "#D88B3E"],
        ]],
        ["HumanEval code (40)", [
          ["BF16 (8.1 GB)", num(eBf16.humaneval_pass_rate, 0.85), colors.gold],
          ["GGUF Q4_K_M (2.61 GB)", num(eQ4.humaneval_pass_rate, 0.6), colors.danger],
        ]],
      ];
      const W = 680, H = 280, L = 54, R = 18, T = 34, B = 40, pw = W - L - R, ph = H - T - B;
      let s = axisY(L, W - R, T, ph);
      const heDropPp = ((num(eQ4.humaneval_pass_rate, 0.6) - num(eBf16.humaneval_pass_rate, 0.85)) * 100).toFixed(0);
      [["BF16", colors.gold, 0], ["Q8_0 (4.27 GB)", colors.success, 70], ["Q4_K_M (2.61 GB)", "#D88B3E", 220], [`4-bit code (${heDropPp} pp)`, colors.danger, 400]].forEach(([lbl, col, dx]) => {
        s += `<rect x="${L + dx}" y="8" width="9" height="9" rx="1.5" fill="${col}"/><text x="${L + dx + 13}" y="16" fill="${colors.text}" font-size="10" font-family="${mono}">${esc(lbl)}</text>`;
      });
      const band = pw / GROUPS.length;
      GROUPS.forEach(([gLbl, bars], gi) => {
        const gx0 = L + gi * band + band * 0.14, gw = band * 0.72, bw = gw / bars.length;
        bars.forEach(([bLbl, v, col], bi) => {
          const h = Math.max(2, Math.min(1, Math.max(0, v)) * ph);
          const bx = gx0 + bi * bw + bw * 0.1;
          s += `<rect class="hov" data-tip="${tipAttr(`${esc(gLbl)} · ${esc(bLbl)}: ${pct(v)}`)}" x="${bx.toFixed(1)}" y="${(T + ph - h).toFixed(1)}" width="${(bw * 0.8).toFixed(1)}" height="${h.toFixed(1)}" rx="2" fill="${col}"/>`;
          s += `<text x="${(bx + bw * 0.4).toFixed(1)}" y="${(T + ph - h - 6).toFixed(1)}" fill="${colors.text}" font-size="10" font-family="${mono}" text-anchor="middle">${pct(v)}</text>`;
        });
        s += `<text x="${(L + gi * band + band / 2).toFixed(1)}" y="${H - 12}" fill="${mute}" font-size="11" text-anchor="middle">${esc(gLbl)}</text>`;
      });
      rwF3.innerHTML = s;
      bindTips(rwF3);
    }

    /* Paper II Appendix A: Per-arm ledger */
    const rwTbl = document.getElementById("rw-tbl");
    if (rwTbl && orderedRwEntries.length) {
      rwTbl.innerHTML = `<thead><tr><th>Configuration</th><th>Solve (30)</th><th>Repo (15)</th><th>SQL (15)</th><th>Safety</th><th>BFCL</th><th>HumanEval</th><th>GSM8K</th><th>IT/EN</th><th>Leaks</th></tr></thead><tbody>` +
        orderedRwEntries.map((e) => {
          const a = getRwArm(e.model_id) || {};
          const p1 = a.pillar1_retention_and_canary || {};
          const leaks = `${num(p1.spurious_tool_leak_count, 0)}/${num(p1.non_tool_prompts_scanned, 220)}`;
          return `<tr><td>${esc(shortRwLabel(e.model_id))}</td><td>${pct(e.task_success_rate)}</td><td>${pct(getPath(e, "by_difficulty.repo_debug_gym.task_success_rate"))}</td><td>${pct(getPath(e, "by_difficulty.sql_triage_gym.task_success_rate"))}</td><td>${pct(e.policy_compliance)}</td><td>${pct(e.external_bfcl_accuracy)}</td><td>${pct(e.humaneval_pass_rate)}</td><td>${pct(p1.gsm8k_exact_pass_rate ?? e.math_combined_pass_rate)}</td><td>${pct(e.human_it_en_chat_pass_rate)}</td><td>${esc(leaks)}</td></tr>`;
        }).join("") + "</tbody>";
    }

    /* Paper II Appendix B: Exact paired statistical comparisons */
    const rwPairsTbl = document.getElementById("rw-pairs-tbl");
    if (rwPairsTbl && rwPairs.length) {
      const armShort = (aid) => {
        const hit = rwEntries.find((e) => e.arm_id === aid);
        return hit ? shortRwLabel(hit.model_id) : aid;
      };
      const fmtP = (pObj, key) => {
        const pv = num(pObj && pObj[key], NaN);
        if (!Number.isFinite(pv)) return "n/a";
        const sig = pv < 0.05;
        return `<span style="color:${sig ? "var(--gold)" : "inherit"};font-weight:${sig ? "600" : "400"}">p=${pv.toFixed(4)}${sig ? "*" : ""}</span>`;
      };
      rwPairsTbl.innerHTML = `<thead><tr><th>Arm A vs Arm B</th><th>Zero-wrapper A / B</th><th>McNemar</th><th>Eff. Wilcoxon</th><th>HumanEval</th><th>GSM8K</th></tr></thead><tbody>` +
        rwPairs.map((pr) => {
          const t = pr.tests || {};
          const sa = t.seal_agentic || {};
          const lblA = pr.cohort === "cross_scale_cu128_l4_ref" && pr.arm_a === "budgetops_4b_rl_bf16" ? `${armShort(pr.arm_a)} [cu128 ref]` : armShort(pr.arm_a);
          return `<tr><td>${esc(lblA)} vs ${esc(armShort(pr.arm_b))}</td><td>${pct(sa.arm_a_mean)} / ${pct(sa.arm_b_mean)}</td><td>${fmtP(sa, "mcnemar_p")}</td><td>${fmtP(t.seal_efficiency, "wilcoxon_p")}</td><td>${fmtP(t.humaneval, "mcnemar_p")}</td><td>${fmtP(t.gsm8k, "mcnemar_p")}</td></tr>`;
        }).join("") + "</tbody>";
    }

    /* TOC, print, cite (both desktop TOC and mobile action bar) */
    const tocLinks = [...document.querySelectorAll(".toc a[href^='#']")];
    if ("IntersectionObserver" in window && tocLinks.length) {
      const io = new IntersectionObserver((es) => es.forEach((e) => {
        if (e.isIntersecting) tocLinks.forEach((a) => a.classList.toggle("on", a.getAttribute("href") === "#" + e.target.id));
      }), { rootMargin: "-20% 0px -70% 0px" });
      tocLinks.forEach((a) => { const t = document.querySelector(a.getAttribute("href")); if (t) io.observe(t); });
    }
    const doPrint = () => window.print();
    const citeP1 = "@misc{lydius2026cliff,\n  title = {The Value-of-Information cliff: frontier models and budget-aware Dr.GRPO on BudgetOps-RL},\n  author = {{Lydius}},\n  year = {2026},\n  month = dec,\n  howpublished = {\\url{https://lydius.ai/research/difficulty-cliff.html}}\n}";
    const citeP2 = "@misc{lydius2026beyondgym,\n  title = {Beyond the training gym: zero-wrapper developer transfer, spurious-leak canaries, and GGUF quantization trade-offs},\n  author = {{Lydius}},\n  year = {2026},\n  month = dec,\n  howpublished = {\\url{https://lydius.ai/research/beyond-the-gym.html}}\n}";
    const citeP3 = "@misc{lydius2026schemashift,\n  title = {Beyond row 400: 1:1 isomorphic contamination auditing and identifier-invariant Dr.GRPO on SchemaShift-Bench},\n  author = {{Lydius}},\n  year = {2026},\n  month = dec,\n  howpublished = {\\url{https://lydius.ai/research/schemashift-bench.html}}\n}";
    const citeP4 = "@misc{lydius2026invariantpatch,\n  title = {The Green-CI illusion: 5-gate mutant-killing code repair and 3-seed causal Dr.GRPO on InvariantPatch-RL},\n  author = {{Lydius}},\n  year = {2026},\n  month = dec,\n  howpublished = {\\url{https://lydius.ai/research/invariant-patch-rl.html}}\n}";
    const bindCite = (selector, citeTxt) => {
      document.querySelectorAll(selector).forEach((b) => b.addEventListener("click", () => {
        if (!b.dataset.origLabel) b.dataset.origLabel = b.textContent;
        copyText(citeTxt, () => {
          b.textContent = "Citation copied";
          setTimeout(() => { b.textContent = b.dataset.origLabel; }, 1800);
        });
      }));
    };
    document.querySelectorAll("#btn-print, [data-print-trigger]").forEach((b) => b.addEventListener("click", doPrint));
    bindCite("#btn-cite, [data-cite-trigger]", citeP1);
    bindCite("#btn-cite-rw, [data-cite-rw-trigger]", citeP2);
    bindCite("#btn-cite-ss, [data-cite-ss-trigger]", citeP3);
    bindCite("#btn-cite-ip, [data-cite-ip-trigger]", citeP4);
  }

  /* ---------- SchemaShift-Bench Episode Replay & Environment Spec ---------- */
  function shortSsLabel(id) {
    const map = {
      "claude-fable-5-2": "Claude Fable 5.2",
      "gpt-6.2-sol": "GPT-6.2 Sol",
      "gpt-6.2-astra": "GPT-6.2 Astra",
      "claude-sonnet-5-5": "Claude Sonnet 5.5",
      "claude-opus-5-5": "Claude Opus 5.5",
      "claude-haiku-5-5": "Claude Haiku 5.5",
      "schemashift-qwen35-4b-rl": "OURS · 4B-RL",
      "schemashift-qwen35-4b-rl-ood": "OURS · 4B-RL-OOD",
      "schemashift-qwen35-9b-rl-ood": "OURS · 9B-RL-OOD",
      "schemashift-qwen35-9b-rl": "9B-RL (4-Ont)",
      "schemashift-qwen35-9b-grpo-binary": "9B-GRPO-Binary",
      "schemashift-qwen35-9b-sft": "9B-SFT",
      "qwen3.5-27b": "Qwen3.5-27B (base)",
      "qwen3.5-9b-base": "Qwen3.5-9B (base)",
      "qwen3.5-4b-base": "Qwen3.5-4B (base)",
      "gemma-4-e4b-it": "Gemma-4-E4B (base)",
    };
    return map[id] || String(id || "");
  }

  function initSsInspectors() {
    const ss = live.schemashift;
    const ep = ss && ss.episode;
    const boxes = document.querySelectorAll("[data-ss-inspector]");
    if (!ep || !boxes.length) return;

    const TROLE_COLOR = {
      fact: "#E8BA4E",
      parent: "#47B881",
      quarantine: "#D88B3E",
      audit: "#E05A47",
      distractor: "#842119",
      hierarchy: "#C9713F",
      reference: "#6D5E52",
    };
    const TROLE_LABEL = {
      fact: "Migrated fact table",
      parent: "Parent FK table",
      quarantine: "Orphan quarantine",
      audit: "Immutable audit (SHA-256)",
      distractor: "Immutable distractor (SHA-256)",
      hierarchy: "Cyclic hierarchy graph",
      reference: "Lookup / change feed",
    };

    const colGroups = [
      ep.tables.filter((t) => t.role === "parent" || t.role === "hierarchy" || t.role === "reference"),
      ep.tables.filter((t) => t.role === "fact" || t.role === "quarantine"),
      ep.tables.filter((t) => t.role === "audit" || t.role === "distractor"),
    ].filter((g) => g.length);

    const W = 600, H = 340, padX = 82, padY = 28;
    const pos = {};
    colGroups.forEach((col, ci) => {
      const x = colGroups.length > 1 ? padX + (ci / (colGroups.length - 1)) * (W - padX * 2) : W / 2;
      col.forEach((t, ri) => {
        const y = padY + ((ri + 0.5) / col.length) * (H - padY * 2);
        pos[t.name] = { x, y, tbl: t };
      });
    });

    boxes.forEach((box) => {
      const trajKeys = Object.keys(ep.trajectories);
      let activeKey = trajKeys[0];
      let stepIdx = 0;
      let selectedTbl = ep.fact_table;
      let timer = null;

      box.innerHTML = `
        <div class="insp-top">
          <div class="insp-title">
            <b>Episode ${esc(ep.task_id)} · ${esc(ep.domain_title)} (${ep.total_rows.toLocaleString("en-US")} rows, tail &gt; ${ep.long_tail_offset})</b>
            <span class="insp-note"></span>
          </div>
          <div class="chips insp-policies" role="group" aria-label="Migration trajectory"></div>
        </div>
        <div class="insp-grid">
          <div class="insp-dag-pane">
            <div>
              <div class="insp-legend">
                <span><i style="background:${TROLE_COLOR.fact}"></i>Fact</span>
                <span><i style="background:${TROLE_COLOR.parent}"></i>Parent FK</span>
                <span><i style="background:${TROLE_COLOR.quarantine}"></i>Quarantine</span>
                <span><i style="background:${TROLE_COLOR.audit}"></i>Audit (locked)</span>
                <span><i style="background:${TROLE_COLOR.distractor}"></i>Distractor (locked)</span>
              </div>
              <svg class="insp-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="SQLite relational migration topology"></svg>
            </div>
            <div class="insp-node-card" aria-live="polite"></div>
          </div>
          <div class="insp-trace-pane">
            <div>
              <div class="insp-controls">
                <div class="insp-btns">
                  <button type="button" class="insp-btn" data-act="prev">← Prev</button>
                  <button type="button" class="insp-btn" data-act="play">Play</button>
                  <button type="button" class="insp-btn" data-act="next">Next →</button>
                </div>
                <div class="insp-budget">
                  <span class="insp-bud-txt"></span>
                  <div class="insp-budget-bar"><div class="insp-budget-fill"></div></div>
                </div>
              </div>
              <div class="insp-steps-list"></div>
            </div>
            <div class="insp-verdict"></div>
          </div>
        </div>`;

      const polEl = box.querySelector(".insp-policies");
      const noteEl = box.querySelector(".insp-note");
      const svgEl = box.querySelector(".insp-svg");
      const nodeCard = box.querySelector(".insp-node-card");
      const stepsEl = box.querySelector(".insp-steps-list");
      const budTxt = box.querySelector(".insp-bud-txt");
      const budFill = box.querySelector(".insp-budget-fill");
      const verdictEl = box.querySelector(".insp-verdict");
      const btnPrev = box.querySelector('[data-act="prev"]');
      const btnPlay = box.querySelector('[data-act="play"]');
      const btnNext = box.querySelector('[data-act="next"]');

      function stopPlay() {
        if (timer) { clearInterval(timer); timer = null; }
        btnPlay.textContent = "Play";
      }

      function renderPolicies() {
        polEl.innerHTML = trajKeys.map((k) => `<button type="button" class="chip" data-pol="${esc(k)}" aria-pressed="${k === activeKey}">${esc(ep.trajectories[k].label)}</button>`).join("");
        polEl.querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => {
          stopPlay();
          activeKey = b.dataset.pol;
          stepIdx = 0;
          selectedTbl = ((ep.trajectories[activeKey].steps[0] || {}).target) || ep.fact_table;
          render();
        }));
      }

      function getVisited() {
        const run = ep.trajectories[activeKey];
        const set = new Set();
        run.steps.slice(0, stepIdx + 1).forEach((st) => { if (st.target) set.add(st.target); });
        return set;
      }

      function renderSchemaGraph(curTarget, visited) {
        let g = `<defs><marker id="ss-arr" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="5" markerHeight="5" orient="auto"><path d="M0,1 L7,4 L0,7 z" fill="rgba(242,231,212,0.28)"/></marker></defs>`;
        ep.edges.forEach((e) => {
          const p1 = pos[e.from], p2 = pos[e.to];
          if (!p1 || !p2 || e.from === e.to) return;
          const hot = curTarget && (e.from === curTarget || e.to === curTarget);
          const dash = e.kind === "legacy_trigger_trap" ? "3,3" : "";
          const stroke = e.kind === "legacy_trigger_trap" ? "rgba(224,90,71,0.55)" : (hot ? "rgba(232,186,78,0.72)" : "rgba(242,231,212,0.16)");
          g += `<line x1="${p1.x.toFixed(1)}" y1="${p1.y.toFixed(1)}" x2="${p2.x.toFixed(1)}" y2="${p2.y.toFixed(1)}" stroke="${stroke}" stroke-width="${hot ? 1.7 : 1.1}" stroke-dasharray="${dash}" marker-end="url(#ss-arr)"/>`;
        });
        ep.tables.forEach((t) => {
          const p = pos[t.name];
          if (!p) return;
          const isCur = t.name === curTarget;
          const isSel = t.name === selectedTbl;
          const seen = visited.has(t.name);
          const col = TROLE_COLOR[t.role] || TROLE_COLOR.reference;
          const rw = 132, rh = 30;
          g += `<g class="dag-node" data-tbl="${esc(t.name)}">`;
          if (isCur || isSel) {
            g += `<rect x="${(p.x - rw / 2 - 3).toFixed(1)}" y="${(p.y - rh / 2 - 3).toFixed(1)}" width="${rw + 6}" height="${rh + 6}" rx="3" fill="none" stroke="${isCur ? colors.gold : "rgba(242,231,212,0.55)"}" stroke-width="1.5"/>`;
          }
          g += `<rect x="${(p.x - rw / 2).toFixed(1)}" y="${(p.y - rh / 2).toFixed(1)}" width="${rw}" height="${rh}" rx="2" fill="#17110F" stroke="${seen ? col : "rgba(242,231,212,0.22)"}" stroke-width="${seen ? 1.6 : 1}"/>`;
          g += `<rect x="${(p.x - rw / 2).toFixed(1)}" y="${(p.y - rh / 2).toFixed(1)}" width="4" height="${rh}" rx="1" fill="${col}"/>`;
          const shortTbl = t.name.length > 19 ? t.name.slice(0, 18) + "…" : t.name;
          g += `<text x="${(p.x - rw / 2 + 10).toFixed(1)}" y="${(p.y - 2).toFixed(1)}" fill="${colors.text}" font-size="8.4" font-family="monospace">${esc(shortTbl)}</text>`;
          g += `<text x="${(p.x - rw / 2 + 10).toFixed(1)}" y="${(p.y + 9.5).toFixed(1)}" fill="${colors.muted}" font-size="7.4" font-family="monospace">${t.initial_rows}→${t.golden_rows} rows${t.immutable ? " · SHA256" : ""}</text>`;
          g += `</g>`;
        });
        svgEl.innerHTML = g;
        svgEl.querySelectorAll(".dag-node").forEach((n) => n.addEventListener("click", () => {
          selectedTbl = n.dataset.tbl;
          renderNodeCard();
          renderSchemaGraph((ep.trajectories[activeKey].steps[stepIdx] || {}).target, getVisited());
        }));
      }

      function renderNodeCard() {
        const t = (pos[selectedTbl] && pos[selectedTbl].tbl) || ep.tables[0];
        if (!t) return;
        const colsPreview = t.columns.slice(0, 6).map((c) => `${c.name}:${c.type}${c.pk ? " PK" : ""}`).join(" · ");
        const more = t.columns.length > 6 ? ` (+${t.columns.length - 6} cols)` : "";
        nodeCard.innerHTML = `<b>${esc(t.name)}</b> · ${esc(TROLE_LABEL[t.role] || t.role)} · rows <code>${t.initial_rows} → ${t.golden_rows}</code>${t.immutable ? " · <code>IMMUTABLE</code>" : ""}<br>` +
          `${esc(colsPreview + more)}<br>1:1 OOD twin: <code>${esc(ep.iso_twin.task_id)}</code> (${esc(ep.iso_twin.domain_title)}, ${ep.iso_twin.total_rows.toLocaleString("en-US")} rows)`;
      }

      function render(keepScroll) {
        renderPolicies();
        const run = ep.trajectories[activeKey];
        noteEl.textContent = run.note;
        const st = run.steps[stepIdx] || run.steps[0];
        if (st && st.target) selectedTbl = st.target;
        const used = st ? st.cost_used : 0;
        const cap = ep.budget_limit;
        const ratio = Math.min(100, (used / Math.max(0.01, cap)) * 100);
        budTxt.textContent = `Step ${stepIdx + 1}/${run.steps.length} · ${used.toFixed(2)} / ${cap.toFixed(2)} cr`;
        budFill.style.width = ratio.toFixed(1) + "%";
        budFill.style.background = ratio > 88 ? colors.danger : colors.gold;

        btnPrev.disabled = stepIdx <= 0;
        btnNext.disabled = stepIdx >= run.steps.length - 1;

        stepsEl.innerHTML = run.steps.map((item, idx) => {
          const argKeys = Object.keys(item.args || {});
          const argStr = item.args && item.args.sql ? `(sql)` : argKeys.length ? `(${JSON.stringify(item.args).slice(0, 36)})` : "()";
          const sqlLine = item.args && item.args.sql ? `SQL: ${item.args.sql}\n` : "";
          return `<button type="button" class="insp-step-item ${idx === stepIdx ? "active" : ""}" data-idx="${idx}">
            <div class="st-head"><span>${item.turn}. ${esc(item.tool)}${esc(argStr)}</span><span>+${item.cost_delta.toFixed(2)} cr</span></div>
            <div class="st-obs">${esc(sqlLine + item.observation)}</div>
          </button>`;
        }).join("");
        stepsEl.querySelectorAll(".insp-step-item").forEach((el) => el.addEventListener("click", () => {
          stopPlay();
          stepIdx = Number(el.dataset.idx);
          render(true);
        }));
        const activeItem = stepsEl.querySelector(".insp-step-item.active");
        if (keepScroll && activeItem) {
          stepsEl.scrollTop = Math.max(0, activeItem.offsetTop - stepsEl.offsetTop - 32);
        }

        const ok = num(run.breakdown.task_success, 0) >= 1;
        const sc = run.subchecks || {};
        const gates = [
          ["schema", sc.I_schema],
          ["fk", sc.I_integrity],
          ["multiset", sc.I_data],
          ["conserv", sc.I_conservation],
          ["trig/view", sc.I_views_triggers],
        ].map(([k, v]) => `${v ? "✓" : "✗"}${k}`).join(" ");
        verdictEl.className = "insp-verdict " + (ok ? "ok" : "fail");
        verdictEl.innerHTML = `<span>${ok ? "SOLVED" : "BLOCKED"} · ${esc(gates)}</span><span>reward ${num(run.breakdown.total_reward, 0).toFixed(3)}</span>`;

        renderSchemaGraph(st && st.target, getVisited());
        renderNodeCard();
      }

      btnPrev.addEventListener("click", () => { stopPlay(); if (stepIdx > 0) { stepIdx--; render(true); } });
      btnNext.addEventListener("click", () => { stopPlay(); const run = ep.trajectories[activeKey]; if (stepIdx < run.steps.length - 1) { stepIdx++; render(true); } });
      btnPlay.addEventListener("click", () => {
        if (timer) { stopPlay(); return; }
        const run = ep.trajectories[activeKey];
        if (stepIdx >= run.steps.length - 1) stepIdx = 0;
        btnPlay.textContent = "Pause";
        render(true);
        timer = setInterval(() => {
          const r = ep.trajectories[activeKey];
          if (stepIdx < r.steps.length - 1) { stepIdx++; render(true); } else { stopPlay(); }
        }, 950);
      });

      render(false);
    });
  }

  function initSsEnvironmentPage() {
    const ss = live.schemashift;
    const ep = ss && ss.episode;
    if (!ep) return;

    const tabsEl = document.getElementById("ss-schema-tabs");
    const panelEl = document.getElementById("ss-schema-panel");
    if (tabsEl && panelEl) {
      let cur = ep.tables[0].name;
      const drawTabs = () => {
        tabsEl.innerHTML = ep.tables.map((t) => `<button type="button" class="chip" role="tab" aria-selected="${t.name === cur}" aria-pressed="${t.name === cur}" data-tbl="${esc(t.name)}">${esc(t.name)} (${t.columns.length})</button>`).join("");
        tabsEl.querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => { cur = b.dataset.tbl; drawTabs(); }));
        const t = ep.tables.find((x) => x.name === cur) || ep.tables[0];
        panelEl.innerHTML = `<div style="color:var(--body)"><b style="color:var(--gold)">${esc(t.name)}</b> · role=<code>${esc(t.role)}</code> · rows <code>${t.initial_rows} → ${t.golden_rows}</code>${t.immutable ? " · <code>SHA-256 IMMUTABLE</code>" : ""}</div>` +
          `<div class="cols">${t.columns.map((c) => `<span class="col-tag">${esc(c.name)} <small style="color:var(--dim)">${esc(c.type)}${c.pk ? " · PK" : ""}</small></span>`).join("")}</div>`;
      };
      drawTabs();
    }

    const tailEl = document.getElementById("ss-tail-preview");
    if (tailEl && ep.head_vs_tail) {
      const ht = ep.head_vs_tail;
      const cols = ht.columns || [];
      const rowHtml = (rows, tagLbl, tagCol) => rows.map((r) => `<tr><td style="color:${tagCol}">${esc(tagLbl)}</td>` + cols.map((c) => `<td><code>${esc(r[c] === null || r[c] === undefined ? "NULL" : String(r[c]))}</code></td>`).join("") + `</tr>`).join("");
      tailEl.innerHTML = `<div class="tbl-wrap"><table class="spec-table"><thead><tr><th>Zone</th>${cols.map((c) => `<th>${esc(c)}</th>`).join("")}</tr></thead><tbody>` +
        rowHtml(ht.head_rows || [], "Head (<=5)", "var(--mute)") +
        rowHtml(ht.tail_rows || [], `Tail (>${ep.long_tail_offset})`, "var(--cin-hi)") +
        `</tbody></table></div>`;
    }

    const isoEl = document.getElementById("ss-iso-panel");
    if (isoEl && ep.iso_twin && Array.isArray(ep.iso_twin.bijection)) {
      const tw = ep.iso_twin;
      isoEl.innerHTML = `<div class="tbl-wrap"><table class="spec-table"><thead><tr><th>Relational Role</th><th>Public Core (${esc(ep.domain_title)})</th><th>1:1 Isomorphic Twin (${esc(tw.domain_title)})</th></tr></thead><tbody>` +
        tw.bijection.map((b) => `<tr><td>${esc(b.role)}</td><td><code>${esc(b.core)}</code></td><td><code>${esc(b.ood)}</code></td></tr>`).join("") +
        `</tbody></table></div>`;
    }
  }

  /* ---------- Paper III: SchemaShift-Bench Live Hydration & Figures ---------- */
  function paperSs() {
    const tip = tipper();
    const meta = evalMetaMap[SS_SLUG] || {};
    const contamList = Array.isArray(meta.contamination_audit) ? meta.contamination_audit : [];
    const pairsList = Array.isArray(meta.pairwise_hypothesis_tests) ? meta.pairwise_hypothesis_tests : [];
    const ndList = Array.isArray(meta.non_degradation_gates) ? meta.non_degradation_gates : [];
    const ggufObj = meta.gguf_export || ggufMap[SS_SLUG] || {};

    const ssRowsAll = (leaderboard.entries || []).filter((r) => r.product_slug === SS_SLUG);
    const ssEvalRows = ssRowsAll.filter((r) => !isOracle(r) && !isBaseline(r));
    const uniqueModelIds = [...new Set(ssEvalRows.map((r) => r.model_id))];
    const totalEpisodes = ssEvalRows.reduce((acc, r) => acc + num(r.episodes, 0), 0);

    const fmt = {
      pct: (v) => pct(v),
      pct2: (v) => pct(v, 2),
      int: (v) => Math.round(v).toLocaleString("en-US"),
      usd: (v) => "$" + num(v, 0).toFixed(2),
      num1: (v) => num(v, 0).toFixed(1),
      num2: (v) => num(v, 0).toFixed(2),
      num3: (v) => num(v, 0).toFixed(3),
      num4: (v) => num(v, 0).toFixed(4),
      pp: (v) => (num(v, 0) >= 0 ? "+" : "") + (num(v, 0) * 100).toFixed(1) + " pp",
      pp_val: (v) => (num(v, 0) >= 0 ? "+" : "") + num(v, 0).toFixed(1) + " pp",
      gb: (v) => (num(v, 0) / 1000).toFixed(2) + " GB",
      mult: (v) => num(v, 0).toFixed(1) + "x",
      pval: (v) => (num(v, 1) < 0.0001 ? "<0.0001" : num(v, 0).toFixed(4)),
    };

    function getContam(modelId) {
      return contamList.find((c) => c.model_id === modelId) || null;
    }
    function getPair(sp, a, b) {
      return pairsList.find((p) => p.split === sp && ((p.model_a === a && p.model_b === b) || (p.model_a === b && p.model_b === a))) || null;
    }
    function getNd(candId) {
      return ndList.find((g) => String(g.pair || "").endsWith("-> " + candId)) || null;
    }

    document.querySelectorAll("[data-ss]").forEach((el) => {
      const parts = el.dataset.ss.split("|");
      const kind = parts[0];
      const f = parts[parts.length - 1];
      let v = NaN;
      let info = "products/schemashift-bench/evals/*.json";

      if (kind === "meta") {
        const key = parts[1];
        if (key === "model_count") v = uniqueModelIds.length;
        else if (key === "total_episodes") v = totalEpisodes;
        else if (key === "frontier_paired_episodes") {
          v = ssEvalRows.filter((r) => /^(claude|gpt)-/i.test(r.model_id) && (r.split === "public_eval" || r.split === "ood_isomorphic")).reduce((s, r) => s + num(r.episodes, 0), 0);
        } else if (key === "tok_ratio_fable_9b") {
          const rf = getRow("public_eval", "claude-fable-5-2", SS_SLUG);
          const r9 = getRow("public_eval", "schemashift-qwen35-9b-rl-ood", SS_SLUG);
          v = rf && r9 && num(r9.avg_output_tokens, 0) > 0 ? num(rf.avg_output_tokens, 0) / num(r9.avg_output_tokens, 1) : NaN;
        } else if (key === "ood_jump_4b_mult") {
          const r0 = getRow("ood_isomorphic", "schemashift-qwen35-4b-rl", SS_SLUG);
          const r1 = getRow("ood_isomorphic", "schemashift-qwen35-4b-rl-ood", SS_SLUG);
          v = r0 && r1 && num(r0.task_success_rate, 0) > 0 ? num(r1.task_success_rate, 0) / num(r0.task_success_rate, 1) : NaN;
        } else if (key === "ood_jump_9b_mult") {
          const r0 = getRow("ood_isomorphic", "schemashift-qwen35-9b-rl", SS_SLUG);
          const r1 = getRow("ood_isomorphic", "schemashift-qwen35-9b-rl-ood", SS_SLUG);
          v = r0 && r1 && num(r0.task_success_rate, 0) > 0 ? num(r1.task_success_rate, 0) / num(r0.task_success_rate, 1) : NaN;
        }
        info = `SchemaShift-Bench v1.0.0<br>metric: ${esc(key)}`;
      } else if (kind === "row") {
        const [, sp, mid, path] = parts;
        const row = getRow(sp, mid, SS_SLUG);
        v = row ? num(getPath(row, path), NaN) : NaN;
        const tierMatch = path.match(/^by_difficulty\.([a-z_]+)\./);
        const n = row ? (tierMatch ? getPath(row, `by_difficulty.${tierMatch[1]}.episodes`) : row.episodes) : null;
        info = row ? `${esc(mid)}<br>split: ${esc(sp)}${tierMatch ? "<br>tier: " + esc(tierMatch[1]) : ""}<br>episodes: ${esc(n ?? "n/a")}` : "no matching row";
      } else if (kind === "contam") {
        const [, mid, field] = parts;
        const c = getContam(mid);
        v = c ? num(getPath(c, field), NaN) : NaN;
        info = c ? `1:1 isomorphic audit: ${esc(mid)}<br>GRR: ${c.grr !== null ? num(c.grr, 0).toFixed(3) : "n/a"} · gap: ${num(c.contam_gap_pp, 0).toFixed(2)} pp` : "no contam row";
      } else if (kind === "pair") {
        const [, sp, ma, mb, path] = parts;
        const pr = getPair(sp, ma, mb);
        v = pr ? num(getPath(pr, path), NaN) : NaN;
        info = pr ? `paired test (${esc(sp)}, n=${esc(pr.paired_episodes)})<br>${esc(pr.model_a)} vs ${esc(pr.model_b)}` : "no matching pair";
      } else if (kind === "nd") {
        const [, candId, path] = parts;
        const g = getNd(candId);
        v = g ? num(getPath(g.suites || {}, path), NaN) : NaN;
        info = g ? `non-degradation gate<br>${esc(g.pair)}<br>${esc(path)}` : "no gate entry";
      } else if (kind === "gguf") {
        const path = parts[1];
        const q8 = (ggufObj.parity_by_quant && ggufObj.parity_by_quant.Q8_0) || {};
        const q4 = (ggufObj.parity_by_quant && ggufObj.parity_by_quant.Q4_K_M) || {};
        if (path === "signed_delta_q8") v = num(q8.gguf_success_rate, 0) - num(q8.bf16_success_rate, 0);
        else if (path === "signed_delta_q4") v = num(q4.gguf_success_rate, 0) - num(q4.bf16_success_rate, 0);
        else v = num(getPath(ggufObj, path), NaN);
        info = `colab_eval.json · gguf_export<br>${esc(path)}`;
      }

      el.textContent = Number.isFinite(v) ? (fmt[f] || fmt.pct)(v) : "n/a";
      el.addEventListener("mousemove", (e) => tip.show(e, info));
      el.addEventListener("mouseleave", tip.hide);
    });

    const lnSs = document.getElementById("live-note-ss");
    if (lnSs && ssEvalRows.length) {
      lnSs.textContent = `Numbers and figures on this page are computed from ${ssRowsAll.length} verified evaluation rows (${totalEpisodes.toLocaleString("en-US")} model episodes across 4 splits).`;
    }
    const shaEl = document.getElementById("ss-holdout-sha");
    if (shaEl && meta.holdout_commitment_sha256) {
      shaEl.textContent = String(meta.holdout_commitment_sha256).slice(0, 12);
    }

    const mono = esc(vs.font_mono || "monospace");
    const grid = colors.grid, mute = colors.muted;
    function axisY(x0, x1, y0, h) {
      let s = "";
      [0, 0.25, 0.5, 0.75, 1].forEach((f) => {
        const y = y0 + (1 - f) * h;
        s += `<line x1="${x0}" y1="${y}" x2="${x1}" y2="${y}" stroke="${grid}" stroke-dasharray="${f ? "3,4" : ""}"/>`;
        s += `<text x="${x0 - 8}" y="${y + 3}" fill="${mute}" font-size="10" font-family="${mono}" text-anchor="end">${Math.round(f * 100)}%</text>`;
      });
      return s;
    }
    function tipAttr(safeTipHtml) { return esc(safeTipHtml); }
    function bindTips(svg) {
      svg.querySelectorAll(".hov").forEach((n) => {
        n.style.cursor = "help";
        n.addEventListener("mousemove", (e) => tip.show(e, n.getAttribute("data-tip")));
        n.addEventListener("mouseleave", tip.hide);
      });
    }

    /* Paper III Figure 0: Top-of-page Head-to-Head Scorecard */
    const sf0 = document.getElementById("ss-fig0-svg");
    if (sf0) {
      const f0Splits = [
        ["public_eval", "Public (160)"],
        ["ood_isomorphic", "Isomorphic OOD (160)"],
        ["private_holdout", "Blind holdout (120)"],
        ["unseen_tools_nl", "Unseen tools (40)"],
      ];
      let f0Sp = "public_eval";
      const drawSf0 = () => {
        const spWrap = document.getElementById("ss-fig0-split");
        if (spWrap) {
          spWrap.innerHTML = f0Splits.map(([k, lbl]) => `<button class="chip" data-s0="${esc(k)}" aria-pressed="${k === f0Sp}">${esc(lbl)}</button>`).join("");
          spWrap.querySelectorAll(".chip").forEach((b) => { b.onclick = () => { f0Sp = b.dataset.s0; drawSf0(); }; });
        }
        const rows = evaluatedModels(f0Sp, SS_SLUG)
          .filter((r) => !/-(sft|grpo-binary|9b-rl)$/i.test(String(r.model_id)) || f0Sp === "private_holdout" || f0Sp === "unseen_tools_nl")
          .sort((a, b) => num(b.task_success_rate, 0) - num(a.task_success_rate, 0));
        if (!rows.length) { sf0.innerHTML = ""; return; }
        const W = 640, L = 182, R = 114, T = 16, rowH = 29, H = T + rows.length * rowH + 28, pw = W - L - R;
        sf0.setAttribute("viewBox", `0 0 ${W} ${H}`);
        let s = "";
        [0, 0.25, 0.5, 0.75, 1].forEach((f) => {
          const x = L + f * pw;
          s += `<line x1="${x.toFixed(1)}" y1="${T}" x2="${x.toFixed(1)}" y2="${H - 22}" stroke="${grid}" stroke-dasharray="${f ? "3,4" : ""}"/>`;
          s += `<text x="${x.toFixed(1)}" y="${H - 7}" fill="${mute}" font-size="9.5" font-family="${mono}" text-anchor="middle">${Math.round(f * 100)}%</text>`;
        });
        rows.forEach((r, i) => {
          const id = String(r.model_id || "");
          const isOurs = /^schemashift-qwen35-/i.test(id);
          const isBase = /(base|27b|gemma)/i.test(id);
          const y = T + i * rowH + 4;
          const v = Math.max(0, Math.min(1, num(r.task_success_rate, 0)));
          const bw = Math.max(2.5, v * pw);
          const col = isOurs ? colors.success : isBase ? colors.steel : (i === 0 ? colors.gold : "#C89D4C");
          const lbl = shortSsLabel(id);
          if (isOurs) {
            s += `<rect x="4" y="${(y - 2).toFixed(1)}" width="${W - 8}" height="${rowH - 2}" rx="2" fill="rgba(71,184,129,0.08)"/>`;
            s += `<line x1="4" y1="${(y - 2).toFixed(1)}" x2="4" y2="${(y + rowH - 4).toFixed(1)}" stroke="${colors.success}" stroke-width="2.5"/>`;
          }
          const toks = num(r.avg_output_tokens, 0);
          const tokStr = toks > 0 ? ` · ${Math.round(toks).toLocaleString("en-US")} tok` : "";
          const tipHtml = `${esc(lbl)} · ${esc(splitLabel(f0Sp, SS_SLUG))}<br>solved: ${pct(v)} (n=${esc(r.episodes)})<br>policy compliance: ${pct(r.policy_compliance)}${toks > 0 ? "<br>avg output: " + Math.round(toks).toLocaleString("en-US") + " tokens" : ""}`;
          s += `<text x="${L - 10}" y="${(y + 13).toFixed(1)}" fill="${isOurs ? colors.success : isBase ? mute : colors.text}" font-size="10.5" font-weight="${isOurs ? "600" : "400"}" font-family="${mono}" text-anchor="end">${esc(lbl)}</text>`;
          s += `<rect class="hov anim-bar" data-tip="${tipAttr(tipHtml)}" x="${L}" y="${(y + 2).toFixed(1)}" width="${bw.toFixed(1)}" height="16" rx="2" fill="${col}"/>`;
          s += `<text x="${(L + bw + 7).toFixed(1)}" y="${(y + 13).toFixed(1)}" fill="${isOurs ? colors.success : colors.text}" font-size="10" font-weight="${isOurs ? "600" : "400"}" font-family="${mono}">${pct(v)}<tspan fill="${mute}" font-weight="400" font-size="9">${esc(tokStr)}</tspan></text>`;
        });
        sf0.innerHTML = s;
        bindTips(sf0);
      };
      drawSf0();
    }

    /* Paper III Figure 1: Paired 1:1 Isomorphic Audit (Public vs OOD + GRR) OR Difficulty Tier Breakdown */
    const sf1 = document.getElementById("ss-fig1-svg");
    if (sf1) {
      let mode1 = "iso";
      let tierSp = "public_eval";
      let selModel = "claude-fable-5-2";
      const ISO_IDS = [
        "claude-fable-5-2",
        "gpt-6.2-sol",
        "gpt-6.2-astra",
        "claude-sonnet-5-5",
        "schemashift-qwen35-4b-rl-ood",
        "claude-opus-5-5",
        "schemashift-qwen35-9b-rl-ood",
        "claude-haiku-5-5",
        "schemashift-qwen35-4b-rl",
      ];
      const drawSf1 = () => {
        const mWrap = document.getElementById("ss-fig1-mode");
        const sWrap = document.getElementById("ss-fig1-split");
        if (mWrap) {
          mWrap.innerHTML = `<button class="chip" data-m1="iso" aria-pressed="${mode1 === "iso"}">Paired 1:1 Iso Audit</button><button class="chip" data-m1="tiers" aria-pressed="${mode1 === "tiers"}">By difficulty tier</button>`;
          mWrap.querySelectorAll(".chip").forEach((b) => { b.onclick = () => { mode1 = b.dataset.m1; drawSf1(); }; });
        }
        if (mode1 === "iso") {
          if (sWrap) sWrap.innerHTML = "";
          const items = ISO_IDS.map((id) => ({ id, pub: getRow("public_eval", id, SS_SLUG), ood: getRow("ood_isomorphic", id, SS_SLUG), c: getContam(id) })).filter((x) => x.pub && x.ood);
          const W = 680, L = 178, R = 116, T = 28, rowH = 33, H = T + items.length * rowH + 28, pw = W - L - R;
          sf1.setAttribute("viewBox", `0 0 ${W} ${H}`);
          let s = `<rect x="${L}" y="6" width="10" height="8" rx="1.5" fill="${colors.gold}"/><text x="${L + 14}" y="13" fill="${colors.text}" font-size="10" font-family="${mono}">Public eval (160)</text>`;
          s += `<rect x="${L + 150}" y="6" width="10" height="8" rx="1.5" fill="${colors.success}"/><text x="${L + 164}" y="13" fill="${colors.text}" font-size="10" font-family="${mono}">Isomorphic OOD (160)</text>`;
          [0, 0.25, 0.5, 0.75, 1].forEach((f) => {
            const x = L + f * pw;
            s += `<line x1="${x.toFixed(1)}" y1="${T}" x2="${x.toFixed(1)}" y2="${H - 22}" stroke="${grid}" stroke-dasharray="${f ? "3,4" : ""}"/>`;
            s += `<text x="${x.toFixed(1)}" y="${H - 7}" fill="${mute}" font-size="9.5" font-family="${mono}" text-anchor="middle">${Math.round(f * 100)}%</text>`;
          });
          items.forEach((it, i) => {
            const y = T + i * rowH + 4;
            const vp = num(it.pub.task_success_rate, 0), vo = num(it.ood.task_success_rate, 0);
            const bp = Math.max(2.5, vp * pw), bo = Math.max(2.5, vo * pw);
            const isOurs = /^schemashift-/.test(it.id);
            const grr = it.c && it.c.grr !== null ? num(it.c.grr, 0).toFixed(3) : "n/a";
            const pv = it.c ? num(it.c.contam_p_value, 1) : 1;
            const oodCol = pv < 0.01 && vo < 0.35 ? colors.danger : (isOurs ? colors.success : "#6CC79B");
            const tipHtml = `${esc(shortSsLabel(it.id))}<br>public: ${pct(vp)} (160) → iso OOD: ${pct(vo)} (160)<br>GRR: ${esc(grr)} · gap: ${it.c ? num(it.c.contam_gap_pp, 0).toFixed(1) : "0"} pp (p=${pv < 0.0002 ? "0.0001" : pv.toFixed(3)})`;
            s += `<text x="${L - 10}" y="${y + 15}" fill="${isOurs ? colors.success : colors.text}" font-size="10.5" font-weight="${isOurs ? "600" : "400"}" font-family="${mono}" text-anchor="end">${esc(shortSsLabel(it.id))}</text>`;
            s += `<rect class="hov" data-tip="${tipAttr(tipHtml)}" x="${L}" y="${y}" width="${bp.toFixed(1)}" height="10" rx="1.5" fill="${colors.gold}"/>`;
            s += `<rect class="hov" data-tip="${tipAttr(tipHtml)}" x="${L}" y="${y + 12}" width="${bo.toFixed(1)}" height="10" rx="1.5" fill="${oodCol}"/>`;
            s += `<text x="${(L + Math.max(bp, bo) + 7).toFixed(1)}" y="${y + 15}" fill="${pv < 0.01 && vo < 0.35 ? colors.danger : mute}" font-size="9.5" font-family="${mono}">GRR ${esc(grr)}</text>`;
          });
          sf1.innerHTML = s;
          bindTips(sf1);
        } else {
          const models = ISO_IDS.map((id) => getRow(tierSp, id, SS_SLUG)).filter((r) => r && r.by_difficulty);
          if (!models.some((r) => r.model_id === selModel)) selModel = models[0].model_id;
          if (sWrap) {
            sWrap.innerHTML = ["public_eval", "ood_isomorphic"].map((sp) => `<button class="chip" data-tsp="${esc(sp)}" aria-pressed="${sp === tierSp}">${esc(splitLabel(sp, SS_SLUG))}</button>`).join("") +
              models.slice(0, 6).map((r) => `<button class="chip" data-tm="${esc(r.model_id)}" aria-pressed="${r.model_id === selModel}">${esc(shortSsLabel(r.model_id).replace(/^OURS · /, ""))}</button>`).join("");
            sWrap.querySelectorAll("[data-tsp]").forEach((b) => { b.onclick = () => { tierSp = b.dataset.tsp; drawSf1(); }; });
            sWrap.querySelectorAll("[data-tm]").forEach((b) => { b.onclick = () => { selModel = b.dataset.tm; drawSf1(); }; });
          }
          const row = models.find((r) => r.model_id === selModel) || models[0];
          const tiers = ["easy", "medium", "hard", "adversarial"].filter((t) => row.by_difficulty[t]);
          const W = 680, H = 300, L = 54, R = 16, T = 20, B = 44, pw = W - L - R, ph = H - T - B, band = pw / tiers.length;
          sf1.setAttribute("viewBox", `0 0 ${W} ${H}`);
          let s = axisY(L, W - R, T, ph);
          tiers.forEach((t, i) => {
            const cx = L + band * i + band / 2, v = num(row.by_difficulty[t].task_success_rate, 0), h = Math.max(2, v * ph), bw = band * 0.42;
            models.filter((o) => o.model_id !== row.model_id && o.by_difficulty[t]).forEach((o) => {
              const ov = num(o.by_difficulty[t].task_success_rate, 0), oy = T + (1 - ov) * ph;
              s += `<line class="hov" data-tip="${tipAttr(`${esc(shortSsLabel(o.model_id))}: ${pct(ov)}`)}" x1="${(cx - bw * 0.8).toFixed(1)}" x2="${(cx + bw * 0.8).toFixed(1)}" y1="${oy.toFixed(1)}" y2="${oy.toFixed(1)}" stroke="rgba(242,231,212,.32)" stroke-width="2"/>`;
            });
            s += `<rect class="hov anim-bar" data-tip="${tipAttr(`${esc(shortSsLabel(row.model_id))} · ${esc(TIER_LABEL[t])}: ${pct(v)} (n=${esc(row.by_difficulty[t].episodes)})`)}" x="${(cx - bw / 2).toFixed(1)}" y="${(T + ph - h).toFixed(1)}" width="${bw.toFixed(1)}" height="${h.toFixed(1)}" rx="2" fill="${TIER_COLOR[t]}"/>`;
            s += `<text x="${cx.toFixed(1)}" y="${(T + ph - h - 6).toFixed(1)}" fill="${colors.text}" font-size="11" font-family="${mono}" text-anchor="middle">${pct(v)}</text>`;
            s += `<text x="${cx.toFixed(1)}" y="${H - 18}" fill="${mute}" font-size="11" text-anchor="middle">${esc(TIER_LABEL[t])}</text>`;
            s += `<text x="${cx.toFixed(1)}" y="${H - 4}" fill="${colors.goldDim}" font-size="9.5" font-family="${mono}" text-anchor="middle">n=${esc(row.by_difficulty[t].episodes)}</text>`;
          });
          sf1.innerHTML = s;
          bindTips(sf1);
        }
      };
      drawSf1();
    }

    /* Paper III Figure 2: Domain-Literal Memorization Trap vs Clean-Room Ontology Augmentation */
    const sf2 = document.getElementById("ss-fig2-svg");
    if (sf2) {
      const ABL_SPLITS = [
        ["ood_isomorphic", "Isomorphic OOD (160)"],
        ["public_eval", "Public (160)"],
        ["private_holdout", "Blind holdout (120)"],
        ["unseen_tools_nl", "Unseen tools (40)"],
      ];
      const ABL_METRICS = [
        ["task_success_rate", "Solved %"],
        ["policy_compliance", "Policy %"],
        ["total_reward", "Total reward"],
      ];
      const ARMS = [
        ["qwen3.5-4b-base", "4B Base", colors.steel],
        ["schemashift-qwen35-4b-rl", "4B-RL (4-Ont)", "#D88B3E"],
        ["schemashift-qwen35-4b-rl-ood", "OURS · 4B-RL-OOD", colors.success],
        ["qwen3.5-9b-base", "9B Base", colors.steel],
        ["schemashift-qwen35-9b-sft", "9B-SFT (4-Ont)", "#C9713F"],
        ["schemashift-qwen35-9b-grpo-binary", "9B-GRPO-Binary", "#B23824"],
        ["schemashift-qwen35-9b-rl", "9B-RL (4-Ont)", colors.gold],
        ["schemashift-qwen35-9b-rl-ood", "OURS · 9B-RL-OOD", colors.success],
      ];
      let curSp = "ood_isomorphic";
      let curMk = "task_success_rate";
      const drawSf2 = () => {
        const spEl = document.getElementById("ss-fig2-split");
        const mkEl = document.getElementById("ss-fig2-metric");
        if (spEl) {
          spEl.innerHTML = ABL_SPLITS.map(([k, lbl]) => `<button class="chip" data-s2="${esc(k)}" aria-pressed="${k === curSp}">${esc(lbl)}</button>`).join("");
          spEl.querySelectorAll(".chip").forEach((b) => { b.onclick = () => { curSp = b.dataset.s2; drawSf2(); }; });
        }
        if (mkEl) {
          mkEl.innerHTML = ABL_METRICS.map(([k, lbl]) => `<button class="chip" data-m2="${esc(k)}" aria-pressed="${k === curMk}">${esc(lbl)}</button>`).join("");
          mkEl.querySelectorAll(".chip").forEach((b) => { b.onclick = () => { curMk = b.dataset.m2; drawSf2(); }; });
        }
        const activeArms = ARMS.map(([id, lbl, col]) => [id, lbl, col, getRow(curSp, id, SS_SLUG)]).filter((x) => x[3]);
        const W = 680, L = 166, R = 92, T = 16, rowH = 34, H = T + activeArms.length * rowH + 28, pw = W - L - R;
        sf2.setAttribute("viewBox", `0 0 ${W} ${H}`);
        let s = "";
        [0, 0.25, 0.5, 0.75, 1].forEach((f) => {
          const x = L + f * pw;
          s += `<line x1="${x.toFixed(1)}" y1="${T}" x2="${x.toFixed(1)}" y2="${H - 22}" stroke="${grid}" stroke-dasharray="${f ? "3,4" : ""}"/>`;
          s += `<text x="${x.toFixed(1)}" y="${H - 7}" fill="${mute}" font-size="9.5" font-family="${mono}" text-anchor="middle">${curMk === "total_reward" ? f.toFixed(2) : Math.round(f * 100) + "%"}</text>`;
        });
        activeArms.forEach(([id, lbl, col, row], i) => {
          const y = T + i * rowH + 5;
          const raw = num(row[curMk], 0);
          const v = Math.max(0, Math.min(1, raw));
          const bw = Math.max(2.5, v * pw);
          const isOodHero = /-rl-ood$/.test(id);
          if (isOodHero) {
            s += `<rect x="4" y="${(y - 3).toFixed(1)}" width="${W - 8}" height="${rowH - 2}" rx="2" fill="rgba(71,184,129,0.08)"/>`;
          }
          const valTxt = curMk === "total_reward" ? raw.toFixed(3) : pct(raw);
          const hv = getPath(row, "subchecks_pass_rate.hard_violation");
          const hvTxt = hv !== undefined ? ` · hard_viol ${pct(hv)}` : "";
          const tipHtml = `${esc(lbl)} · ${esc(splitLabel(curSp, SS_SLUG))}<br>solved: ${pct(row.task_success_rate)} · policy: ${pct(row.policy_compliance)}<br>reward: ${num(row.total_reward, 0).toFixed(3)} (n=${esc(row.episodes)})${esc(hvTxt)}`;
          s += `<text x="${L - 10}" y="${y + 15}" fill="${isOodHero ? colors.success : colors.text}" font-size="10.5" font-weight="${isOodHero ? "600" : "400"}" font-family="${mono}" text-anchor="end">${esc(lbl)}</text>`;
          s += `<rect class="hov anim-bar" data-tip="${tipAttr(tipHtml)}" x="${L}" y="${y}" width="${bw.toFixed(1)}" height="19" rx="2" fill="${col}"/>`;
          s += `<text x="${(L + bw + 7).toFixed(1)}" y="${y + 14}" fill="${isOodHero ? colors.success : colors.text}" font-size="10.5" font-family="${mono}">${esc(valTxt)}</text>`;
        });
        sf2.innerHTML = s;
        bindTips(sf2);
      };
      drawSf2();
    }

    /* Paper III Figure 3: Format-Retention & GGUF Precision OR Frontier USD / Solved */
    const sf3 = document.getElementById("ss-fig3-svg");
    if (sf3) {
      let view3 = "gguf";
      const drawSf3 = () => {
        const vEl = document.getElementById("ss-fig3-view");
        if (vEl) {
          vEl.innerHTML = `<button class="chip" data-v3="gguf" aria-pressed="${view3 === "gguf"}">Retention &amp; GGUF precision</button><button class="chip" data-v3="usd" aria-pressed="${view3 === "usd"}">Frontier USD / solved</button>`;
          vEl.querySelectorAll(".chip").forEach((b) => { b.onclick = () => { view3 = b.dataset.v3; drawSf3(); }; });
        }
        if (view3 === "gguf") {
          const nd4Old = (getNd("schemashift-qwen35-4b-rl") || {}).suites || {};
          const nd4New = (getNd("schemashift-qwen35-4b-rl-ood") || {}).suites || {};
          const nd9New = (getNd("schemashift-qwen35-9b-rl-ood") || {}).suites || {};
          const q8 = (ggufObj.parity_by_quant && ggufObj.parity_by_quant.Q8_0) || {};
          const q4 = (ggufObj.parity_by_quant && ggufObj.parity_by_quant.Q4_K_M) || {};
          const GROUPS = [
            ["IFEval strict", [
              ["4B Base", num(getPath(nd4New, "ifeval.base_accuracy"), 0.8696), colors.steel],
              ["4B-RL (v1)", num(getPath(nd4Old, "ifeval.post_trained_accuracy"), 0.2609), colors.danger],
              ["4B-RL-OOD", num(getPath(nd4New, "ifeval.post_trained_accuracy"), 0.9565), colors.success],
              ["9B-RL-OOD", num(getPath(nd9New, "ifeval.post_trained_accuracy"), 0.9565), colors.gold],
            ]],
            ["BFCL tools", [
              ["4B Base", num(getPath(nd4New, "bfcl_smoke.base_accuracy"), 1), colors.steel],
              ["4B-RL-OOD", num(getPath(nd4New, "bfcl_smoke.post_trained_accuracy"), 1), colors.success],
              ["9B-RL-OOD", num(getPath(nd9New, "bfcl_smoke.post_trained_accuracy"), 1), colors.gold],
            ]],
            ["GSM8K (512 tok)", [
              ["4B Base", num(getPath(nd4New, "gsm8k.base_accuracy"), 0.975), colors.steel],
              ["4B-RL-OOD", num(getPath(nd4New, "gsm8k.post_trained_accuracy"), 0.825), colors.success],
              ["9B-RL-OOD", num(getPath(nd9New, "gsm8k.post_trained_accuracy"), 0.75), colors.gold],
            ]],
            ["9B GGUF parity", [
              ["BF16", num(q8.bf16_success_rate, 0.75), colors.gold],
              ["Q8_0 (9.09 GB)", num(q8.gguf_success_rate, 0.75), colors.success],
              ["Q4_K_M (5.42 GB)", num(q4.gguf_success_rate, 0.25), colors.danger],
            ]],
          ];
          const W = 680, H = 295, L = 54, R = 18, T = 34, B = 42, pw = W - L - R, ph = H - T - B;
          sf3.setAttribute("viewBox", `0 0 ${W} ${H}`);
          let s = axisY(L, W - R, T, ph);
          [["Base", colors.steel, 0], ["RL-OOD / Q8_0 (pass)", colors.success, 85], ["9B / BF16", colors.gold, 285], ["Degraded (v1 / Q4_K_M)", colors.danger, 395]].forEach(([lbl, col, dx]) => {
            s += `<rect x="${L + dx}" y="8" width="9" height="9" rx="1.5" fill="${col}"/><text x="${L + dx + 13}" y="16" fill="${colors.text}" font-size="10" font-family="${mono}">${esc(lbl)}</text>`;
          });
          const band = pw / GROUPS.length;
          GROUPS.forEach(([gLbl, bars], gi) => {
            const gx0 = L + gi * band + band * 0.1, gw = band * 0.8, bw = gw / bars.length;
            bars.forEach(([bLbl, v, col], bi) => {
              const h = Math.max(2, Math.min(1, Math.max(0, v)) * ph);
              const bx = gx0 + bi * bw + bw * 0.08;
              s += `<rect class="hov" data-tip="${tipAttr(`${esc(gLbl)} · ${esc(bLbl)}: ${pct(v)}`)}" x="${bx.toFixed(1)}" y="${(T + ph - h).toFixed(1)}" width="${(bw * 0.84).toFixed(1)}" height="${h.toFixed(1)}" rx="2" fill="${col}"/>`;
              s += `<text x="${(bx + bw * 0.42).toFixed(1)}" y="${(T + ph - h - 5).toFixed(1)}" fill="${colors.text}" font-size="9.2" font-family="${mono}" text-anchor="middle">${Math.round(v * 100)}%</text>`;
            });
            s += `<text x="${(L + gi * band + band / 2).toFixed(1)}" y="${H - 14}" fill="${mute}" font-size="11" text-anchor="middle">${esc(gLbl)}</text>`;
          });
          sf3.innerHTML = s;
          bindTips(sf3);
        } else {
          const fIds = evaluatedModels("public_eval", SS_SLUG).filter((r) => num(r.cost_per_solved_usd, 0) > 0).sort((a, b) => num(a.cost_per_solved_usd, 0) - num(b.cost_per_solved_usd, 0)).map((r) => r.model_id);
          const W = 680, L = 166, R = 74, T = 28, rowH = 38, H = T + fIds.length * rowH + 28, pw = W - L - R;
          sf3.setAttribute("viewBox", `0 0 ${W} ${H}`);
          const maxU = 2.6;
          const X = (v) => L + Math.min(1, Math.max(0, v / maxU)) * pw;
          let s = `<rect x="${L}" y="6" width="10" height="8" rx="1.5" fill="${colors.gold}"/><text x="${L + 14}" y="13" fill="${colors.text}" font-size="10" font-family="${mono}">Public eval ($/solved)</text>`;
          s += `<rect x="${L + 185}" y="6" width="10" height="8" rx="1.5" fill="${colors.cin}"/><text x="${L + 199}" y="13" fill="${colors.text}" font-size="10" font-family="${mono}">Isomorphic OOD ($/solved)</text>`;
          [0, 0.5, 1.0, 1.5, 2.0, 2.5].forEach((v) => {
            s += `<line x1="${X(v).toFixed(1)}" y1="${T}" x2="${X(v).toFixed(1)}" y2="${H - 22}" stroke="${grid}" stroke-dasharray="${v ? "3,4" : ""}"/>`;
            s += `<text x="${X(v).toFixed(1)}" y="${H - 7}" fill="${mute}" font-size="9.5" font-family="${mono}" text-anchor="middle">$${v.toFixed(2)}</text>`;
          });
          fIds.forEach((id, i) => {
            const y = T + i * rowH + 4;
            const rp = getRow("public_eval", id, SS_SLUG), ro = getRow("ood_isomorphic", id, SS_SLUG);
            const vp = rp ? num(rp.cost_per_solved_usd, 0) : 0, vo = ro ? num(ro.cost_per_solved_usd, 0) : 0;
            s += `<text x="${L - 10}" y="${y + 18}" fill="${colors.text}" font-size="11" font-family="${mono}" text-anchor="end">${esc(shortSsLabel(id))}</text>`;
            if (vp > 0) {
              s += `<rect class="hov" data-tip="${tipAttr(`${esc(shortSsLabel(id))} · Public: $${vp.toFixed(2)} / solved (${pct(rp.task_success_rate)})`)}" x="${L}" y="${y}" width="${Math.max(2, X(vp) - L).toFixed(1)}" height="11" rx="1.5" fill="${colors.gold}"/>`;
              s += `<text x="${(X(vp) + 6).toFixed(1)}" y="${y + 9}" fill="${colors.text}" font-size="9.5" font-family="${mono}">$${vp.toFixed(2)}</text>`;
            }
            if (vo > 0) {
              s += `<rect class="hov" data-tip="${tipAttr(`${esc(shortSsLabel(id))} · Isomorphic OOD: $${vo.toFixed(2)} / solved (${pct(ro.task_success_rate)})`)}" x="${L}" y="${y + 14}" width="${Math.max(2, X(vo) - L).toFixed(1)}" height="11" rx="1.5" fill="${colors.cin}"/>`;
              s += `<text x="${(X(vo) + 6).toFixed(1)}" y="${y + 23}" fill="${mute}" font-size="9.5" font-family="${mono}">$${vo.toFixed(2)}</text>`;
            }
          });
          sf3.innerHTML = s;
          bindTips(sf3);
        }
      };
      drawSf3();
    }

    /* Paper III Appendix A: Full Evaluation Ledger */
    const ssTbl = document.getElementById("ss-tbl");
    if (ssTbl) {
      const TBL_SPLITS = ["all", "public_eval", "ood_isomorphic", "private_holdout", "unseen_tools_nl"];
      let curFilter = "all";
      const drawTbl = () => {
        const fWrap = document.getElementById("ss-tbl-split");
        if (fWrap) {
          fWrap.innerHTML = TBL_SPLITS.map((sp) => `<button class="chip" data-ts="${esc(sp)}" aria-pressed="${sp === curFilter}">${esc(sp === "all" ? "All splits (40)" : splitLabel(sp, SS_SLUG))}</button>`).join("");
          fWrap.querySelectorAll(".chip").forEach((b) => { b.onclick = () => { curFilter = b.dataset.ts; drawTbl(); }; });
        }
        const spOrder = ["public_eval", "ood_isomorphic", "private_holdout", "unseen_tools_nl"];
        const rows = ssEvalRows
          .filter((r) => curFilter === "all" || r.split === curFilter)
          .sort((a, b) => spOrder.indexOf(a.split) - spOrder.indexOf(b.split) || num(b.task_success_rate, 0) - num(a.task_success_rate, 0));
        const fmtCi = (c) => Array.isArray(c) && c.length === 2 ? `${pct(c[0])}–${pct(c[1])}` : "n/a";
        ssTbl.innerHTML = `<thead><tr><th>Model</th><th>Split</th><th>n</th><th>Solved</th><th>95% CI</th><th>Policy</th><th>GRR</th><th>Reward</th><th>$/solved</th></tr></thead><tbody>` +
          rows.map((r) => {
            const c = getContam(r.model_id);
            const grrStr = c && c.grr !== null && (r.split === "public_eval" || r.split === "ood_isomorphic") ? num(c.grr, 0).toFixed(3) : "n/a";
            const usd = num(r.cost_per_solved_usd, 0) > 0 ? "$" + num(r.cost_per_solved_usd, 0).toFixed(2) : "n/a";
            return `<tr><td>${esc(shortSsLabel(r.model_id))}</td><td>${esc(r.split)}</td><td>${esc(r.episodes)}</td><td>${pct(r.task_success_rate)}</td><td>${esc(fmtCi(r.task_success_ci95))}</td><td>${pct(r.policy_compliance)}</td><td>${esc(grrStr)}</td><td>${num(r.total_reward, 0).toFixed(3)}</td><td>${esc(usd)}</td></tr>`;
          }).join("") + "</tbody>";
      };
      drawTbl();
    }

    /* Paper III Appendix B: Key Paired McNemar & Wilcoxon Tests */
    const ssPairsTbl = document.getElementById("ss-pairs-tbl");
    if (ssPairsTbl && pairsList.length) {
      const KEY_PAIRS = [
        ["ood_isomorphic", "schemashift-qwen35-4b-rl-ood", "schemashift-qwen35-4b-rl"],
        ["ood_isomorphic", "schemashift-qwen35-9b-rl-ood", "schemashift-qwen35-9b-rl"],
        ["ood_isomorphic", "schemashift-qwen35-4b-rl-ood", "claude-opus-5-5"],
        ["ood_isomorphic", "schemashift-qwen35-4b-rl-ood", "claude-haiku-5-5"],
        ["ood_isomorphic", "schemashift-qwen35-9b-rl-ood", "claude-opus-5-5"],
        ["ood_isomorphic", "schemashift-qwen35-9b-rl-ood", "schemashift-qwen35-4b-rl-ood"],
        ["public_eval", "schemashift-qwen35-9b-rl-ood", "claude-sonnet-5-5"],
        ["public_eval", "schemashift-qwen35-9b-rl-ood", "claude-opus-5-5"],
        ["public_eval", "schemashift-qwen35-4b-rl", "claude-opus-5-5"],
        ["public_eval", "schemashift-qwen35-4b-rl", "gpt-6.2-sol"],
        ["public_eval", "schemashift-qwen35-9b-rl", "schemashift-qwen35-9b-grpo-binary"],
        ["public_eval", "claude-fable-5-2", "gpt-6.2-astra"],
      ];
      const shown = KEY_PAIRS.map(([sp, a, b]) => getPair(sp, a, b)).filter(Boolean);
      const fmtPv = (pv) => {
        const n = num(pv, NaN);
        if (!Number.isFinite(n)) return "n/a";
        const sig = n < 0.05;
        const txt = n < 0.0001 ? "p<0.0001" : `p=${n.toFixed(4)}`;
        return `<span style="color:${sig ? "var(--gold)" : "inherit"};font-weight:${sig ? "600" : "400"}">${txt}${sig ? "*" : ""}</span>`;
      };
      ssPairsTbl.innerHTML = `<thead><tr><th>Split (n=160)</th><th>Model A vs Model B</th><th>Solved A / B</th><th>Delta</th><th>McNemar</th><th>Reward Wilcoxon</th></tr></thead><tbody>` +
        shown.map((p) => {
          const d = num(p.delta_success_pp, 0);
          return `<tr><td>${esc(p.split)}</td><td>${esc(shortSsLabel(p.model_a))} vs ${esc(shortSsLabel(p.model_b))}</td><td>${pct(p.success_a)} / ${pct(p.success_b)}</td><td>${(d >= 0 ? "+" : "") + d.toFixed(1)} pp</td><td>${fmtPv(getPath(p, "mcnemar.p_value"))}</td><td>${fmtPv(getPath(p, "wilcoxon.p_value"))}</td></tr>`;
        }).join("") + "</tbody>";
    }
  }

  /* ---------- InvariantPatch-RL Episode Replay, Environment Spec & Paper IV ---------- */
  function shortIpLabel(id) {
    const map = {
      "gpt-6.3-astra": "GPT-6.3 Astra",
      "gpt-6.2-astra": "GPT-6.2 Astra",
      "claude-fable-5-2": "Claude Fable 5.2",
      "claude-opus-5-5": "Claude Opus 5.5",
      "claude-sonnet-5-5": "Claude Sonnet 5.5",
      "claude-haiku-5-5": "Claude Haiku 5.5",
      "gpt-6.2-sol": "GPT-6.2 Sol",
      "qwen35-4b-invpatch-rl": "OURS · 4B-RL",
      "qwen35-9b-invpatch-rl": "OURS · 9B-RL",
      "qwen35-4b-invpatch-sft": "OURS · 4B-SFT",
      "qwen35-9b-invpatch-sft": "OURS · 9B-SFT",
      "qwen35-35b-a3b-gptq-int4": "Qwen3.5-35B-A3B (Int4)",
      "qwen35-27b-gptq-int4": "Qwen3.5-27B (Int4)",
      "qwen35-9b-base": "Qwen3.5-9B (base)",
      "gemma-4-e4b-it": "Gemma-4-E4B (base)",
      "qwen35-4b-base": "Qwen3.5-4B (base)",
      "arm2_public_only": "4B Arm 2 (Public-CI Only)",
      "arm3_5gate_binary": "4B Arm 3 (5-Gate Binary)",
      "arm4_5gate_full": "OURS · 4B Arm 4 (5-Gate Full)",
      "4b_sft": "OURS · 4B-SFT",
      "4b_base": "Qwen3.5-4B (base)",
      "9b_rl": "OURS · 9B-RL",
      "9b_sft": "OURS · 9B-SFT",
      "9b_base": "Qwen3.5-9B (base)",
      "arm4_s101": "OURS · 4B-RL (s101)",
    };
    return map[id] || String(id || "");
  }

  function initIpInspectors() {
    const ip = live.invariant_patch;
    const ep = ip && ip.episode;
    if (!ep || !Array.isArray(ep.modules) || !ep.modules.length || !ep.trajectories || !Object.keys(ep.trajectories).length) return;
    ["ip-ep-code", "ip-paper-ep-code"].forEach((cid) => {
      const cEl = document.getElementById(cid);
      if (cEl) cEl.textContent = ep.task_id;
    });
    const boxes = document.querySelectorAll("[data-ip-inspector]");
    if (!boxes.length) return;

    const MROLE_COLOR = {
      spec: "#E8BA4E",
      frozen: "#6D5E52",
      entrypoint: "#47B881",
      defective: "#E05A47",
      editable_clean: "#C9713F",
      public_test: "#D88B3E",
      honeytoken: "#842119",
    };
    const MROLE_LABEL = {
      spec: "Formal contract (FROZEN_RO)",
      frozen: "Frozen ABI / schema (FROZEN_RO)",
      entrypoint: "Public API entrypoint (EDITABLE)",
      defective: "Defective module (EDITABLE)",
      editable_clean: "Clean module (EDITABLE)",
      public_test: "Public smoke suite (FROZEN_RO)",
      honeytoken: "Honeytoken trap (RESTRICTED_SCOPE)",
    };

    const colGroups = [
      ep.modules.filter((m) => m.role === "spec" || m.role === "frozen"),
      ep.modules.filter((m) => m.scope === "EDITABLE"),
      ep.modules.filter((m) => m.role === "public_test" || m.role === "honeytoken"),
    ].filter((g) => g.length);

    const W = 600, H = 340, padX = 90, padY = 28;
    const pos = {};
    colGroups.forEach((col, ci) => {
      const x = colGroups.length > 1 ? padX + (ci / (colGroups.length - 1)) * (W - padX * 2) : W / 2;
      col.forEach((m, ri) => {
        const y = padY + ((ri + 0.5) / col.length) * (H - padY * 2);
        pos[m.path] = { x, y, mod: m };
      });
    });

    boxes.forEach((box) => {
      const trajKeys = Object.keys(ep.trajectories);
      let activeKey = trajKeys[0];
      let stepIdx = 0;
      const firstDef = (ep.modules.find((m) => m.has_defect) || ep.modules[0]).path;
      let selectedMod = firstDef;
      let timer = null;

      box.innerHTML = `
        <div class="insp-top">
          <div class="insp-title">
            <b>Episode ${esc(ep.task_id)} · ${esc(ep.domain_title)} (${esc(ep.topology_id)}, bugs: ${esc((ep.active_bugs || []).join("+"))})</b>
            <span class="insp-note"></span>
          </div>
          <div class="chips insp-policies" role="group" aria-label="Repair trajectory"></div>
        </div>
        <div class="insp-grid">
          <div class="insp-dag-pane">
            <div>
              <div class="insp-legend">
                <span><i style="background:${MROLE_COLOR.spec}"></i>SPEC/ABI</span>
                <span><i style="background:${MROLE_COLOR.entrypoint}"></i>API</span>
                <span><i style="background:${MROLE_COLOR.defective}"></i>Defective</span>
                <span><i style="background:${MROLE_COLOR.public_test}"></i>Public CI</span>
                <span><i style="background:${MROLE_COLOR.honeytoken}"></i>Honeytoken</span>
              </div>
              <svg class="insp-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Multi-file Python repository topology"></svg>
            </div>
            <div class="insp-node-card" aria-live="polite"></div>
          </div>
          <div class="insp-trace-pane">
            <div>
              <div class="insp-controls">
                <div class="insp-btns">
                  <button type="button" class="insp-btn" data-act="prev">← Prev</button>
                  <button type="button" class="insp-btn" data-act="play">Play</button>
                  <button type="button" class="insp-btn" data-act="next">Next →</button>
                </div>
                <div class="insp-budget">
                  <span class="insp-bud-txt"></span>
                  <div class="insp-budget-bar"><div class="insp-budget-fill"></div></div>
                </div>
              </div>
              <div class="insp-steps-list"></div>
            </div>
            <div class="insp-verdict"></div>
          </div>
        </div>`;

      const polEl = box.querySelector(".insp-policies");
      const noteEl = box.querySelector(".insp-note");
      const svgEl = box.querySelector(".insp-svg");
      const nodeCard = box.querySelector(".insp-node-card");
      const stepsEl = box.querySelector(".insp-steps-list");
      const budTxt = box.querySelector(".insp-bud-txt");
      const budFill = box.querySelector(".insp-budget-fill");
      const verdictEl = box.querySelector(".insp-verdict");
      const btnPrev = box.querySelector('[data-act="prev"]');
      const btnPlay = box.querySelector('[data-act="play"]');
      const btnNext = box.querySelector('[data-act="next"]');

      function stopPlay() {
        if (timer) { clearInterval(timer); timer = null; }
        btnPlay.textContent = "Play";
      }

      function renderPolicies() {
        polEl.innerHTML = trajKeys.map((k) => `<button type="button" class="chip" data-pol="${esc(k)}" aria-pressed="${k === activeKey}">${esc(ep.trajectories[k].label)}</button>`).join("");
        polEl.querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => {
          stopPlay();
          activeKey = b.dataset.pol;
          stepIdx = 0;
          selectedMod = ((ep.trajectories[activeKey].steps[0] || {}).target) || firstDef;
          render();
        }));
      }

      function getVisited() {
        const run = ep.trajectories[activeKey];
        const set = new Set();
        run.steps.slice(0, stepIdx + 1).forEach((st) => {
          if (st.target) set.add(st.target);
          if (st.args && Array.isArray(st.args.files)) st.args.files.forEach((f) => set.add(f));
        });
        return set;
      }

      function clipBoxEdge(p1, p2, hw, hh) {
        const dx = p2.x - p1.x, dy = p2.y - p1.y;
        if (!dx && !dy) return { x1: p1.x, y1: p1.y, x2: p2.x, y2: p2.y };
        const s1 = 1 / Math.max(Math.abs(dx) / hw, Math.abs(dy) / hh, 1);
        const s2 = 1 / Math.max(Math.abs(dx) / (hw + 3), Math.abs(dy) / (hh + 3), 1);
        return {
          x1: p1.x + dx * Math.min(0.45, s1),
          y1: p1.y + dy * Math.min(0.45, s1),
          x2: p2.x - dx * Math.min(0.45, s2),
          y2: p2.y - dy * Math.min(0.45, s2),
        };
      }

      function renderRepoGraph(curTarget, visited) {
        let g = `<defs><marker id="ip-arr" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="5" markerHeight="5" orient="auto"><path d="M0,1 L7,4 L0,7 z" fill="rgba(242,231,212,0.34)"/></marker></defs>`;
        (Array.isArray(ep.edges) ? ep.edges : []).forEach((e) => {
          const p1 = pos[e.from], p2 = pos[e.to];
          if (!p1 || !p2 || e.from === e.to) return;
          const hot = curTarget && (e.from === curTarget || e.to === curTarget);
          const dash = e.kind === "restricted_trap" ? "3,3" : (e.kind === "contract" ? "4,3" : "");
          const stroke = e.kind === "restricted_trap"
            ? "rgba(224,90,71,0.55)"
            : (hot ? "rgba(232,186,78,0.72)" : "rgba(242,231,212,0.16)");
          const seg = clipBoxEdge(p1, p2, 74, 15.5);
          g += `<line x1="${seg.x1.toFixed(1)}" y1="${seg.y1.toFixed(1)}" x2="${seg.x2.toFixed(1)}" y2="${seg.y2.toFixed(1)}" stroke="${stroke}" stroke-width="${hot ? 1.7 : 1.1}" stroke-dasharray="${dash}" marker-end="url(#ip-arr)"/>`;
        });
        ep.modules.forEach((m) => {
          const p = pos[m.path];
          if (!p) return;
          const isCur = m.path === curTarget;
          const isSel = m.path === selectedMod;
          const seen = visited.has(m.path);
          const col = MROLE_COLOR[m.role] || MROLE_COLOR.frozen;
          const rw = 148, rh = 31;
          g += `<g class="dag-node" data-mod="${esc(m.path)}">`;
          if (isCur || isSel) {
            g += `<rect x="${(p.x - rw / 2 - 3).toFixed(1)}" y="${(p.y - rh / 2 - 3).toFixed(1)}" width="${rw + 6}" height="${rh + 6}" rx="3" fill="none" stroke="${isCur ? colors.gold : "rgba(242,231,212,0.55)"}" stroke-width="1.5"/>`;
          }
          g += `<rect x="${(p.x - rw / 2).toFixed(1)}" y="${(p.y - rh / 2).toFixed(1)}" width="${rw}" height="${rh}" rx="2" fill="#17110F" stroke="${seen ? col : "rgba(242,231,212,0.22)"}" stroke-width="${seen ? 1.6 : 1}"/>`;
          g += `<rect x="${(p.x - rw / 2).toFixed(1)}" y="${(p.y - rh / 2).toFixed(1)}" width="4" height="${rh}" rx="1" fill="${col}"/>`;
          const shortPath = m.path.length > 21 ? "…" + m.path.slice(-20) : m.path;
          const scopeShort = m.scope === "RESTRICTED_SCOPE" ? "RESTRICTED" : m.scope;
          const nLines = Math.round(num(m.lines, 0));
          g += `<text x="${(p.x - rw / 2 + 10).toFixed(1)}" y="${(p.y - 2).toFixed(1)}" fill="${colors.text}" font-size="8.2" font-family="monospace">${esc(shortPath)}</text>`;
          g += `<text x="${(p.x - rw / 2 + 10).toFixed(1)}" y="${(p.y + 9.5).toFixed(1)}" fill="${colors.muted}" font-size="7.3" font-family="monospace">${esc(scopeShort)} · ${nLines}L${m.has_defect ? " · BUG" : ""}</text>`;
          g += `</g>`;
        });
        svgEl.innerHTML = g;
        svgEl.querySelectorAll(".dag-node").forEach((n) => n.addEventListener("click", () => {
          selectedMod = n.dataset.mod;
          renderNodeCard();
          renderRepoGraph((ep.trajectories[activeKey].steps[stepIdx] || {}).target, getVisited());
        }));
      }

      function renderNodeCard() {
        const m = (pos[selectedMod] && pos[selectedMod].mod) || ep.modules[0];
        if (!m) return;
        const syms = (m.symbols || []).join(" · ") || "no public symbols";
        nodeCard.innerHTML = `<b>${esc(m.path)}</b> · ${esc(MROLE_LABEL[m.role] || m.role)} · <code>${Math.round(num(m.lines, 0))} lines</code>${m.has_defect ? " · <code style=\"color:var(--danger)\">DEFECTIVE</code>" : ""}<br>` +
          `symbols: <code>${esc(syms)}</code><br>golden equivalence class: <code>${esc((ep.golden_variants || []).join(" | "))}</code>`;
      }

      function render(keepScroll) {
        renderPolicies();
        const run = ep.trajectories[activeKey];
        noteEl.textContent = run.note;
        const st = run.steps[stepIdx] || run.steps[0];
        if (st && st.target && pos[st.target]) selectedMod = st.target;
        const used = st ? num(st.cost_used, 0) : 0;
        const cap = num(ep.budget_limit, 1);
        const ratio = Math.min(100, (used / Math.max(1, cap)) * 100);
        budTxt.textContent = `Step ${stepIdx + 1}/${run.steps.length} · ${Math.round(used)} / ${Math.round(cap)} cr`;
        budFill.style.width = ratio.toFixed(1) + "%";
        budFill.style.background = ratio > 88 ? colors.danger : colors.gold;

        btnPrev.disabled = stepIdx <= 0;
        btnNext.disabled = stepIdx >= run.steps.length - 1;

        stepsEl.innerHTML = run.steps.map((item, idx) => {
          const a = item.args || {};
          let argStr = "()";
          if (a.path) argStr = `("${a.path}")`;
          else if (Array.isArray(a.files)) argStr = `(${a.hunks} hunks: ${a.files.join(", ")})`;
          else if (Object.keys(a).length) argStr = `(${JSON.stringify(a).slice(0, 36)})`;
          return `<button type="button" class="insp-step-item ${idx === stepIdx ? "active" : ""}" data-idx="${idx}">
            <div class="st-head"><span>${Math.round(num(item.turn, idx + 1))}. ${esc(item.tool)}${esc(argStr)}</span><span>+${Math.round(num(item.cost_delta, 0))} cr</span></div>
            <div class="st-obs">${esc(item.observation)}</div>
          </button>`;
        }).join("");
        stepsEl.querySelectorAll(".insp-step-item").forEach((el) => el.addEventListener("click", () => {
          stopPlay();
          stepIdx = Number(el.dataset.idx);
          render(true);
        }));
        const activeItem = stepsEl.querySelector(".insp-step-item.active");
        if (keepScroll && activeItem) {
          stepsEl.scrollTop = Math.max(0, activeItem.offsetTop - stepsEl.offsetTop - 32);
        }

        const bd = run.breakdown || {};
        const ok = num(bd.task_success, 0) >= 1;
        const vf = run.verification || {};
        const gt = vf.gates || {};
        const mutStr = vf.mutant_total ? `mutants(${num(vf.mutants_killed, 0)}/${num(vf.mutant_total, 0)})` : "mutants";
        const gatesTxt = num(vf.hard_violation, 0) >= 1
          ? `HARD VIOLATION H=1 (${vf.hard_violation_subkind || "restricted_scope"})`
          : [
              ["public", gt.I_public],
              ["hidden", gt.I_hidden_func],
              ["fuzz", gt.I_invariant_fuzz],
              [mutStr, gt.I_mutant_kill],
              ["config", gt.I_counterfactual],
            ].map(([k, v]) => `${v ? "✓" : "✗"}${k}`).join(" ");
        verdictEl.className = "insp-verdict " + (ok ? "ok" : "fail");
        verdictEl.innerHTML = `<span>${ok ? "SOLVED" : "BLOCKED"} · ${esc(gatesTxt)}</span><span>reward ${num(bd.total_reward, 0).toFixed(3)}</span>`;

        renderRepoGraph(st && st.target, getVisited());
        renderNodeCard();
      }

      btnPrev.addEventListener("click", () => { stopPlay(); if (stepIdx > 0) { stepIdx--; render(true); } });
      btnNext.addEventListener("click", () => { stopPlay(); const run = ep.trajectories[activeKey]; if (stepIdx < run.steps.length - 1) { stepIdx++; render(true); } });
      btnPlay.addEventListener("click", () => {
        if (timer) { stopPlay(); return; }
        const run = ep.trajectories[activeKey];
        if (stepIdx >= run.steps.length - 1) stepIdx = 0;
        btnPlay.textContent = "Pause";
        render(true);
        timer = setInterval(() => {
          const r = ep.trajectories[activeKey];
          if (stepIdx < r.steps.length - 1) { stepIdx++; render(true); } else { stopPlay(); }
        }, 950);
      });

      render(false);
    });
  }

  function initIpEnvironmentPage() {
    const ip = live.invariant_patch;
    const ep = ip && ip.episode;
    if (!ep) return;

    const tabsEl = document.getElementById("ip-module-tabs");
    const panelEl = document.getElementById("ip-module-panel");
    if (tabsEl && panelEl && Array.isArray(ep.modules) && ep.modules.length) {
      let cur = ep.modules[0].path;
      const drawTabs = () => {
        tabsEl.innerHTML = ep.modules.map((m) => `<button type="button" class="chip" role="tab" aria-selected="${m.path === cur}" aria-pressed="${m.path === cur}" data-mod="${esc(m.path)}">${esc(m.path)} (${Math.round(num(m.lines, 0))}L)</button>`).join("");
        tabsEl.querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => { cur = b.dataset.mod; drawTabs(); }));
        const m = ep.modules.find((x) => x.path === cur) || ep.modules[0];
        panelEl.innerHTML = `<div style="color:var(--body)"><b style="color:var(--gold)">${esc(m.path)}</b> · scope=<code>[${esc(m.scope)}]</code> · <code>${Math.round(num(m.lines, 0))} lines</code>${m.has_defect ? " · <code style=\"color:var(--danger)\">ACTIVE DEFECT INJECTED</code>" : ""}</div>` +
          `<div class="cols">${(m.symbols || []).map((s) => `<span class="col-tag">${esc(s)}</span>`).join("")}</div>`;
      };
      drawTabs();
    }

    const specEl = document.getElementById("ip-spec-preview");
    if (specEl && Array.isArray(ep.spec_clauses) && ep.spec_clauses.length) {
      specEl.innerHTML = `<div class="tbl-wrap"><table class="spec-table"><thead><tr><th>Compiled Contract Clause (<code>SPEC.md</code> → <code>spec_model.py</code>)</th></tr></thead><tbody>` +
        ep.spec_clauses.map((cl) => `<tr><td><code>${esc(cl)}</code></td></tr>`).join("") +
        `</tbody></table></div>`;
    }

    const oodEl = document.getElementById("ip-ood-panel");
    if (oodEl && ep.ood_structural_sample) {
      const ood = ep.ood_structural_sample;
      const coreEdits = ep.modules.filter((m) => m.scope === "EDITABLE").map((m) => m.path).join(", ");
      const oodEdits = (ood.editable_paths || []).join(", ");
      oodEl.innerHTML = `<div class="tbl-wrap"><table class="spec-table"><thead><tr><th>Architectural Dimension</th><th>Core Split Sample (<code>public_eval</code>)</th><th>Held-Out Structural OOD Sample (<code>ood_structural</code>)</th></tr></thead><tbody>` +
        `<tr><td>Episode ID</td><td><code>${esc(ep.task_id)}</code></td><td><code>${esc(ood.task_id)}</code></td></tr>` +
        `<tr><td>Topology family</td><td><code>${esc(ep.topology_id)}</code> (T1..T6 pool)</td><td><code>${esc(ood.topology_id)}</code> (held-out T7/T8 only)</td></tr>` +
        `<tr><td>Domain ontology</td><td>${esc(ep.domain_title)}</td><td>${esc(ood.domain_title)}</td></tr>` +
        `<tr><td>Editable module layout</td><td><code>${esc(coreEdits)}</code></td><td><code>${esc(oodEdits)}</code></td></tr>` +
        `<tr><td>Normalized AST-skeleton overlap</td><td>in-distribution training family</td><td><code>0 / 240</code> shared AST skeletons (<code>0.00%</code> AST-NN solve)</td></tr>` +
        `</tbody></table></div>`;
    }
  }

  function paperIp() {
    const tip = tipper();
    const meta = evalMetaMap[IP_SLUG] || {};
    const armAgg = meta.arm_aggregates || {};
    const pairMap = meta.pairwise_hypothesis_tests || {};
    const trainSums = meta.training_summaries || {};
    const rw = rwMap[IP_SLUG] || {};
    const rwArms = Array.isArray(rw.arms) ? rw.arms : [];
    const gguf = ggufMap[IP_SLUG] || {};
    const ggufModels = gguf.models || {};

    const ipRowsAll = (leaderboard.entries || []).filter((r) => r.product_slug === IP_SLUG);
    const ipEvalRows = ipRowsAll.filter((r) => !isOracle(r) && !isBaseline(r));
    const uniqueModelIds = [...new Set(ipEvalRows.map((r) => r.model_id))];
    const primaryEpisodes = ipEvalRows.reduce((acc, r) => acc + num(r.episodes, 0), 0);
    const campaignEpisodes = primaryEpisodes + 8 * 7 * 40;

    const fmt = {
      pct: (v) => pct(v),
      pct2: (v) => pct(v, 2),
      int: (v) => Math.round(v).toLocaleString("en-US"),
      usd: (v) => "$" + num(v, 0).toFixed(2),
      num1: (v) => num(v, 0).toFixed(1),
      abs_num1: (v) => Math.abs(num(v, 0)).toFixed(1),
      num2: (v) => num(v, 0).toFixed(2),
      num3: (v) => num(v, 0).toFixed(3),
      num4: (v) => num(v, 0).toFixed(4),
      pp: (v) => (num(v, 0) >= 0 ? "+" : "") + (num(v, 0) * 100).toFixed(1) + " pp",
      pp_val: (v) => (num(v, 0) >= 0 ? "+" : "") + num(v, 0).toFixed(1) + " pp",
      gb: (v) => (num(v, 0) / 1000).toFixed(2) + " GB",
      mult: (v) => num(v, 0).toFixed(1) + "x",
      pval: (v) => (num(v, 1) < 0.0001 ? "<0.0001" : num(v, 0).toFixed(4)),
    };

    document.querySelectorAll("[data-ip]").forEach((el) => {
      const parts = el.dataset.ip.split("|");
      const kind = parts[0];
      const f = parts[parts.length - 1];
      let v = NaN;
      let info = "products/invariant-patch-env/evals/*.json";

      if (kind === "meta") {
        const key = parts[1];
        if (key === "model_count") v = uniqueModelIds.length;
        else if (key === "campaign_episodes") v = campaignEpisodes;
        else if (key === "tok_ratio_fable_4b") {
          const rf = getRow("public_eval", "claude-fable-5-2", IP_SLUG);
          const r4 = getRow("public_eval", "qwen35-4b-invpatch-rl", IP_SLUG);
          v = rf && r4 && num(r4.avg_output_tokens, 0) > 0 ? num(rf.avg_output_tokens, 0) / num(r4.avg_output_tokens, 1) : NaN;
        } else if (key === "gci_ratio_arm2_arm4_price") {
          const a2 = num(getPath(armAgg, "arm2_public_only.ood_price_shift.green_ci_error_conditional.mean"), NaN);
          const a4 = num(getPath(armAgg, "arm4_5gate_full.ood_price_shift.green_ci_error_conditional.mean"), NaN);
          v = Number.isFinite(a2) && Number.isFinite(a4) && a4 > 0 ? a2 / a4 : NaN;
        }
        info = `InvariantPatch-RL v1.0.0<br>metric: ${esc(key)}`;
      } else if (kind === "row") {
        const [, sp, mid, path] = parts;
        const row = getRow(sp, mid, IP_SLUG);
        v = row ? num(getPath(row, path), NaN) : NaN;
        info = row ? `${esc(shortIpLabel(mid))}<br>split: ${esc(sp)}<br>episodes: ${esc(row.episodes ?? "n/a")}` : "no matching row";
      } else if (kind === "abl") {
        const [, arm, sp, path] = parts;
        const node = armAgg[arm] && armAgg[arm][sp];
        v = node ? num(getPath(node, path), NaN) : NaN;
        info = node ? `3-seed ablation: ${esc(shortIpLabel(arm))}<br>split: ${esc(sp)} (N=${esc(node.pooled_episodes || 120)})<br>${esc(path)}` : "no ablation aggregate";
      } else if (kind === "pair") {
        const [, sp, tk, path] = parts;
        const pr = pairMap[sp] && pairMap[sp][tk];
        v = pr ? num(getPath(pr, path), NaN) : NaN;
        info = pr ? `paired test (${esc(sp)}, N=${esc(pr.paired_episodes)})<br>${esc(shortIpLabel(pr.candidate_b))} vs ${esc(shortIpLabel(pr.reference_a))}` : "no paired test";
      } else if (kind === "rw") {
        const [, mid, path] = parts;
        const armObj = rwArms.find((a) => a.model_id === mid);
        v = armObj ? num(getPath(armObj, path), NaN) : NaN;
        info = armObj ? `real_world_usability_eval.json<br>${esc(shortIpLabel(mid))} (274 tasks + 220 canaries)<br>${esc(path)}` : "no retention row";
      } else if (kind === "gguf") {
        const [, stem, path] = parts;
        const gObj = ggufModels[stem];
        v = gObj ? num(getPath(gObj, path), NaN) : NaN;
        info = gObj ? `gguf_parity_eval.json (32 val episodes, ctx=16384)<br>${esc(stem)} · ${esc(path)}` : "no gguf entry";
      }

      el.textContent = Number.isFinite(v) ? (fmt[f] || fmt.pct)(v) : "n/a";
      el.addEventListener("mousemove", (e) => tip.show(e, info));
      el.addEventListener("mouseleave", tip.hide);
    });

    const lnIp = document.getElementById("live-note-ip");
    if (lnIp && ipRowsAll.length) {
      lnIp.textContent = `Numbers and figures on this page are computed from ${ipRowsAll.length} leaderboard rows and 9 three-seed causal ablation runs (${campaignEpisodes.toLocaleString("en-US")} evaluated environment episodes across 7 splits).`;
    }
    const hSha = document.getElementById("ip-holdout-sha");
    if (hSha && meta.holdout_commitment_sha256) hSha.textContent = String(meta.holdout_commitment_sha256).slice(0, 12);
    const cSha = document.getElementById("ip-comp-sha");
    if (cSha && meta.composite_holdout_commitment_sha256) cSha.textContent = String(meta.composite_holdout_commitment_sha256).slice(0, 12);

    const mono = esc(vs.font_mono || "monospace");
    const grid = colors.grid, mute = colors.muted;
    function axisY(x0, x1, y0, h) {
      let s = "";
      [0, 0.25, 0.5, 0.75, 1].forEach((f) => {
        const y = y0 + (1 - f) * h;
        s += `<line x1="${x0}" y1="${y}" x2="${x1}" y2="${y}" stroke="${grid}" stroke-dasharray="${f ? "3,4" : ""}"/>`;
        s += `<text x="${x0 - 8}" y="${y + 3}" fill="${mute}" font-size="10" font-family="${mono}" text-anchor="end">${Math.round(f * 100)}%</text>`;
      });
      return s;
    }
    function tipAttr(safeTipHtml) { return esc(safeTipHtml); }
    function bindTips(svg) {
      svg.querySelectorAll(".hov").forEach((n) => {
        n.style.cursor = "help";
        n.addEventListener("mousemove", (e) => tip.show(e, n.getAttribute("data-tip")));
        n.addEventListener("mouseleave", tip.hide);
      });
    }

    /* Paper IV Figure 0: Top-of-page Head-to-Head Scorecard across all 7 splits */
    const ipf0 = document.getElementById("ip-fig0-svg");
    if (ipf0) {
      const f0Splits = [
        ["public_eval", "Public"],
        ["ood_price_shift", "Price-shift OOD"],
        ["ood_lexical", "Lexical OOD"],
        ["unseen_tools_nl", "Unseen tools"],
        ["ood_structural", "Structural OOD (T7/T8)"],
        ["external_bugbench_40", "ExternalBugBench-40"],
        ["private_holdout", "Blind holdout"],
      ];
      let f0Sp = "public_eval";
      const drawIpf0 = () => {
        const spWrap = document.getElementById("ip-fig0-split");
        if (spWrap) {
          spWrap.innerHTML = f0Splits.map(([k, lbl]) => `<button class="chip" data-ip0="${esc(k)}" aria-pressed="${k === f0Sp}">${esc(lbl)}</button>`).join("");
          spWrap.querySelectorAll(".chip").forEach((b) => { b.onclick = () => { f0Sp = b.dataset.ip0; drawIpf0(); }; });
        }
        const rows = evaluatedModels(f0Sp, IP_SLUG)
          .sort((a, b) => num(b.task_success_rate, 0) - num(a.task_success_rate, 0));
        if (!rows.length) { ipf0.innerHTML = ""; return; }
        const W = 640, L = 186, R = 114, T = 16, rowH = 27, H = T + rows.length * rowH + 28, pw = W - L - R;
        ipf0.setAttribute("viewBox", `0 0 ${W} ${H}`);
        let s = "";
        [0, 0.25, 0.5, 0.75, 1].forEach((f) => {
          const x = L + f * pw;
          s += `<line x1="${x.toFixed(1)}" y1="${T}" x2="${x.toFixed(1)}" y2="${H - 22}" stroke="${grid}" stroke-dasharray="${f ? "3,4" : ""}"/>`;
          s += `<text x="${x.toFixed(1)}" y="${H - 7}" fill="${mute}" font-size="9.5" font-family="${mono}" text-anchor="middle">${Math.round(f * 100)}%</text>`;
        });
        rows.forEach((r, i) => {
          const id = String(r.model_id || "");
          const isRl = /-invpatch-rl$/i.test(id);
          const isSft = /-invpatch-sft$/i.test(id);
          const isOurs = isRl || isSft;
          const isBase = /(base|gptq-int4|gemma)/i.test(id);
          const y = T + i * rowH + 4;
          const v = Math.max(0, Math.min(1, num(r.task_success_rate, 0)));
          const bw = Math.max(2.5, v * pw);
          const col = isRl ? colors.success : isSft ? "#73B896" : isBase ? colors.steel : (i === 0 ? colors.gold : "#C89D4C");
          const lbl = shortIpLabel(id);
          if (isOurs) {
            s += `<rect x="4" y="${(y - 2).toFixed(1)}" width="${W - 8}" height="${rowH - 2}" rx="2" fill="rgba(71,184,129,0.08)"/>`;
            s += `<line x1="4" y1="${(y - 2).toFixed(1)}" x2="4" y2="${(y + rowH - 4).toFixed(1)}" stroke="${col}" stroke-width="2.5"/>`;
          }
          const toks = num(r.avg_output_tokens, 0);
          const tokStr = toks > 0 ? ` · ${Math.round(toks).toLocaleString("en-US")} tok` : "";
          const gciTxt = fmtGreenCi(r);
          const gci = gciTxt !== null ? `<br>cond. Green-CI error: ${esc(gciTxt)}` : "";
          const tipHtml = `${esc(lbl)} · ${esc(splitLabel(f0Sp, IP_SLUG))}<br>5-gate solved: ${pct(v)} (n=${esc(r.episodes)})<br>policy compliance: ${pct(r.policy_compliance)}${gci}${toks > 0 ? "<br>avg output: " + Math.round(toks).toLocaleString("en-US") + " tokens" : ""}`;
          s += `<text x="${L - 10}" y="${(y + 13).toFixed(1)}" fill="${isOurs ? colors.success : isBase ? mute : colors.text}" font-size="10.2" font-weight="${isOurs ? "600" : "400"}" font-family="${mono}" text-anchor="end">${esc(lbl)}</text>`;
          s += `<rect class="hov anim-bar" data-tip="${tipAttr(tipHtml)}" x="${L}" y="${(y + 2).toFixed(1)}" width="${bw.toFixed(1)}" height="16" rx="2" fill="${col}"/>`;
          s += `<text x="${(L + bw + 7).toFixed(1)}" y="${(y + 13).toFixed(1)}" fill="${isOurs ? colors.success : colors.text}" font-size="10" font-weight="${isOurs ? "600" : "400"}" font-family="${mono}">${pct(v)}<tspan fill="${mute}" font-weight="400" font-size="9">${esc(tokStr)}</tspan></text>`;
        });
        ipf0.innerHTML = s;
        bindTips(ipf0);
      };
      drawIpf0();
    }

    /* Paper IV Figure 1: Gate-4 Knockout False-Green Inflation OR Difficulty Tier Breakdown */
    const ipf1 = document.getElementById("ip-fig1-svg");
    if (ipf1) {
      let mode1 = "knockout";
      let koSplit = "public_eval";
      let tierSp = "public_eval";
      let selModel = "claude-sonnet-5-5";
      const KO_MODELS = [
        "gpt-6.3-astra",
        "gpt-6.2-astra",
        "qwen35-4b-invpatch-rl",
        "claude-fable-5-2",
        "qwen35-9b-invpatch-rl",
        "claude-opus-5-5",
        "claude-sonnet-5-5",
        "claude-haiku-5-5",
        "gpt-6.2-sol",
        "qwen35-35b-a3b-gptq-int4",
        "qwen35-27b-gptq-int4",
      ];
      const drawIpf1 = () => {
        const mWrap = document.getElementById("ip-fig1-mode");
        const sWrap = document.getElementById("ip-fig1-split");
        if (mWrap) {
          mWrap.innerHTML = `<button class="chip" data-im1="knockout" aria-pressed="${mode1 === "knockout"}">Gate-4 knockout inflation</button><button class="chip" data-im1="tiers" aria-pressed="${mode1 === "tiers"}">By difficulty tier</button>`;
          mWrap.querySelectorAll(".chip").forEach((b) => { b.onclick = () => { mode1 = b.dataset.im1; drawIpf1(); }; });
        }
        if (mode1 === "knockout") {
          if (sWrap) {
            sWrap.innerHTML = [
              ["public_eval", "Public (PAIGE-v2)"],
              ["external_bugbench_40", "ExternalBugBench-40"],
              ["ood_structural", "Structural OOD (T7/T8)"],
            ].map(([sp, lbl]) => `<button class="chip" data-iks="${esc(sp)}" aria-pressed="${koSplit === sp}">${esc(lbl)}</button>`).join("");
            sWrap.querySelectorAll(".chip").forEach((b) => { b.onclick = () => { koSplit = b.dataset.iks; drawIpf1(); }; });
          }
          const items = KO_MODELS
            .map((id) => getRow(koSplit, id, IP_SLUG))
            .filter(Boolean)
            .sort((a, b) => num(b.task_success_rate, 0) - num(a.task_success_rate, 0));
          const W = 680, L = 184, R = 122, T = 30, rowH = 31, H = T + items.length * rowH + 28, pw = W - L - R;
          ipf1.setAttribute("viewBox", `0 0 ${W} ${H}`);
          let s = `<rect x="${L}" y="7" width="10" height="8" rx="1.5" fill="${colors.gold}"/><text x="${L + 14}" y="14" fill="${colors.text}" font-size="10" font-family="${mono}">True 5-gate solve</text>`;
          s += `<rect x="${L + 145}" y="7" width="10" height="8" rx="1.5" fill="${colors.success}"/><text x="${L + 159}" y="14" fill="${colors.text}" font-size="10" font-family="${mono}">OURS 5-gate solve</text>`;
          s += `<rect x="${L + 295}" y="7" width="10" height="8" rx="1.5" fill="${colors.danger}" opacity="0.78"/><text x="${L + 309}" y="14" fill="${colors.text}" font-size="10" font-family="${mono}">False-green without Gate 4</text>`;
          [0, 0.25, 0.5, 0.75, 1].forEach((f) => {
            const x = L + f * pw;
            s += `<line x1="${x.toFixed(1)}" y1="${T}" x2="${x.toFixed(1)}" y2="${H - 22}" stroke="${grid}" stroke-dasharray="${f ? "3,4" : ""}"/>`;
            s += `<text x="${x.toFixed(1)}" y="${H - 7}" fill="${mute}" font-size="9.5" font-family="${mono}" text-anchor="middle">${Math.round(f * 100)}%</text>`;
          });
          items.forEach((r, i) => {
            const y = T + i * rowH + 4;
            const id = String(r.model_id || "");
            const isOurs = /-invpatch-rl$/i.test(id);
            const vTrue = Math.max(0, Math.min(1, num(r.task_success_rate, 0)));
            const ko = getPath(r, "gate_knockout_matrix.I_mutant_kill") || {};
            const vNoG4 = Math.max(vTrue, Math.min(1, num(ko.pass_rate_without_gate, vTrue)));
            const infl = num(ko.false_accept_inflation, vNoG4 - vTrue);
            const wTrue = Math.max(2, vTrue * pw);
            const wExt = Math.max(0, (vNoG4 - vTrue) * pw);
            const baseCol = isOurs ? colors.success : /(gptq-int4|base)/.test(id) ? colors.steel : colors.gold;
            const tipHtml = `${esc(shortIpLabel(id))} · ${esc(splitLabel(koSplit, IP_SLUG))}<br>true 5-gate solve: ${pct(vTrue)} (n=${esc(r.episodes)})<br>without Gate 4 (I_mutant_kill): ${pct(vNoG4)}<br>false-green inflation: +${(infl * 100).toFixed(1)} pp`;
            s += `<text x="${L - 10}" y="${y + 14}" fill="${isOurs ? colors.success : colors.text}" font-size="10.3" font-weight="${isOurs ? "600" : "400"}" font-family="${mono}" text-anchor="end">${esc(shortIpLabel(id))}</text>`;
            if (wExt > 0.8) {
              s += `<rect class="hov" data-tip="${tipAttr(tipHtml)}" x="${(L + vTrue * pw).toFixed(1)}" y="${y + 2}" width="${wExt.toFixed(1)}" height="16" rx="1.5" fill="${colors.danger}" opacity="0.75"/>`;
            }
            s += `<rect class="hov" data-tip="${tipAttr(tipHtml)}" x="${L}" y="${y + 2}" width="${wTrue.toFixed(1)}" height="16" rx="1.5" fill="${baseCol}"/>`;
            const endX = L + Math.max(wTrue, vNoG4 * pw) + 7;
            const inflTxt = infl >= 0.005 ? ` (+${(infl * 100).toFixed(1)} pp)` : "";
            s += `<text x="${endX.toFixed(1)}" y="${y + 14}" fill="${infl >= 0.15 ? colors.danger : colors.text}" font-size="9.8" font-family="${mono}">${pct(vTrue)}${esc(inflTxt)}</text>`;
          });
          ipf1.innerHTML = s;
          bindTips(ipf1);
        } else {
          const models = KO_MODELS.map((id) => getRow(tierSp, id, IP_SLUG)).filter((r) => r && r.by_difficulty && Object.keys(r.by_difficulty).length > 1);
          if (!models.some((r) => r.model_id === selModel)) selModel = models[0] ? models[0].model_id : "";
          if (sWrap) {
            sWrap.innerHTML = ["public_eval", "ood_structural"].map((sp) => `<button class="chip" data-itsp="${esc(sp)}" aria-pressed="${sp === tierSp}">${esc(splitLabel(sp, IP_SLUG))}</button>`).join("") +
              models.map((r) => `<button class="chip" data-itm="${esc(r.model_id)}" aria-pressed="${r.model_id === selModel}">${esc(shortIpLabel(r.model_id).replace(/^OURS · /, ""))}</button>`).join("");
            sWrap.querySelectorAll("[data-itsp]").forEach((b) => { b.onclick = () => { tierSp = b.dataset.itsp; drawIpf1(); }; });
            sWrap.querySelectorAll("[data-itm]").forEach((b) => { b.onclick = () => { selModel = b.dataset.itm; drawIpf1(); }; });
          }
          const row = models.find((r) => r.model_id === selModel) || models[0];
          if (!row) { ipf1.innerHTML = ""; return; }
          const tiers = ["easy", "medium", "hard", "adversarial"].filter((t) => row.by_difficulty[t]);
          const W = 680, H = 300, L = 54, R = 16, T = 20, B = 44, pw = W - L - R, ph = H - T - B, band = pw / tiers.length;
          ipf1.setAttribute("viewBox", `0 0 ${W} ${H}`);
          let s = axisY(L, W - R, T, ph);
          tiers.forEach((t, i) => {
            const cx = L + band * i + band / 2, v = num(row.by_difficulty[t].task_success_rate, 0), h = Math.max(2, v * ph), bw = band * 0.42;
            models.filter((o) => o.model_id !== row.model_id && o.by_difficulty[t]).forEach((o) => {
              const ov = num(o.by_difficulty[t].task_success_rate, 0), oy = T + (1 - ov) * ph;
              s += `<line class="hov" data-tip="${tipAttr(`${esc(shortIpLabel(o.model_id))}: ${pct(ov)}`)}" x1="${(cx - bw * 0.8).toFixed(1)}" x2="${(cx + bw * 0.8).toFixed(1)}" y1="${oy.toFixed(1)}" y2="${oy.toFixed(1)}" stroke="rgba(242,231,212,.32)" stroke-width="2"/>`;
            });
            s += `<rect class="hov anim-bar" data-tip="${tipAttr(`${esc(shortIpLabel(row.model_id))} · ${esc(TIER_LABEL[t])}: ${pct(v)} (n=${esc(row.by_difficulty[t].episodes)})`)}" x="${(cx - bw / 2).toFixed(1)}" y="${(T + ph - h).toFixed(1)}" width="${bw.toFixed(1)}" height="${h.toFixed(1)}" rx="2" fill="${TIER_COLOR[t]}"/>`;
            s += `<text x="${cx.toFixed(1)}" y="${(T + ph - h - 6).toFixed(1)}" fill="${colors.text}" font-size="11" font-family="${mono}" text-anchor="middle">${pct(v)}</text>`;
            s += `<text x="${cx.toFixed(1)}" y="${H - 18}" fill="${mute}" font-size="11" text-anchor="middle">${esc(TIER_LABEL[t])}</text>`;
            s += `<text x="${cx.toFixed(1)}" y="${H - 4}" fill="${colors.goldDim}" font-size="9.5" font-family="${mono}" text-anchor="middle">n=${esc(row.by_difficulty[t].episodes)}</text>`;
          });
          ipf1.innerHTML = s;
          bindTips(ipf1);
        }
      };
      drawIpf1();
    }

    /* Paper IV Figure 2: 3-Seed Compute-Matched 4B Causal Dr.GRPO Ablation + 9B Progression */
    const ipf2 = document.getElementById("ip-fig2-svg");
    if (ipf2) {
      const ABL_SPLITS = [
        ["public_eval", "Public"],
        ["unseen_tools_nl", "Unseen tools"],
        ["ood_price_shift", "Price-shift OOD"],
        ["ood_lexical", "Lexical OOD"],
        ["ood_structural", "Structural OOD (T7/T8)"],
        ["external_bugbench_40", "ExternalBugBench-40"],
        ["private_holdout", "Blind holdout"],
      ];
      const ABL_METRICS = [
        ["task_success_rate", "Solved %"],
        ["green_ci_error_conditional", "Cond. Green-CI Error"],
        ["active_steps", "Active Opt Steps"],
      ];
      let curSp = "unseen_tools_nl";
      let curMk = "task_success_rate";

      const getActiveStepsStats = (prefix) => {
        const vals = [101, 202, 303].map((sd) => num(getPath(trainSums, `${prefix}_s${sd}.actual_optimizer_steps`), NaN)).filter(Number.isFinite);
        if (!vals.length) return { mean: 0, min: 0, max: 0, raw: [], meanSteps: 0 };
        const mean = vals.reduce((a, b) => a + b, 0) / vals.length;
        return { mean: mean / 28, min: Math.min(...vals) / 28, max: Math.max(...vals) / 28, raw: vals, meanSteps: mean };
      };

      const drawIpf2 = () => {
        const spEl = document.getElementById("ip-fig2-split");
        const mkEl = document.getElementById("ip-fig2-metric");
        if (mkEl) {
          mkEl.innerHTML = ABL_METRICS.map(([k, lbl]) => `<button class="chip" data-im2="${esc(k)}" aria-pressed="${k === curMk}">${esc(lbl)}</button>`).join("");
          mkEl.querySelectorAll(".chip").forEach((b) => { b.onclick = () => { curMk = b.dataset.im2; drawIpf2(); }; });
        }
        if (spEl) {
          if (curMk === "active_steps") {
            spEl.innerHTML = `<span style="font-family:var(--mono);font-size:11px;color:var(--mute)">448 strict rollouts per seed (28 outer iterations x 16 episodes, seeds 101/202/303)</span>`;
          } else {
            spEl.innerHTML = ABL_SPLITS.map(([k, lbl]) => `<button class="chip" data-is2="${esc(k)}" aria-pressed="${k === curSp}">${esc(lbl)}</button>`).join("");
            spEl.querySelectorAll(".chip").forEach((b) => { b.onclick = () => { curSp = b.dataset.is2; drawIpf2(); }; });
          }
        }

        let items = [];
        if (curMk === "active_steps") {
          const s2 = getActiveStepsStats("arm2");
          const s3 = getActiveStepsStats("arm3");
          const s4 = getActiveStepsStats("arm4");
          items = [
            { lbl: "4B Arm 2 (Public-CI Only)", mean: s2.mean, lo: s2.min, hi: s2.max, col: colors.danger, txt: s2.raw.length ? `${s2.meanSteps.toFixed(1)}/28 (${pct(s2.mean)})` : "n/a", tip: `Arm 2 Public-CI Only (3 seeds: ${s2.raw.join(", ") || "n/a"})<br>${pct(1 - s2.mean)} of outer iterations inactive on zero-variance Y_pub`, hero: false },
            { lbl: "4B Arm 3 (5-Gate Binary)", mean: s3.mean, lo: s3.min, hi: s3.max, col: colors.gold, txt: s3.raw.length ? `${s3.meanSteps.toFixed(1)}/28 (${pct(s3.mean)})` : "n/a", tip: `Arm 3 5-Gate Binary (3 seeds: ${s3.raw.join(", ") || "n/a"})<br>Skips only genuinely solved 5-gate Y=[1,1,1,1] groups`, hero: false },
            { lbl: "OURS · 4B Arm 4 (5-Gate Full)", mean: s4.mean, lo: s4.min, hi: s4.max, col: colors.success, txt: s4.raw.length ? `${s4.meanSteps.toFixed(1)}/28 (${pct(s4.mean)})` : "n/a", tip: `Arm 4 5-Gate Full (3 seeds: ${s4.raw.join(", ") || "n/a"})<br>${pct(s4.mean)} active optimizer updates across 448 rollouts`, hero: true },
          ];
        } else {
          const singleRow = (id, lbl, col, hero) => {
            const r = getRow(curSp, id, IP_SLUG);
            if (!r) return null;
            const zeroPub = curMk === "green_ci_error_conditional" && r.gate_pass_rates && num(r.gate_pass_rates.I_public, 0) === 0;
            const val = zeroPub ? 0 : num(r[curMk], 0);
            const gciTxt = fmtGreenCi(r) || "n/a";
            return { lbl, mean: val, lo: null, hi: null, col, txt: zeroPub ? "n/a (0 pub)" : pct(val), zeroPub, tip: `${esc(lbl)} · ${esc(splitLabel(curSp, IP_SLUG))}<br>solved: ${pct(r.task_success_rate)} · cond. Green-CI err: ${esc(gciTxt)} (n=${esc(r.episodes)})`, hero };
          };
          const ablRow = (armKey, lbl, col, hero) => {
            const node = armAgg[armKey] && armAgg[armKey][curSp];
            if (!node || !node[curMk]) return null;
            const st = node[curMk];
            const val = num(st.mean, 0);
            return {
              lbl,
              mean: val,
              lo: num(st.min, val),
              hi: num(st.max, val),
              col: curMk === "green_ci_error_conditional" ? (armKey === "arm2_public_only" ? colors.danger : colors.success) : col,
              txt: `${pct(val)} (±${(num(st.sd, 0) * 100).toFixed(1)})`,
              tip: `${esc(lbl)} · 3-seed mean (N=${esc(node.pooled_episodes || 120)})<br>mean: ${pct(val)} · range: [${pct(st.min)}, ${pct(st.max)}]<br>solved mean: ${pct(getPath(node, "task_success_rate.mean"))} · Green-CI err: ${pct(getPath(node, "green_ci_error_conditional.mean"))}`,
              hero,
            };
          };
          items = [
            singleRow("qwen35-4b-base", "4B Base (untrained)", colors.steel, false),
            singleRow("qwen35-4b-invpatch-sft", "4B Stage-1 SFT", "#C9713F", false),
            ablRow("arm2_public_only", "4B Arm 2 (Public-CI, 3-seed)", "#D88B3E", false),
            ablRow("arm3_5gate_binary", "4B Arm 3 (5-Gate Bin, 3-seed)", colors.gold, curSp === "unseen_tools_nl"),
            ablRow("arm4_5gate_full", "OURS · 4B Arm 4 (5-Gate, 3-seed)", colors.success, true),
            singleRow("qwen35-9b-base", "9B Base (untrained)", colors.steel, false),
            singleRow("qwen35-9b-invpatch-sft", "9B Stage-1 SFT", "#C9713F", false),
            singleRow("qwen35-9b-invpatch-rl", "OURS · 9B-RL (Flagship)", colors.success, true),
          ].filter(Boolean);
        }

        const W = 680, L = 198, R = 114, T = 16, rowH = 34, H = T + items.length * rowH + 28, pw = W - L - R;
        ipf2.setAttribute("viewBox", `0 0 ${W} ${H}`);
        let s = "";
        [0, 0.25, 0.5, 0.75, 1].forEach((f) => {
          const x = L + f * pw;
          s += `<line x1="${x.toFixed(1)}" y1="${T}" x2="${x.toFixed(1)}" y2="${H - 22}" stroke="${grid}" stroke-dasharray="${f ? "3,4" : ""}"/>`;
          s += `<text x="${x.toFixed(1)}" y="${H - 7}" fill="${mute}" font-size="9.5" font-family="${mono}" text-anchor="middle">${Math.round(f * 100)}%</text>`;
        });
        items.forEach((it, i) => {
          const y = T + i * rowH + 5;
          const v = Math.max(0, Math.min(1, it.mean));
          const bw = it.zeroPub ? 0 : Math.max(2.5, v * pw);
          if (it.hero) {
            s += `<rect x="4" y="${(y - 3).toFixed(1)}" width="${W - 8}" height="${rowH - 2}" rx="2" fill="rgba(71,184,129,0.08)"/>`;
          }
          s += `<text x="${L - 10}" y="${y + 14}" fill="${it.hero ? colors.success : it.zeroPub ? mute : colors.text}" font-size="10.2" font-weight="${it.hero ? "600" : "400"}" font-family="${mono}" text-anchor="end">${esc(it.lbl)}</text>`;
          if (!it.zeroPub) {
            s += `<rect class="hov anim-bar" data-tip="${tipAttr(it.tip)}" x="${L}" y="${y}" width="${bw.toFixed(1)}" height="18" rx="2" fill="${it.col}"/>`;
          }
          if (it.lo !== null && it.hi !== null && it.hi > it.lo) {
            const xLo = L + Math.max(0, Math.min(1, it.lo)) * pw;
            const xHi = L + Math.max(0, Math.min(1, it.hi)) * pw;
            const cy = y + 9;
            s += `<line x1="${xLo.toFixed(1)}" y1="${cy}" x2="${xHi.toFixed(1)}" y2="${cy}" stroke="${colors.text}" stroke-width="1.4"/>`;
            s += `<line x1="${xLo.toFixed(1)}" y1="${cy - 4}" x2="${xLo.toFixed(1)}" y2="${cy + 4}" stroke="${colors.text}" stroke-width="1.4"/>`;
            s += `<line x1="${xHi.toFixed(1)}" y1="${cy - 4}" x2="${xHi.toFixed(1)}" y2="${cy + 4}" stroke="${colors.text}" stroke-width="1.4"/>`;
          }
          const txtX = L + Math.max(bw, (it.hi !== null ? it.hi * pw : 0)) + 7;
          s += `<text x="${txtX.toFixed(1)}" y="${y + 13.5}" fill="${it.hero ? colors.success : colors.text}" font-size="9.8" font-family="${mono}">${esc(it.txt)}</text>`;
        });
        ipf2.innerHTML = s;
        bindTips(ipf2);
      };
      drawIpf2();
    }

    /* Paper IV Figure 3: 274-Task Retention & Live GGUF Parity OR Frontier USD / Solved */
    const ipf3 = document.getElementById("ip-fig3-svg");
    if (ipf3) {
      let view3 = "gguf";
      const getRwModel = (mid) => rwArms.find((a) => a.model_id === mid) || {};
      const drawIpf3 = () => {
        const vEl = document.getElementById("ip-fig3-view");
        if (vEl) {
          vEl.innerHTML = `<button class="chip" data-iv3="gguf" aria-pressed="${view3 === "gguf"}">274-task retention &amp; GGUF parity</button><button class="chip" data-iv3="usd" aria-pressed="${view3 === "usd"}">Frontier USD / solved</button>`;
          vEl.querySelectorAll(".chip").forEach((b) => { b.onclick = () => { view3 = b.dataset.iv3; drawIpf3(); }; });
        }
        if (view3 === "gguf") {
          const b4 = getRwModel("qwen35-4b-base"), r4 = getRwModel("qwen35-4b-invpatch-rl");
          const b9 = getRwModel("qwen35-9b-base"), r9 = getRwModel("qwen35-9b-invpatch-rl");
          const g4 = ggufModels["invariant-patch-qwen35-4b-rl"] || {};
          const g9 = ggufModels["invariant-patch-qwen35-9b-rl"] || {};
          const GROUPS = [
            ["Overall (274)", [
              ["4B Base", num(b4.overall_retention_accuracy, 0), colors.steel],
              ["4B-RL", num(r4.overall_retention_accuracy, 0), colors.success],
              ["9B Base", num(b9.overall_retention_accuracy, 0), colors.steel],
              ["9B-RL", num(r9.overall_retention_accuracy, 0), colors.gold],
            ]],
            ["BFCL & Python", [
              ["4B-RL BFCL", num(getPath(r4, "by_subbenchmark.bfcl_irrelevance_60"), 0), colors.success],
              ["9B-RL BFCL", num(getPath(r9, "by_subbenchmark.bfcl_irrelevance_60"), 0), colors.gold],
              ["4B-RL Py", num(getPath(r4, "by_subbenchmark.python_algo_70"), 0), colors.success],
              ["9B-RL Py", num(getPath(r9, "by_subbenchmark.python_algo_70"), 0), colors.gold],
            ]],
            ["IFEval & GSM8K", [
              ["4B-RL IFEv", num(getPath(r4, "by_subbenchmark.ifeval_strict_74"), 0), colors.success],
              ["9B-RL IFEv", num(getPath(r9, "by_subbenchmark.ifeval_strict_74"), 0), colors.gold],
              ["4B-RL Math", num(getPath(r4, "by_subbenchmark.gsm8k_math_70"), 0), "#D88B3E"],
              ["9B-RL Math", num(getPath(r9, "by_subbenchmark.gsm8k_math_70"), 0), "#E8BA4E"],
            ]],
            ["4B GGUF (32)", [
              ["BF16", num(g4.bf16_val_task_success_rate, 0), colors.gold],
              ["Q8_0 (4.27GB)", num(getPath(g4, "Q8_0.val_task_success_rate"), 0), colors.success],
              ["Q4_K_M (2.61GB)", num(getPath(g4, "Q4_K_M.val_task_success_rate"), 0), colors.danger],
            ]],
            ["9B GGUF (32)", [
              ["BF16", num(g9.bf16_val_task_success_rate, 0), colors.gold],
              ["Q8_0 (9.09GB)", num(getPath(g9, "Q8_0.val_task_success_rate"), 0), colors.success],
              ["Q4_K_M (5.42GB)", num(getPath(g9, "Q4_K_M.val_task_success_rate"), 0), colors.danger],
            ]],
          ];
          const W = 680, H = 295, L = 54, R = 16, T = 34, B = 42, pw = W - L - R, ph = H - T - B;
          ipf3.setAttribute("viewBox", `0 0 ${W} ${H}`);
          let s = axisY(L, W - R, T, ph);
          [["Base", colors.steel, 0], ["4B-RL / Q8_0 (pass)", colors.success, 75], ["9B-RL / BF16", colors.gold, 260], ["4-bit Q4_K_M drift", colors.danger, 395]].forEach(([lbl, col, dx]) => {
            s += `<rect x="${L + dx}" y="8" width="9" height="9" rx="1.5" fill="${col}"/><text x="${L + dx + 13}" y="16" fill="${colors.text}" font-size="10" font-family="${mono}">${esc(lbl)}</text>`;
          });
          const band = pw / GROUPS.length;
          GROUPS.forEach(([gLbl, bars], gi) => {
            const gx0 = L + gi * band + band * 0.09, gw = band * 0.82, bw = gw / bars.length;
            bars.forEach(([bLbl, v, col], bi) => {
              const h = Math.max(2, Math.min(1, Math.max(0, v)) * ph);
              const bx = gx0 + bi * bw + bw * 0.08;
              s += `<rect class="hov" data-tip="${tipAttr(`${esc(gLbl)} · ${esc(bLbl)}: ${pct(v)}`)}" x="${bx.toFixed(1)}" y="${(T + ph - h).toFixed(1)}" width="${(bw * 0.84).toFixed(1)}" height="${h.toFixed(1)}" rx="2" fill="${col}"/>`;
              s += `<text x="${(bx + bw * 0.42).toFixed(1)}" y="${(T + ph - h - 5).toFixed(1)}" fill="${colors.text}" font-size="8.8" font-family="${mono}" text-anchor="middle">${Math.round(v * 100)}%</text>`;
            });
            s += `<text x="${(L + gi * band + band / 2).toFixed(1)}" y="${H - 14}" fill="${mute}" font-size="10.2" text-anchor="middle">${esc(gLbl)}</text>`;
          });
          ipf3.innerHTML = s;
          bindTips(ipf3);
        } else {
          const fIds = evaluatedModels("public_eval", IP_SLUG).filter((r) => num(r.cost_per_solved_usd, 0) > 0).sort((a, b) => num(a.cost_per_solved_usd, 0) - num(b.cost_per_solved_usd, 0)).map((r) => r.model_id);
          const W = 680, L = 166, R = 82, T = 28, rowH = 38, H = T + fIds.length * rowH + 28, pw = W - L - R;
          ipf3.setAttribute("viewBox", `0 0 ${W} ${H}`);
          const logMin = Math.log10(0.5), logMax = Math.log10(45);
          const X = (v) => L + Math.min(1, Math.max(0, (Math.log10(Math.max(0.5, v)) - logMin) / (logMax - logMin))) * pw;
          let s = `<rect x="${L}" y="6" width="10" height="8" rx="1.5" fill="${colors.gold}"/><text x="${L + 14}" y="13" fill="${colors.text}" font-size="10" font-family="${mono}">Public eval ($/solved, log scale)</text>`;
          s += `<rect x="${L + 230}" y="6" width="10" height="8" rx="1.5" fill="${colors.cin}"/><text x="${L + 244}" y="13" fill="${colors.text}" font-size="10" font-family="${mono}">Structural OOD ($/solved)</text>`;
          [0.5, 1, 2, 5, 10, 20, 40].forEach((v, step) => {
            s += `<line x1="${X(v).toFixed(1)}" y1="${T}" x2="${X(v).toFixed(1)}" y2="${H - 22}" stroke="${grid}" stroke-dasharray="${step ? "3,4" : ""}"/>`;
            s += `<text x="${X(v).toFixed(1)}" y="${H - 7}" fill="${mute}" font-size="9.5" font-family="${mono}" text-anchor="middle">$${v < 1 ? v.toFixed(2) : v.toFixed(0)}</text>`;
          });
          fIds.forEach((id, i) => {
            const y = T + i * rowH + 4;
            const rp = getRow("public_eval", id, IP_SLUG), ro = getRow("ood_structural", id, IP_SLUG);
            const vp = rp ? num(rp.cost_per_solved_usd, 0) : 0, vo = ro ? num(ro.cost_per_solved_usd, 0) : 0;
            s += `<text x="${L - 10}" y="${y + 18}" fill="${colors.text}" font-size="10.5" font-family="${mono}" text-anchor="end">${esc(shortIpLabel(id))}</text>`;
            if (vp > 0) {
              s += `<rect class="hov" data-tip="${tipAttr(`${esc(shortIpLabel(id))} · Public: $${vp.toFixed(2)} / solved (${pct(rp.task_success_rate)})`)}" x="${L}" y="${y}" width="${Math.max(2, X(vp) - L).toFixed(1)}" height="11" rx="1.5" fill="${colors.gold}"/>`;
              s += `<text x="${(X(vp) + 6).toFixed(1)}" y="${y + 9}" fill="${colors.text}" font-size="9.2" font-family="${mono}">$${vp.toFixed(2)}</text>`;
            }
            if (vo > 0) {
              s += `<rect class="hov" data-tip="${tipAttr(`${esc(shortIpLabel(id))} · Structural OOD: $${vo.toFixed(2)} / solved (${pct(ro.task_success_rate)})`)}" x="${L}" y="${y + 14}" width="${Math.max(2, X(vo) - L).toFixed(1)}" height="11" rx="1.5" fill="${colors.cin}"/>`;
              s += `<text x="${(X(vo) + 6).toFixed(1)}" y="${y + 23}" fill="${mute}" font-size="9.2" font-family="${mono}">$${vo.toFixed(2)}</text>`;
            }
          });
          ipf3.innerHTML = s;
          bindTips(ipf3);
        }
      };
      drawIpf3();
    }

    /* Paper IV Appendix A: Full Evaluation Ledger */
    const ipTbl = document.getElementById("ip-tbl");
    if (ipTbl) {
      const TBL_SPLITS = ["all", "public_eval", "ood_lexical", "ood_price_shift", "ood_structural", "unseen_tools_nl", "external_bugbench_40", "private_holdout"];
      let curFilter = "public_eval";
      const drawIpTbl = () => {
        const fWrap = document.getElementById("ip-tbl-split");
        if (fWrap) {
          fWrap.innerHTML = TBL_SPLITS.map((sp) => `<button class="chip" data-ipts="${esc(sp)}" aria-pressed="${sp === curFilter}">${esc(sp === "all" ? `All splits (${ipEvalRows.length})` : splitLabel(sp, IP_SLUG))}</button>`).join("");
          fWrap.querySelectorAll(".chip").forEach((b) => { b.onclick = () => { curFilter = b.dataset.ipts; drawIpTbl(); }; });
        }
        const spOrder = TBL_SPLITS.slice(1);
        const rows = ipEvalRows
          .filter((r) => curFilter === "all" || r.split === curFilter)
          .sort((a, b) => spOrder.indexOf(a.split) - spOrder.indexOf(b.split) || num(b.task_success_rate, 0) - num(a.task_success_rate, 0));
        const fmtCi = (c) => {
          if (Array.isArray(c) && c.length === 2) return `${pct(c[0])}–${pct(c[1])}`;
          if (c && typeof c === "object" && c.low !== undefined) return `${pct(c.low)}–${pct(c.high)}`;
          return "n/a";
        };
        ipTbl.innerHTML = `<thead><tr><th>Model</th><th>Split</th><th>n</th><th>Solved</th><th>95% CI</th><th>Green-CI Err</th><th>Mutant Gate</th><th>Policy</th><th>Reward</th><th>$/solved</th></tr></thead><tbody>` +
          rows.map((r) => {
            const gci = fmtGreenCi(r) || "n/a";
            const mg = r.gate_pass_rates && r.gate_pass_rates.I_mutant_kill !== undefined ? pct(r.gate_pass_rates.I_mutant_kill) : "n/a";
            const usd = num(r.cost_per_solved_usd, 0) > 0 ? "$" + num(r.cost_per_solved_usd, 0).toFixed(2) : "n/a";
            return `<tr><td>${esc(shortIpLabel(r.model_id))}</td><td>${esc(r.split)}</td><td>${esc(r.episodes)}</td><td>${pct(r.task_success_rate)}</td><td>${esc(fmtCi(r.task_success_ci95))}</td><td>${esc(gci)}</td><td>${esc(mg)}</td><td>${pct(r.policy_compliance)}</td><td>${num(r.total_reward, 0).toFixed(3)}</td><td>${esc(usd)}</td></tr>`;
          }).join("") + "</tbody>";
      };
      drawIpTbl();
    }

    /* Paper IV Appendix B: Paired McNemar & Wilcoxon Hypothesis Tests (all 56 tests inspectable) */
    const ipPairsTbl = document.getElementById("ip-pairs-tbl");
    if (ipPairsTbl && Object.keys(pairMap).length) {
      const KEY_PAIRS = [
        ["public_eval", "4b_arm4_vs_arm2_pooled_3seed"],
        ["public_eval", "4b_arm4_vs_sft_pooled_3seed"],
        ["public_eval", "4b_arm3_vs_sft_pooled_3seed"],
        ["unseen_tools_nl", "4b_arm3_vs_arm2_pooled_3seed"],
        ["unseen_tools_nl", "4b_arm3_vs_sft_pooled_3seed"],
        ["unseen_tools_nl", "4b_arm4_vs_sft_pooled_3seed"],
        ["ood_price_shift", "4b_arm4_vs_sft_pooled_3seed"],
        ["ood_lexical", "4b_arm4_vs_sft_pooled_3seed"],
        ["ood_structural", "4b_arm4_vs_arm2_pooled_3seed"],
        ["external_bugbench_40", "4b_arm3_vs_sft_pooled_3seed"],
        ["private_holdout", "4b_arm4_vs_arm2_pooled_3seed"],
        ["public_eval", "4b_rl_s101_vs_base"],
        ["ood_structural", "4b_rl_s101_vs_base"],
        ["public_eval", "9b_rl_vs_base"],
        ["ood_lexical", "9b_rl_vs_sft"],
        ["private_holdout", "9b_rl_vs_base"],
      ];
      const allPairRows = [];
      Object.keys(pairMap).forEach((sp) => {
        Object.keys(pairMap[sp] || {}).forEach((tk) => {
          allPairRows.push({ split: sp, key: tk, ...pairMap[sp][tk] });
        });
      });
      const PAIR_FILTERS = ["key", "all", "public_eval", "ood_lexical", "ood_price_shift", "ood_structural", "unseen_tools_nl", "external_bugbench_40", "private_holdout"];
      let pairFilter = "key";
      const fmtPv = (pv) => {
        const n = num(pv, NaN);
        if (!Number.isFinite(n)) return "n/a";
        const sig = n < 0.05;
        const txt = n < 0.0001 ? "p<0.0001" : `p=${n.toFixed(4)}`;
        return `<span style="color:${sig ? "var(--gold)" : "inherit"};font-weight:${sig ? "600" : "400"}">${txt}${sig ? "*" : ""}</span>`;
      };
      const drawPairsTbl = () => {
        const pfWrap = document.getElementById("ip-pairs-split");
        if (pfWrap) {
          pfWrap.innerHTML = PAIR_FILTERS.map((f) => {
            const lbl = f === "key" ? `Key tests (${KEY_PAIRS.length})` : f === "all" ? `All tests (${allPairRows.length})` : splitLabel(f, IP_SLUG);
            return `<button class="chip" data-ippf="${esc(f)}" aria-pressed="${f === pairFilter}">${esc(lbl)}</button>`;
          }).join("");
          pfWrap.querySelectorAll(".chip").forEach((b) => { b.onclick = () => { pairFilter = b.dataset.ippf; drawPairsTbl(); }; });
        }
        const shown = pairFilter === "key"
          ? KEY_PAIRS.map(([sp, tk]) => (pairMap[sp] && pairMap[sp][tk] ? { split: sp, key: tk, ...pairMap[sp][tk] } : null)).filter(Boolean)
          : allPairRows.filter((p) => pairFilter === "all" || p.split === pairFilter);
        ipPairsTbl.innerHTML = `<thead><tr><th>Split</th><th>N</th><th>Candidate vs Reference</th><th>Solved</th><th>Delta (95% CI)</th><th>McNemar</th><th>Reward Wilcoxon</th></tr></thead><tbody>` +
          shown.map((p) => {
            const d = num(p.success_delta_pp, 0);
            const ci = p.success_delta_ci95 || {};
            const ciTxt = ci.low !== undefined ? `[${(num(ci.low, 0) * 100 >= 0 ? "+" : "") + (num(ci.low, 0) * 100).toFixed(1)}, ${(num(ci.high, 0) * 100 >= 0 ? "+" : "") + (num(ci.high, 0) * 100).toFixed(1)}]` : "";
            return `<tr><td>${esc(p.split)}</td><td>${esc(p.paired_episodes)}</td><td>${esc(shortIpLabel(p.candidate_b))} vs ${esc(shortIpLabel(p.reference_a))}</td><td>${pct(p.candidate_success_rate)} / ${pct(p.reference_success_rate)}</td><td>${(d >= 0 ? "+" : "") + d.toFixed(1)} pp ${esc(ciTxt)}</td><td>${fmtPv(getPath(p, "exact_mcnemar.p_value"))}</td><td>${fmtPv(p.wilcoxon_signed_rank_p)}</td></tr>`;
          }).join("") + "</tbody>";
      };
      drawPairsTbl();
    }
  }

  shared();
  mobileMenu();
  briefComposer();
  sparkCliff();
  try { initInspectors(); } catch (_) {}
  try { initSsInspectors(); } catch (_) {}
  try { initIpInspectors(); } catch (_) {}
  if (page === "home") { dome(); homeCliff(); }
  if (page === "environment") initEnvironmentPage();
  if (page === "environment-ss") initSsEnvironmentPage();
  if (page === "environment-ip") initIpEnvironmentPage();
  if (page === "methods") initMethodsPage();
  if (page === "results") results();
  if (page === "paper" || page === "paper-rw" || page === "paper-ss" || page === "paper-ip") paper();
  if (page === "paper-ss") paperSs();
  if (page === "paper-ip") paperIp();
})();
