// The menu on small screens, the record slips, and the name search. The site works without this file.
const menu = document.querySelector(".menu"), nav = document.getElementById("nav");
menu.addEventListener("click", () => menu.setAttribute("aria-expanded", nav.classList.toggle("open")));

const slip = document.getElementById("slip"), box = document.getElementById("records");
if (box) {
  const records = JSON.parse(box.textContent);
  let from = null;
  const close = () => { slip.hidden = true; if (from) from.focus(); };
  const line = (cls, words) => { const p = document.createElement("p"); p.className = cls; p.textContent = words; slip.append(p); return p; };
  document.addEventListener("click", (e) => {
    const a = e.target.closest("a[data-record]");
    if (!a) { if (!slip.hidden && !slip.contains(e.target)) slip.hidden = true; return; }
    const r = records[a.dataset.record];
    if (!r || e.metaKey || e.ctrlKey) return;
    e.preventDefault();
    from = a;
    slip.replaceChildren();
    const b = document.createElement("button");
    b.textContent = "Close"; b.onclick = close; slip.append(b);
    line("book", r[0]); line("where", r[1]);
    if (r[2]) line("says", r[2]);
    const more = line("more", "");
    for (const [words, href] of [["In the list of records", a.href], ["Open the source", r[3]]]) if (href) {
      const l = document.createElement("a"); l.href = href; l.textContent = words; more.append(l, " \u00a0 ");
    }
    slip.hidden = false; b.focus({ preventScroll: true });
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !slip.hidden) close(); });
}

const q = document.getElementById("q");
if (q) {
  const plain = (s) => s.toLowerCase().normalize("NFKD").replace(/[\u0300-\u036f]/g, "");
  const bells = [...document.querySelectorAll(".bell")].map((el) => [el, plain(el.textContent)]);
  q.addEventListener("input", () => {
    const words = plain(q.value).split(/\s+/).filter(Boolean);
    let n = 0;
    for (const [el, t] of bells) { const on = words.every((w) => t.includes(w)); el.hidden = !on; el.style.display = on ? "" : "none"; n += on; }
    for (const part of document.querySelectorAll(".panel-of-bells")) part.hidden = words.length > 0 && ![...part.querySelectorAll(".bell")].some((el) => !el.hidden);
    for (const few of document.querySelectorAll(".bells, .kin > div")) { const on = [...few.querySelectorAll(".bell")].some((el) => !el.hidden); few.hidden = !on; few.style.display = on ? "" : "none"; if (few.previousElementSibling && few.previousElementSibling.tagName === "H3") few.previousElementSibling.hidden = !on; }
    document.getElementById("found").textContent = words.length ? `${n} found` : "";
  });
}

const kinds = [...document.querySelectorAll(".kinds button")];
for (const b of kinds) b.addEventListener("click", () => {
  for (const x of kinds) x.setAttribute("aria-pressed", x === b);
  for (const c of document.querySelectorAll(".lead-card")) c.hidden = !!b.dataset.kind && c.dataset.kind !== b.dataset.kind;
  for (const s of document.querySelectorAll(".leads")) s.hidden = ![...s.querySelectorAll(".lead-card")].some((c) => !c.hidden);
});
