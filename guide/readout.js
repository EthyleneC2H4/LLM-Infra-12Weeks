// Show the same measurements for the supplied pair and for a learner's own files.
// Personal reports stay in this page's memory. Only a written observation is saved.
(() => {
  "use strict";
  const data = JSON.parse(document.getElementById("localdata").textContent);
  const digits = new Intl.NumberFormat("zh-CN", { maximumFractionDigits: 5 });

  function valueAt(result, path, kind) {
    if (kind === "median") {
      // W12 uses each run's P95, then takes the median of three runs at fixed load.
      const runs = result.results?.filter(
        (r) => r.input_tokens === 64 && r.concurrency === 4,
      );
      if (
        runs?.length !== 3 ||
        new Set(runs.map((r) => r.run)).size !== 3 ||
        !runs.every((r) => r.success === 64 && Number.isFinite(r[path]))
      )
        return;
      return runs.map((r) => r[path]).sort((a, b) => a - b)[1];
    }
    return path.split(".").reduce((obj, key) => obj?.[key], result);
  }
  function format(result, [title, path, kind]) {
    const value = valueAt(result, path, kind);
    if (kind === "text" && typeof value === "string" && value.length <= 32)
      return value;
    if (kind === "bool" && typeof value === "boolean")
      return value ? "是" : "否";
    if (
      kind === "shape" &&
      Array.isArray(value) &&
      value.length >= 2 &&
      value.length <= 3 &&
      value.every(Number.isInteger)
    )
      return value.join(" × ");
    if (Number.isFinite(value)) {
      if (kind === "percent" && value >= 0 && value <= 1)
        return digits.format(value * 100) + "%";
      if (kind === "number" || kind === "median")
        return value !== 0 && Math.abs(value) < 0.0001
          ? value.toExponential(2)
          : digits.format(value);
    }
    throw new Error(
      "无法读出「" + title + "」。请使用本周命令生成的完整 JSON。",
    );
  }
  function matches(example, report) {
    if (report?.week !== example.week || !report.params || !report.result)
      return false;
    const params = { ...report.params };
    // The training gate uses a new seed. Match the two runs to one another below.
    if (example.week === 3) {
      if (!Number.isInteger(params.seed) || params.seed !== report.result.seed)
        return false;
      delete params.seed;
    }
    if (example.week === 11) {
      // The initial W11 samples predate the optional request-order argument.
      if (
        JSON.stringify(report.result.output_lengths) !==
        JSON.stringify(example.result.output_lengths)
      )
        return false;
      if (params.lengths == null) delete params.lengths;
    }
    const expected = { ...example.params };
    if (example.week === 3) delete expected.seed;
    return (
      Object.keys(params).length === Object.keys(expected).length &&
      Object.entries(expected).every(([key, v]) => params[key] === v)
    );
  }

  for (const panel of document.querySelectorAll(".readout")) {
    const no = panel.dataset.lab;
    const lab = data.weeks.find((w) => w.no === no).lab;
    const find = (selector) => panel.querySelector(selector);
    const examples = lab.filenames.map((name) =>
      JSON.parse(data.files["examples/w" + no + "/" + name]),
    );
    const picker = find('input[type="file"]'),
      error = find('[role="alert"]'),
      status = find('[role="status"]');
    const reset = find("[data-examples]"),
      importButton = find("[data-import-runs]");

    function show(runs, own) {
      // Prepare every row first. A bad input must not leave a mix of old and new values.
      const body = document.createDocumentFragment();
      for (const metric of lab.metrics) {
        const tr = document.createElement("tr");
        const th = document.createElement("th");
        th.scope = "row";
        th.textContent = metric[0];
        th.title = metric[1];
        tr.append(th);
        for (const run of runs) {
          const td = document.createElement("td");
          td.textContent = format(run.result, metric);
          tr.append(td);
        }
        body.append(tr);
      }
      find("tbody").replaceChildren(body);
      const seed = no === "03" ? " · 种子 " + runs[0].result.seed : "";
      find(".sample-kind").textContent = (own ? "我的结果" : "随附样例") + seed;
      panel.classList.toggle("own-runs", own);
      reset.hidden = !own;
      error.hidden = true;
    }
    function order(reports) {
      if (
        no === "09" &&
        reports.some(
          (r) =>
            r?.week === 9 && r.params?.prompt === 64 && r.params?.new === 8,
        )
      )
        throw new Error(
          "这份长提示报告生成了 8 枚，属于第 7 小时的变式。核心实验两组都生成 5 枚，请使用 w09-base.json 和 w09-p64.json。",
        );
      if (
        no === "06" &&
        reports.some((r) => r?.week === 6 && r.params?.profile === false)
      )
        throw new Error(
          "两组都要开启 CPU 采样。请运行本页命令，选择 w06-t16.json 和 w06-t7.json。",
        );
      const runs = examples.map((example, i) => {
        const run = reports.find((report) => matches(example, report));
        if (!run)
          throw new Error(
            "缺少「" +
              lab.columns[i] +
              "」的结果。请按本周命令运行，再选择 " +
              lab.filenames[i] +
              " 和其余报告。",
          );
        return run;
      });
      for (const key of ["base_steps", "seed"]) {
        if (!runs.every((r) => r.result[key] === runs[0].result[key]))
          throw new Error("基座的种子或训练步数不同。请使用同一基座重新运行。");
      }
      if (
        !runs.every((r) =>
          ["torch", "device", "torch_threads", "arch", "os"].every(
            (k) => r.env?.[k] === runs[0].env?.[k],
          ),
        )
      )
        throw new Error("报告的运行环境不同。请在相同的环境中重跑这几条命令。");
      return runs;
    }
    importButton.onclick = () => picker.click();
    reset.onclick = () => {
      show(examples, false);
      status.textContent = "已恢复随附样例";
      importButton.focus({ preventScroll: true });
    };
    picker.onchange = async () => {
      const files = Array.from(picker.files);
      if (!files.length) return;
      picker.value = "";
      error.hidden = true;
      status.textContent = "";
      try {
        if (files.length !== examples.length)
          throw new Error(
            "请在同一次选择中选中 " + examples.length + " 份 JSON，顺序不限。",
          );
        if (files.some((file) => file.size > 2_000_000))
          throw new Error(
            "所选文件过大。请选择 labs/run.py 生成的 JSON 报告。",
          );
        const reports = await Promise.all(
          files.map(async (file) => JSON.parse(await file.text())),
        );
        show(order(reports), true);
        status.textContent = "已根据实验参数排列你选择的报告。";
        find(".run-table").scrollIntoView({ block: "nearest" });
      } catch (e) {
        error.textContent =
          e instanceof SyntaxError
            ? "文件不是有效的 JSON，请重新选择实验报告。"
            : e.message;
        error.hidden = false;
      }
    };
    show(examples, false);
  }
})();
