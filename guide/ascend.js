// The role track, checks and answers use the reader's existing backup store.
function setupAscend(data, readState, change, follow, download) {
  const { tracks, jobs, slo, prefix } = data.ascend;
  const keys = Object.keys(jobs);
  const get = (id) => document.getElementById(id);
  const root = get("ascend");
  const all = (selector, base = root) =>
    Array.from(base.querySelectorAll(selector));
  const unit = (key) => root.querySelector('[data-asc-unit="' + key + '"]');
  const reference = JSON.parse(data.files["examples/ascend/evalscope.json"]);
  const route = (key) => "#ascend-" + key;
  const trackId = () => readState().ascend.track || "engine";
  const heading = (key) => jobs[key].name;
  function tag(kind, text, className) {
    const node = document.createElement(kind);
    node.textContent = text;
    if (className) node.className = className;
    return node;
  }
  function paint() {
    const saved = readState().ascend;
    const id = trackId();
    const [, goal, path] = tracks[id];
    const done = path.filter((key) => saved[key]).length;
    const first = path.find((key) => !saved[key]);
    get("as-total").textContent =
      "已完成 " + keys.filter((key) => saved[key]).length + " / " + keys.length;
    get("as-progress").textContent =
      "本路线 " +
      done +
      " / " +
      path.length +
      " · 每项 60 分钟 · W 表示关联周次";
    for (const button of all("[data-asc-track]"))
      button.setAttribute("aria-pressed", button.dataset.ascTrack === id);
    get("as-why").textContent = goal;
    get("as-order").replaceChildren(
      ...path.map((key, i) => {
        const a = tag("a", "");
        a.href = route(key);
        if (first === key) a.setAttribute("aria-current", "step");
        a.append(
          tag("b", saved[key] ? "✓" : String(i + 1)),
          tag("span", heading(key)),
          tag("small", "W" + jobs[key].week),
        );
        return a;
      }),
    );
    const start = get("as-resume");
    start.href = route(first || path[0]);
    start.querySelector("span").textContent =
      (first ? (done ? "继续 · " : "开始 · ") : "复习 · ") +
      heading(first || path[0]);
    for (const key of keys) {
      const card = unit(key);
      card.querySelector("[data-asc-check]").checked = !!saved[key];
      const next = card.querySelector("[data-asc-next]");
      const i = path.indexOf(key);
      const to = i < 0 ? null : path[i + 1];
      next.href = to ? route(to) : "#ascend";
      next.querySelector("span").textContent = to
        ? "下一项 · " + heading(to)
        : "回到路线";
    }
  }
  function setCase(panel, which, share = false) {
    for (const button of all("[data-asc-case]", panel))
      button.setAttribute("aria-pressed", button.dataset.ascCase === which);
    for (const item of all("[data-asc-result]", panel))
      item.hidden = item.dataset.ascResult !== which;
    if (share) {
      try {
        history.replaceState(
          null,
          "",
          route(panel.dataset.ascUnit) + "-" + which,
        );
      } catch {
        /* Case switching also works in file viewers without history. */
      }
    }
  }
  function show(key, condition) {
    const selected = Object.hasOwn(jobs, key);
    const hardware = key === "hardware";
    get("as-index").hidden = selected || hardware;
    get("as-nav").hidden = !(selected || hardware);
    get("as-machine").hidden = !hardware;
    for (const item of all("[data-asc-unit]"))
      item.hidden = item.dataset.ascUnit !== key;
    if (!selected && !hardware) return null;
    get("as-select").value = key;
    if (selected)
      setCase(unit(key), ["1", "2", "3"].includes(condition) ? condition : "1");
    const name = selected ? heading(key) : "真机清单";
    get("crumb").textContent = "昇腾实战 · " + name;
    document.title = name + " · " + document.title;
    get("source").href = data.docs.ascend + "#" + key;
    return get("as-nav");
  }
  get("as-select").onchange = (e) => follow(route(e.target.value));
  for (const b of all("[data-asc-track]"))
    b.onclick = () => {
      change("ascend", "track", b.dataset.ascTrack);
      paint();
    };
  for (const box of all("[data-asc-check]"))
    box.onchange = () => {
      change("ascend", box.dataset.ascCheck, box.checked);
      paint();
    };
  for (const key of keys) {
    const panel = unit(key);
    const buttons = all("[data-asc-case]", panel);
    buttons.forEach((b, i) => {
      b.onclick = () => setCase(panel, b.dataset.ascCase, true);
      b.onkeydown = (e) => {
        if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key)) return;
        e.preventDefault();
        const n = buttons.length;
        const at = {
          ArrowLeft: (i + n - 1) % n,
          ArrowRight: (i + 1) % n,
          Home: 0,
          End: n - 1,
        }[e.key];
        buttons[at].focus();
        buttons[at].click();
      };
    });
  }
  function showSLO() {
    const limit = Number(get("as-limit").value);
    get("as-ms").value = limit + " ms";
    const result = get("as-goodput");
    result.replaceChildren();
    for (const [i, group] of slo.entries()) {
      const hits = group.times.filter(
        ([ttft, tpot]) => ttft <= limit && tpot !== null && tpot <= 0.3,
      ).length;
      const label = all("[data-asc-case]", unit("measure"))[i].querySelector(
        "span",
      ).textContent;
      const row = tag("div", "");
      row.append(
        tag("span", label),
        tag("span", hits + " / " + group.times.length),
        tag("b", (hits / group.seconds).toFixed(2) + " 请求/秒"),
      );
      result.append(row);
    }
  }
  function showCosts() {
    const rate = 2 ** Number(get("as-speed").value);
    get("as-mib").value = rate + " MiB/s";
    get("as-speed").setAttribute("aria-valuetext", get("as-mib").value);
    const mib = prefix.kv_bytes / 2 ** 20;
    const transfer = (1000 * mib) / rate + 1;
    const total = prefix.suffix_median_ms + transfer;
    const full = prefix.full_median_ms;
    const max = Math.max(full, total);
    const out = get("as-cost");
    out.replaceChildren();
    for (const [name, ms] of [
      ["完整重算", full],
      ["读回并续算", total],
    ]) {
      const row = tag("div", ""),
        track = tag("span", "", "as-bar");
      const value = tag("i", "");
      value.style.width = (ms / max) * 100 + "%";
      track.append(value);
      row.append(tag("span", name), track, tag("b", ms.toFixed(2) + " ms"));
      out.append(row);
    }
    const threshold = full - prefix.suffix_median_ms - 1;
    const delta = full - total;
    out.append(
      tag(
        "p",
        "本例" +
          (delta > 0 ? "读回" : "重算") +
          "少用 " +
          Math.abs(delta).toFixed(2) +
          " ms。" +
          (threshold > 0
            ? "临界带宽约 " + ((1000 * mib) / threshold).toFixed(2) + " MiB/s。"
            : "开销超过了能节省的计算。"),
      ),
    );
  }
  get("as-limit").oninput = showSLO;
  get("as-speed").oninput = showCosts;
  showSLO();
  showCosts();

  function showParallel() {
    const tp = Number(get("as-tp").value);
    const pp = Number(get("as-pp").value);
    const perReplica = tp * pp;
    const dp = 8 / perReplica;
    const grid = get("as-grid");
    const note = get("as-grid-note");
    grid.replaceChildren();
    if (!Number.isInteger(dp)) {
      note.textContent =
        "每个模型副本需要 " +
        perReplica +
        " 张卡，已超过 8 张。请减小 TP 或 PP。";
      return;
    }
    for (let replica = 0; replica < dp; replica++) {
      const row = tag("div", "");
      row.append(tag("b", "副本 " + (replica + 1)));
      for (let stage = 0; stage < pp; stage++) {
        const group = tag("span", "");
        for (let i = 0; i < tp; i++)
          group.append(tag("i", String(replica * perReplica + stage * tp + i)));
        row.append(group);
      }
      grid.append(row);
    }
    note.textContent =
      "每行一个模型副本，行内每组是一个流水段，数字表示示例卡号。DP = 8 ÷ " +
      tp +
      " ÷ " +
      pp +
      " = " +
      dp +
      "。全局批量为 " +
      dp +
      " × 2 × 4 = " +
      dp * 8 +
      " 条。若要固定在 16 条，应累积 " +
      8 / dp +
      " 个微批。";
  }
  get("as-tp").onchange = get("as-pp").onchange = showParallel;
  showParallel();

  // Read only numeric, aggregated fields. Reports and raw traces never enter localStorage.
  function numbers(group, expected) {
    const count = group["Total Requests"];
    if (
      group.Concurrency !== expected ||
      !Number.isSafeInteger(count) ||
      count < 2 ||
      group["Success Requests"] !== count ||
      group["Failed Requests"] !== 0 ||
      !Array.isArray(group.server_trace) ||
      group.server_trace.length !== count
    )
      throw Error("请检查两个并发组、请求成功数与 trace 条数。");
    const fields = [
      "Avg TTFT (ms)",
      "mean_wait_ms",
      "mean_first_work_ms",
      "Avg TPOT (ms)",
    ];
    const values = fields.map((key) => group[key]);
    if (!values.every((x) => Number.isFinite(x) && x >= 0))
      throw Error("缺少有效的耗时。");
    for (const row of group.server_trace) {
      if (
        !Number.isInteger(row.tokens) ||
        row.tokens < 2 ||
        row.tokens > 8 ||
        ![row.wait_ms, row.first_work_ms].every(
          (x) => Number.isFinite(x) && x >= 0,
        )
      )
        throw Error("服务端记录不完整，无法比较解码间隔。");
    }
    for (const [index, key] of [
      [1, "wait_ms"],
      [2, "first_work_ms"],
    ]) {
      const avg = group.server_trace.reduce((s, t) => s + t[key], 0) / count;
      if (Math.abs(avg - values[index]) > 0.001)
        throw Error("服务端均值与明细不符。");
    }
    return values;
  }
  function showReport(report, own) {
    if (
      report?.model !== reference.model ||
      report.mode !== reference.mode ||
      !["cpu", "npu"].includes(report.device) ||
      !Array.isArray(report.groups) ||
      report.groups.length !== 2 ||
      report.groups[0]?.["Total Requests"] !==
        report.groups[1]?.["Total Requests"]
    )
      throw Error("请选择本课 ascend_bench.py 生成的 comparison.json。");
    const values = report.groups.map((group, i) => numbers(group, i + 1));
    const table = get("as-bench-rows");
    table.replaceChildren();
    const titles = ["客户端 TTFT", "等锁", "锁内首枚", "客户端 TPOT"];
    const head = tag("div", "");
    head.append(tag("b", "均值 / ms"), tag("b", "并发 1"), tag("b", "并发 2"));
    table.append(head);
    titles.forEach((name, i) => {
      const item = tag("div", "");
      item.append(
        tag("span", name),
        ...values.map((row) => tag("span", row[i].toFixed(2))),
      );
      table.append(item);
    });
    get("as-env").textContent =
      (own ? "我的" : "随附") +
      " " +
      report.device.toUpperCase() +
      " · 每组 " +
      report.groups[0]["Total Requests"] +
      " 条";
    const delta = (i) => (values[1][i] - values[0][i]).toFixed(2);
    get("as-bench-note").textContent =
      "并发 2 减并发 1，首枚差 " +
      delta(0) +
      " ms，等锁差 " +
      delta(1) +
      " ms。核对锁内首枚耗时再判断。两侧计时边界不同，这个小样本不用于估计 P99。";
    get("as-reset").hidden = !own;
    get("as-import").textContent =
      "只在当前页面比较。刷新后恢复随附记录，文件不会上传。";
  }
  const picker = get("as-report");
  get("as-open").onclick = () => picker.click();
  picker.onchange = async () => {
    const file = picker.files[0];
    if (!file) return;
    try {
      if (file.size > 1024 * 1024)
        throw Error("请选小于 1 MiB 的 comparison.json。");
      showReport(JSON.parse(await file.text()), true);
    } catch (err) {
      get("as-import").textContent =
        err instanceof SyntaxError || err instanceof TypeError
          ? "未读入。请确认是本课生成的比较文件。"
          : "未读入。" + err.message;
    } finally {
      picker.value = "";
    }
  };
  get("as-reset").onclick = () => showReport(reference, false);
  showReport(reference, false);
  function records() {
    const state = readState();
    const [track, , steps] = tracks[trackId()];
    const lines = [
      "## 昇腾训推实战 · " + track,
      "",
      "当前顺序　" + steps.map(heading).join(" → "),
      "",
    ];
    for (const key of keys) {
      const job = jobs[key];
      lines.push(
        "- [" +
          (state.ascend[key] ? "x" : " ") +
          "] W" +
          job.week +
          "　" +
          job.title,
      );
    }
    return lines;
  }
  function exportWork() {
    const state = readState();
    const steps = tracks[trackId()][2];
    const lines = ["# 训推排障记录", "", ...records(), ""];
    for (const key of keys) {
      const job = jobs[key],
        card = unit(key);
      const entry = card.querySelector("[data-write]").dataset;
      const response = state.responses[entry.entry];
      if (
        !state.ascend[key] &&
        !response &&
        card.hidden &&
        !steps.includes(key)
      )
        continue;
      lines.push(
        "## " + job.title,
        "",
        "[题目与复算入口](https://ethylenec2h4.github.io/token-to-cluster/" +
          route(key) +
          ")",
        "",
        "随附对照（" +
          card.querySelector(".as-case-head span").textContent +
          "）",
        "",
        ...all("[data-asc-result]", card).map((row, i) => {
          const title = all("[data-asc-case]", card)[i].querySelector(
            "span",
          ).textContent;
          return (
            "- " +
            title +
            "　" +
            all("dl div", row)
              .map(
                (item) =>
                  item.querySelector("dt").textContent +
                  " " +
                  item.querySelector("dd").textContent,
              )
              .join("，")
          );
        }),
        "",
        entry.prompt,
        "",
        response || "（还未作答）",
        "",
        "### 自己的复现记录",
        "",
        "- 环境、版本和正确性门槛",
        "- 唯一改动与固定负载",
        "- 观察、分母与单位",
        "- 可能的反例和下一次验证",
        "- 验收条件与回退方式",
        "",
      );
    }
    download(
      "昇腾训推-实战记录.md",
      lines.join("\n"),
      "text/markdown;charset=utf-8",
    );
  }
  for (const button of all("[data-asc-export]")) button.onclick = exportWork;
  return { paint, show, records };
}
