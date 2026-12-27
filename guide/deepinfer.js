// No engine or network is involved in this reader. The two points are illustrative.
(() => {
  "use strict";
  const get = (id) => document.getElementById(id);
  const route = get("di-route");
  const stages = Array.from(route.querySelectorAll("button"));
  const notes = Array.from(route.querySelectorAll("li"));
  function show(i) {
    stages.forEach((button, j) =>
      button.setAttribute("aria-pressed", String(i === j)),
    );
    notes.forEach((note, j) => {
      note.hidden = i !== j;
    });
  }
  stages.forEach((button, i) => {
    button.onclick = () => show(i);
    button.onkeydown = (event) => {
      if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key))
        return;
      event.preventDefault();
      const n = stages.length;
      const index =
        event.key === "Home"
          ? 0
          : event.key === "End"
          ? n - 1
          : (i + (event.key === "ArrowLeft" ? n - 1 : 1)) % n;
      show(index);
      stages[index].focus();
    };
  });
  show(0);

  const examples = JSON.parse(get("localdata").textContent)
    .files["examples/deepinfer/teaching.jsonl"].trim()
    .split("\n")
    .map((line) => JSON.parse(line));
  const load = get("di-load"),
    slider = get("di-rate"),
    variable = get("di-varlen");
  const number = new Intl.NumberFormat("zh-CN", { maximumFractionDigits: 3 });
  function calculate() {
    const row = examples.find(
      (item) => item.decode_num_requests === Number(load.value),
    );
    const sps = row.decode_avg_sps,
      k = row.nextn,
      n = row.decode_num_requests,
      cp = row.cp;
    const a = Number(slider.value) / 100;
    const speed = sps * (1 + k * a);
    const full = (sps * n * (1 + k)) / cp;
    const hide = variable.checked;
    slider.disabled = hide;
    slider.setAttribute(
      "aria-valuetext",
      hide ? "变长验证不适用" : slider.value + "%",
    );
    get("di-pct").textContent = hide ? "不适用" : slider.value + "%";
    get("di-full").textContent = number.format(full);
    get("di-speed").textContent = hide ? "—" : number.format(speed);
    get("di-tps").textContent = hide ? "—" : number.format((speed * n) / cp);
    get("di-calc-info").textContent = hide
      ? "变长验证不能再乘固定的接受率因子。左侧只保留原始满接受口径，尚未测量变长模式的实际步速。"
      : "单位为 token/s。每步平均输出 1 + " +
        k +
        " × " +
        a +
        " = " +
        number.format(1 + k * a) +
        " 枚。把每用户速度乘 " +
        n +
        " 再除以 CP=" +
        cp +
        "，得到每卡估算值。";
  }
  load.onchange = slider.oninput = variable.onchange = calculate;
  calculate();
})();
