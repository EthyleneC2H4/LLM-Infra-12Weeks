"""Render the DeepInfer track from DeepInfer.md, retaining the original timecodes and source links."""

from urllib.parse import parse_qs, urlsplit

from lesson_links import anchor, fragment, write

TOPICS = {
    "08": "并行拓扑",
    "09": "前缀缓存",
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
        "week": "w" + no,
        "lesson": "DeepInfer",
        "name": name,
        "span": span,
        "seconds": end - start,
        "href": a["href"],
    }


def render_deepinfer(page, template):
    chunks = []
    for marker in page.select("a[name]"):
        title = marker.find_next("h2")
        key = marker["name"]
        anchor(title, "deepinfer-" + key)
        marker.parent.decompose()
        chunks.append((key, title))
    lead = page.h1.find_next_sibling("p")
    intro = lead.find_next_siblings("p", limit=3)
    lead["class"] = "di-lead"
    intro[2]["class"] = "di-sources"
    lead.insert_after(fragment(template("di-home", topics=TOPICS)))
    clips = []
    for key, title in chunks:
        if key == "trace":
            original = title.find_next_sibling("ol")
            buttons = [li.a.get_text(strip=True) for li in original.select("li")]
            original.replace_with(
                fragment(template("di-trace", buttons=buttons, items=str(original)))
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
        media = unit.ul
        videos = [video_meta(key, a) for a in media.select("a")]
        if not videos or sum(c["seconds"] for c in videos) > 25 * 60:
            raise ValueError(f"DeepInfer W{key} 视频超出预算或为空")
        clips.extend(videos)
        media.replace_with(fragment(template("di-videos", clips=videos)))
        if key == "12":
            unit.select_one(".cmd").insert_after(fragment(template("di-metrics")))
        question = next(
            p for p in unit.find_all("p", recursive=False) if p.get_text().startswith("闭卷")
        )
        question.append("　")
        question.append(
            write(
                "w" + key,
                "写下回答",
                question.get_text().removeprefix("闭卷").strip(),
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
