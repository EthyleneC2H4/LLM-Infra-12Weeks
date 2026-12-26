// Numerical teaching widgets use only the supplied experiment traces.
function setupWarmup(data, save) {
  "use strict";
  const get = (id) => document.getElementById(id);
  // The example, the exercise and the highlighted output share the same run.
  const sample = JSON.parse(data.files["examples/w01/w01-base.json"]).result;
  const exercise = get("label-exercise");
  const labels = get("shift-labels"),
    target = get("shift-target"),
    shape = get("shift-shape");
  const feedback = get("shift-feedback");
  const normalize = (text) => text.normalize("NFKC").replace(/\s+/g, "");
  get("label-record").textContent = sample.record;
  get("shift-hint").textContent =
    sample.input_shape[0] + " 条样本，词表 " + sample.vocab.length + " 项";
  function alignment(value) {
    const grid = get("alignment");
    grid.replaceChildren();
    const row = (title, values) => {
      const heading = document.createElement("b");
      heading.textContent = title;
      grid.append(heading);
      for (let i = 0; i < sample.x.length; i++) {
        const cell = document.createElement("span");
        cell.textContent = values[i] ?? "?";
        if (i === sample.first_answer_index) cell.className = "at-equals";
        grid.append(cell);
      }
    };
    row(
      "位置",
      Array.from(sample.x, (_, i) => i),
    );
    row("输入", sample.x);
    row("标签", value);
  }
  function redraw(value) {
    feedback.hidden = true;
    get("shift-next").hidden = true;
    exercise.querySelector("[type=submit]").hidden = false;
    for (const field of [labels, target, shape])
      field.removeAttribute("aria-invalid");
    alignment(value);
  }
  function persist(checked, passed) {
    save(
      {
        labels: labels.value,
        target: target.value,
        shape: shape.value,
        checked,
      },
      passed,
    );
  }
  exercise.addEventListener("input", () => {
    redraw(normalize(labels.value));
    persist(false, false);
  });
  exercise.addEventListener("reset", () => {
    redraw("");
    save({}, false);
    labels.focus();
  });
  function check() {
    const row = normalize(labels.value);
    const guess = normalize(target.value);
    const dims = shape.value
      .normalize("NFKC")
      .trim()
      .replace(/^\[([^\]]*)\]$|^\(([^)]*)\)$/, "$1$2")
      .trim()
      .split(/\s*[,xX×]\s*|\s+/)
      .map(Number);
    const mismatch = Array.from(sample.y).findIndex((ch, i) => row[i] !== ch);
    const messages = [];
    function warn(field, message) {
      field.setAttribute("aria-invalid", "true");
      messages.push(message);
    }
    if (row.length !== sample.y.length)
      warn(labels, "标签要和输入一样长，结束符也算一个位置。");
    else if (mismatch >= 0)
      warn(labels, "再看下标 " + mismatch + "，目标取原文中它右边的字符。");
    if (guess !== sample.y[sample.first_answer_index])
      warn(target, "等号下方要预测答案的第一位。");
    if (dims.join(",") !== sample.logits_shape.join(","))
      warn(shape, "按批大小、输入位置数、词表大小依次填入三个数字。");
    feedback.classList.toggle("correct", !messages.length);
    feedback.textContent =
      messages.join(" ") ||
      "全部正确。输入去掉末字符，标签去掉首字符，十个位置各预测一次。";
    feedback.hidden = false;
    get("shift-next").hidden = messages.length > 0;
    exercise.querySelector("[type=submit]").hidden = !messages.length;
    return !messages.length;
  }
  exercise.onsubmit = (event) => {
    event.preventDefault();
    const passed = check();
    persist(true, passed);
    if (passed) get("shift-next").focus({ preventScroll: true });
    feedback.scrollIntoView({ block: "nearest" });
  };
  return (draft) => {
    if (get("labels").open) return;
    labels.value = draft.labels || "";
    target.value = draft.target || "";
    shape.value = draft.shape || "";
    redraw(normalize(labels.value));
    if (draft.checked) check();
  };
}
(() => {
  "use strict";
  const get = (id) => document.getElementById(id);
  const data = JSON.parse(get("localdata").textContent);
  function quantity(n) {
    const units = ["B", "KiB", "MiB", "GiB", "TiB"];
    let i = 0;
    while (n >= 1024 && i < 4) {
      i++;
      n /= 1024;
    }
    return (
      n.toLocaleString("en-US", { maximumFractionDigits: 3 }) + " " + units[i]
    );
  }
  function kv() {
    const [layers, dim, defaultHeads] = get("kv-model")
      .value.split(",")
      .map(Number);
    const h = Number(get("kv-heads").value),
      bytes = Number(get("kv-width").value),
      n = 2 ** Number(get("kv-len").value),
      count = Number(get("kv-count").value);
    const per = 2 * layers * h * dim * bytes;
    get("kv-len-tag").textContent = n.toLocaleString("en-US") + " token";
    get("kv-count-tag").textContent = count + " 条";
    get("kv-len").setAttribute(
      "aria-valuetext",
      n.toLocaleString("en-US") + " token",
    );
    get("per").textContent = quantity(per);
    get("single").textContent = quantity(per * n);
    get("sum").textContent = quantity(per * n * count);
    get("kv-note").textContent =
      (h === defaultHeads
        ? "当前为默认头数。"
        : "已改变头数，此时为对照假设。") +
      "只计 K、V 张量，假设无前缀共享、滑窗或分页空洞，未计缩放因子。";
  }
  get("kv-model").addEventListener("change", () => {
    const heads = get("kv-heads"),
      qwen = get("kv-model").value.startsWith("24,");
    heads.replaceChildren(
      ...(qwen ? [1, 2, 7, 14] : [1, 2, 4, 8, 16, 32]).map(
        (v) => new Option(String(v), String(v)),
      ),
    );
    heads.value = qwen ? "2" : "8";
    kv();
  });
  ["kv-len", "kv-count", "kv-width", "kv-heads"].forEach(
    (k) => (get(k).oninput = kv),
  );
  const tick = get("tick"),
    order = get("order");
  order.onchange = () => {
    tick.value = "2";
    drawTrace();
  };
  function drawTrace() {
    const sorted = order.value === "sorted";
    const demo = sorted ? data.sortedTrace : data.trace;
    const plots = [demo.static, demo.continuous];
    const lastTick = Math.max(...plots.map((p) => p.ticks));
    tick.max = String(lastTick);
    const n = Number(tick.value);
    get("tick-label").textContent = n;
    tick.setAttribute("aria-valuetext", "第 " + n + " 轮");
    get("stepback").disabled = n <= 1;
    get("stepforth").disabled = n >= lastTick;
    plots.forEach((p, i) => {
      const host = get("trace-" + (i ? "b" : "a")),
        cap = document.createElement("b");
      cap.textContent =
        (i ? "连续批处理" : "固定批处理") +
        "　" +
        p.ticks +
        " 轮　·　槽位利用率 " +
        (100 * p.slot_utilization).toFixed(1) +
        "%";
      const group = document.createElement("div");
      group.className = "lanes";
      group.append(cap);
      const a = document.createElement("div"),
        b = document.createElement("div");
      const slot = [null, null];
      for (let t = 1; t <= lastTick; t++) {
        let running = p.trace[t - 1] || "";
        for (let idx = 0; idx < 2; idx++)
          if (!running.includes(slot[idx] || "!")) slot[idx] = null;
        for (const job of running)
          if (!slot.includes(job)) slot[slot.indexOf(null)] = job;
        [a, b].forEach((row, j) => {
          const cell = document.createElement("span");
          cell.className =
            (slot[j] ? "busy" : "empty") + (n === t ? " live" : "");
          cell.textContent = slot[j] || "·";
          cell.setAttribute(
            "aria-label",
            "第" + t + "轮，槽位" + (j + 1) + "，" + (slot[j] || "空闲"),
          );
          row.append(cell);
        });
      }
      group.style.setProperty("--ticks", lastTick);
      group.append(a, b);
      host.replaceChildren(group);
    });
    get("trace-observation").textContent =
      "第 " +
      n +
      " 轮，固定批处理运行 " +
      (plots[0].trace[n - 1] || "无") +
      "。" +
      (n <= plots[1].ticks
        ? "连续批处理运行 " + plots[1].trace[n - 1] + "。"
        : "连续批处理已结束。") +
      (sorted
        ? "两批短请求各自同时结束，两种策略的时间线相同。"
        : n === 2
        ? "B 已完成，连续策略让 C 补位。"
        : "");
  }
  tick.oninput = drawTrace;
  get("stepback").onclick = () => {
    tick.stepDown();
    drawTrace();
  };
  get("stepforth").onclick = () => {
    tick.stepUp();
    drawTrace();
  };
  kv();
  drawTrace();
})();
