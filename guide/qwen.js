// All computations stay in this tab. Imported reports are never placed in the progress backup.
(() => {
  "use strict";
  const get = (id) => document.getElementById(id);
  const files = JSON.parse(get("localdata").textContent).files;
  const reward = (code, target) =>
    Number(code[0] === target[0]) / 2 + Number(code[1] === target[1]) / 2;
  function ticket() {
    const kind = get("q-class").value,
      priority = get("q-level").value;
    const code = (kind || "·") + (priority || "·");
    get("q-code").textContent = code;
    const feedback =
      !kind || !priority
        ? "还差一项，选完再判断。"
        : code === "B1"
        ? "得 1 分。快递归物流，明早出差表示紧急。"
        : "得 " +
          reward(code, "B1") +
          " 分。" +
          (kind !== "B"
            ? "快递应该转给哪个部门？"
            : "类别对了。明早出差还有多少时间？");
    get("q-verdict").textContent = feedback;
  }
  get("q-class").onchange = get("q-level").onchange = ticket;

  const picks = Array.from(document.querySelectorAll(".q-guess"));
  const fmt = new Intl.NumberFormat("zh-CN", { maximumFractionDigits: 2 });
  function group() {
    const scores = picks.map((p) => reward(p.value, "B1"));
    const total = scores.reduce((sum, n) => sum + n, 0);
    picks.forEach((p, i) => {
      const card = p.closest(".q-rewards > div");
      const other = (total - scores[i]) / (picks.length - 1);
      const a = scores[i] - other;
      card.querySelector(".q-score").textContent = fmt.format(scores[i]);
      card.querySelector(".q-others").textContent = fmt.format(other);
      card.querySelector(".q-adv").textContent =
        (a > 0 ? "+" : "") + fmt.format(a);
      card.dataset.sign = a > 0 ? "positive" : a < 0 ? "negative" : "zero";
    });
    get("q-adv-hint").textContent =
      new Set(scores).size === 1
        ? "本组没有相对差异，三条优势全为 0。此次跳过优化器，不改变权重。"
        : "正优势鼓励这个动作，负优势抑制它。三条优势相加应为 0。";
  }
  for (const pick of picks) pick.onchange = group;
  function preset(codes) {
    picks.forEach((p, i) => (p.value = codes[i]));
    group();
  }
  get("q-equal").onclick = () => preset(["B0", "A1", "D1"]);
  get("q-reset").onclick = () => preset(["B1", "B0", "A0"]);
  group();

  const costs = ["q-rate", "q-duration", "q-extra"].map(get);
  function estimate() {
    const values = costs.map((i) => i.valueAsNumber);
    const [rate, mins, extra] = values;
    const sum = (rate * mins) / 60 + extra;
    get("q-cost").textContent =
      values.every((v) => Number.isFinite(v) && v >= 0) && Number.isFinite(sum)
        ? "预估合计 " +
          sum.toFixed(2) +
          "，其中算力 " +
          ((rate * mins) / 60).toFixed(2) +
          "，其他费用 " +
          extra.toFixed(2) +
          "。"
        : "请填写三个非负数字，币种保持一致。";
  }
  for (const input of costs) input.oninput = estimate;

  const names = {
    base: "原模型",
    lm: "继续训练",
    sft: "SFT",
    dpo: "DPO",
    rl: "RLOO",
    full: "全参数",
  };
  const samples = new Map(
    ["base", "lm", "sft", "dpo", "rl"].map((stage) => [
      stage,
      JSON.parse(files["examples/qwen/" + stage + ".json"]),
    ]),
  );
  const reference = samples.get("base");
  const longer = ["sft", "rl"].map((stage) =>
    JSON.parse(files["examples/qwen/longer/" + stage + ".json"]),
  );
  const user = new Map();
  const temperatures = ["longer", "explore", "hotter"].map((run) => {
    const data = JSON.parse(files["examples/qwen/" + run + "/rl.json"]);
    return { ...data, name: "T " + data.train.temperature.toFixed(1) };
  });
  let current = 0;
  function verify(data) {
    if (
      !data ||
      !Object.hasOwn(names, data.stage) ||
      data.model !== reference.model ||
      data.split !== "dev" ||
      data.task !== reference.task ||
      !Array.isArray(data.rows) ||
      data.rows.length !== reference.rows.length
    )
      throw Error(
        "请选择本专题同一版本的开发集 report.json，验收集和其他实验不能混入。",
      );
    const totals = {
      format_ok: 0,
      free_exact: 0,
      route_exact: 0,
      category_ok: 0,
      priority_ok: 0,
    };
    for (const [i, row] of data.rows.entries()) {
      const gold = reference.rows[i];
      if (
        !row ||
        row.target !== gold.target ||
        row.text !== gold.text ||
        typeof row.free !== "string" ||
        row.free.length > 256 ||
        typeof row.route !== "string" ||
        !/^[A-D][01]$/.test(row.route)
      )
        throw Error("工单顺序、答案或输出格式与课程不匹配。");
      totals.format_ok += Number(/^[A-D][01]$/.test(row.free));
      totals.free_exact += Number(row.free === row.target);
      totals.route_exact += Number(row.route === row.target);
      totals.category_ok += Number(row.route[0] === row.target[0]);
      totals.priority_ok += Number(row.route[1] === row.target[1]);
    }
    if (
      data.metrics?.n !== data.rows.length ||
      Object.keys(totals).some((k) => data.metrics[k] !== totals[k])
    )
      throw Error("报告的逐条结果与汇总计数不同，请重新导出。");
    return data;
  }
  function element(tag, text, css) {
    const el = document.createElement(tag);
    el.textContent = text;
    if (css) el.className = css;
    return el;
  }
  function reports() {
    if (user.size) return Array.from(user.values());
    if (get("q-mode").value === "temperature") return temperatures;
    if (get("q-mode").value === "longer") {
      return [
        { ...samples.get("sft"), name: "SFT 24" },
        { ...longer[0], name: "SFT 64" },
        { ...samples.get("rl"), name: "RL 24" },
        { ...longer[1], name: "RL 64" },
      ];
    }
    return Array.from(samples.values());
  }
  function showGroup() {
    const index = Number(get("q-group").value) - 1;
    const group = temperatures[0].train.trace[index];
    get("q-group-case").textContent = group.text + "　目标 " + group.target;
    const holder = get("q-group-rows");
    holder.replaceChildren();
    for (const item of temperatures) {
      const trace = item.train.trace[index];
      const block = element("div", "");
      const meta = element("div", "", "q-group-meta");
      meta.append(
        element("strong", item.name),
        element("span", trace.skipped ? "本组跳过" : "本组更新"),
        element(
          "span",
          "总更新 " + item.train.updates + " / " + item.train.steps,
        ),
      );
      const tokens = element("div", "", "q-candidates");
      trace.guesses.forEach((code, i) => {
        const cell = element("span", "", trace.scores[i] === 1 ? "q-good" : "");
        cell.append(
          element("b", code),
          element("small", fmt.format(trace.scores[i])),
        );
        tokens.append(cell);
      });
      block.append(meta, tokens);
      holder.append(block);
    }
  }
  get("q-group").onchange = showGroup;
  function showRows() {
    const gold = reference.rows[current];
    get("q-message").textContent = gold.text;
    get("q-case-id").textContent =
      "工单 " +
      (current + 1) +
      " / " +
      reference.rows.length +
      " · 目标 " +
      gold.target;
    const grid = get("q-answers");
    grid.replaceChildren(
      element("span", "版本"),
      element("span", "自由生成"),
      element("span", "受限路由"),
    );
    for (const report of reports()) {
      const row = report.rows[current];
      grid.append(element("b", report.name || names[report.stage]));
      for (const result of [row.free, row.route]) {
        const pass = result === gold.target;
        const cell = element(
          "span",
          (pass ? "✓ " : "× ") +
            (result === "" ? "空回答" : JSON.stringify(result).slice(1, -1)),
          pass ? "q-match" : "q-miss",
        );
        grid.append(cell);
      }
    }
  }
  function chart() {
    const bars = get("q-bars");
    const metric = get("q-metric").value;
    bars.replaceChildren();
    for (const report of reports()) {
      const n = report.metrics.n,
        count = report.metrics[metric];
      const line = element("div", "", "q-bar");
      const track = element("span", "", "q-track");
      const fill = element("span", "");
      fill.style.width = (100 * count) / n + "%";
      track.append(fill);
      line.append(
        element("span", report.name || names[report.stage]),
        track,
        element("b", count + " / " + n),
      );
      bars.append(line);
    }
    showRows();
    get("q-source").textContent = user.size
      ? "我的报告 · 开发集"
      : "随附实测 · CPU · 开发集";
    get("q-demo").hidden = !user.size;
    get("q-modes").hidden = !!user.size;
    for (const links of document.querySelectorAll("[data-q-raw]")) {
      links.hidden = !!user.size || links.dataset.qRaw !== get("q-mode").value;
    }
    get("q-mode-info").hidden = !!user.size || get("q-mode").value !== "longer";
    get("q-rollouts").hidden =
      !!user.size || get("q-mode").value !== "temperature";
    if (!get("q-rollouts").hidden) showGroup();
  }
  get("q-metric").onchange = chart;
  get("q-mode").onchange = chart;
  get("q-back").onclick = () => {
    current = (current + reference.rows.length - 1) % reference.rows.length;
    showRows();
  };
  get("q-forward").onclick = () => {
    current = (current + 1) % reference.rows.length;
    showRows();
  };
  get("q-demo").onclick = () => {
    user.clear();
    get("q-mode").value = "main";
    current = 0;
    chart();
    get("q-status").textContent = "已清除本页读入的报告，恢复随附实测。";
  };
  get("q-open").onclick = () => get("q-file").click();
  get("q-file").onchange = async (e) => {
    const selected = Array.from(e.target.files);
    e.target.value = "";
    if (!selected.length) return;
    try {
      if (selected.length > 6 || selected.some((file) => file.size > 2000000))
        throw Error("一次最多选择 6 个报告，每个不超过 2 MB。");
      const parsed = new Map();
      for (const file of selected) {
        const data = verify(JSON.parse(await file.text()));
        const run =
          typeof data.run === "string" && /^[a-zA-Z0-9_-]{1,48}$/.test(data.run)
            ? data.run
            : "first";
        const key = run + "/" + data.stage;
        if (parsed.has(key))
          throw Error("同一轮的同一阶段请每次只选一份，分次读取可以替换。");
        const label = names[data.stage] + (run === "first" ? "" : " · " + run);
        parsed.set(key, { ...data, name: label });
      }
      for (const [stage, record] of parsed) user.set(stage, record);
      chart();
      get("q-status").textContent =
        "已核对 " +
        user.size +
        " 份报告的 16 条工单。同一轮的同一阶段会替换旧值。";
    } catch (err) {
      get("q-status").textContent =
        err instanceof SyntaxError
          ? "无法读取 JSON，请选择原始 report.json。"
          : err.message;
    }
  };
  chart();
})();
