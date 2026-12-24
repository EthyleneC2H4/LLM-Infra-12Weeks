// Numerical teaching widgets use only the supplied experiment traces.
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
