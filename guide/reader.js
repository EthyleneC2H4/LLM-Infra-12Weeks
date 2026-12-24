(() => {
  "use strict";
  const get = (id) => document.getElementById(id),
    all = (q, root = document) => Array.from(root.querySelectorAll(q));
  const data = JSON.parse(get("localdata").textContent),
    idFor = (i) => "w" + String(i).padStart(2, "0");
  const key = "llminfra.12weeks.v1";
  let state = { done: {}, notes: {} },
    canSave = true,
    timer,
    active = "home";
  try {
    const prev = JSON.parse(localStorage.getItem(key) || "null");
    if (prev && prev.done && prev.notes) state = prev;
    localStorage.setItem(key, JSON.stringify(state));
  } catch (e) {
    canSave = false;
    get("warning").hidden = false;
  }
  function save() {
    if (canSave)
      try {
        localStorage.setItem(key, JSON.stringify(state));
      } catch (e) {
        canSave = false;
        get("warning").hidden = false;
      }
    if (!canSave)
      all(".storage").forEach(
        (n) => (n.textContent = "当前页暂存，请在关闭前导出周记。"),
      );
  }

  // 周计划和题解共用同一份预测。答题不会替学习者勾选课次。
  state.answers = state.answers || {};
  function paintQuizzes() {
    all("[data-quiz]").forEach((panel) => {
      const key = panel.dataset.quiz;
      const selected = state.answers[key];
      const passed = selected === panel.dataset.correct;
      all("[data-choice]", panel).forEach((button) => {
        const active = button.dataset.choice === selected;
        button.setAttribute("aria-pressed", String(active));
        button.classList.toggle("passed", active && passed);
        button.classList.toggle("missed", active && !passed);
      });
      const notice = panel.querySelector(".feedback");
      notice.hidden = !selected;
      notice.classList.toggle("missed", !passed);
      notice.textContent = passed
        ? "答对了。"
        : selected
        ? "再想一下。" + panel.dataset.hint
        : "";
      panel.querySelector(".reason").hidden = !passed;
      panel.querySelector(".retry").hidden = !selected;
    });
  }
  all("[data-quiz]").forEach((panel) => {
    const q = panel.dataset.quiz;
    all("[data-choice]", panel).forEach((button) => {
      button.onclick = () => {
        state.answers[q] = button.dataset.choice;
        paintQuizzes();
        save();
      };
    });
    panel.querySelector(".retry").onclick = () => {
      delete state.answers[q];
      paintQuizzes();
      save();
      panel.querySelector("[data-choice]").focus({ preventScroll: true });
    };
  });
  paintQuizzes();

  function toast(s) {
    get("toast").textContent = s;
    get("toast").hidden = false;
    clearTimeout(timer);
    timer = setTimeout(() => (get("toast").hidden = true), 2100);
  }
  const letters = ["A", "B", "C", "D"];
  const startlink = get("startlink"),
    startvideo = get("startvideo"),
    initPhase = get("startphase").textContent,
    initDetail = get("startdetail").textContent;
  function progress() {
    let finished = 0,
      next;
    all("[data-check]").forEach(
      (n) => (n.checked = !!state.done[n.dataset.check]),
    );
    all("[data-jump]").forEach((n) =>
      n.classList.toggle("complete", !!state.done[n.dataset.jump]),
    );
    data.weeks.forEach((w, i) => {
      const ident = idFor(i + 1),
        n = letters.filter((k) => state.done[ident + k]).length;
      finished += n;
      get("dot" + ident.slice(1)).textContent =
        n === 4 ? "✓" : n ? n + "/4" : "";
      if (n < 4 && !next)
        next = [i + 1, letters.find((k) => !state.done[ident + k])];
    });
    get("nprogress").textContent = finished + " / 48";
    get("pg").value = finished;
    if (next) {
      const [n, k] = next,
        week = data.weeks[n - 1],
        first = n === 1 && k === "A";
      get("startphase").textContent = first
        ? initPhase
        : "接着学　/　第 " + n + " 周　·　" + k + " 课";
      get("startname").textContent = week.title;
      get("startdetail").textContent = first ? initDetail : week.focus;
      startlink.href = "#" + idFor(n) + (first ? "" : "-" + k);
      startlink.firstChild.nodeValue = first
        ? "进入第 1 周 "
        : "继续 " + k + " 课 ";
      startvideo.hidden = !["A", "B"].includes(k);
      if (!startvideo.hidden) {
        const v = week.video[k === "A" ? 0 : 1][0];
        startvideo.href = v.href;
        startvideo.lastChild.nodeValue = first
          ? " 播放 07:52–22:11"
          : " 打开本课视频";
      }
    } else {
      get("startphase").textContent = "已完成全部 48 个课次";
      get("startname").textContent = "试着独立复现一次";
      get("startdetail").textContent =
        "选一个未用过的输入和并发组合，先预测，再用一页报告解释结果。";
      startlink.href = "#review";
      startlink.firstChild.nodeValue = "结业复盘 ";
      startvideo.hidden = true;
    }
  }
  all("[data-check]").forEach((el) =>
    el.addEventListener("change", () => {
      state.done[el.dataset.check] = el.checked;
      progress();
      save();
    }),
  );
  all("[data-note]").forEach((el) => {
    el.value = state.notes[el.dataset.note] || "";
    el.addEventListener("input", () => {
      state.notes[el.dataset.note] = el.value;
      save();
    });
  });
  all(".export").forEach((b) =>
    b.addEventListener("click", () => {
      const lines = [
        "# 大模型系统 · 学习周记",
        "",
        "当前进度 " + get("nprogress").textContent,
        "",
      ];
      data.weeks.forEach((w, index) => {
        const id = idFor(index + 1);
        lines.push("## " + id.toUpperCase() + " · " + w.title, "");
        letters.forEach((k, i) =>
          lines.push(
            "- [" +
              (state.done[id + k] ? "x" : " ") +
              "] " +
              k +
              " 课 · " +
              ["看片", "精听", "对照实验", "独立题"][i],
          ),
        );
        if (state.answers[id]) {
          const quiz = document.querySelector('[data-quiz="' + id + '"]');
          const option = quiz.querySelector(
            '[data-choice="' + state.answers[id] + '"] span',
          );
          lines.push(
            "",
            quiz.querySelector("h3").textContent,
            "我选择了 " +
              option.textContent +
              "　" +
              (state.answers[id] === quiz.dataset.correct
                ? "已答对"
                : "还需复盘"),
          );
        }
        lines.push("", state.notes[id] || "（本周尚无笔记）", "");
      });
      const blob = new Blob([lines.join("\n")], {
        type: "text/markdown;charset=utf-8",
      });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "LLM-Infra-周记.md";
      document.body.append(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
      toast("已生成含勾选状态的 12 周笔记");
    }),
  );
  function menu(open) {
    document.body.classList.toggle("menu-on", open);
    get("veil").hidden = !open;
    get("menu").setAttribute("aria-expanded", String(open));
  }
  get("menu").onclick = () =>
    menu(!document.body.classList.contains("menu-on"));
  get("veil").onclick = () => menu(false);
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") menu(false);
  });
  window
    .matchMedia("(max-width:850px)")
    .addEventListener("change", () => menu(false));
  const docs = data.docs;
  function go() {
    const [id, place] = (location.hash.slice(1) || "home").split("-");
    active = Object.hasOwn(data.titles, id) ? id : "home";
    all("[data-page]").forEach(
      (el) => (el.hidden = el.dataset.page !== active),
    );
    all(".navitem").forEach((a) => {
      const inAnswers = /^s[0-9]{2}$/.test(active);
      if (a.getAttribute("href") === "#" + (inAnswers ? "solutions" : active))
        a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    });
    menu(false);
    get("crumb").textContent = data.titles[active];
    document.title = data.titles[active] + " · 大模型系统学习手册";
    get("source").href = docs[active] || "weeks/" + active.slice(1) + ".md";
    if (place === "code" && /^s[0-9]{2}$/.test(active)) {
      const details = get("code-" + active);
      details.open = true;
      details.scrollIntoView({ block: "start" });
    } else if (
      place &&
      active.startsWith("w") &&
      (place === "notes" || letters.includes(place))
    ) {
      const elem =
        place === "notes"
          ? get("note" + active)
          : active === "w01" && place === "A"
          ? get("begin")
          : get(active + place);
      if (elem) elem.scrollIntoView({ block: "start" });
    } else window.scrollTo(0, 0);
    const current = document.querySelector(".navitem[aria-current]");
    if (current && window.innerWidth > 850) {
      const r = current.getBoundingClientRect();
      if (r.bottom > window.innerHeight || r.top < 0)
        get("aside").scrollTop += r.top - window.innerHeight / 2;
    }
  }
  window.addEventListener("hashchange", go);
  all('a[href^="#"]').forEach((a) =>
    a.addEventListener("click", (e) => {
      menu(false);
      if (a.hash === location.hash) {
        e.preventDefault();
        go();
      }
    }),
  );
  all("[data-jump]").forEach(
    (b) =>
      (b.onclick = () => {
        const t = b.dataset.jump;
        const h = "#" + t.slice(0, 3) + "-" + t[3];
        if (location.hash === h) go();
        else location.hash = h;
      }),
  );
  all("[data-file]").forEach(
    (a) =>
      (a.onclick = (e) => {
        if (e.metaKey || e.ctrlKey || e.shiftKey) return;
        e.preventDefault();
        get("previewname").textContent = a.dataset.file;
        get("previewbody").textContent = data.files[a.dataset.file] || "";
        get("preview").showModal();
        get("previewbody").parentElement.scrollTop = 0;
      }),
  );
  get("close").onclick = () => get("preview").close();
  all(".copy").forEach((btn) =>
    btn.addEventListener("click", async () => {
      const code = btn.closest(".cmd,.inline-source").querySelector("code");
      try {
        await navigator.clipboard.writeText(code.textContent.trim());
        toast(
          code.classList.contains("language-python")
            ? "完整代码已复制"
            : "命令已复制",
        );
      } catch (e) {
        const r = document.createRange();
        r.selectNodeContents(code);
        const s = window.getSelection();
        s.removeAllRanges();
        s.addRange(r);
        toast("内容已选中，可用系统复制快捷键");
      }
    }),
  );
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
  progress();
  go();
  kv();
  drawTrace();
})();
