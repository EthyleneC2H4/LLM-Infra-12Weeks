// The reader uses no server. Lesson completion, predictions, clips and notes are independent.
(() => {
  "use strict";
  const get = (id) => document.getElementById(id);
  const all = (selector, root = document) =>
    Array.from(root.querySelectorAll(selector));
  const one = (selector, root = document) => root.querySelector(selector);
  const data = JSON.parse(get("localdata").textContent);
  const weeks = data.weeks,
    clips = data.clips;
  const weekIds = weeks.map((week) => "w" + week.no);
  const letters = ["A", "B", "C", "D"];
  const labels = ["看片", "精听", "实验", "独立题"];
  const mobile = matchMedia("(max-width: 60em)");
  const prefersDark = matchMedia("(prefers-color-scheme: dark)");
  let active = "home",
    editing = null,
    toastTimer;
  const { project, legacy } = data;
  const storageKey = project.slug + ".progress.v1";
  const themeKey = project.slug + ".theme";

  // Playback happens on the original site. Store only times the learner enters.
  const diWeeks = weeks.filter((w) => w.deepinfer).map((w) => "w" + w.no);
  const clipsById = new Map(
    [...clips, ...data.diClips, ...data.qwenClips].map((c) => [c.id, c]),
  );
  const coreLesson = (c) => c.lesson === "A" || c.lesson === "B";
  const introTimes = { 1: 472, 4: 1331, 6: 2093 };
  function segmentAt(stop) {
    if (stop === undefined) return null;
    return stop < introTimes[4] ? 1 : stop < introTimes[6] ? 4 : 6;
  }
  const clipStart = (clip) =>
    parseInt(new URL(clip.href).searchParams.get("t") || "0", 10);
  const validTime = (clip, seconds) =>
    clip &&
    Number.isInteger(seconds) &&
    seconds >= clipStart(clip) &&
    seconds < clipStart(clip) + clip.seconds;
  function printTime(seconds) {
    const hours = Math.floor(seconds / 3600);
    const two = (n) => String(n).padStart(2, "0");
    return (
      (hours ? hours + ":" : "") +
      two(Math.floor(seconds / 60) % 60) +
      ":" +
      two(seconds % 60)
    );
  }
  function readTime(value) {
    const parts = value.trim().replaceAll("：", ":").split(":");
    if (
      parts.length < 2 ||
      parts.length > 3 ||
      parts.some((part) => !/^\d{1,3}$/.test(part))
    )
      return NaN;
    if (parts.slice(1).some((part) => Number(part) >= 60)) return NaN;
    return parts.reduce((total, n) => total * 60 + Number(n), 0);
  }
  function playback(clip) {
    const stamp = state.stops[clip.id];
    if (stamp === undefined) return clip.href;
    const url = new URL(clip.href);
    url.searchParams.set("t", stamp + (clip.lesson === "DeepInfer" ? "" : "s"));
    return url.href;
  }
  function resumeClip() {
    // A deliberate first-lesson bookmark can be newer than a saved playback time.
    if (
      state.warmup.preferred &&
      state.warmup.step &&
      !state.done.w01A &&
      !state.seen[clips[0].id]
    )
      return;
    const id = Object.keys(state.stops)
      .reverse()
      .find((key) => {
        const c = clipsById.get(key);
        return (
          c &&
          coreLesson(c) &&
          !state.done[c.week + c.lesson] &&
          !state.seen[key]
        );
      });
    return clipsById.get(id);
  }

  // The schedule and lesson share a question key. Weekly notes remain a separate document.
  const questions = new Map();
  for (const week of weekIds) {
    const triggers = all("[data-entry], [data-task]", get(week));
    triggers.push(
      ...all(
        '#review [data-write="' +
          week +
          '"], #deepinfer [data-write="' +
          week +
          '"], #qwen [data-write="' +
          week +
          '"], #ascend [data-write="' +
          week +
          '"], #frontier [data-write="' +
          week +
          '"]',
      ),
    );
    for (const trigger of triggers) {
      const d = trigger.dataset;
      const clip = clipsById.get(d.task);
      const key = d.entry || d.task;
      questions.set(key, {
        key,
        week,
        clip,
        title: clip?.task || d.topic,
        prompt: clip?.prompt || d.prompt,
        feedback: clip?.explanation || d.feedback,
      });
    }
  }
  const fields = [
    "done",
    "notes",
    "answers",
    "seen",
    "stops",
    "warmup",
    "responses",
    "hours",
    "deepinfer",
    "diAnswers",
    "qwen",
    "reviewTags",
    "papers",
    "ascend",
  ];
  const validKeys = {
    done: new Set(weekIds.flatMap((id) => letters.map((k) => id + k))),
    stops: new Set(clipsById.keys()),
    notes: new Set(weekIds),
    answers: new Set(weekIds),
    seen: new Set(clipsById.keys()),
    deepinfer: new Set(diWeeks),
    diAnswers: new Set(data.diClips.map((clip) => clip.id)),
    qwen: new Set(["1", "2", "3", "4"]),
    reviewTags: new Set(Object.keys(data.concepts)),
    papers: new Set(Object.keys(data.papers)),
    ascend: new Set(["track", ...Object.keys(data.ascend.jobs)]),
    warmup: new Set([
      "labels",
      "shape",
      "target",
      "checked",
      "step",
      "preferred",
    ]),
    responses: new Set(questions.keys()),
    hours: new Set(weekIds),
  };
  const empty = () => ({
    done: {},
    notes: {},
    answers: {},
    seen: {},
    stops: {},
    warmup: {},
    responses: {},
    hours: {},
    deepinfer: {},
    diAnswers: {},
    qwen: {},
    reviewTags: {},
    papers: {},
    ascend: {},
  });
  function validWarmup(key, value) {
    if (key === "checked" || key === "preferred")
      return typeof value === "boolean";
    if (key === "step")
      return Number.isInteger(value) && value >= 1 && value <= 6;
    return (
      typeof value === "string" &&
      value.length <= { labels: 48, shape: 32, target: 1 }[key]
    );
  }
  function readState(value, strict = false) {
    if (!value || typeof value !== "object" || !value.done || !value.notes)
      throw new Error("无法识别进度文件");
    const safe = empty();
    for (const field of fields) {
      const bucket = value[field] ?? {};
      if (typeof bucket !== "object" || Array.isArray(bucket))
        throw new Error("记录格式有误");
      for (const [key, v] of Object.entries(bucket)) {
        const valid =
          validKeys[field].has(key) &&
          (field === "ascend" && key === "track"
            ? typeof v === "string" && Object.hasOwn(data.ascend.tracks, v)
            : field === "hours"
            ? [6, 7, 8].includes(v)
            : field === "warmup"
            ? validWarmup(key, v)
            : field === "notes" || field === "responses"
            ? typeof v === "string"
            : field === "answers" || field === "diAnswers"
            ? ["A", "B", "C"].includes(v)
            : field === "stops"
            ? validTime(clipsById.get(key), v)
            : typeof v === "boolean");
        if (valid) safe[field][key] = v;
        else if (strict) throw new Error("备份中有无法匹配的周次或记录");
      }
    }
    return safe;
  }
  function readLatest() {
    // The old record stays intact. The first edit writes to the new namespace.
    const text =
      localStorage.getItem(storageKey) ?? localStorage.getItem(legacy.progress);
    return text === null ? empty() : readState(JSON.parse(text));
  }
  function toast(message) {
    const t = get("toast");
    t.textContent = message;
    t.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => (t.hidden = true), 2500);
  }
  let canSave = true,
    state = empty();
  try {
    state = readLatest();
    // Test availability without rewriting the user's data.
    const probe = storageKey + ".probe";
    localStorage.setItem(probe, "1");
    localStorage.removeItem(probe);
  } catch {
    canSave = false;
  }
  function showSaveStatus() {
    get("warning").hidden = canSave;
    const msg = canSave ? "已保存在当前浏览器" : "当前仅暂存，关闭前请导出备份";
    for (const item of all(".storage")) item.textContent = msg;
    get("storage-footer").textContent = canSave
      ? "学习记录仅保存在当前浏览器"
      : msg;
  }
  function writeState() {
    if (canSave) {
      try {
        localStorage.setItem(storageKey, JSON.stringify(state));
      } catch {
        canSave = false;
      }
    }
    showSaveStatus();
  }
  function latestBeforeEdit() {
    // Another tab may have just written another week. Only apply this specific edit.
    if (canSave) {
      try {
        state = readLatest();
      } catch {
        canSave = false;
      }
    }
  }
  function change(field, key, value) {
    latestBeforeEdit();
    if (field === "stops") {
      delete state.stops[key]; // reinserting records the newest stop
      if (value !== null) {
        delete state.seen[key];
        if (coreLesson(clipsById.get(key))) delete state.warmup.preferred;
      }
    }
    if (field === "warmup" && key === "step")
      state.warmup.preferred = value !== null;
    if (field === "seen" && value) {
      delete state.stops[key];
      if (key === clips[0].id) delete state.warmup.preferred;
    }
    if (value === null) delete state[field][key];
    else state[field][key] = value;
    writeState();
  }
  window.addEventListener("storage", (event) => {
    if (event.key !== storageKey || !event.newValue || !canSave) return;
    try {
      state = readLatest();
      renderState();
    } catch {
      canSave = false;
      showSaveStatus();
    }
  });
  function setTheme(dark) {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    const next = dark ? "切换浅色模式" : "切换深色模式";
    get("theme").title = next;
    get("theme").setAttribute("aria-label", next);
  }
  let theme;
  try {
    theme =
      localStorage.getItem(themeKey) ?? localStorage.getItem(legacy.theme);
  } catch {}
  setTheme(theme ? theme === "dark" : prefersDark.matches);
  get("theme").onclick = () => {
    const dark = document.documentElement.dataset.theme !== "dark";
    setTheme(dark);
    theme = dark ? "dark" : "light";
    try {
      localStorage.setItem(themeKey, theme);
    } catch {}
  };
  prefersDark.addEventListener("change", () => {
    if (!theme) setTheme(prefersDark.matches);
  });

  function paintQuizzes() {
    for (const panel of all("[data-quiz]")) {
      const selected = state.answers[panel.dataset.quiz];
      const passed = selected === panel.dataset.correct;
      for (const button of all("[data-choice]", panel)) {
        const picked = selected === button.dataset.choice;
        button.setAttribute("aria-pressed", String(picked));
        button.classList.toggle("passed", picked && passed);
        button.classList.toggle("missed", picked && !passed);
      }
      const notice = one(".feedback", panel);
      notice.hidden = !selected;
      notice.classList.toggle("missed", !passed);
      notice.textContent = passed
        ? "答对了。"
        : selected
        ? "再想一下。" + panel.dataset.hint
        : "";
      one(".reason", panel).hidden = !passed;
      one(".retry", panel).hidden = !selected;
    }
  }
  for (const panel of all("[data-quiz]")) {
    const q = panel.dataset.quiz;
    for (const btn of all("[data-choice]", panel)) {
      btn.onclick = () => {
        change("answers", q, btn.dataset.choice);
        paintQuizzes();
      };
    }
    one(".retry", panel).onclick = () => {
      change("answers", q, null);
      paintQuizzes();
      const first = one("[data-choice]", panel);
      first.focus({ preventScroll: true });
      first.scrollIntoView({ block: "nearest" });
    };
  }

  function updateStart(next) {
    const start = get("startlink"),
      watch = get("startvideo");
    const paused = resumeClip();
    const primary = one("span", start),
      secondary = one("span", watch);
    const phase = get("startphase"),
      clock = get("starttime");
    const title = get("startname"),
      desc = get("startdetail");
    if (!next) {
      phase.textContent = "已完成全部 48 课";
      clock.textContent = "";
      title.textContent = "用一次独立复现检验所学";
      desc.textContent =
        "选一个没测过的输入长度和并发组合，先预测，再用一页报告解释结果。";
      start.href = "#review";
      primary.textContent = "结业复盘";
      watch.hidden = true;
    } else {
      const { id, week, letter } = next;
      const first = id === "w01" && letter === "A";
      const candidates = clips.filter(
        (v) => v.week === id && v.lesson === letter,
      );
      const video = paused || candidates.find((v) => !state.seen[v.id]);
      const intro = first && !paused && video === clips[0];
      const step = intro ? state.warmup.step : null;
      const kickoff = intro && !step;
      const recap = candidates.length && !video;
      const section = letters.indexOf(letter);
      phase.textContent = "第 " + Number(week.no) + " 周 · " + letter + " 课";
      clock.textContent = kickoff
        ? "前 45 分钟"
        : labels[section] + " " + week.minutes[section] + " 分钟";
      title.textContent = week.title;
      desc.textContent = kickoff
        ? "先看 14 分钟视频，试着预测下一个字符，再用小实验核对。"
        : candidates.length && !video
        ? "本课视频已看完。合上视频，试着回答本课问题。"
        : letter === "D"
        ? "独立完成 " + id + "，再用公开样例验证自己的思路。"
        : letter === "C"
        ? "对照实验目标　" + week.outcome
        : week.focus;
      if (paused)
        desc.textContent =
          "上次停在 " +
          paused.name +
          " 的 " +
          printTime(state.stops[paused.id]) +
          "。";
      start.href = "#" + id + "-" + letter;
      primary.textContent = kickoff ? "开始第一课" : "继续 " + letter + " 课";
      watch.hidden = !video;
      if (video) {
        watch.href = playback(video);
        secondary.textContent = paused
          ? "续播 " + printTime(state.stops[video.id])
          : kickoff
          ? "播放 07:52–22:11"
          : "播放本段视频";
        watch.title = video.name + "　" + video.span;
      }
      if (step) {
        const titles = [
          "看视频，找出输入和目标",
          "补全下一词标签",
          "运行第一次实验",
          "对照损失和生成",
          "写两句复述",
          "从 34:53 接着看",
        ];
        start.href = "#w01-step" + step;
        primary.textContent = "继续学习";
        desc.textContent = titles[step - 1] + "。";
        clock.textContent =
          step === 6 ? "后 45 分钟" : "前 45 分钟 · 第 " + step + "/5 步";
        const startTime = introTimes[step];
        watch.hidden = !startTime;
        if (startTime) {
          watch.href = atSecond(video, startTime);
          secondary.textContent = "播放 " + printTime(startTime) + " 起";
        }
      } else if (paused === clips[0]) {
        start.href = "#w01-step" + segmentAt(state.stops[paused.id]);
      } else if (recap) {
        start.href = "#" + id + "-task" + letter;
        primary.textContent = "复述并完成 " + letter + " 课";
      } else if (video && (paused || video !== candidates[0])) {
        start.href = "#" + video.route.replace("-q", "-v");
        if (!paused) desc.textContent = "接着看 " + video.name + "。";
      }
    }
    for (const link of all("[data-current]"))
      link.href = start.getAttribute("href");
  }
  function atSecond(clip, seconds) {
    const url = new URL(clip.href);
    url.searchParams.set("t", seconds + "s");
    return url.href;
  }
  function paintPlace() {
    for (const button of all("[data-place]")) {
      const chosen =
        Number(button.dataset.place) === state.warmup.step && !resumeClip();
      button.setAttribute("aria-pressed", String(chosen));
      button.title = chosen ? "取消这个续学位置" : "下次从这里继续";
    }
    const clip = clips[0];
    const stop = state.warmup.preferred ? undefined : state.stops[clip.id];
    const segment = segmentAt(stop);
    for (const step of [1, 4]) {
      const row = get("w01-step" + step);
      const link = one(".intro-media a", row);
      const current = segment === step;
      const from = current ? stop : introTimes[step];
      const until = step === 1 ? introTimes[4] : introTimes[6];
      link.href = atSecond(clip, from);
      one("span", link).textContent =
        (current ? "续播 " : step === 1 ? "播放 " : "续看 ") +
        printTime(from) +
        "–" +
        printTime(until);
      one("[data-intro-stamp] span", row).textContent = current
        ? "修改停点"
        : "记录停点";
    }
    const last = one("#w01 .video-link");
    const at = segment === 6 ? stop : introTimes[6];
    last.href = atSecond(clip, at);
    one(".timing", last).textContent = printTime(at) + "–42:13";
  }
  const restoreWarmup = setupWarmup(data, (draft, passed) => {
    latestBeforeEdit();
    state.warmup = { ...draft, step: passed ? 3 : 2, preferred: true };
    writeState();
    paintPlace();
  });
  get("labels").addEventListener("close", () => progress());
  for (const button of all("[data-place]")) {
    button.onclick = () => {
      const step = Number(button.dataset.place);
      const clear = button.getAttribute("aria-pressed") === "true";
      change("warmup", "step", clear ? null : step);
      paintPlace();
      progress();
      toast(
        clear
          ? "已取消续学位置"
          : !canSave
          ? "只在当前页面暂存"
          : state.done.w01A || state.seen[clips[0].id]
          ? "保留本页书签，首页继续未完成的内容"
          : "已记下位置，可从首页继续",
      );
    };
  }
  // An extra hour does not add a required lesson or change previous checkmarks.
  function showPlan(next) {
    const home = get("week-plan");
    home.hidden = !next;
    for (const picker of all("[data-hours]")) {
      const onHome = picker.dataset.hours === "home";
      const week = onHome
        ? next?.week
        : weeks[weekIds.indexOf(picker.dataset.hours)];
      if (!week) continue;
      const id = "w" + week.no;
      const hours = state.hours[id] || 6;
      const extension = week.deepinfer
        ? "#deepinfer-" + week.no
        : "#" + id + "-extra";
      picker.dataset.weekId = id;
      for (const button of all("[data-budget]", picker)) {
        button.setAttribute(
          "aria-pressed",
          String(Number(button.dataset.budget) === hours),
        );
      }
      if (onHome) {
        const target = week.no === "01" ? null : week.ascend;
        get("plan-ascend").href = target ? "#ascend-" + target.id : "#ascend";
        one("span", get("plan-ascend")).textContent = target
          ? "昇腾 · " + target.label
          : "昇腾训推实战";
        get("plan-figure").href = "#w" + week.no + "-figure";
        get("plan-title").textContent = "第 " + Number(week.no) + " 周安排";
        for (const link of all("[data-slot]", home)) {
          const slot = link.dataset.slot;
          const index = letters.indexOf(slot);
          link.href = "#" + id + "-" + slot;
          if (slot === "extra") {
            link.href = extension;
            one("span", link).textContent = week.deepinfer
              ? "DeepInfer"
              : "进阶追问";
          }
          link.hidden =
            (slot === "transfer" && hours < 7) ||
            (slot === "extra" && hours < 8);
          if (index >= 0) {
            one("small", link).textContent = week.minutes[index] + " 分";
            link.classList.toggle("finished", !!state.done[id + slot]);
          }
          if (slot === next.letter) link.setAttribute("aria-current", "step");
          else link.removeAttribute("aria-current");
        }
        get("plan-hint").textContent =
          hours === 6
            ? "本周交付　" + week.outcome
            : "变式练习　" +
              week.transfer +
              (hours === 8 ? "　·　进阶追问　" + week.extra : "");
      } else {
        const page = get(id);
        for (const link of all("[data-option]", page))
          link.hidden = Number(link.dataset.option) > hours;
        const nextLink = one(".advance", get(id + "-finish"));
        nextLink.href = "#" + id + (hours > 6 ? "-transfer" : "-notes");
        nextLink.firstChild.textContent =
          hours > 6 ? "进入第 7 小时 · 变式练习 " : "整理本周笔记 ";
        one(".trial-links a:last-child", page).href =
          hours === 8 ? extension : "#" + id + "-notes";
        one(".trial-links a:last-child", page).lastChild.textContent =
          hours === 8
            ? week.deepinfer
              ? "学 DeepInfer"
              : "继续第 8 小时"
            : "本周笔记";
      }
    }
  }
  for (const button of all("[data-budget]")) {
    button.onclick = () => {
      const id = button.closest("[data-hours]").dataset.weekId;
      const hours = Number(button.dataset.budget);
      change("hours", id, hours);
      progress();
      if (!canSave) toast("本周时长仅在当前页面暂存");
    };
  }
  const diQuestions = all("[data-di-question]");
  function paintDeepInfer() {
    const passed = new Set();
    for (const panel of diQuestions) {
      const selected = state.diAnswers[panel.dataset.diQuestion];
      const notice = one(".di-feedback", panel);
      for (const button of all("[data-di-choice]", panel)) {
        const picked = selected === button.dataset.diChoice;
        button.setAttribute("aria-pressed", String(picked));
        if (picked) {
          const correct = button.dataset.correct === "true";
          if (correct) passed.add(panel.dataset.diQuestion);
          notice.classList.toggle("missed", !correct);
          notice.textContent =
            (correct ? "答对了。" : "再试一次。") + button.dataset.message;
        }
      }
      if (!selected) notice.textContent = "";
      one(".di-rerun", panel).hidden = !selected;
    }
    get("di-drills").textContent =
      "已答 " +
      Object.keys(state.diAnswers).length +
      " / " +
      diQuestions.length;
    const pending = diWeeks.filter((w) => !state.deepinfer[w]);
    const stopped = Object.keys(state.stops)
      .reverse()
      .map((k) => clipsById.get(k))
      .find(
        (c) =>
          c?.lesson === "DeepInfer" &&
          pending.includes(c.week) &&
          !state.seen[c.id],
      );
    const started = data.diClips.find(
      (c) =>
        pending.includes(c.week) && (state.seen[c.id] || state.diAnswers[c.id]),
    );
    const next = stopped?.week || started?.week || pending[0];
    for (const box of all("[data-di-check]"))
      box.checked = !!state.deepinfer[box.dataset.diCheck];
    for (const a of all("[data-di-link]")) {
      const id = a.dataset.diLink;
      a.classList.toggle("finished", !!state.deepinfer[id]);
      if (next === id) a.setAttribute("aria-current", "step");
      else a.removeAttribute("aria-current");
    }
    const total = diWeeks.length;
    get("di-count").textContent =
      "已完成 " + (total - pending.length) + " / " + total;
    const resume = get("di-resume");
    const firstVisit =
      total === pending.length &&
      !stopped &&
      !started &&
      !diWeeks.some((w) => state.responses[w + "-deepinfer"]);
    get("di-setup-link").hidden = firstVisit;
    if (firstVisit) {
      resume.href = "#deepinfer-start";
      one("span", resume).textContent = "从本机上手";
      return;
    }
    const lesson = data.diClips.filter((c) => c.week === next);
    const practice = lesson.find(
      (c) => !passed.has(c.id) && (state.seen[c.id] || state.diAnswers[c.id]),
    );
    const unstarted = lesson.find((c) => !passed.has(c.id));
    function suggest(place, label) {
      resume.href = "#deepinfer-" + place;
      one("span", resume).textContent = label;
    }
    if (!next) {
      suggest("finish", "完成专题验收");
    } else if (stopped) {
      const to =
        stopped === lesson[0] ? next.slice(1) : "watch" + stopped.start;
      suggest(
        to,
        "续看 " + printTime(state.stops[stopped.id]) + " · " + stopped.name,
      );
    } else if (practice) {
      suggest(
        "lab" + practice.start,
        (state.diAnswers[practice.id] ? "再试一次 · " : "接着练 · ") +
          practice.name,
      );
    } else if (!unstarted) {
      suggest(
        "recall" + next.slice(1),
        "回到 " + next.toUpperCase() + " 闭卷练习",
      );
    } else if (unstarted !== lesson[0]) {
      suggest("watch" + unstarted.start, "继续看 · " + unstarted.name);
    } else {
      suggest(
        next.slice(1),
        "进入 " +
          next.toUpperCase() +
          " · " +
          weeks[weekIds.indexOf(next)].deepinfer,
      );
    }
  }
  for (const panel of diQuestions) {
    const key = panel.dataset.diQuestion;
    for (const button of all("[data-di-choice]", panel)) {
      button.onclick = () => {
        change("diAnswers", key, button.dataset.diChoice);
        paintDeepInfer();
      };
    }
    one("[data-di-retry]", panel).onclick = () => {
      change("diAnswers", key, null);
      get("deepinfer-result" + clipsById.get(key).start).open = false;
      paintDeepInfer();
      one("[data-di-choice]", panel).focus({ preventScroll: true });
    };
  }
  for (const box of all("[data-di-check]"))
    box.onchange = () => {
      change("deepinfer", box.dataset.diCheck, box.checked);
      paintDeepInfer();
    };
  function paintQwen() {
    const units = all("[data-q-done]");
    const pending = units.filter((box) => !state.qwen[box.dataset.qDone]);
    const stopped = Object.keys(state.stops)
      .reverse()
      .map((k) => clipsById.get(k))
      .find((c) => c?.lesson === "Qwen" && !state.qwen[c.unit]);
    const started = data.qwenClips.find(
      (c) => state.seen[c.id] && !state.qwen[c.unit],
    );
    const next = stopped?.unit || started?.unit || pending[0]?.dataset.qDone;
    for (const box of units) {
      const no = box.dataset.qDone;
      box.checked = !!state.qwen[no];
      const link = one('[data-q-jump="' + no + '"]');
      link.classList.toggle("finished", box.checked);
      if (no === next) link.setAttribute("aria-current", "step");
      else link.removeAttribute("aria-current");
    }
    get("q-progress").textContent =
      units.length - pending.length + " / " + units.length + " 周";
    const action = get("q-next");
    const missing = data.qwenClips.find(
      (c) => c.unit === next && !state.seen[c.id],
    );
    const first = pending.length === units.length && !started && !stopped;
    get("q-prep").hidden = first;
    const jump = (key, text) => {
      action.href = "#qwen-" + key;
      one("span", action).textContent = text;
    };
    if (first) jump("start", "从第一条工单开始");
    else if (stopped)
      jump(
        "watch" + stopped.id,
        "续看第 " + next + " 周 · " + printTime(state.stops[stopped.id]),
      );
    else if (!next) jump("board", "完成最终验收");
    else if (!missing) jump("do" + next, "继续第 " + next + " 周实验");
    else if (started) jump("watch" + missing.id, "继续第 " + next + " 周视频");
    else jump(next, "进入第 " + next + " 周");
  }
  for (const box of all("[data-q-done]"))
    box.onchange = () => {
      change("qwen", box.dataset.qDone, box.checked);
      paintQwen();
    };
  // Keep each reading independent of core lesson and video progress.
  const paperKeys = Object.keys(data.papers);
  function paintPapers() {
    const open = paperKeys.filter((id) => !state.papers[id]);
    for (const box of all("[data-frontier-check]")) {
      box.checked = !!state.papers[box.dataset.frontierCheck];
    }
    for (const a of all("[data-frontier-link]")) {
      const done = !!state.papers[a.dataset.frontierLink];
      a.classList.toggle("finished", done);
      a.setAttribute(
        "aria-label",
        a.textContent.trim() + (done ? " · 已读" : " · 未读"),
      );
    }
    const count = paperKeys.length - open.length;
    get("paper-progress").textContent =
      "已读 " + count + " / " + paperKeys.length;
    const resume = get("paper-resume");
    resume.href = "#frontier-" + (open[0] || paperKeys[0]);
    one("span", resume).textContent = !count
      ? "从第一讲开始"
      : open.length
      ? "继续 · " + data.papers[open[0]].name
      : "从第一讲复习";
  }
  for (const box of all("[data-frontier-check]")) {
    box.onchange = () => {
      change("papers", box.dataset.frontierCheck, box.checked);
      paintPapers();
    };
  }
  const paperCases = new Map();
  function choosePaper(key, condition) {
    const selected = Object.hasOwn(data.papers, key);
    get("paper-map").hidden = selected;
    get("paper-jump").hidden = !selected;
    get("frontier").classList.toggle("reading-paper", selected);
    for (const section of all("[data-paper]"))
      section.hidden = section.dataset.paper !== key;
    if (selected) {
      get("paper-select").value = key;
      const index = /^[123]$/.test(condition) ? Number(condition) - 1 : 0;
      paperCases.get(key)(index);
    }
  }
  get("paper-select").onchange = (e) => follow("#frontier-" + e.target.value);
  for (const exercise of all(".paper-try")) {
    const options = all("[data-scenario]", exercise);
    const outputs = all(".paper-output", exercise);
    const unit = exercise.closest("[data-paper]");
    const key = unit.dataset.paper;
    const commands = all("[data-paper-command]", unit);
    const choices = all("[data-guess]", unit);
    const feedback = one(".paper-feedback", unit);
    const solution = Number(one(".paper-predict", unit).dataset.tryCase);
    const implementation = one(".paper-implementation", unit);
    const lines = options.map((_, i) =>
      one('[data-trace-line="' + i + '"]', implementation),
    );
    // Keep the chart, result, copied function and command on the same input.
    function showCase(index, saveLink = false) {
      for (const [i, option] of options.entries()) {
        option.setAttribute("aria-pressed", String(i === index));
        lines[i].toggleAttribute("data-current-line", i === index);
        outputs[i].hidden = commands[i].hidden = i !== index;
      }
      one(".paper-example-name", unit).textContent = one(
        ".scenario-name",
        options[index],
      ).textContent;
      one(".paper-call", unit).textContent = options[index].dataset.call;
      one("[data-source-step] code", unit).textContent =
        lines[index].textContent.trim();
      if (saveLink) {
        // A copied URL or a reload should reconstruct this case. Switching inputs
        // does not add three stops to Back or change any course completion flags.
        try {
          const hash = "#frontier-" + key + "-" + (index + 1);
          history.replaceState(null, "", hash);
        } catch {
          /* Some file viewers cannot replace the URL. */
        }
      }
    }
    paperCases.set(key, showCase);
    for (const choice of choices) {
      choice.onclick = () => {
        for (const other of choices)
          other.setAttribute("aria-pressed", String(other === choice));
        const correct = choice.hasAttribute("data-correct");
        feedback.hidden = false;
        feedback.textContent =
          (correct ? "答对了。" : "再想一步。") + choice.dataset.feedback;
        feedback.classList.toggle("right", correct);
        if (correct) showCase(solution, true);
      };
    }
    one("[data-source-step]", unit).onclick = () => {
      implementation.open = true;
      one(".paper-code pre", implementation).scrollLeft = 0;
      const focus = one("[data-current-line]", implementation);
      focus.focus({ preventScroll: true });
      focus.scrollIntoView({
        block: "center",
        inline: "nearest",
        behavior: "instant",
      });
    };
    one("[data-back-case]", unit).onclick = () => {
      focusAt(one('[data-scenario][aria-pressed="true"]', exercise));
    };
    for (const [index, button] of options.entries()) {
      button.onclick = () => showCase(index, true);
      button.onkeydown = (e) => {
        if (!["ArrowRight", "ArrowLeft", "End", "Home"].includes(e.key)) return;
        e.preventDefault();
        const n = options.length;
        const next =
          e.key === "Home"
            ? 0
            : e.key === "End"
            ? n - 1
            : (index + (e.key === "ArrowRight" ? 1 : n - 1)) % n;
        options[next].focus();
        options[next].click();
      };
    }
  }
  const ascend = setupAscend(data, () => state, change, follow, download);
  function progress() {
    ascend.paint();
    paintPapers();
    paintQwen();
    paintDeepInfer();
    const last = resumeClip();
    let finished = 0,
      next = last
        ? {
            id: last.week,
            week: weeks[weekIds.indexOf(last.week)],
            letter: last.lesson,
          }
        : null;
    for (const el of all("[data-check]"))
      el.checked = !!state.done[el.dataset.check];
    for (const el of all("[data-jump]")) {
      const done = !!state.done[el.dataset.jump];
      el.classList.toggle("complete", done);
      el.setAttribute(
        "aria-label",
        el.dataset.jump.at(-1) +
          " 课，" +
          el.lastElementChild.textContent +
          (done ? "，已完成" : ""),
      );
    }
    for (const counter of all("[data-video-count]")) {
      const items = clips.filter(
        (c) => c.week + c.lesson === counter.dataset.videoCount,
      );
      counter.textContent =
        items.filter((c) => state.seen[c.id]).length +
        "/" +
        items.length +
        " 段";
    }
    for (const week of weeks) {
      const id = "w" + week.no;
      const mask = letters.map((k) => !!state.done[id + k]);
      const count = mask.filter(Boolean).length;
      if (!next && count !== 4)
        next = { id, week, letter: letters[mask.indexOf(false)] };
      finished += count;
      const dot = get("dot" + week.no);
      dot.classList.toggle("partial", count > 0 && count < 4);
      dot.classList.toggle("all", count === 4);
      dot.style.setProperty("--share", count * 25 + "%");
      dot.setAttribute("aria-label", count + " / 4 课已完成");
      one('[data-week-count="' + week.no + '"]').textContent = count + "/4 课";
      const row = one('.topic[data-week="' + week.no + '"]');
      row.classList.toggle("upcoming", next?.id === id);
      row.classList.toggle("completed", count === 4);
      one(".topic-progress", row).setAttribute(
        "aria-label",
        count + " / 4 课已完成",
      );
      all(".topic-progress i", row).forEach((item, i) =>
        item.classList.toggle("checked", mask[i]),
      );
      const die = one('[data-tile="' + id + '"]');
      die.classList.toggle("is-next", next?.id === id);
      die.classList.toggle("is-done", count === 4);
      all(".die-unit", die).forEach((item, i) =>
        item.classList.toggle("lit", mask[i]),
      );
    }
    for (const group of all(".road")) {
      const n = all(".topic-progress i.checked", group).length;
      one(".phase-state", group).textContent = n ? n + " / 16 课" : "";
    }
    get("nprogress").textContent = finished + " / 48";
    get("pg").value = finished;
    updateStart(next);
    showPlan(next);
  }
  for (const el of all("[data-check]")) {
    el.addEventListener("change", () => {
      change("done", el.dataset.check, el.checked);
      progress();
      if (!canSave) toast("当前仅暂存，请到学习笔记导出备份");
    });
  }
  for (const btn of all("[data-phase-filter]")) {
    btn.addEventListener("click", () => {
      for (const b of all("[data-phase-filter]"))
        b.setAttribute("aria-pressed", String(b === btn));
      for (const group of all(".road"))
        group.hidden =
          btn.dataset.phaseFilter !== "all" &&
          btn.dataset.phaseFilter !== group.dataset.phase;
    });
  }

  const knowledge = setupKnowledge(
    data,
    () => state.reviewTags,
    (key, value) => change("reviewTags", key, value),
    openPreview,
  );
  function filterVideos() {
    const concept = get("video-concept").value;
    const selectedWeek = get("video-week").value,
      filter = get("video-status").value;
    let n = 0,
      duration = 0,
      seen = 0;
    for (const row of all(".vids [data-video-row]")) {
      const clip = clipsById.get(row.dataset.videoRow);
      const marked = !!state.seen[clip.id];
      row.hidden =
        !(selectedWeek === "all" || selectedWeek === clip.week) ||
        (concept !== "all" && !clip.concepts.includes(concept)) ||
        (filter === "seen" && !marked) ||
        (filter === "remaining" && marked);
      if (!row.hidden) {
        n++;
        duration += clip.seconds;
        if (marked) seen++;
      }
    }
    const mins = Math.ceil(duration / 60);
    get("video-count").textContent =
      n +
      " 段，约 " +
      (mins >= 60 ? Math.floor(mins / 60) + " 小时 " : "") +
      (mins % 60 ? (mins % 60) + " 分钟" : mins === 0 ? "0 分钟" : "") +
      "　已看 " +
      seen +
      " 段";
    get("no-videos").hidden = n !== 0;
    one(".vids").closest(".tbl").hidden = n === 0;
  }
  function paintClips() {
    for (const button of all("[data-stamp]")) {
      const clip = clipsById.get(button.dataset.stamp);
      const stop = state.stops[clip.id];
      const label = stop === undefined ? "记录停点" : "停在 " + printTime(stop);
      one("span", button).textContent = label;
      button.classList.toggle("saved", stop !== undefined);
      button.setAttribute("aria-label", label + " " + clip.name);
      const link = one(".video-link", button.closest(".clip"));
      if (!coreLesson(clip)) {
        link.href = playback(clip);
        one(".timing", link).textContent =
          stop === undefined ? clip.span : "续播 " + printTime(stop);
        continue;
      }
      const row = one('[data-video-row="' + clip.id + '"]');
      const inTable = one("td:nth-child(2) a", row);
      link.href = inTable.href = playback(clip);
      const timeCell = one("td:nth-child(3)", row);
      timeCell.textContent =
        stop === undefined ? clip.span : "续播 " + printTime(stop);
    }

    for (const btn of all("[data-seen]")) {
      const id = btn.dataset.seen,
        seen = !!state.seen[id];
      btn.setAttribute("aria-pressed", String(seen));
      btn.setAttribute(
        "aria-label",
        (seen ? "取消看完标记 " : "标记已看完 ") + clipsById.get(id).name,
      );
      one("span", btn).textContent = seen
        ? "已看完"
        : btn.closest(".clip")
        ? "标记看完"
        : "看完";
    }
    for (const advance of all("[data-di-advance]")) {
      one("span", advance).hidden = !!state.seen[advance.dataset.diAdvance];
    }
    paintPlace();
    filterVideos();
  }
  for (const btn of all("[data-seen]")) {
    btn.onclick = () => {
      const id = btn.dataset.seen;
      change("seen", id, !state.seen[id]);
      paintClips();
      progress();
      if (btn.closest("tr")?.hidden)
        get("video-status").focus({ preventScroll: true });
    };
  }
  get("video-week").onchange = filterVideos;
  get("video-concept").onchange = filterVideos;
  get("video-status").onchange = filterVideos;
  get("clear-videos").onclick = () => {
    get("video-week").value = "all";
    get("video-concept").value = "all";
    get("video-status").value = "all";
    filterVideos();
    get("video-week").focus();
  };

  let editingClip;
  const stamp = get("stamp"),
    stampInput = get("stamp-time");
  for (const b of all("[data-stamp],[data-intro-stamp]")) {
    b.onclick = () => {
      const part = Number(b.dataset.introStamp);
      editingClip = part ? clips[0] : clipsById.get(b.dataset.stamp);
      const start = clipStart(editingClip);
      get("stamp-name").textContent = editingClip.name;
      get("stamp-range").textContent =
        printTime(start) + "–" + printTime(start + editingClip.seconds);
      const current = state.stops[editingClip.id];
      stampInput.value = current === undefined ? "" : printTime(current);
      stampInput.placeholder =
        "如 " +
        printTime(
          (introTimes[part] || start) + Math.min(120, editingClip.seconds - 1),
        );
      get("stamp-error").hidden = true;
      stampInput.removeAttribute("aria-invalid");
      get("clear-stamp").hidden = current === undefined;
      stamp.showModal();
      stampInput.focus();
      stampInput.select();
    };
  }
  function commitStamp(value) {
    change("stops", editingClip.id, value);
    stamp.close();
    paintClips();
    progress();
    toast(
      !canSave
        ? "当前页暂存，关闭前请备份"
        : value === null
        ? "已清除停点"
        : "下次从 " + printTime(value) + " 继续",
    );
  }
  get("stamp-form").onsubmit = (e) => {
    e.preventDefault();
    const seconds = readTime(stampInput.value);
    if (!validTime(editingClip, seconds)) {
      get("stamp-error").textContent =
        "请用 分:秒 或 时:分:秒，且在本段开始至结束之前。";
      get("stamp-error").hidden = false;
      stampInput.setAttribute("aria-invalid", "true");
      stampInput.focus();
      return;
    }
    commitStamp(seconds);
  };
  get("clear-stamp").onclick = () => commitStamp(null);

  function syncNotes() {
    for (const week of weeks) {
      const id = "w" + week.no;
      const text = state.notes[id] || "";
      const textarea = get("note" + id);
      if (textarea.value !== text && document.activeElement !== textarea)
        textarea.value = text;
      const entry = one('[data-journal="' + id + '"]');
      one(".note-summary", entry).textContent = text.trim() || "还没有笔记";
      entry.classList.toggle("empty", !text.trim());
      one("button span", entry).textContent = text.trim()
        ? "编辑笔记"
        : "写笔记";
    }
    if (editing && document.activeElement !== get("quick-text"))
      get("quick-text").value = state[editing.field][editing.key] || "";
  }
  function replies(week) {
    return [...questions.values()].filter(
      (q) => q.week === week && state.responses[q.key]?.trim(),
    );
  }
  function syncResponses() {
    for (const a of all("[data-task],[data-entry]")) {
      const key = a.dataset.task || a.dataset.entry;
      const hasText = !!state.responses[key]?.trim();
      a.classList.toggle("answered", hasText);
      if (hasText)
        a.setAttribute("aria-label", a.textContent + "，已写回答，点击修改");
      else a.removeAttribute("aria-label");
    }
    for (const panel of all("[data-responses]")) {
      const entries = replies(panel.dataset.responses);
      panel.hidden = entries.length === 0;
      one("summary", panel).textContent =
        "已写 " + entries.length + " 份练习回答";
      const list = one("div", panel);
      list.replaceChildren();
      for (const q of entries) {
        const button = document.createElement("button");
        button.type = "button";
        const title = document.createElement("b"),
          excerpt = document.createElement("span");
        title.textContent = q.title;
        excerpt.textContent = state.responses[q.key];
        button.append(title, excerpt);
        button.setAttribute("aria-haspopup", "dialog");
        button.onclick = () => openNote(q.week, q.key);
        list.append(button);
      }
    }
  }
  for (const note of all("[data-note]")) {
    note.addEventListener("input", () => {
      change("notes", note.dataset.note, note.value);
      syncNotes();
    });
  }
  function showQuestionContext(id, key) {
    const context = get("quick-context");
    context.replaceChildren();
    if (key === id + "-gate") {
      const index = Number(id.slice(1)) / 4 - 1;
      const tasks = all(".gate-steps", get("review"))[index];
      const panel = document.createElement("details");
      const summary = document.createElement("summary");
      summary.textContent = "查看本关 3 项要求";
      const list = document.createElement("ol");
      for (const source of all("li", tasks)) {
        const item = document.createElement("li");
        item.textContent = source.textContent;
        list.append(item);
      }
      panel.append(summary, list);
      context.append(panel);
      context.hidden = false;
      return;
    }
    context.hidden = key !== id + "-observe";
    if (context.hidden) return;
    const old = state.responses[id + "-predict"];
    if (old?.trim()) {
      const prior = document.createElement("p");
      prior.textContent = "我的预测　" + old;
      context.append(prior);
    }
    const panel = one(".readout", get(id));
    const title = document.createElement("b");
    title.textContent = one(".sample-kind", panel).textContent;
    context.append(title, one(".run-table", panel).cloneNode(true));
  }
  function openNote(id, key) {
    const question = questions.get(key);
    const clip = question?.clip;
    editing = question
      ? { field: "responses", key }
      : { field: "notes", key: id };
    const week = weeks[weekIds.indexOf(id)];
    const text = get("quick-text");
    get("quick-title").textContent =
      "第 " +
      Number(week.no) +
      " 周　" +
      (question?.title || week.short + " · 周记");
    get("quick-caption").textContent = question?.prompt || week.focus;
    get("task-tools").hidden = !clip;
    const reviewing = key === id + "-observe";
    get("response-guide").hidden = !question || reviewing;
    showQuestionContext(id, key);
    const check = get("task-solution");
    check.open = false;
    check.hidden = !question?.feedback;
    one("p", check).textContent = question?.feedback || "";
    if (clip) {
      get("task-answer").href = "#" + clip.answer;
      get("task-lab").href =
        "#" + id + (clip.answer.endsWith("-d") ? "-D" : "-C");
      get("task-lab").lastChild.textContent = clip.answer.endsWith("-d")
        ? "独立作业"
        : "动手实验";
    }
    text.placeholder = reviewing
      ? "记下数字，再试着解释。这份观察会单独保存在「学习笔记」里。"
      : question
      ? "写下你的想法，或先记一个没想明白的地方。"
      : "记录一个预测、一组结果、一个还没想通的问题。";
    text.value = state[editing.field][editing.key] || "";
    get("quick").showModal();
    text.focus();
    text.setSelectionRange(text.value.length, text.value.length);
    text.scrollTop = text.scrollHeight;
    const pad = one(".pad", get("quick"));
    // Leave the table above the answer, but don't focus a field outside a short screen.
    pad.scrollTop = Math.max(
      0,
      text.offsetTop + text.offsetHeight + 12 - pad.clientHeight,
    );
  }
  let solutionVisit = null;
  get("task-answer").onclick = (event) => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey)
      return;
    solutionVisit = { to: event.currentTarget.hash, key: editing.key };
  };
  get("return-task").onclick = () => {
    const q = questions.get(solutionVisit.key);
    window.addEventListener("hashchange", () => openNote(q.week, q.key), {
      once: true,
    });
    history.back();
  };
  for (const button of all("[data-quick-note]"))
    button.onclick = () => openNote(button.dataset.quickNote);
  get("quick-text").oninput = (e) => {
    if (editing) {
      change(editing.field, editing.key, e.target.value || null);
      if (editing.field === "notes") syncNotes();
    }
  };
  one(".primary", get("quick")).addEventListener("click", () => {
    if (
      editing?.key === "w01-first" &&
      get("quick-text").value.trim() &&
      !state.done.w01A
    ) {
      change("warmup", "step", 6);
      paintPlace();
      progress();
      if (canSave) toast("复述已保存，下次从 34:53 续看");
    }
  });
  get("quick").addEventListener("close", () => {
    if (get("quick").open) return;
    editing = null;
    get("quick-context").replaceChildren();
    syncNotes();
    syncResponses();
  });
  function download(name, text, type) {
    const file = new Blob([text], { type });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(file);
    link.download = name;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 15000);
  }
  // file: pages cannot reliably download a sibling file via the download attribute.
  // Use the exact generated bytes even when the reader has been copied on its own.
  for (const link of all('a[download][href^="notebooks/"]')) {
    link.addEventListener("click", (event) => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      const name = link.getAttribute("href").split("/").pop();
      const payload = data.notebooks[name];
      if (!payload) return;
      event.preventDefault();
      download(name, payload, "application/x-ipynb+json");
    });
  }
  function exportNotes() {
    const lines = [
      "# " + project.name + " · 学习周记",
      "",
      "当前进度 " + get("nprogress").textContent,
      "",
    ];
    const pinned = Object.entries(data.concepts).filter(
      ([key]) => state.reviewTags[key],
    );
    if (pinned.length) {
      lines.push("## 待复习的知识点", "");
      for (const [, entry] of pinned)
        lines.push(
          "- **" +
            entry.label +
            "**（" +
            data.domains[entry.field] +
            "） " +
            entry.ask,
        );
      lines.push("");
    }
    for (const week of weeks) {
      const id = "w" + week.no;
      lines.push("## " + id.toUpperCase() + " · " + week.title, "");
      lines.push(
        "本周知识点　" +
          all("h1 + .knowledge [data-concept]", get(id))
            .map((a) => a.textContent)
            .join(" · "),
        "",
      );
      const hours = state.hours[id] || 6;
      lines.push("本周计划 " + hours + " 小时 · 核心 6 小时", "");
      letters.forEach((k, i) =>
        lines.push(
          "- [" +
            (state.done[id + k] ? "x" : " ") +
            "] " +
            k +
            " 课 · " +
            labels[i] +
            " · " +
            week.minutes[i] +
            " 分钟",
        ),
      );
      if (hours >= 7) lines.push("- 变式练习 · 60 分钟 · " + week.transfer);
      if (hours === 8) lines.push("- 进阶追问 · 60 分钟 · " + week.extra);
      lines.push("");
      for (const clip of clips.filter((c) => c.week === id)) {
        lines.push(
          "- [" +
            (state.seen[clip.id] ? "x" : " ") +
            "] [" +
            clip.name +
            "](" +
            playback(clip) +
            ") " +
            clip.span +
            (state.stops[clip.id] !== undefined
              ? "，停在 " + printTime(state.stops[clip.id])
              : ""),
        );
      }
      if (week.deepinfer) {
        lines.push(
          "",
          "- [" +
            (state.deepinfer[id] ? "x" : " ") +
            "] DeepInfer · " +
            week.deepinfer,
        );
        for (const c of data.diClips.filter((c) => c.week === id)) {
          const stop = state.stops[c.id];
          lines.push(
            "  - [" +
              (state.seen[c.id] ? "x" : " ") +
              "] [" +
              c.name +
              "](" +
              playback(c) +
              ") " +
              c.span +
              (stop === undefined ? "" : "，停在 " + printTime(stop)),
          );
          const answer = state.diAnswers[c.id];
          if (answer) {
            const pick = one(
              "#deepinfer-lab" + c.start + ' [data-di-choice="' + answer + '"]',
            );
            lines.push(
              "    - [暂停复查](" + c.pause + ") · " + c.prompt,
              "    - 我选择了 " +
                answer +
                " " +
                pick.lastElementChild.textContent +
                "，" +
                (pick.dataset.correct === "true" ? "已答对" : "还需复盘") +
                "。" +
                pick.dataset.message,
            );
          }
        }
      }
      if (state.answers[id]) {
        const q = one('[data-quiz="' + id + '"]');
        const option = one('[data-choice="' + state.answers[id] + '"] span', q);
        lines.push(
          "",
          one(".quiz-question", q).textContent,
          "我选择了 " +
            option.textContent +
            "　" +
            (state.answers[id] === q.dataset.correct ? "已答对" : "还需复盘"),
        );
      }
      if (id === "w01" && state.warmup.labels) {
        const { labels, target, shape } = state.warmup;
        lines.push(
          "",
          "### 热身 · 我的预测",
          "",
          "标签 " + labels,
          "等号的目标 " + (target || "未填"),
          "logits 形状 " + (shape || "未填"),
          "",
        );
      }
      for (const q of replies(id)) {
        lines.push(
          "",
          "### " + q.title,
          "",
          q.prompt,
          "",
          state.responses[q.key],
          "",
        );
      }
      lines.push("", "### 周记", "", state.notes[id] || "（本周尚无笔记）", "");
    }
    lines.push("## Qwen 小模型实战", "");
    for (const unit of all("[data-q-unit]")) {
      const no = unit.dataset.qUnit;
      lines.push(
        "- [" +
          (state.qwen[no] ? "x" : " ") +
          "] " +
          one("h2", unit).textContent,
      );
      for (const clip of data.qwenClips.filter((c) => c.unit === no)) {
        lines.push(
          "  - [" +
            (state.seen[clip.id] ? "x" : " ") +
            "] [" +
            clip.name +
            "](" +
            playback(clip) +
            ") " +
            clip.span +
            (state.stops[clip.id] !== undefined
              ? "，停在 " + printTime(state.stops[clip.id])
              : ""),
        );
      }
    }
    lines.push("", ...ascend.records());
    lines.push("", "## 前沿系统精读", "");
    for (const [key, entry] of Object.entries(data.papers)) {
      lines.push(
        "- [" +
          (state.papers[key] ? "x" : " ") +
          "] [" +
          entry.paper +
          "](" +
          entry.href +
          ") · W" +
          entry.week,
      );
    }
    download(
      project.name + "-周记.md",
      lines.join("\n"),
      "text/markdown;charset=utf-8",
    );
    toast("已生成含勾选状态的 12 周笔记");
  }
  for (const b of all(".export")) b.onclick = exportNotes;
  for (const b of all(".backup"))
    b.onclick = () => {
      const dump = JSON.stringify(
        { format: storageKey, progress: state },
        null,
        2,
      );
      download(project.name + "-学习备份.json", dump, "application/json");
      toast("学习记录备份已生成");
    };
  get("restore").onclick = () => get("backup-file").click();
  get("backup-file").onchange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    try {
      const dump = JSON.parse(await file.text());
      if (dump.format !== storageKey && dump.format !== legacy.progress)
        throw new Error("文件不是本指南导出的备份");
      const imported = readState(dump.progress, true);
      const count = Object.values(imported.done).filter(Boolean).length;
      const notes = Object.values(imported.notes).filter((x) =>
        x.trim(),
      ).length;
      if (
        !confirm(
          "备份含 " +
            count +
            " 个已完成课次、" +
            notes +
            " 份周记、" +
            Object.keys(imported.responses).length +
            " 份练习回答。导入将替换当前浏览器的学习记录，是否继续？",
        )
      )
        return;
      state = imported;
      writeState();
      renderState();
      toast(canSave ? "已恢复进度和周记" : "已载入本页，请及时备份");
    } catch {
      toast("无法读取备份，请选择本指南导出的 JSON 文件");
    } finally {
      e.target.value = "";
    }
  };
  function renderState() {
    knowledge.paint();
    restoreWarmup(state.warmup);
    syncResponses();
    paintQuizzes();
    syncNotes();
    paintClips();
    progress();
    showSaveStatus();
  }

  const aside = get("aside"),
    nav = get("nav"),
    main = one("main");
  function menu(open, restore = true) {
    const wasOpen = document.body.classList.contains("menu-on");
    document.body.classList.toggle("menu-on", open);
    main.inert = open;
    get("veil").hidden = !open;
    get("menu").setAttribute("aria-expanded", String(open));
    if (open) {
      const selected = one(".navitem[aria-current]") || get("close-nav");
      selected.focus({ preventScroll: true });
      selected.scrollIntoView({ block: "nearest" });
    } else if (wasOpen && restore) get("menu").focus({ preventScroll: true });
  }
  get("menu").onclick = () => menu(true);
  get("close-nav").onclick = () => menu(false);
  get("veil").onclick = () => menu(false);
  mobile.addEventListener("change", () => menu(false, false));
  get("collapse").onclick = () => {
    const hidden = document.body.classList.toggle("collapsed");
    get("collapse").setAttribute("aria-expanded", String(!hidden));
    get("collapse").title = hidden ? "展开侧栏" : "收起侧栏";
    get("collapse").setAttribute("aria-label", get("collapse").title);
  };
  function trapDrawer(e) {
    if (e.key === "Escape") {
      menu(false);
      return;
    }
    if (e.key !== "Tab") return;
    const links = all("a,button,summary", aside).filter(
      (el) => el.getClientRects().length,
    );
    // Some WebKit configurations skip links on Tab. Keep the drawer's order explicit.
    e.preventDefault();
    const position = links.indexOf(document.activeElement);
    links[
      (position + (e.shiftKey ? -1 : 1) + links.length) % links.length
    ].focus();
  }
  function focusAt(target) {
    if (!target) return;
    target.focus({ preventScroll: true });
    target.scrollIntoView({ block: "start", behavior: "instant" });
  }
  function navActive() {
    const current = /^s\d{2}$/.test(active) ? "solutions" : active;
    if (active === "home") {
      const upcoming = one(".topic.upcoming")?.dataset.week || "01";
      const desired = one('.navitem[href="#w' + upcoming + '"]').closest(
        "details",
      );
      for (const section of all(".week-group"))
        section.open = section === desired;
    }
    for (const a of all(".navitem")) {
      if (a.hash === "#" + current) {
        a.setAttribute("aria-current", "page");
        const group = a.closest("details");
        if (group) {
          for (const section of all(".week-group"))
            section.open = section === group;
        }
        if (!mobile.matches && !document.body.classList.contains("collapsed")) {
          const r = a.getBoundingClientRect(),
            area = nav.getBoundingClientRect();
          if (r.top < area.top || r.bottom > area.bottom)
            nav.scrollTop += r.top - area.top - area.height / 2;
        }
      } else a.removeAttribute("aria-current");
    }
  }
  const contents = setupContents();
  let sectionFrame = false;
  function updateSections() {
    sectionFrame = false;
    const page = one("article:not([hidden])");
    const steps = one(".steps", page);
    contents.update(steps?.getBoundingClientRect().bottom);
    if (!steps) return;
    const cutoff = steps.getBoundingClientRect().bottom + 65;
    let section = "";
    for (const h of all(".lesson", page))
      if (h.getBoundingClientRect().top < cutoff) section = h.id;
    for (const btn of all("[data-jump]", steps)) {
      if (section === btn.dataset.jump)
        btn.setAttribute("aria-current", "step");
      else btn.removeAttribute("aria-current");
    }
    const stage = section ? section.at(-1) + " 课" : "";
    get("crumb").textContent =
      (mobile.matches
        ? "第 " + Number(active.slice(1)) + " 周"
        : data.titles[active]) + (stage ? " · " + stage : "");
  }
  function observeScroll() {
    if (!sectionFrame) {
      requestAnimationFrame(updateSections);
      sectionFrame = true;
    }
  }
  window.addEventListener("scroll", observeScroll, { passive: true });
  window.addEventListener("resize", observeScroll);
  function go(event) {
    if (event) one("dialog[open]")?.close();
    const [id, place, condition] = (location.hash.slice(1) || "home").split(
      "-",
    );
    active = Object.hasOwn(data.titles, id) ? id : "home";
    menu(false, false);
    for (const item of all("[data-page]"))
      item.hidden = item.dataset.page !== active;
    const page = one("article:not([hidden])");
    contents.setPage(page);
    navActive();
    get("crumb").textContent = data.titles[active];
    document.title =
      active === "home"
        ? project.name + " · " + project.english
        : data.titles[active] + " · " + project.name;
    get("source").href = data.docs[active];
    let target = place ? get(active + "-" + place) : null;
    if (active === "ascend") target = ascend.show(place, condition);
    if (active === "frontier") {
      choosePaper(place, condition);
      if (Object.hasOwn(data.papers, place)) {
        const current = data.papers[place];
        get("crumb").textContent =
          (mobile.matches ? "" : "前沿系统精读 · ") +
          current.no +
          " " +
          current.name;
        document.title = data.papers[place].paper + " · " + document.title;
        get("source").href = data.docs[active] + "#" + place;
        target = /^[123]$/.test(condition)
          ? one(
              '[data-paper="' +
                place +
                '"] [data-scenario][aria-pressed="true"]',
            )
          : get("paper-jump");
      }
    }
    if (target && !page.contains(target)) target = null;
    if (active === "topics" && !history.state?.guide) {
      if (place === "figures") {
        knowledge.showArea();
        knowledge.showPreviews(true);
        target = null;
      } else if (place === "saved") {
        knowledge.showArea("", true);
        target = null;
      } else if (Object.hasOwn(data.domains, place)) {
        knowledge.showArea(place);
        target = null;
      } else if (!place || target?.hidden) knowledge.showArea();
    }
    if (target?.matches(".reading-demo")) {
      target.open = true;
      if (condition) selectFigure(target, Number(condition));
      target = one("summary", target);
    }
    if (target?.matches(".di-window")) target.closest("details").open = true;
    if (
      target?.matches(
        "details.transfer,details.deepening,details.readout,details.di-setup,details.di-reading,details.q-work",
      )
    ) {
      target.open = true;
      target = one("summary", target);
    }
    const returning = solutionVisit?.to === location.hash && !!target;
    get("return-task").hidden = !returning;
    if (returning) target.after(get("return-task"));
    else solutionVisit = null;
    if (place === "code" && /^s\d{2}$/.test(active)) {
      const panel = get("code-" + active);
      panel.open = true;
      target = one("summary", panel);
    } else if (/^w\d{2}$/.test(active)) {
      if (place === "notes") target = get("note" + active);
      if (letters.includes(place)) target = get(active + place);
    }
    const previous = event && history.state?.guide;
    if (previous && previous.hash === location.hash) {
      const from = page.querySelectorAll("a, button, textarea")[previous.index];
      (from || get("book")).focus({ preventScroll: true });
      window.scrollTo({ top: previous.y, behavior: "instant" });
      if (from && previous.width !== innerWidth)
        from.scrollIntoView({ block: "center" });
    } else if (target) {
      focusAt(target);
      openActivity(target);
    } else {
      window.scrollTo({ top: 0, behavior: "instant" });
      const title = one("h1", page);
      title.tabIndex = -1;
      title.focus({ preventScroll: true });
    }
    updateSections();
    checkOverflows();
    requestAnimationFrame(checkOverflows);
  }
  function follow(hash) {
    if (hash === location.hash) go();
    else {
      // Browser Back should land beside the exact task, even within a long lesson.
      try {
        const index = all("a, button, textarea", get(active)).indexOf(
          document.activeElement,
        );
        history.replaceState(
          {
            guide: {
              hash: location.hash,
              y: window.scrollY,
              width: innerWidth,
              index,
            },
          },
          "",
        );
      } catch {
        /* Some file viewers disable history state. Hash routes still work. */
      }
      location.hash = hash;
    }
  }
  function openActivity(link) {
    const d = link.dataset;
    if (d.concept) knowledge.show(d.concept);
    else if (d.task) {
      const clip = clipsById.get(d.task);
      openNote(clip.week, clip.id);
    } else if (d.write) openNote(d.write, d.entry);
    else if (link.hasAttribute("data-labels")) get("labels").showModal();
    else if (d.starter || link.hasAttribute("data-root"))
      openWorkspace(d.starter);
    else return false;
    return true;
  }
  window.addEventListener("hashchange", go);
  document.addEventListener("click", (e) => {
    const link = e.target.closest('a[href^="#"]');
    if (!link || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    link.closest("dialog")?.close();
    if (link.closest("#aside")) menu(false, false);
    const watched = link.dataset.diAdvance;
    if (watched && !state.seen[watched]) {
      change("seen", watched, true);
      paintClips();
      paintDeepInfer();
    }
    if (openActivity(link)) return;
    if (link.classList.contains("skip")) {
      focusAt(get("book"));
      return;
    }
    follow(link.hash);
  });
  for (const b of all("[data-jump]")) {
    b.onclick = () => {
      const t = b.dataset.jump;
      follow("#" + t.slice(0, 3) + "-" + t[3]);
    };
  }
  // The clone can be renamed or moved. A server URL never tells us the reader's disk path.
  function projectDirectory() {
    if (location.protocol !== "file:") return null;
    try {
      const root = new URL("./", document.baseURI);
      if (
        root.protocol !== "file:" ||
        /[\0\r\n]/.test(decodeURIComponent(root.pathname))
      )
        return null;
      return root;
    } catch {
      return null;
    }
  }
  const root = projectDirectory();
  const local = !!root;
  const windows = local
    ? !!root.hostname || /^\/[a-z]:\//i.test(root.pathname)
    : /^Win/.test(navigator.platform);
  // Preserve URL escaping for editors. Decode only when showing a native file name.
  function editorPath(path) {
    const file = new URL(path, root);
    return (file.hostname ? "//" + file.hostname : "") + file.pathname;
  }
  // A separately cloned checkout is optional. Remote study links always work by default.
  if (local) {
    for (const toolbar of all("#qwen .q-edit")) {
      toolbar.hidden = false;
      for (const link of all("[data-q-editor]", toolbar)) {
        link.href =
          link.dataset.qEditor +
          "://file" +
          editorPath("results/qwen/my_tasks.py");
      }
    }
    const selector = get("di-editor");
    get("di-scope").hidden = false;
    selector.value = "web";
    const official = all("#deepinfer a[data-di-local]").map((a) => {
      const url = new URL(a.href);
      const path = url.pathname.split("/").slice(5).join("/");
      const line = url.hash.match(/^#L(\d+)/)?.[1];
      const location =
        editorPath("upstream/DeepInfer/" + path) + (line ? ":" + line : "");
      return { a, web: a.href, location };
    });
    selector.onchange = () => {
      const scheme = selector.value;
      for (const { a, web, location } of official) {
        if (scheme === "web") {
          a.href = web;
          a.target = "_blank";
          a.removeAttribute("title");
        } else {
          a.href = scheme + "://file" + location;
          a.removeAttribute("target");
          a.title = decodeURIComponent(location);
        }
      }
    };
  }
  function localPath(path) {
    if (!local) return path;
    const name = decodeURIComponent(editorPath(path));
    return windows
      ? name.replace(/^\/(?=[a-z]:\/)/i, "").replaceAll("/", "\\")
      : name;
  }
  function enterDirectory() {
    const dir = localPath("./");
    return windows
      ? "Set-Location -LiteralPath '" +
          dir.replaceAll("'", "''") +
          "' -ErrorAction Stop"
      : "cd '" + dir.replaceAll("'", "'\\''") + "'";
  }
  function withDirectory(lines) {
    if (!windows) return [enterDirectory(), ...lines].join(" &&\n");
    // Windows PowerShell 5.1 does not have &&. Stop if any command fails.
    const steps = lines.join("\n  if (-not $?) { return }\n  ");
    return "& {\n  " + enterDirectory() + "\n  " + steps + "\n}";
  }
  if (local) {
    get("run-instruction").textContent =
      "复制含路径命令，在" +
      (windows ? " PowerShell " : "终端") +
      "中粘贴并回车。它会先进入";
  }
  function localTools(dialog, path, line) {
    const fullPath = localPath(path);
    const copy = one("[data-copy-path]", dialog);
    if (!local) one("span", copy).textContent = "复制相对路径";
    copy.onclick = () => copyText(copy, fullPath);
    for (const editor of all("[data-editor]", dialog)) {
      editor.hidden = !local;
      if (!local) continue;
      const name = editorPath(path);
      editor.href =
        editor.dataset.editor + "://file" + name + (line ? ":" + line : "");
      editor.title = "在 " + editor.textContent.trim() + " 打开 " + fullPath;
    }
  }
  const assignmentWeek = get("assignment-week");
  assignmentWeek.onchange = () => openWorkspace(assignmentWeek.value);
  get("choose-starter").onclick = () => get("starter-file").click();
  get("starter-file").onchange = async (event) => {
    const file = event.target.files[0];
    if (!file) return;
    event.target.value = "";
    const status = get("index-status");
    if (file.name !== "my_lab.py" || file.size > 1_000_000) {
      status.textContent = "请选择 labs 目录下的 my_lab.py。";
      return;
    }
    try {
      // Keep line numbers only in this tab. The file is never evaluated, saved or sent.
      const lines = (await file.text()).split(/\r?\n/);
      const positions = weekIds.map(
        (id) =>
          lines.findIndex((line) =>
            new RegExp("^def\\s+" + id + "\\s*\\(").test(line),
          ) + 1,
      );
      if (!positions.every(Boolean)) {
        status.textContent = "没有找到完整的 12 个作业函数，原定位未更改。";
        return;
      }
      weeks.forEach((week, i) => {
        week.starter.line = positions[i];
      });
      status.textContent = "已按当前作业定位，行号仅在此页面有效。";
      if (get("workspace").open && !get("assignment").hidden)
        openWorkspace(assignmentWeek.value);
    } catch {
      status.textContent = "读取失败，原定位未更改。";
    }
  };
  function openWorkspace(id) {
    if (id === "current")
      id = weekIds.find((w) => !state.done[w + "D"]) || weekIds[0];
    const week = weeks[weekIds.indexOf(id)];
    const path = week ? "labs/my_lab.py" : "./";
    const dialog = get("workspace");
    get("workspace-title").textContent = week
      ? "第 " + Number(week.no) + " 周 · 独立作业"
      : "学习包根目录";
    get("assignment").hidden = !week;
    get("workspace-task").hidden = !week;
    get("reindex").hidden = !week || !local;
    if (week) {
      assignmentWeek.value = id;
      get("workspace-task").href = "#" + id + "-D";
      get("assignment-name").textContent = week.starter.signature;
      get("assignment-text").textContent = week.starter.prompt;
    }
    get("workspace-instructions").textContent = week
      ? "在 my_lab.py 里替换本题的 raise NotImplementedError。"
      : "这里是 index.html 和 labs 文件夹所在的目录。";
    if (!local) {
      get("workspace-instructions").textContent +=
        "网页中显示仓库相对路径。双击本地 index.html 可获取实际路径和编辑器入口。";
    }
    get("workspace-path").textContent = localPath(path);
    get("working-directory").hidden = !!week || !local;
    get("cd-command").textContent = local ? enterDirectory() : "";
    get("workspace-help").href = week ? "#labs-tests" : "#labs-start";
    one("span", get("workspace-help")).textContent = week
      ? "自测说明"
      : "首次运行说明";
    localTools(dialog, path, week?.starter.line);
    if (!dialog.open) dialog.showModal();
  }

  const preview = get("preview");
  function openPreview(path, line, label, alternate, swapped = false) {
    const source = data.files[path];
    const body = get("previewbody");
    const pre = body.parentElement;
    const toggle = get("compare-run");
    toggle.hidden = !alternate?.peer;
    if (alternate?.peer) {
      toggle.textContent =
        "切换到" + (swapped ? alternate.currentRun : alternate.toggle);
      toggle.onclick = () =>
        openPreview(
          swapped ? alternate.file : alternate.peer,
          Number(swapped ? alternate.line : alternate.peerLine),
          label,
          alternate,
          !swapped,
        );
    }
    get("previewname").textContent = path;
    const type = path.startsWith("examples/") ? "随附样例" : "源码预览";
    get("preview-context").textContent = [
      type,
      label,
      line && "第 " + line + " 行",
    ]
      .filter(Boolean)
      .join(" · ");
    localTools(preview, path, line);
    let mark;
    if (line) {
      const lines = source.split("\n");
      mark = document.createElement("mark");
      mark.textContent = lines[line - 1];
      const above = lines.slice(0, line - 1);
      const below = lines.slice(line);
      let header = "";
      if (above.length && path.endsWith(".csv")) {
        header = document.createElement("span");
        header.className = "csv-head";
        header.textContent = above.shift() + "\n";
      }
      body.replaceChildren(
        header,
        above.length ? above.join("\n") + "\n" : "",
        mark,
        below.length ? "\n" + below.join("\n") : "",
      );
    } else body.textContent = source;
    if (!preview.open) preview.showModal();
    preview.scrollTop = 0;
    // Measure within the scroll container, independent of the previous file's scroll offset.
    pre.scrollLeft = 0;
    pre.scrollTop = mark ? mark.offsetTop - pre.clientHeight * 0.22 : 0;
  }
  for (const a of all("[data-file]")) {
    a.onclick = (e) => {
      if (e.metaKey || e.ctrlKey || e.shiftKey) return;
      e.preventDefault();
      openPreview(
        a.dataset.file,
        Number(a.dataset.line),
        a.dataset.caption || a.dataset.field,
        a.dataset,
      );
    };
  }
  get("close").onclick = () => preview.close();
  for (const d of all("dialog")) {
    d.addEventListener("click", (e) => {
      if (e.target !== d) return;
      const r = d.getBoundingClientRect();
      if (
        e.clientX < r.left ||
        e.clientX > r.right ||
        e.clientY < r.top ||
        e.clientY > r.bottom
      )
        d.close();
    });
    for (const b of all("[data-close]", d)) b.onclick = () => d.close();
  }
  async function copyText(button, content, message = "路径已复制") {
    try {
      await navigator.clipboard.writeText(content);
    } catch {
      // A file: reader may have no clipboard permission. Keep the full command selectable.
      const field = get("manual-copy");
      field.value = content;
      get("copy-fallback").showModal();
      field.select();
      return;
    }
    const label = one("span", button) || button;
    const original = (button.dataset.original ||= label.textContent);
    label.textContent = "已复制";
    button.classList.add("copied");
    if (!button.closest("dialog")) toast(message);
    clearTimeout(button.feedbackTimer);
    button.feedbackTimer = setTimeout(() => {
      button.classList.remove("copied");
      label.textContent = original;
    }, 1500);
  }
  for (const b of all(".copy")) {
    const block = b.closest(".cmd,.inline-source");
    const code = one("code", block);
    const content = () => code.textContent.trim();
    const python = code.matches(".language-python, .mini-python");
    b.onclick = () =>
      copyText(b, content(), python ? "完整代码已复制" : "命令已复制");
    if (block.hasAttribute("data-linux")) continue;
    const script =
      code.classList.contains("language-bash") &&
      content()
        .split("\n")
        .every(
          (line) =>
            /^python3(?:\.12)? /.test(line) ||
            /^\.(qwen-venv|venv-eval)\/bin\/python /.test(line) ||
            line === "source .venv/bin/activate",
        );
    if (!script) continue;
    if (windows) {
      code.textContent = code.textContent
        .replace(/^python3\.12 /gm, "py -3.12 ")
        .replace(
          /^\.qwen-venv\/bin\/python /gm,
          ".\\.qwen-venv\\Scripts\\python.exe ",
        )
        .replace(/^\.venv-eval\/bin\/python /gm, ".\\.venv-eval\\Scripts\\python.exe ")
        .replace(/--evalscope \.venv-eval\/bin\/evalscope$/gm,
          "--evalscope .\\.venv-eval\\Scripts\\evalscope.exe")
        .replace(
          /^source \.venv\/bin\/activate$/gm,
          ".\\.venv\\Scripts\\Activate.ps1",
        )
        .replace(/^python3 /gm, "python ");
    }
    if (local) {
      const withPath = document.createElement("button");
      withPath.type = "button";
      withPath.className = "with-path";
      withPath.textContent = "复制含路径命令";
      const command = withDirectory(content().split("\n"));
      withPath.title = command;
      withPath.onclick = () =>
        copyText(withPath, command, "已复制目录和命令，可在终端粘贴");
      block.prepend(withPath);
    }
  }
  function checkOverflows() {
    for (const el of all(
      "article:not([hidden]) pre,article:not([hidden]) .tbl",
    )) {
      const scrolls =
        el.clientWidth > 0 &&
        (el.scrollWidth > el.clientWidth + 1 ||
          el.scrollHeight > el.clientHeight + 2);
      if (!el.nextElementSibling?.classList.contains("pan-hint")) {
        const msg = document.createElement("span");
        msg.className = "pan-hint";
        msg.textContent = "左右滑动或使用方向键查看完整内容";
        el.after(msg);
      }
      el.nextElementSibling.hidden = !scrolls;
      if (scrolls) {
        el.tabIndex = 0;
        if (!el.hasAttribute("aria-label"))
          el.setAttribute(
            "aria-label",
            el.tagName === "PRE" ? "代码，可横向滚动" : "可横向浏览的数据表",
          );
      } else el.removeAttribute("tabindex");
    }
  }
  window.addEventListener("resize", checkOverflows);
  document.addEventListener(
    "toggle",
    (e) => {
      if (e.target.open) requestAnimationFrame(checkOverflows);
    },
    true,
  );
  document.fonts.ready.then(checkOverflows);

  const finder = get("finder"),
    query = get("query"),
    results = get("matches");
  const entries = [];
  entries.push({
    name: "知识标签",
    kind: "复习",
    to: "topics",
    more: "按领域查看知识点 待复习",
  });
  for (const [key, item] of Object.entries(data.concepts)) {
    entries.push({
      name: item.label,
      kind: "知识点 · " + data.domains[item.field],
      to: "topics-" + key,
      concept: key,
      more: item.alias + " " + item.ask,
    });
  }
  for (const [path, code] of Object.entries(data.files)) {
    if (!path.endsWith(".py")) continue;
    const functions = Array.from(
      code.matchAll(/^\s*(?:def|class)\s+(\w+)/gm),
      (match) => match[1],
    );
    entries.push({
      name: path,
      kind: "代码",
      to: path,
      more: functions.join(" "),
      file: true,
    });
  }
  for (const week of weeks) {
    const id = "w" + week.no,
      first = one('[data-page="' + id + '"]');
    const figure = one(".reading-demo", first);
    entries.push({
      name: one("summary b", figure).textContent,
      kind: "第 " + Number(week.no) + " 周 · 随堂图解",
      to: id + "-figure",
      more: "D2L 动手学深度学习 Jupyter Notebook " + figure.textContent,
    });
    entries.push({
      name: "my_lab.py · " + id + " " + week.short,
      kind: "独立作业",
      to: id + "-starter",
      more:
        "labs/my_lab.py " + week.starter.signature + " " + week.starter.prompt,
    });
    entries.push({
      name: week.title,
      kind: "第 " + Number(week.no) + " 周",
      to: id,
      more: week.short + " " + week.outcome + " " + week.focus,
    });
    for (const lesson of all(".lesson", first)) {
      let node = lesson.nextElementSibling,
        body = "";
      while (node && !node.classList.contains("lesson")) {
        if (
          !node.classList.contains("exercise") &&
          !node.classList.contains("notes")
        )
          body += " " + node.textContent;
        node = node.nextElementSibling;
      }
      entries.push({
        name: week.short + " · " + lesson.children[1].textContent,
        kind: "第 " + Number(week.no) + " 周 " + lesson.id.at(-1) + " 课",
        to: id + "-" + lesson.id.at(-1),
        more: body,
      });
    }
    const solution = "s" + week.no;
    entries.push({
      name: one('[data-page="' + solution + '"] h1').textContent,
      kind: "W" + week.no + " 题解",
      to: solution,
      more:
        "solutions/" +
        id +
        "/solution.py " +
        week.short +
        " " +
        one('[data-page="' + solution + '"]').textContent,
    });
  }
  for (const clip of clips) {
    entries.push({
      name: clip.name,
      kind: "视频 · " + clip.week.toUpperCase() + " " + clip.lesson,
      to: clip.week + "-" + clip.lesson,
      more: clip.span,
    });
    entries.push({
      name: clip.task,
      kind: "课后题 · " + clip.week.toUpperCase() + " " + clip.lesson,
      to: clip.route,
      more: clip.prompt + " " + clip.name,
    });
  }
  entries.push({
    name: "DeepInfer 专题",
    kind: "源码学习",
    to: "deepinfer",
    more: "DeepSeek V4.1 Flash 离线推理",
  });
  for (const part of all("#deepinfer h2[id]")) {
    entries.push({
      name: "DeepInfer · " + part.textContent,
      kind: "源码学习",
      to: part.id,
      more: part.closest(".di-unit")?.textContent || "",
    });
  }
  for (const title of all("#qwen h2[id]")) {
    entries.push({
      name: "Qwen · " + title.textContent,
      kind: "模型实战",
      to: title.id,
      more: title.closest(".q-unit")?.textContent || "",
    });
  }
  entries.push({name: "昇腾训推实战", kind: "工程路线", to: "ascend",
    more: "升腾 Ascend 推理 训练 算子 通信 适配"});
  const ascTerms = {
    align: "模型迁移 适配 精度对齐 算子 torch_npu",
    measure: "压测 EvalScope 评测 P95 P99 SLA SLO goodput",
    reuse: "LMCache APC prefix cache KV Cache 前缀复用",
    split: "PD 分离 Prefill Decode 交接 KV 传输 Mooncake",
    tile: "内核 流水线 编译器 Ascend C tiling",
    train: "双卡 多卡 分布式训练 HCCL 通信 DDP",
    rollout: "RL Infra 强化学习 后训练 verl AReaL",
  };
  for (const [key, info] of Object.entries(data.ascend.jobs)) {
    const section = get("ascend-" + key).closest(".as-unit");
    entries.push({name: "昇腾 · " + info.short, kind: "W" + info.week + " 工程实战",
      to: "ascend-" + key, more: info.title + " Ascend 升腾 " + ascTerms[key] + " " + section.textContent});
  }
  entries.push({name:"昇腾 · 真机清单与交付模板",kind:"工程实战",to:"ascend-hardware",
    more: "升腾 " + get("as-machine").textContent});
  for (const [key, info] of Object.entries(data.papers)) {
    const section = one('[data-paper="' + key + '"]');
    entries.push({
      name: info.paper,
      paperTitle: info.paper.split(" · ")[0].toLowerCase(),
      kind: "前沿精读 · " + info.name,
      to: "frontier-" + key,
      more: info.question + " " + section.textContent,
    });
  }
  for (const [slug, title] of Object.entries(data.titles)) {
    if (["deepinfer", "topics", "ascend"].includes(slug)) continue;
    if (!/^[ws]\d{2}$/.test(slug))
      entries.push({
        name: title,
        kind: "指南",
        to: slug,
        more:
          slug === "notebook"
            ? "周记 备份"
            : one('[data-page="' + slug + '"]').textContent,
      });
  }
  let selected = 0;
  function chooseMatch(index) {
    const links = all("a", results);
    if (!links.length) return;
    selected = (index + links.length) % links.length;
    links.forEach((a, i) => a.classList.toggle("selected", selected === i));
    links[selected].scrollIntoView({ block: "nearest" });
  }
  function find() {
    const text = query.value.trim().toLowerCase();
    const terms = text.split(/\s+/);
    const hit = entries
      .map((entry) => {
        const name = entry.name.toLowerCase();
        const base = (name + " " + entry.kind + " " + entry.to).toLowerCase();
        const full = base + " " + entry.more.toLowerCase();
        return {
          entry,
          rank:
            entry.paperTitle === text
              ? 6
              : entry.concept && knowledge.exact(entry.concept, text)
              ? 5
              : entry.file && entry.more.toLowerCase().split(" ").includes(text)
              ? 4
              : terms.every((t) => full.includes(t))
              ? terms.every((t) => name.includes(t))
                ? 3
                : terms.every((t) => base.includes(t))
                ? 2
                : 1
              : 0,
        };
      })
      .filter((item) => item.rank)
      .sort((a, b) => b.rank - a.rank);
    const suggestions = text
      ? hit.slice(0, 25).map((item) => item.entry)
      : ["topics", "videos", "figures", "labs", "solutions", "notebook", "review"].map(
          (to) => entries.find((e) => e.to === to),
        );
    get("find-status").textContent = !text
      ? "常用入口"
      : !hit.length
      ? "没有找到相关内容。试试 KV、并行或 w03。"
      : hit.length + " 条匹配" + (hit.length > 25 ? "，显示前 25 条" : "");
    results.replaceChildren();
    for (const entry of suggestions) {
      const a = document.createElement("a"),
        label = document.createElement("span"),
        kind = document.createElement("small");
      a.href = entry.file ? entry.to : "#" + entry.to;
      if (entry.concept) {
        a.dataset.concept = entry.concept;
        a.setAttribute("aria-haspopup", "dialog");
      }
      label.textContent = entry.name;
      kind.textContent = entry.kind;
      if (entry.file) {
        a.onclick = (e) => {
          e.preventDefault();
          finder.close();
          openPreview(entry.to);
        };
      }
      a.append(label, kind);
      results.append(a);
    }
    results.scrollTop = 0;
    chooseMatch(0);
  }
  function openSearch() {
    if (one("dialog[open]")) return;
    menu(false, false);
    query.value = "";
    finder.showModal();
    find();
    query.focus();
  }
  get("search").onclick = openSearch;
  get("hotkey").textContent = /Mac|iPhone|iPad/.test(navigator.platform)
    ? "⌘ K"
    : "Ctrl K";
  query.oninput = find;
  query.addEventListener("keydown", (e) => {
    if (e.isComposing) return;
    if (e.key === "Escape") {
      e.preventDefault();
      finder.close();
      return;
    }
    if (["ArrowDown", "ArrowUp"].includes(e.key)) {
      e.preventDefault();
      chooseMatch(selected + (e.key === "ArrowDown" ? 1 : -1));
    }
    if (e.key === "Enter") {
      e.preventDefault();
      one("a.selected", results)?.click();
    }
  });
  window.addEventListener("keydown", (e) => {
    document.body.classList.add("by-key");
    if (document.body.classList.contains("menu-on")) {
      trapDrawer(e);
      return;
    }
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      openSearch();
    }
  });
  window.addEventListener(
    "pointerdown",
    () => document.body.classList.remove("by-key"),
    { passive: true },
  );
  renderState();
  go();
})();
