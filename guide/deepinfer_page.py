"""Render the DeepInfer track from DeepInfer.md, retaining the original timecodes and source links."""

import json
from urllib.parse import parse_qs, urlsplit

from deepinfer_practice import CAPTIONS, CHOICES, RAW, SAMPLE, experiment
from lesson_links import anchor, fragment, write

TOPICS = {
    "08": "并行拓扑",
    "09": "窗口与前缀",
    "10": "低精度布局",
    "11": "异步调度",
    "12": "吞吐复算",
}


def seconds(timecode):
    value = 0
    for part in timecode.split(":"):
        value = value * 60 + int(part)
    return value


def video_meta(no, a):
    span, name = a.get_text(strip=True).split(" · ", 1)
    start, end = map(seconds, span.split("–"))
    url = urlsplit(a["href"])
    if int(parse_qs(url.query)["t"][0]) != start or not start < end <= 8416:
        raise ValueError(f"视频起点或区间不符：{span}")
    return {
        "id": f"di_{url.path.strip('/').split('/')[-1]}_{start}",
        "start": start,
        "week": "w" + no,
        "lesson": "DeepInfer",
        "name": name,
        "span": span,
        "seconds": end - start,
        "href": a["href"],
    }


def render_segment(no, media, template, outputs, files):
    """A single clip, its pause, the question, the commands and their matching output."""
    item = media.li
    clip = video_meta(no, item.a.extract())
    pause = item.a
    url = urlsplit(pause["href"])
    point = int(parse_qs(url.query)["t"][0])
    start = clip["start"]
    if (
        url._replace(query="") != urlsplit(clip["href"])._replace(query="")
        or not start <= point < start + clip["seconds"]
        or seconds(pause.get_text(strip=True).split()[-1]) != point
    ):
        raise ValueError(f"暂停点超出片段或时间码不符：{clip['name']}")
    pause["class"] = "di-pause"
    clip["pause"] = pause["href"]
    clip["stamp"] = pause.get_text(strip=True).split()[-1]
    question = media.find_next_sibling("p", class_="di-ask")
    command = question.find_next_sibling("div", class_="cmd")
    answer = command.find_next_sibling("details")
    if answer.find_previous_sibling("ul") is not media:
        raise ValueError(f"片段缺少自己的题目、命令或核对区：{clip['name']}")
    correct, choices = CHOICES[start]
    clip["prompt"] = question.get_text().removeprefix("预测").strip()
    premise = []
    node = media.find_next_sibling()
    while node is not question:
        if node.name != "p":
            raise ValueError(f"预测题前缺少背景说明：{clip['name']}")
        following = node.find_next_sibling()
        premise.append(str(node.extract()))
        node = following
    question.replace_with(
        fragment(
            template(
                "di-prediction",
                clip=clip,
                premise="".join(premise),
                question=question.decode_contents(),
                choices=choices,
                correct=correct,
            )
        )
    )
    media.replace_with(
        fragment(template("di-videos", clip=clip, cue=item.decode_contents().strip()))
    )
    commands = command.code.get_text().strip().splitlines()
    cases = experiment(start, commands, outputs, files)
    answer["class"] = "di-reading"
    answer["id"] = f"deepinfer-result{start}"
    answer.summary.insert_after(
        fragment(
            template(
                "di-replay",
                start=start,
                cases=cases,
                caption=CAPTIONS.get(start),
                sample=SAMPLE,
                raw=RAW,
            )
        )
    )
    return clip


def render_deepinfer(page, template, files):
    chunks = []
    for marker in page.select("a[name]"):
        if marker["name"].startswith("watch"):
            # The reader puts this anchor directly on the playable clip.
            marker.parent.decompose()
            continue
        title = marker.find_next("h2")
        key = marker["name"]
        anchor(title, "deepinfer-" + key)
        marker.parent.decompose()
        chunks.append((key, title))
    lead = page.h1.find_next_sibling("p")
    intro = lead.find_next_siblings("p", limit=3)
    lead["class"] = "di-lead"
    intro[2]["class"] = "di-sources"
    # The editor opens only files from the recommended checkout. Historical links stay online.
    checkout = page.select_one(".di-setup .cmd code").get_text().splitlines()[-1]
    revision = checkout.split("--detach ")[-1].strip()
    if not page.select_one(
        f'a[href="https://github.com/deepseek-ai/DeepInfer/commit/{revision}"]'
    ):
        raise ValueError("专题标注的源码版本与本地检出命令不一致")
    for source in page.select(
        f'a[href^="https://github.com/deepseek-ai/DeepInfer/blob/{revision}/"]'
    ):
        source["data-di-local"] = ""
    lead.insert_after(fragment(template("di-home", topics=TOPICS)))
    warmup = page.select_one(f'a[href="{SAMPLE}"]')
    warmup["data-find"] = json.dumps(page.select_one(".cmd code").get_text().strip()) + ":"
    outputs = json.loads(files[SAMPLE])
    example = "examples/deepinfer/yoco.json"
    visible = json.loads(files[example])
    page.select_one(f'a[href="{example}"]').parent.insert_after(
        fragment(template("di-window", length=len(visible["visible"])))
    )
    for sample in page.select(f'a[href="{SAMPLE}"]')[1:]:
        previous = sample.find_previous("div", class_="cmd")
        sample["data-find"] = json.dumps(previous.code.get_text().splitlines()[0]) + ":"
    clips = []
    for key, title in chunks:
        if key == "trace":
            original = title.find_next_sibling("ol")
            buttons = [li.a.get_text(strip=True) for li in original.select("li")]
            original.replace_with(
                fragment(template("di-trace", buttons=buttons, items=str(original)))
            )
            continue
        if key == "finish":
            checklist = title.find_next_sibling("ol")
            checklist.insert_after(
                write(
                    "w12",
                    "写下专题验收",
                    "画出请求路径，核对槽数与字节数，再比较每用户速度、每卡吞吐和首字时间。",
                    "deepinfer-final",
                    "DeepInfer · 专题验收",
                )
            )
            continue
        if key not in TOPICS:
            continue
        # Group the Markdown under its own heading, stopping before the next lesson.
        unit = fragment(f'<section class="di-unit" data-di-unit="{key}"></section>').section
        title.insert_before(unit)
        while unit.next_sibling:
            elem = unit.next_sibling
            if elem.name == "h2" and elem is not title:
                break
            unit.append(elem.extract())
        for prompt in unit.find_all("p", recursive=False):
            if prompt.get_text().startswith("先想"):
                prompt["class"] = "di-question"
            if prompt.get_text().startswith("预测"):
                prompt["class"] = "di-ask"
        videos = [
            render_segment(key, media, template, outputs, files)
            for media in unit.find_all("ul", recursive=False)
        ]
        if not videos or sum(c["seconds"] for c in videos) > 25 * 60:
            raise ValueError(f"DeepInfer W{key} 视频超出预算或为空")
        clips.extend(videos)
        for i, clip in enumerate(videos):
            following = videos[i + 1] if i + 1 < len(videos) else None
            unit.select_one(f"#deepinfer-result{clip['start']}").insert_after(
                fragment(template("di-handoff", clip=clip, following=following, no=key))
            )
        question = next(
            p for p in unit.find_all("p", recursive=False) if p.get_text().startswith("闭卷")
        )
        question["id"] = "deepinfer-recall" + key
        question["tabindex"] = "-1"
        question.append("　")
        question.append(
            write(
                "w" + key,
                "写下回答",
                question.get_text().removeprefix("闭卷").split("回到第")[0].strip(),
                "deepinfer",
                "DeepInfer · " + TOPICS[key],
            )
        )
        unit.append(
            fragment(
                template(
                    "di-end",
                    no=key,
                    following=f"{int(key) + 1:02}" if key != "12" else "finish",
                )
            )
        )
    if len({c["id"] for c in clips}) != len(clips):
        raise ValueError("DeepInfer 视频标识重复")
    return clips
