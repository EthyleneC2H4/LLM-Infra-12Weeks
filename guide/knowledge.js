// 知识卡留在课文上方。课程进度与复习清单分别保存。
function setupKnowledge(data, readMarks, saveMark) {
  "use strict";
  const { concepts, domains } = data;
  const get = (id) => document.getElementById(id);
  const card = get("recall-card");
  const query = get("k-find");
  const only = get("k-only");
  const groups = [...document.querySelectorAll(".k-section")];
  const controls = [...document.querySelectorAll("[data-domain-filter]")];
  const links = [...document.querySelectorAll("a[data-concept]")];
  const fold = (value) => value.toLowerCase().replace(/[\s_-]+/g, "");
  const names = new Map(
    Object.entries(concepts).map(([key, item]) => [
      key,
      [item.label, ...item.alias.split(" / ")].map(fold),
    ]),
  );
  const exact = (key, text) => names.get(key).includes(fold(text));
  let selected = "",
    area = "",
    savedOnly = false;
  const matches = new Map(
    Object.entries(concepts).map(([key, item]) => [
      key,
      fold([item.label, item.alias, domains[item.field], item.ask].join(" ")),
    ]),
  );

  function filter() {
    const terms = query.value.toLowerCase().trim().split(/\s+/).map(fold);
    const marked = readMarks();
    const precise =
      query.value.trim() &&
      [...names.keys()].some((id) => exact(id, query.value));
    let count = 0;
    for (const block of groups) {
      let hits = 0;
      for (const link of block.querySelectorAll("[data-concept]")) {
        const id = link.dataset.concept;
        link.hidden = Boolean(
          (area && area !== block.dataset.area) ||
            (savedOnly && !marked[id]) ||
            (precise
              ? !exact(id, query.value)
              : !terms.every((term) => matches.get(id).includes(term))),
        );
        if (!link.hidden) hits++;
      }
      block.hidden = hits === 0;
      count += hits;
    }
    for (const button of controls) {
      button.setAttribute(
        "aria-pressed",
        String(button.dataset.domainFilter === area),
      );
    }
    only.setAttribute("aria-pressed", String(savedOnly));
    get("k-clear").hidden = !query.value && !area && !savedOnly;
    get("k-count").textContent = count + " 个知识点";
    get("k-empty").hidden = count > 0;
    get("k-empty").textContent =
      savedOnly && !Object.values(marked).some(Boolean)
        ? "待复习里还没有知识点。在知识卡里选择“加入待复习”，就能留到下次回想。"
        : "没有符合条件的知识点。试试中文名称、英文缩写，或清除筛选。";
  }

  function showArea(key = "", review = false) {
    area = key;
    savedOnly = review;
    query.value = "";
    filter();
  }
  function paint() {
    const marked = readMarks();
    const total = Object.values(marked).filter(Boolean).length;
    get("k-pinned-count").textContent = total;
    get("k-study").hidden = total === 0;
    get("k-study").querySelector("span").textContent =
      "复习已标记的 " + total + " 个知识点";
    for (const link of links) {
      const key = link.dataset.concept;
      link.toggleAttribute("data-marked", !!marked[key]);
      link.title = concepts[key].alias + (marked[key] ? " · 待复习" : "");
    }
    const pin = get("k-pin");
    pin.setAttribute("aria-pressed", String(!!marked[selected]));
    pin.querySelector("span").textContent = marked[selected]
      ? "移出待复习"
      : "加入待复习";
    filter();
  }

  function show(key) {
    selected = key;
    const info = concepts[key];
    get("k-area").textContent = domains[info.field];
    get("k-area").dataset.area = info.field;
    get("k-title").textContent = info.label;
    get("k-alias").textContent = info.alias;
    get("k-question").textContent = info.ask;
    get("k-answer").textContent = info.answer;
    get("k-reveal").open = false;
    const more = get("k-resources");
    more.open = false;
    more.hidden = !Object.keys(info.resources).length;
    const materials = get("k-resource-items");
    materials.replaceChildren();
    for (const [route, name] of Object.entries(info.resources)) {
      const ref = document.createElement("a");
      ref.href = "#" + route;
      ref.textContent = name;
      materials.append(ref);
    }
    const dest = get("k-links");
    dest.replaceChildren();
    const rows = new Map();
    for (const [route, [name, caption]] of Object.entries(info.links)) {
      if (!rows.has(name)) {
        const item = document.createElement("section");
        const title = document.createElement("h4");
        title.textContent = name;
        const paths = document.createElement("div");
        item.append(title, paths);
        dest.append(item);
        rows.set(name, { title, paths });
      }
      const link = document.createElement("a");
      link.href = "#" + route;
      link.textContent = caption;
      link.setAttribute("aria-label", name + " · " + caption);
      const { title, paths } = rows.get(name);
      if (caption === "本周" || caption === "本节") {
        link.textContent = name + " →";
        title.replaceChildren(link);
      } else {
        if (caption === "题解") link.classList.add("k-solution");
        if (caption.startsWith("视频 · ")) link.classList.add("k-video");
        paths.append(link);
      }
    }
    paint();
    card.showModal();
    card.scrollTop = 0;
  }

  query.oninput = filter;
  only.onclick = () => {
    savedOnly = !savedOnly;
    filter();
  };
  for (const b of controls)
    b.onclick = () => {
      area = b.dataset.domainFilter;
      filter();
    };
  get("k-clear").onclick = () => {
    showArea();
    query.focus();
  };
  get("k-pin").onclick = () => {
    saveMark(selected, readMarks()[selected] ? null : true);
    paint();
  };
  card.addEventListener("close", () => {
    // 移除当前卡会在“待复习”筛选下隐藏刚才的入口。
    if (
      savedOnly &&
      !readMarks()[selected] &&
      !get("topics").hidden &&
      document.activeElement === document.body
    ) {
      only.focus({ preventScroll: true });
    }
  });

  const topicFilter = get("video-concept");
  const used = new Set(data.clips.flatMap((c) => c.concepts));
  for (const [field, name] of Object.entries(domains)) {
    const group = document.createElement("optgroup");
    group.label = name;
    for (const [id, term] of Object.entries(concepts)) {
      if (term.field === field && used.has(id))
        group.append(new Option(term.label, id));
    }
    if (group.children.length) topicFilter.append(group);
  }
  return { show, paint, showArea, exact };
}
