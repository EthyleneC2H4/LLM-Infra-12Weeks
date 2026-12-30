"""课程内就近跳转。用函数名和样例字段定位，让源码挪行后仍能重新构建。"""

import ast
import re

from activities import LABS, baseline_tag
from bs4 import BeautifulSoup


def fragment(markup):
    return BeautifulSoup(markup, "html.parser")


def link(href, text, icon="", **data):
    a = fragment("<a></a>").a
    a["href"] = href
    if icon:
        a.append(
            fragment(f'<svg class="ic" aria-hidden="true"><use href="#i-{icon}"></use></svg>')
        )
    a.append(text)
    for key, value in data.items():
        a["data-" + key] = value
    if data.keys() & {"write", "starter", "root"}:
        a["aria-haspopup"] = "dialog"
    return a


def links(name, *items):
    row = fragment(f'<div class="step-links {name}"></div>').div
    for item in items:
        row.append(item)
    return row


def write(week, text, prompt, key, topic):
    return link(
        f"#{week}-notes",
        text,
        "notes",
        write=week,
        prompt=prompt,
        entry=f"{week}-{key}",
        topic=topic,
    )


def anchor(node, key):
    node["id"] = key
    node["tabindex"] = "-1"
    node["data-section"] = ""


def anchor_sections(page, slug):
    if re.fullmatch(r"s\d\d", slug):
        keys = {"D": "d", "A 和 B": "ab", "C": "lab"}
        for h in page.select("h2")[1:]:
            key = keys.get(h.get_text().split(" · ")[0], "more")
            anchor(h, slug + "-" + key)
        for a in page.select(f'a[href="#w{slug[1:]}"]'):
            if "实验" in a.get_text():
                a["href"] += "-C"
        for a in page.select('a[href="#review"]'):
            if "模板" in a.get_text():
                a["href"] = "#review-report"
    if slug == "labs":
        for heading, key in zip(
            page.select("h2"),
            ["start", "tests", "extra", "bench", "pythia", "qwen", "vllm", "help"],
            strict=True,
        ):
            anchor(heading, f"labs-{key}")
        anchor(page.h3, "labs-weekly")
        directory = link("#labs-root", "查看学习包目录", "folder", root="")
        directory["id"] = "labs-root"
        page.h2.insert_after(links("root-links", directory))
        for row in page.select("table")[1].select("tbody tr"):
            row.a["href"] += "-C"
        for row in page.select("table")[2].select("tbody tr"):
            cell = row.td
            no = cell.get_text(strip=True)
            cell.clear()
            cell.append(link(f"#w{no}-extra", no))
        for a in page.select('a[href^="#s"]'):
            if a.get_text(strip=True) in ("计时口径", "计时记录"):
                a["href"] += "-more"
    if slug == "solutions":
        for row in page.select("tbody tr"):
            row.a["href"] += "-D"
    if slug == "capstone":
        for heading, key in zip(
            page.select("h2"), ["plan", "table", "p95", "rerun", "deploy"], strict=True
        ):
            anchor(heading, "capstone-" + key)


def starter_info(page, root, w):
    # Use the public function's parameter names. Never serialize a learner's implementation.
    source = (root / "solutions" / w / "solution.py").read_text(encoding="utf-8")
    fn = next(
        n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == w
    )
    params = ", ".join(p.arg for p in fn.args.args)
    prompt = (
        page.select_one('a[href="labs/my_lab.py"]').parent.find_next_sibling("p").get_text()
    )
    return {
        "signature": f"def {w}({params}):",
        "prompt": prompt,
        "line": 10 + (int(w[1:]) - 1) * 5,
    }


def locate_files(page, slug, files, root):
    """Resolve only course links. Local editor paths are constructed at runtime."""
    if page.select_one(".lab-steps"):
        connect_fields(page, slug, files)
    for a in page.select("a[href]"):
        path = a["href"]
        if path.startswith(("#", "https://")):
            continue
        if path == "labs/my_lab.py":
            work = link("#labs-starter", a.get_text(), starter="current")
            if slug == "labs":
                work["id"] = "labs-starter"
            a.replace_with(work)
            continue
        if path not in files and not a.has_attr("data-find"):
            continue
        if path not in files:
            local = (root / path).resolve()
            if (
                not local.is_relative_to(root)
                or not path.startswith(("examples/", "labs/", "solutions/"))
                or local.suffix not in {".py", ".json", ".jsonl", ".csv"}
                or local == root / "labs/my_lab.py"
            ):
                raise ValueError(f"无效的预览路径 {path}")
            files[path] = local.read_text(encoding="utf-8")
        a["data-file"] = path
        a["target"] = "_blank"
        a["rel"] = "noopener"
        a["aria-haspopup"] = "dialog"
        marker = a.attrs.pop("data-find", None)
        text = a.get_text(strip=True)
        if path == "examples/w12/w12-cached-raw.csv" and slug in {"s12", "capstone"}:
            marker = "1,64,4,True,31,"
            a["data-field"] = "第 1 轮 · 64 输入 · 并发 4 · 请求 31"
        if path.endswith("w12/diagnose.py"):
            marker = "def summarize("
        if not marker and not a.has_attr("data-line") and path.endswith(".py"):
            # Existing Markdown links often name the exact function in their label.
            marker = source_marker(files[path], slug, path, text)
        if marker:
            for n, line in enumerate(files[path].splitlines(), 1):
                if marker in line:
                    a["data-line"] = str(n)
                    break
            else:
                raise ValueError(f"{slug} 无法定位 {path} 中的 {marker}")
        if a.has_attr("data-field") and path.endswith(".json"):
            pair_sample(a, files, slug)


def field_line(source, key):
    """Return the line in a pretty-printed run, skipping parameters before result."""
    lines = source.splitlines()
    index = next(n for n, line in enumerate(lines) if '"result":' in line)
    if key == "pairs[5]":
        return next(n for n, line in enumerate(lines, 1) if '"5 =→' in line)
    for part in key.split("."):
        index = next(
            (j for j in range(index + 1, len(lines)) if f'"{part}":' in lines[j]), None
        )
        if index is None:
            return None
    return index + 1


def pair_sample(a, files, week):
    """Keep the observation fixed when the reader changes the experimental condition."""
    no = week[1:]
    _, variant, label, _, _ = LABS[no]
    key = a["data-field"]
    if no == "11" and key == "pages":
        variant, label = "b8", "页长 8"
    base = baseline_tag(no)
    prefix = f"examples/{week}/{week}-"
    is_base = a["href"] == prefix + base + ".json"
    other = prefix + (variant if is_base else base) + ".json"
    line = field_line(files[other], key)
    if line is not None:
        a["data-peer"] = other
        a["data-peer-line"] = str(line)
        a["data-toggle"] = label if is_base else "基准"
        a["data-current-run"] = "基准" if is_base else label


def connect_fields(page, week, files):
    """Named observations in the lab instructions jump to their row, including nested keys."""
    no = week[1:]
    if no == "12":  # Separate CSV links below the SSE instructions.
        return
    variant = LABS[no][1]
    control = "b8" if no == "11" else variant
    rows = page.select(".lab-steps > li")
    for i, row in enumerate(rows):
        tag = baseline_tag(no) if i == 0 or no == "02" else control
        path = f"examples/{week}/{week}-{tag}.json"
        for code in row.select("code"):
            if code.parent.name == "a":
                continue
            name = code.get_text()
            key = {"[4,4,4,4]": "uniform", "[13,1,1,1]": "skew"}.get(name, name.split("/")[0])
            if not re.fullmatch(r"\w+(?:\.\w+)?", key):
                continue
            if key in {"answer_ce", "exact"} and no in {"02", "10"}:
                key = {"02": "held_out", "10": "validation"}[no] + "." + key
            line = field_line(files[path], key)
            if line is None:
                continue
            action = link(path, "", field=key, line=str(line))
            action["class"] = "metric"
            action["title"] = (
                "在" + ("基准" if tag == baseline_tag(no) else "对照") + "样例中查看 " + key
            )
            code.wrap(action)
        if row.select_one(".metric"):
            for extra in row.select("a[data-find]"):
                if extra.get_text(strip=True) in {"查看基准", "查看对照"}:
                    extra.decompose()


def source_marker(source, slug, path, label):
    # Prefer a literal name in the link, then the topic of the lesson.
    for symbol in re.findall(r"[A-Za-z_]\w*", label, re.ASCII):
        for kind in ("def ", "class "):
            if kind + symbol + "(" in source:
                return kind + symbol + "("
    if label.startswith("逐步生成"):
        return "def stream("
    no = slug[1:]
    if path == "labs/check.py" and no in LABS:
        return f"if w == {int(no)}:"
    specific = {
        ("03", "labs/training.py"): "def save(",
        ("06", "labs/systems.py"): "def tiled_attention(",
        ("07", "labs/systems.py"): "def _ddp_worker(",
        ("09", "labs/systems.py"): "def tiled_attention(",
        ("10", "labs/inference.py"): "def fake_quant(",
        ("11", "labs/inference.py"): "def schedule(",
    }
    if (no, path) in specific:
        return specific[no, path]
    if no in LABS and path == f"labs/{LABS[no][0]}.py":
        return f"def w{no}("
    return {
        "labs/budget.py": "def curve(",
        "labs/compile_demo.py": "def compare(",
        "labs/compare.py": "def report(",
        "labs/device_add.py": "def measure(",
        "labs/qwen_probe.py": "def main(",
        "labs/run.py": "def run(",
        "labs/pythia.py": "def measure(",
        "labs/tiny.py": "def targets(" if no == "01" else "class TinyLM(",
        "labs/systems.py": "def _ddp_worker(",
        "labs/service.py": "def handler(",
        "labs/training.py": "def train_step(",
    }.get(path)


def connect_lessons(page, no, lessons, question):
    w, s = "w" + no, "#s" + no
    for h in lessons[:2]:
        prompt = h.find_next_sibling("ul").find_next_sibling("p")
        letter = h["id"][-1]
        anchor(prompt, f"{w}-task{letter}")
        prompt.insert_after(
            links(
                "recap-links",
                write(
                    w,
                    "写下复述",
                    prompt.get_text().removeprefix("合上视频").strip(),
                    "recap" + letter,
                    f"{letter} 课 · 复述",
                ),
                link(s + "-ab", "对照讲解", "book"),
            )
        )

    recall = lessons[2].find_next_sibling("details", class_="recall")
    if recall.a:
        recall.a["href"] += {
            "02": "-lab",
            "03": "-lab",
            "04": "-lab",
            "05": "-lab",
            "07": "-ab",
            "09": "-ab",
            "12": "-lab",
        }.get(no, "-d")
    command = lessons[2].find_next_sibling("div", class_="cmd")
    plan = command.find_previous_sibling("p")
    if "写出本次预测" not in plan.get_text():
        raise ValueError(f"{w} 找不到实验前的预测说明")
    plan.select_one('a[href="#labs-root"]')["data-root"] = ""
    prediction = fragment('<p class="prediction"><b>先猜一下</b></p>').p
    prediction.append(question + "　")
    prediction.append(
        link(
            f"#{w}-notes",
            "写下预测",
            write=w,
            entry=w + "-predict",
            prompt=question,
            topic="C 课 · 实验预测",
        )
    )
    plan.insert_after(prediction)
    module, variant, label, first, second = LABS[no]
    base = baseline_tag(no)
    prefix = f"examples/{w}/{w}-"

    def result(tag, label, key):
        return link(f"{prefix}{tag}.json", label, "data", find=f'"{key}":', field=key)

    lab_links = links(
        "lab-links",
        link(f"labs/{module}.py", "实验源码 · " + w, "code", find=f"def {w}("),
        result(base, "开启缓存" if no == "12" else "基准样例", first),
        result(variant, "对照 · " + label, second if no in {"06", "07"} else first),
        link(s + "-lab", "实验解析", "book"),
    )
    if no == "11":
        lab_links.contents[-1].insert_before(result("b8", "对照 · 页长 8", "pages"))
    command.insert_after(lab_links)
    items = command.find_next_sibling("ol")
    items["class"] = "lab-steps"
    one, two, third, *more_steps = items.find_all("li", recursive=False)
    for item in more_steps:
        item.append(link(s + "-lab", "查看隔离权重示例"))
    if no == "12":
        one.append(link("#labs-bench", "完整压测步骤"))
        column = next(c for c in two.select("code") if c.get_text() == "queue_ms")
        action = link(
            prefix + "cached-raw.csv",
            "",
            find="1,64,4,True,31,",
            field="第 1 轮 · 64 输入 · 并发 4 · 请求 31",
        )
        action["class"] = "metric"
        action["title"] = "打开样例中处在 TTFT P95 的请求"
        column.wrap(action)
        logs = links("trace-links")
        for tag, name in (("cached", "有缓存"), ("plain", "无缓存")):
            for suffix, title in (("raw", "逐请求"), ("summary", "汇总")):
                logs.append(
                    link(
                        f"{prefix}{tag}-{suffix}.csv", f"{name} · {title}", find="input_tokens"
                    )
                )
        two.append(logs)
        third.append(link("#capstone-deploy", "部署图示例"))
    else:
        if not one.a:
            one.append(result(base, "查看基准", first))
        if not two.a:
            two.append(result("b8" if no == "11" else variant, "查看对照", second))
    if no == "01":
        one.a["data-find"] = "def w01("
    if no == "09":
        one.a["data-find"] = "def stream("
    if no in {"09", "11"}:
        anchor(page.select_one(".sandbox"), f"{w}-demo")
    # Make the starter and the exact public test reachable without displaying the solution.
    starter = lessons[3].find_next_sibling("p").a
    editor = link(f"#{w}-starter", "my_lab.py", starter=w)
    editor["id"] = w + "-starter"
    starter.replace_with(editor)
    check = lessons[3].find_next_sibling("div", class_="cmd")
    check.insert_before(
        links(
            "starter-links",
            link(f"#{w}-starter", "打开作业 · " + w, "exercise", starter=w),
            link("labs/check.py", "查看本题测试", "code", find=f"if w == {int(no)}:"),
            link("#labs-tests", "自测说明", "help"),
        )
    )
    test = next(h for h in page.select("h3") if h.get_text() == "闭卷自测")
    prompt = test.find_next_sibling("p")
    prompt.append("　")
    prompt.append(
        write(w, "先写我的回答", prompt.get_text().strip(), "self", "D 课 · 闭卷自测")
    )
    extra = next(h for h in page.select("h2") if h.get_text() == "有余力再做")
    extra.string = "按可用时间加练"
    trial = page.select_one("details.transfer")
    deep = page.select_one("details.deepening")
    anchor(trial, w + "-transfer")
    anchor(deep, w + "-extra")
    trial.append(
        links(
            "trial-links",
            write(
                w,
                "写下我的实验结论",
                trial.p.get_text().split("　", 1)[-1]
                + " 哪个变量改变了？记录两组读数和结论的适用条件。",
                "transfer",
                "变式练习",
            ),
            link("#" + w + "-notes", "本周笔记", "notes"),
        )
    )
    extra_text = deep.find_all("p")[-1]
    after = links("extra-links")
    after.append(
        write(w, "记下进阶收获", extra_text.get_text().split("　", 1)[-1], "deep", "进阶追问")
    )
    if no not in {"04", "08", "12"}:
        after.append(link(s + "-more", "加练示范", "book"))
    if no == "01":
        after.append(link("labs/qwen_probe.py", "分词脚本", "code", find="def main("))
        after.append(link("examples/w01/qwen-en.json", "英文样例", "data", find="text"))
    if no == "03":
        after.append(link("examples/w03/pythia.json", "快照样例", "data", find="step"))
        after.append(link("labs/budget.py", "固定预算脚本", "code", find="def curve("))
    if no == "06":
        after.append(link("labs/compile_demo.py", "编译计时脚本", "code", find="def compare("))
    if no == "09":
        after.append(link("#" + w + "-demo", "打开 KV 计算器", "data"))
        after.append(link("labs/qwen_probe.py", "Qwen 脚本", "code", find="def main("))
    if no == "11":
        after.append(link("#w11-demo", "推演调度过程", "data"))
    if after.contents:
        extra_text.insert_after(after)
    for a in page.select('a[href="#labs"]'):
        if no in {"01", "03", "09", "12"}:
            a["href"] += "-" + {"01": "qwen", "03": "pythia", "09": "qwen", "12": "vllm"}[no]
    for a in page.select('a[href="#review"]'):
        if "模板" in a.get_text():
            a["href"] = "#review-report"


def connect_review(page):
    # The Markdown entry points are attached to the headings below in the reader.
    for jump in page.select("a[name]"):
        parent = jump.parent
        jump.decompose()
        if parent.name == "p" and not parent.get_text(strip=True):
            parent.decompose()
    for n in (1, 2, 3):
        heading = next(h for h in page.select("h3") if h.get_text().startswith(f"第 {n} 关"))
        anchor(heading, f"review-gate{n}")
        tasks = heading.find_next_sibling("ol")
        tasks["class"] = "gate-steps"
        tasks.find_next_sibling("details").insert_after(
            links(
                "gate-links",
                write(
                    f"w{n * 4:02}",
                    "写验收记录",
                    "分别写出三项任务的结果、证据和仍待验证的地方。",
                    "gate",
                    f"第 {n} 关 · 验收记录",
                ),
                link(f"#s{n * 4:02}-more", "对照验收示范", "book"),
                link(f"#w{n * 4:02}-finish", "回到 D 课确认完成", "back"),
            )
        )
    anchor(page.select("h2")[-1], "review-report")
