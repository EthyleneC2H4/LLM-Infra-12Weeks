"""将 Qwen.md 的视频、实验、交付要求生成离线阅读页。"""

import json
from urllib.parse import parse_qs, urlsplit

from lesson_links import anchor, fragment, write

TOPICS = {"1": "部署与推理", "2": "继续训练", "3": "监督微调", "4": "奖励学习"}
NOTES = {"1": "w01", "2": "w03", "3": "w04", "4": "w12"}
PRACTICE = {
    "1": [("动手", "试两种解码"), ("缓存实验", "测缓存")],
    "2": [("动手", "运行训练"), ("检查梯度", "检查梯度"), ("比较损失", "比较损失")],
    "3": [("先手算", "标出监督位置"), ("动手", "训练适配器")],
    "4": [("动手", "手算奖励"), ("训练时把", "运行采样"), ("先在 rl", "检查更新次数")],
}


def seconds(stamp):
    total = 0
    for piece in stamp.split(":"):
        total = 60 * total + int(piece)
    return total


def clip_data(li, no):
    source = li.a.extract()
    span, name = source.get_text(strip=True).split(" · ", 1)
    start, end = map(seconds, span.split("–"))
    query = parse_qs(urlsplit(source["href"]).query)
    video = query["v"][0]
    if start != int(query["t"][0].removesuffix("s")) or end <= start:
        raise ValueError(f"视频时间范围有误 {span}")
    jump = li.select_one('a[href^="https://www.youtube.com/"]')
    point = start
    if jump:
        params = parse_qs(urlsplit(jump["href"]).query)
        point = int(params["t"][0].removesuffix("s"))
        if (
            params["v"] != [video]
            or not start <= point < end
            or point != seconds(jump.get_text().split()[-1])
        ):
            raise ValueError(f"视频回看位置不符 {name}")
    if not li.select_one('a[href^="labs/qwen_practice/"]'):
        raise ValueError(f"视频缺少配套代码 {name}")
    return {
        "id": f"qw_{video}_{start}",
        "name": name,
        "span": span,
        "seconds": end - start,
        "href": source["href"],
        "lesson": "Qwen",
        "week": NOTES[no],
        "unit": no,
        "pause": point,
    }


def render_qwen(page, template, files):
    sections = {}
    for marker in page.select("a[name]"):
        key = marker["name"]
        title = marker.find_next("h2")
        anchor(title, "qwen-" + key)
        sections[key] = title
        marker.parent.decompose()
    lead = page.h1.find_next_sibling("p")
    lead["class"] = "di-lead"
    lead.insert_after(fragment(template("qwen-home", topics=TOPICS)))
    sections["start"].find_next_sibling("p").insert_after(fragment(template("qwen-ticket")))
    ready = next(p for p in page.select("p") if p.get_text().startswith("环境已经准备好"))
    ready["id"] = "qwen-ready"
    ready["tabindex"] = "-1"
    sections["cloud"].find_next_sibling("p").insert_after(fragment(template("qwen-budget")))
    # The browser may be on a Mac or Windows laptop while the terminal is on a Linux GPU host.
    for block in page.select(".cmd"):
        if "--device cuda" in block.code.get_text():
            block["data-linux"] = ""
            block.button.span.string = "复制 Linux 命令"
            block.button["aria-label"] = "复制云端 Linux 命令"
    for a in page.select('a[href^="examples/qwen/"]'):
        if a["href"] == "examples/qwen/probes.json":
            fields = {
                "实际缓存记录": "cpu_cache",
                "服务实测": "cpu_service",
                "MPS 记录": "mps_smoke",
            }
            a["data-find"] = json.dumps(fields[a.get_text(strip=True)]) + ":"
            continue
        a["data-find"] = (
            '"grad_norm":' if a.get_text(strip=True) == "训练日志" else '"metrics":'
        )
    # Use the same saved reports as the plain Markdown table and detect any stale values.
    table = page.select_one(".tbl")
    for tr in table.select("tbody tr"):
        data = json.loads(files[tr.a["href"]])
        values = [
            data["metrics"][k]
            for k in ("format_ok", "free_exact", "route_exact", "category_ok", "priority_ok")
        ]
        if values != [int(c.get_text()) for c in tr.select("td")[1:]]:
            raise ValueError(f"Qwen 讲义和报告不一致 {data['stage']}")
    table.replace_with(
        fragment(template("qwen-results", links=" · ".join(str(a) for a in table.select("a"))))
    )
    clips = []
    for no, topic in TOPICS.items():
        title = sections[no]
        unit = fragment(f'<section class="q-unit" data-q-unit="{no}"></section>').section
        title.insert_before(unit)
        while unit.next_sibling:
            node = unit.next_sibling
            if node.name == "h2" and node is not title:
                break
            unit.append(node.extract())
        media = unit.find("ul", recursive=False)
        entries = []
        for index, (li, (text, action)) in enumerate(
            zip(media.find_all("li", recursive=False), PRACTICE[no], strict=True)
        ):
            clip = clip_data(li, no)
            task = next(
                p for p in unit.find_all("p", recursive=False) if p.get_text().startswith(text)
            )
            target = "qwen-do" + no + ("" if text == "动手" else chr(ord("a") + index))
            task["id"] = target
            task["tabindex"] = "-1"
            clip.update(target=target, action=action)
            clips.append(clip)
            entries.append((clip, li.decode_contents().strip()))
        media.replace_with(fragment(template("qwen-clips", entries=entries, no=no)))
        if no == "4":
            unit.select_one("#qwen-do4").insert_after(fragment(template("qwen-reward")))
        work = next(
            d
            for d in unit.find_all("details", recursive=False)
            if d.summary.get_text().startswith("手写")
        )
        work["class"] = "q-work"
        work["id"] = "qwen-task" + no
        work.select_one(".cmd").insert_after(fragment(template("qwen-work")))
        question = next(
            p for p in unit.find_all("p", recursive=False) if p.get_text().startswith("闭卷")
        )
        question["class"] = "q-recall"
        question.append("　")
        question.append(
            write(
                NOTES[no],
                "写下实验结论",
                question.get_text().removeprefix("闭卷").strip(),
                "qwen" + no,
                "Qwen · " + topic,
            )
        )
        unit.append(
            fragment(
                template(
                    "qwen-end", no=no, following=str(int(no) + 1) if no != "4" else "board"
                )
            )
        )
    if len({c["id"] for c in clips}) != len(clips):
        raise ValueError("Qwen 片段位置重复")
    return clips
