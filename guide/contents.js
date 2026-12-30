// Use one set of links for both the wide reading margin and the compact menu.
function setupContents() {
  const book = document.getElementById("book");
  const bar = document.getElementById("top");
  const rail = document.getElementById("chapter-links");
  const trigger = document.getElementById("chapter-open");
  const dialog = document.getElementById("chapter-menu");
  const wide = matchMedia("(min-width: 80em)");
  const outline = rail.querySelector("div");
  let current,
    rows = [],
    previous;
  function layout() {
    const large =
      !!rows.length &&
      wide.matches &&
      !["resources", "labs", "review", "evidence", "capstone"].includes(
        current.id,
      );
    if (large && dialog.open) dialog.close();
    book.classList.toggle("has-chapter", large);
    trigger.disabled = !rows.length || large;
    trigger.title = trigger.disabled ? "" : "打开本页目录";
    if (trigger.disabled) trigger.removeAttribute("aria-label");
    else trigger.setAttribute("aria-label", "打开本页目录");
  }
  function add(target, text, route = target.id, nested = false) {
    const a = document.createElement("a");
    a.textContent = text;
    a.href = "#" + route;
    if (nested) a.className = "subsection";
    rows.push({ target, a });
    outline.append(a);
  }
  function setPage(page) {
    if (current === page) return;
    current = page;
    rows = [];
    previous = null;
    outline.replaceChildren();
    rail.scrollTop = 0;
    const slug = page.id;
    const week = /^w\d{2}$/.test(slug);
    const solution = /^s\d{2}$/.test(slug);
    if (week) {
      add(page.querySelector("h1"), "本周问题", slug);
      for (const el of page.querySelectorAll(
        ".reading-demo, .lesson, #w01-step1, .clip, .readout, .transfer, .deepening, .notes",
      )) {
        if (el.matches(".reading-demo")) add(el, "随堂图解与代码");
        if (el.matches(".lesson")) {
          const key = el.id.at(-1);
          add(el, key + "　" + el.children[1].textContent, slug + "-" + key);
        }
        if (el.matches("#w01-step1")) add(el, "前 45 分钟", el.id, true);
        if (el.matches(".clip")) {
          const name = el.querySelector(".vname").textContent;
          add(
            el,
            name
              .split(" · ")
              .at(-1)
              .replace(/^L\d+ /, ""),
            el.id,
            true,
          );
        }
        if (el.matches(".readout")) add(el, "并排核对结果", el.id, true);
        if (el.matches(".transfer")) add(el, "变式练习");
        if (el.matches(".deepening")) add(el, "进阶追问");
        if (el.matches(".notes")) add(el, "本周笔记", slug + "-notes");
      }
    } else if (
      solution ||
      [
        "figures",
        "qwen",
        "deepinfer",
        "maintain",
        "resources",
        "labs",
        "capstone",
        "evidence",
        "review",
      ].includes(slug)
    ) {
      add(page.querySelector("h1"), solution ? "先做预测" : "回到开头", slug);
      if (solution)
        add(page.querySelector(".reference"), "参考实现", slug + "-code");
      for (const h of page.querySelectorAll("h2[id]")) {
        add(h, h.textContent.trim().split(" 第 ")[0]);
      }
    }
    layout();
  }
  function update(top) {
    if (!rows.length) return;
    const cutoff = (top || bar.getBoundingClientRect().bottom) + 62;
    let row = rows[0];
    for (const entry of rows) {
      if (!entry.target.getClientRects().length) continue;
      if (entry.target.getBoundingClientRect().top > cutoff) break;
      row = entry;
    }
    if (innerHeight + scrollY >= document.documentElement.scrollHeight - 2) {
      // Two short final sections can both fit in the last viewport.
      const selected = rows.find(
        ({ a, target }) =>
          a.hash === location.hash && target.contains(document.activeElement),
      );
      row = selected || rows.at(-1);
    }
    if (previous === row) return;
    previous?.a.removeAttribute("aria-current");
    row.a.setAttribute("aria-current", "location");
    previous = row;
    if (!trigger.disabled) return;
    const r = row.a.getBoundingClientRect();
    const frame = rail.getBoundingClientRect();
    if (r.top < frame.top || r.bottom > frame.bottom)
      rail.scrollTop += r.top - frame.top - frame.height / 2;
  }
  trigger.addEventListener("click", () => {
    trigger.focus({ preventScroll: true });
    dialog.append(rail);
    dialog.showModal();
    previous?.a.focus({ preventScroll: true });
    // Scrolling a dialog link into view can also move the chapter behind it.
    if (previous) {
      const frame = rail.getBoundingClientRect();
      const r = previous.a.getBoundingClientRect();
      rail.scrollTop += r.top - frame.top - (frame.height - r.height) / 2;
    }
  });
  dialog.addEventListener("close", () => book.append(rail));
  wide.addEventListener("change", layout);
  return { setPage, update };
}
