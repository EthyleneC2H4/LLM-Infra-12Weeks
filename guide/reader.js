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
  const storageKey = "llminfra.12weeks.v1";
  const themeKey = "llminfra.theme";

  // Playback happens on the original site. Store only times the learner enters.
  const clipsById = new Map(clips.map((c) => [c.id, c]));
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
    url.searchParams.set("t", stamp + "s");
    return url.href;
  }
  function resumeClip() {
    const id = Object.keys(state.stops)
      .reverse()
      .find((key) => {
        const c = clipsById.get(key);
        return c && !state.done[c.week + c.lesson] && !state.seen[key];
      });
    return clipsById.get(id);
  }

  const fields = ["done", "notes", "answers", "seen", "stops"];
  const validKeys = {
    done: new Set(weekIds.flatMap((id) => letters.map((k) => id + k))),
    stops: new Set(clipsById.keys()),
    notes: new Set(weekIds),
    answers: new Set(weekIds),
    seen: new Set(clips.map((v) => v.id)),
  };
  const empty = () => ({
    done: {},
    notes: {},
    answers: {},
    seen: {},
    stops: {},
  });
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
          (field === "notes"
            ? typeof v === "string"
            : field === "answers"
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
    const text = localStorage.getItem(storageKey);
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
  function change(field, key, value) {
    // Another tab may have just written another week. Only apply this specific edit.
    if (canSave) {
      try {
        state = readLatest();
      } catch {
        canSave = false;
      }
    }
    if (field === "stops") {
      delete state.stops[key]; // reinserting records the newest stop
      if (value !== null) delete state.seen[key];
    }
    if (field === "seen" && value) delete state.stops[key];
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
    theme = localStorage.getItem(themeKey);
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
      const kickoff = first && !paused && video === clips[0];
      const section = letters.indexOf(letter);
      phase.textContent = "第 " + Number(week.no) + " 周 · " + letter + " 课";
      clock.textContent = kickoff
        ? "前 45 分钟"
        : labels[section] + " " + [90, 90, 100, 80][section] + " 分钟";
      title.textContent = week.title;
      desc.textContent = kickoff
        ? "跟着 Karpathy 切分文本，预测下一枚 token。"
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
      start.href = "#" + id + (kickoff ? "" : "-" + letter);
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
    }
    for (const link of all("[data-current]"))
      link.href = start.getAttribute("href");
  }
  function progress() {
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
    for (const el of all("[data-jump]"))
      el.classList.toggle("complete", !!state.done[el.dataset.jump]);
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

  function filterVideos() {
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
      const link = one("a", button.closest(".clip"));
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
  get("video-status").onchange = filterVideos;
  get("clear-videos").onclick = () => {
    get("video-week").value = "all";
    get("video-status").value = "all";
    filterVideos();
    get("video-week").focus();
  };

  let editingClip;
  const stamp = get("stamp"),
    stampInput = get("stamp-time");
  for (const b of all("[data-stamp]")) {
    b.onclick = () => {
      editingClip = clipsById.get(b.dataset.stamp);
      const start = clipStart(editingClip);
      get("stamp-name").textContent = editingClip.name;
      get("stamp-range").textContent =
        printTime(start) + "–" + printTime(start + editingClip.seconds);
      const current = state.stops[editingClip.id];
      stampInput.value = current === undefined ? "" : printTime(current);
      stampInput.placeholder =
        "如 " + printTime(start + Math.min(120, editingClip.seconds - 1));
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
      get("quick-text").value = state.notes[editing] || "";
  }
  for (const note of all("[data-note]")) {
    note.addEventListener("input", () => {
      change("notes", note.dataset.note, note.value);
      syncNotes();
    });
  }
  for (const button of all("[data-quick-note]")) {
    button.onclick = () => {
      editing = button.dataset.quickNote;
      const week = weeks[weekIds.indexOf(editing)];
      get("quick-title").textContent =
        "第 " + Number(week.no) + " 周　" + week.short;
      get("quick-caption").textContent = week.focus;
      get("quick-text").value = state.notes[editing] || "";
      get("quick").showModal();
      get("quick-text").focus();
    };
  }
  get("quick-text").oninput = (e) => {
    if (editing) {
      change("notes", editing, e.target.value);
      syncNotes();
    }
  };
  get("quick").addEventListener("close", () => {
    editing = null;
    syncNotes();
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
  function exportNotes() {
    const lines = [
      "# 大模型系统 · 学习周记",
      "",
      "当前进度 " + get("nprogress").textContent,
      "",
    ];
    for (const week of weeks) {
      const id = "w" + week.no;
      lines.push("## " + id.toUpperCase() + " · " + week.title, "");
      letters.forEach((k, i) =>
        lines.push(
          "- [" +
            (state.done[id + k] ? "x" : " ") +
            "] " +
            k +
            " 课 · " +
            labels[i],
        ),
      );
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
      lines.push("", state.notes[id] || "（本周尚无笔记）", "");
    }
    download(
      "LLM-Infra-周记.md",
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
      download("LLM-Infra-学习备份.json", dump, "application/json");
      toast("学习记录备份已生成");
    };
  get("restore").onclick = () => get("backup-file").click();
  get("backup-file").onchange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    try {
      const dump = JSON.parse(await file.text());
      if (dump.format !== storageKey)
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
            " 份周记。导入将替换当前浏览器的学习记录，是否继续？",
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
  let sectionFrame = false;
  function updateSections() {
    sectionFrame = false;
    const page = one("article:not([hidden])");
    const steps = one(".steps", page);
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
  function go() {
    const [id, place] = (location.hash.slice(1) || "home").split("-");
    active = Object.hasOwn(data.titles, id) ? id : "home";
    menu(false, false);
    for (const item of all("[data-page]"))
      item.hidden = item.dataset.page !== active;
    const page = one("article:not([hidden])");
    navActive();
    get("crumb").textContent = data.titles[active];
    document.title = data.titles[active] + " · 大模型系统学习手册";
    get("source").href = data.docs[active];
    let target = null;
    if (place === "code" && /^s\d{2}$/.test(active)) {
      const panel = get("code-" + active);
      panel.open = true;
      target = one("summary", panel);
    } else if (/^w\d{2}$/.test(active)) {
      if (place === "notes") target = get("note" + active);
      if (letters.includes(place)) target = get(active + place);
    }
    if (target) focusAt(target);
    else {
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
    else location.hash = hash;
  }
  window.addEventListener("hashchange", go);
  document.addEventListener("click", (e) => {
    const link = e.target.closest('a[href^="#"]');
    if (!link || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    if (link.closest("#finder")) get("finder").close();
    if (link.closest("#aside")) menu(false, false);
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
  const preview = get("preview");
  function openPreview(path) {
    get("previewname").textContent = path;
    get("previewbody").textContent = data.files[path] || "";
    preview.showModal();
    get("previewbody").parentElement.scrollTo(0, 0);
  }
  for (const a of all("[data-file]")) {
    a.onclick = (e) => {
      if (e.metaKey || e.ctrlKey || e.shiftKey) return;
      e.preventDefault();
      openPreview(a.dataset.file);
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
  for (const b of all(".copy")) {
    b.addEventListener("click", async () => {
      const code = one("code", b.closest(".cmd,.inline-source"));
      try {
        await navigator.clipboard.writeText(code.textContent.trim());
        toast(
          code.classList.contains("language-python")
            ? "完整代码已复制"
            : "命令已复制",
        );
        const text = one("span", b) || b;
        text.textContent = "已复制";
        b.classList.add("copied");
        clearTimeout(b.feedbackTimer);
        b.feedbackTimer = setTimeout(() => {
          b.classList.remove("copied");
          text.textContent = one("span", b) ? "复制" : "复制代码";
        }, 1500);
      } catch {
        const r = document.createRange();
        r.selectNodeContents(code);
        const selected = window.getSelection();
        selected.removeAllRanges();
        selected.addRange(r);
        toast("内容已选中，可用系统复制快捷键");
      }
    });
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
  for (const clip of clips)
    entries.push({
      name: clip.name,
      kind: "视频 · " + clip.week.toUpperCase() + " " + clip.lesson,
      to: clip.week + "-" + clip.lesson,
      more: clip.span,
    });
  for (const [slug, title] of Object.entries(data.titles)) {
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
            entry.file && entry.more.toLowerCase().split(" ").includes(text)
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
      : ["videos", "labs", "solutions", "notebook", "review"].map((to) =>
          entries.find((e) => e.to === to),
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
