// FRC Figure Check — content script.
// Marks US official amounts (401(k), standard deduction, Social Security, FHA and conforming limits, state minimum wages ...) in the text of
// AI assistant pages, by the date they are in force. The table (table.js) ships inside the extension: nothing is sent
// anywhere, nothing is stored, no network request is made.
//
// The page itself is never changed: amounts are underlined with the CSS Custom Highlight API, and the note appears in a
// small box added at the end of the document only while the pointer is over an amount. The assistant's own page code
// therefore never sees a node it did not create.
(() => {
  "use strict";
  const T = self.FRC_TABLE;
  if (!T || !Array.isArray(T.entries) || !(window.CSS && CSS.highlights && window.Highlight)) return;
  const DAY = 864e5;
  const today = new Date(new Date().toISOString().slice(0, 10) + "T00:00:00Z");
  const SKIP = new Set(["SCRIPT", "STYLE", "NOSCRIPT", "TEXTAREA", "INPUT", "SELECT", "CODE", "PRE", "SVG"]);
  const BLOCK = /^(P|LI|TD|TH|DIV|SECTION|ARTICLE|BLOCKQUOTE|H[1-6]|DD|DT)$/;
  const CURRENT_WORD = /\b(current|currently|today|now|this year)\b/i;
  const CLASSES = ["stale", "soon", "ok", "dated", "future"];

  // one pattern per amount: 24500, 24,500 and 24_500, with or without $; not part of a longer number
  const ents = T.entries.map((e) => {
    // an hourly rate with cents (state minimum wages): 13.73 or $13.73, not part of a longer number
    if (e.cents) return { ...e, rx: new RegExp("(?<![\\d.,_])\\$?\\s?" + Number(e.value).toFixed(2).replace(".", "\\.") + "(?!\\d)", "g") };
    const s = Number(e.value).toLocaleString("en-US");
    return { ...e, rx: new RegExp("(?<![\\d.,_])\\$?\\s?" + s.replace(/,/g, "[,_]?") + "(?![\\d_]|\\.\\d)", "g") };
  });

  // What the amount is on the reader's own date. Returns null when the text around it is about something else.
  function judge(e, ctx) {
    const low = ctx.toLowerCase();
    if (!e.keywords.some((k) => low.includes(k))) return null;
    // a state rate is marked only where its state is named in the same block (or table row)
    if (e.require && !e.require.every((alts) => alts.some((a) => low.includes(a)))) return null;
    const from = e.valid_from ? new Date(e.valid_from + "T00:00:00Z") : null;
    const to = new Date(e.valid_to + "T00:00:00Z");
    const years = (ctx.match(/(?<!\d)(20\d{2})(?!\d)/g) || []).map(Number);
    const own = to.getUTCFullYear();
    if (from && today < from) return { cls: "future", head: "Not yet in force", text: `${e.meaning}, in force from ${e.valid_from}.` };
    if (today <= to) {
      const days = Math.round((to - today) / DAY);
      const next = e.next ? ` From ${e.next_from}: ${e.next}.` : "";
      return { cls: days <= 45 && e.next ? "soon" : "ok", head: days <= 45 && e.next ? `Changes in ${days} days` : "In force",
               text: `${e.meaning}, in force until ${e.valid_to}.${next}` };
    }
    // A tax-year amount (standard deduction, foreign earned income exclusion) still applies to that year's return, which is
    // filed in the following year: until 15 April it is shown as last year's amount, not as out of date.
    if (e.tax_year && today < new Date(Date.UTC(own + 1, 3, 16)) && !years.some((y) => y > own))
      return { cls: "dated", head: `Tax year ${own} amount`, text: `${e.meaning}: the amount for tax year ${own} returns, filed in ${own + 1}. For tax year ${own + 1}: ${e.now}.` };
    // past its date: an old amount, unless the text says which year it belongs to and does not call it current
    if (years.includes(own) && !years.some((y) => y > own) && !CURRENT_WORD.test(ctx))
      return { cls: "dated", head: `A ${own} amount`, text: `${e.meaning}. Correct for ${own}; no longer in force.` };
    // the table's newest known amount may itself be past its year by the time the reader looks: say so instead of calling it current
    const now = today.getUTCFullYear() > e.now_year ? `the amount for ${today.getUTCFullYear()} (newest in this table: ${e.now}); see the agency source` : e.now;
    return { cls: "stale", head: "Out of date", text: `${e.meaning}, in force until ${e.valid_to}. Now: ${now}.` };
  }

  function blockText(node) {
    // in a table, the subject is in the row's first cell or in the heading above the table, and the year is in this
    // cell's column header: read those, and not the other columns' headers
    const cell = node.parentElement && node.parentElement.closest("td,th");
    if (cell) {
      const tr = cell.closest("tr"), table = cell.closest("table");
      const head = table && (table.querySelector("thead tr") || table.querySelector("tr"));
      const col = head && head !== tr ? head.children[[...tr.children].indexOf(cell)] : null;
      let above = "", n = table, k = 0;
      while (n && k < 3 && !above) { n = n.previousElementSibling || (n.parentElement && n.parentElement.previousElementSibling); k++; if (n && /^(H[1-6]|P|CAPTION)$/.test(n.tagName)) above = n.textContent || ""; }
      const cap = (table && table.querySelector("caption") && table.querySelector("caption").textContent) || "";
      const first = tr && tr.children[0] && tr.children[0] !== cell ? tr.children[0].textContent : "";
      return [first, cell.textContent, col ? col.textContent : "", cap, above].join(" | ");
    }
    let n = node.parentElement;
    while (n && !BLOCK.test(n.tagName)) n = n.parentElement;
    return ((n || node.parentElement).textContent || "");
  }

  function skip(el) {
    for (let n = el; n; n = n.parentElement) if (SKIP.has(n.tagName) || n.isContentEditable || n.id === "frc-fc-tip" || n.id === "frc-fc-badge") return true;
    return false;
  }

  let found = []; // {range, j, src}

  function scan() {
    const sets = Object.fromEntries(CLASSES.map((c) => [c, new Highlight()]));
    const out = [];
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let tn;
    while ((tn = w.nextNode())) {
      const text = tn.nodeValue;
      if (!text || text.length < 4 || !/\d{4}/.test(text.replace(/[,_]/g, ""))) continue;
      if (!tn.parentElement || skip(tn.parentElement)) continue;
      const bt = blockText(tn);
      for (const e of ents) {
        e.rx.lastIndex = 0; let m;
        while ((m = e.rx.exec(text))) {
          const at = bt.indexOf(m[0]);
          const ctx = at >= 0 ? bt.slice(Math.max(0, at - 160), at + m[0].length + 160) : bt.slice(0, 400);
          const j = judge(e, ctx);
          if (!j) continue;
          const r = new Range(); r.setStart(tn, m.index); r.setEnd(tn, m.index + m[0].length);
          sets[j.cls].add(r); out.push({ range: r, j, src: e.source });
        }
      }
    }
    for (const c of CLASSES) CSS.highlights.set("frc-" + c, sets[c]);
    found = out;
    badgeUpdate();
  }

  // a small note in the corner when the page holds an out-of-date amount or one about to change; click goes to the first
  const badge = document.createElement("div");
  badge.id = "frc-fc-badge"; badge.hidden = true; badge.setAttribute("role", "button");
  let dismissed = false;
  function badgeUpdate() {
    if (!badge.isConnected) document.documentElement.appendChild(badge);
    const stale = found.filter((h) => h.j.cls === "stale"), soon = found.filter((h) => h.j.cls === "soon");
    const lead = stale.length ? stale : soon;
    if (dismissed || !lead.length) { badge.hidden = true; return; }
    badge.replaceChildren();
    const dot = document.createElement("span"); dot.className = "dot"; dot.style.background = stale.length ? "#e53935" : "#d99a00";
    const t = document.createElement("span");
    t.textContent = stale.length ? `${stale.length} out-of-date amount${stale.length > 1 ? "s" : ""}` : `${soon.length} amount${soon.length > 1 ? "s" : ""} change${soon.length > 1 ? "" : "s"} soon`;
    const x = document.createElement("span"); x.className = "x"; x.textContent = "×"; x.title = "Hide on this page";
    x.addEventListener("click", (ev) => { ev.stopPropagation(); dismissed = true; badge.hidden = true; });
    badge.append(dot, t, x); badge.title = "FRC Figure Check: click to go to the first one";
    badge.onclick = () => { const r = lead[0].range.getBoundingClientRect(); window.scrollBy({ top: r.top - innerHeight / 3, behavior: "smooth" }); };
    badge.hidden = false;
  }

  // the note: one small box, shown only while the pointer is over a marked amount
  const tip = document.createElement("div");
  tip.id = "frc-fc-tip"; tip.hidden = true;
  document.documentElement.appendChild(tip);
  let hideTimer = null;
  function show(hit, x, y) {
    clearTimeout(hideTimer);
    tip.className = "frc-tip-" + hit.j.cls;
    tip.replaceChildren();
    const b = document.createElement("b"); b.textContent = hit.j.head;
    const p = document.createElement("div"); p.textContent = hit.j.text;
    const a = document.createElement("a"); a.href = hit.src; a.target = "_blank"; a.rel = "noopener"; a.textContent = "Agency source";
    const f = document.createElement("div"); f.className = "frc-tip-foot"; f.textContent = "FRC Figure Check · table of " + T.generated;
    tip.append(b, p, a, f);
    tip.style.left = Math.min(x + 12, innerWidth - 340) + "px"; tip.style.top = (y + 16) + "px"; tip.hidden = false;
  }
  tip.addEventListener("mouseenter", () => clearTimeout(hideTimer));
  tip.addEventListener("mouseleave", () => { tip.hidden = true; });
  document.addEventListener("mousemove", (ev) => {
    if (tip.contains(ev.target)) return;
    const hit = found.find((h) => [...h.range.getClientRects()].some((q) => ev.clientX >= q.left - 1 && ev.clientX <= q.right + 1 && ev.clientY >= q.top - 1 && ev.clientY <= q.bottom + 1));
    if (hit) show(hit, ev.clientX, ev.clientY);
    else if (!tip.hidden) { clearTimeout(hideTimer); hideTimer = setTimeout(() => { tip.hidden = true; }, 350); }
  }, { passive: true });

  // answers arrive word by word: scan again once the page has been quiet for a moment
  let timer = null;
  new MutationObserver((muts) => {
    if (muts.every((m) => tip.contains(m.target) || badge.contains(m.target))) return;
    clearTimeout(timer); timer = setTimeout(scan, 900);
  }).observe(document.body, { childList: true, subtree: true, characterData: true });
  scan();
  self.FRC_FC_SCAN = scan;   // used by the test page only
  self.FRC_FC_FOUND = () => found.map((h) => ({ text: h.range.toString(), cls: h.j.cls }));
})();
