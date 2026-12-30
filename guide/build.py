"""Read the lessons and their tested solutions. Build one offline HTML reader."""

import argparse
import base64
import json
import keyword
import posixpath
import re
import tokenize
from html import escape
from io import StringIO
from pathlib import Path
from urllib.parse import unquote

from activities import QUESTIONS
from ascend_page import JOBS, render_ascend
from bs4 import BeautifulSoup, NavigableString
from concept_art import render_cards
from concept_art import styles as diagram_styles
from deepinfer_page import TOPICS, render_deepinfer
from frontier_page import render_frontier, sync_paper_images
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from knowledge import Knowledge, catalog
from lesson_links import (
    anchor_sections,
    connect_lessons,
    connect_review,
    locate_files,
    starter_info,
)
from markdown_it import MarkdownIt
from observations import HAND_CHECKS, lab_info
from qwen_page import render_qwen
from workbook import CLIPS, READINGS, lesson_figure, sync_notebooks

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PROJECT = {
    "name": "从词元到集群",
    "english": "Token to Cluster",
    "slug": "token-to-cluster",
    "subtitle": "大模型系统实作指南",
}
# Only used to read progress and preferences saved by previous releases.
LEGACY = {"progress": "llminfra.12weeks.v1", "theme": "llminfra.theme"}
TEMPLATES = Environment(
    loader=FileSystemLoader(HERE / "templates"),
    autoescape=True,
    undefined=StrictUndefined,
    trim_blocks=True,
    lstrip_blocks=True,
)
MARKDOWN = MarkdownIt("commonmark", {"html": True}).enable("table")
STAGES = ["训练与后训练", "计算与分布式", "推理与服务"]
DOCUMENTS = {
    "home": ("README.md", "学习概览"),
    "solutions": ("solutions/README.md", "练习与题解"),
    "videos": ("videos.md", "视频课表"),
    "figures": ("notebooks/README.md", "随堂图解与代码"),
    "topics": ("topics.md", "知识标签"),
    "ascend": ("Ascend.md", "昇腾训推实战"),
    "frontier": ("Frontier.md", "前沿系统精读"),
    "resources": ("resources.md", "课程与资源"),
    "labs": ("labs/README.md", "实验手册"),
    "deepinfer": ("DeepInfer.md", "DeepInfer 专题"),
    "qwen": ("Qwen.md", "Qwen 小模型实战"),
    "review": ("review.md", "复盘与验收"),
    "evidence": ("examples/README.md", "实测样例"),
    "capstone": ("solutions/capstone.md", "结业报告示范"),
    "maintain": ("guide/README.md", "使用与维护"),
}
for number in range(1, 13):
    DOCUMENTS[f"w{number:02}"] = (f"weeks/{number:02}.md", f"W{number:02}")
    DOCUMENTS[f"s{number:02}"] = (f"solutions/w{number:02}/README.md", f"题解 {number:02}")
ROUTES = {path: slug for slug, (path, _) in DOCUMENTS.items()}


def template(name, **values):
    return TEMPLATES.get_template(name + ".html").render(**values)


def html(text):
    return BeautifulSoup(text, "html.parser")


def icon(name):
    return html(f'<svg class="ic" aria-hidden="true"><use href="#i-{name}"></use></svg>')


def keep_readable_numbers(document):
    """Keep short numbers such as 45,024 together at high browser zoom."""
    numeric = re.compile(r"(?<![\w.])([0-9]{1,3}(?:,[0-9]{3}){1,3}|[0-9]{4})(?![0-9])")
    for text in document.find_all(string=numeric):
        if text.parent.name not in {"li", "p", "td", "strong"}:
            continue
        parts = numeric.split(text)
        for i, value in enumerate(parts):
            if i % 2:
                number = document.new_tag("span", attrs={"class": "numeral"})
                number.string = value
                text.insert_before(number)
            elif value:
                text.insert_before(NavigableString(value))
        text.extract()


def read_page(path, files):
    """Check per-document relative links before moving a page into index.html."""
    document = html(MARKDOWN.render((ROOT / path).read_text(encoding="utf-8")))
    keep_readable_numbers(document)
    for a in document.select("a[href]"):
        if a.parent.name == "p" and len(a.get_text()) <= 11:
            a["class"] = "short-link"
        href = a["href"]
        if href.startswith("https://"):
            a["target"] = "_blank"
            a["rel"] = "noopener noreferrer"
            continue
        location, _, fragment = href.partition("#")
        if not location and fragment:
            a["href"] = "#" + ROUTES[path] + "-" + unquote(fragment)
            continue
        ref = posixpath.normpath(posixpath.join(posixpath.dirname(path), location))
        if ref == "index.html":
            a["href"] = "#" + (fragment or "home")
        elif ref in ROUTES:
            a["href"] = "#" + ROUTES[ref]
            if fragment:
                # Markdown file anchors and the single-page reader share the same destination.
                anchor = unquote(fragment)
                section = "transfer" if anchor == "有余力再做" else anchor
                a["href"] += "-" + section
        else:
            # Only bundle teaching materials, never the student's working file or cache.
            local = (ROOT / ref).resolve()
            if not local.is_relative_to(ROOT) or not local.is_file():
                raise ValueError(f"无效本地链接 {path} → {href}")
            a["href"] = ref
            a["target"] = "_blank"
            a["rel"] = "noopener"
            if (
                ref.startswith(("examples/", "labs/", "solutions/", "tests/", "guide/"))
                and ref != "labs/my_lab.py"
                and local.suffix in {".json", ".jsonl", ".py", ".csv", ".txt"}
            ):
                files[ref] = local.read_text(encoding="utf-8")
                a["data-file"] = ref
                if (path == "topics.md" and ref.startswith("examples/")) or (path == "Ascend.md" and fragment):
                    if not re.fullmatch(r"L[1-9]\d*", fragment) or int(fragment[1:]) > len(
                        files[ref].splitlines()
                    ):
                        raise ValueError(f"请为记录指定有效行号 {href}")
                    a["data-line"] = fragment[1:]
    for pre in document.find_all("pre"):
        if pre.select_one("code.language-bash"):
            wrap = pre.wrap(document.new_tag("div", attrs={"class": "cmd"}))
            button = html(
                '<button class="copy" type="button" aria-label="复制命令"><span>复制</span></button>'
            ).button
            button.insert(0, icon("copy"))
            wrap.insert(0, button)
        else:
            pre["class"] = (
                "formula"
                if "字节 =" in pre.get_text() or "scale =" in pre.get_text()
                else "diagram"
            )
            pre["tabindex"] = "0"
            pre["aria-label"] = "示例，可横向滚动"
    return document


def parse_clips(video_page):
    """Use video identity and start time as the stable key, not the row number."""
    items = []
    table = video_page.table
    table.thead.tr.append(html('<th scope="col">进度</th>'))
    for tr in table.select("tbody tr"):
        unit, lesson = tr.td.get_text().split()
        cells = tr.select("td")
        link = cells[1].a
        href = link["href"]
        duration = 0
        for field in cells[3].get_text(strip=True).split(":"):
            duration = duration * 60 + int(field)
        key = href.split("?v=")[1].replace("&t=", "_")
        answer, prompt, explanation = QUESTIONS[key]
        task = cells[4].a
        route = f"{unit.lower()}-q{1 + sum(c['week'] == unit.lower() for c in items)}"
        task["href"] = "#" + route
        task["data-task"] = key
        task["aria-haspopup"] = "dialog"
        clip = {
            "id": key,
            "week": unit.lower(),
            "lesson": lesson,
            "name": link.get_text(strip=True),
            "span": cells[2].get_text(strip=True),
            "href": href,
            "seconds": duration,
            "task": task.get_text(strip=True),
            "route": route,
            "prompt": prompt,
            "explanation": explanation,
            "answer": answer if "-" in answer else "s" + unit[1:] + "-" + answer,
        }
        tr["data-video-row"] = key
        tr["data-week"] = unit.lower()
        tr.append(
            html(
                f'<td><button type="button" data-seen="{key}" aria-pressed="false" aria-label="标记已看完 {escape(clip["name"])}"><svg aria-hidden="true" class="ic"><use href="#i-check"></use></svg><span>看完</span></button></td>'
            )
        )
        items.append(clip)
    return items


def format_tables(document, slug):
    for index, table in enumerate(document.select("table")):
        table.wrap(html('<div class="tbl"></div>').div)
        headings = [th.get_text(strip=True) for th in table.select("thead th")]
        table["class"] = "cardtable"
        if slug == "videos":
            table["class"] = "vids"
            for tr in table.select("tbody tr"):
                week, section = tr.td.get_text().split()
                tr.a["href"] = f"#{week.lower()}-{section}"
        elif slug == "review":
            table["class"] = "checktable"
            table.select("th")[-1].string = "周记"
            for n, tr in enumerate(table.select("tbody tr"), 1):
                cells = tr.select("td")
                for cell, letter in zip(cells[1:5], "ABCD", strict=True):
                    cell.clear()
                    cell.append(
                        html(
                            f'<input type="checkbox" data-check="w{n:02}{letter}" aria-label="第{n}周 {letter} 课">'
                        )
                    )
                cells[-1].append(html(f'<a href="#w{n:02}-notes">周记</a>'))
                for cell in cells[1:5]:
                    cell.input.wrap(html('<label class="cell-check"></label>').label)
        elif slug == "home" and index == 0:
            table["class"] = "rhythm"
        elif "TTFT P95" in headings:
            table["class"] = "data"
        else:
            for row in table.select("tbody tr"):
                for cell, label in zip(row.select("td"), headings, strict=True):
                    cell["data-label"] = label


def week_info(number, row, page, clips):
    """Use the plan table and each week’s own links as the course metadata."""
    cells = row.select("td")
    first_videos = []
    for heading in page.select("h3"):
        if heading.get_text().startswith(("A 课", "B 课")):
            first = heading.find_next_sibling("ul").find("a")
            first_videos.append([{"href": first["href"]}])
    if len(first_videos) != 2:
        raise ValueError(f"W{number:02} 缺少 A 或 B 课视频")
    # Each week is the source of its four budgets. Check the actual playlist, including pauses.
    minutes = []
    reserves = []
    for letter in "ABCD":
        title = next(
            h.get_text()
            for h in page.select("h2,h3")
            if h.get_text().startswith(letter + " 课 ·")
        )
        budget = int(re.search(r"(\d+) 分钟", title)[1])
        minutes.append(budget)
        if letter in "AB":
            seconds = sum(
                v["seconds"]
                for v in clips
                if v["week"] == f"w{number:02}" and v["lesson"] == letter
            )
            announced = 0
            for part in title.split("含视频 ")[1].split(":"):
                announced = announced * 60 + int(part)
            if seconds != announced or budget * 60 - seconds < 720:
                raise ValueError(
                    f"W{number:02} {letter} 请核对片长，至少留 12 分钟用于回想、暂停和复述"
                )
            reserves.append((budget * 60 - seconds) // 60)
    if sum(minutes) != 360:
        raise ValueError(f"W{number:02} 四课应合计 360 分钟")
    return {
        "minutes": minutes,
        "reserves": reserves,
        "transfer": page.select_one(".transfer summary").get_text().split(" · ", 1)[1],
        "extra": page.select_one(".deepening summary").get_text().split(" · ", 1)[1],
        "deepinfer": TOPICS.get(f"{number:02}"),
        "no": f"{number:02}",
        "title": page.h1.get_text().split(" · ", 1)[1],
        "stage": STAGES[(number - 1) // 4],
        "short": cells[1].get_text(strip=True),
        "focus": page.h2.get_text(strip=True),
        "duration": cells[2].get_text(strip=True),
        "outcome": cells[3].get_text(strip=True),
        "video": first_videos,
    }


def highlight_python(source):
    """Annotate tokens without changing whitespace or relying on a highlighter's HTML version."""
    starts = [0]
    for line in source.splitlines(keepends=True):
        starts.append(starts[-1] + len(line))

    spans = []
    cursor = 0
    styles = {tokenize.COMMENT: "c1", tokenize.STRING: "s", tokenize.NUMBER: "mi"}
    for token in tokenize.generate_tokens(StringIO(source).readline):
        kind = styles.get(token.type)
        if token.type == tokenize.NAME:
            if keyword.iskeyword(token.string):
                kind = "k"
            elif token.string in {
                "int",
                "float",
                "str",
                "list",
                "tuple",
                "print",
                "len",
                "sum",
            }:
                kind = "nb"
        if tokenize.tok_name[token.type].startswith("FSTRING"):
            kind = "s"
        if not kind:
            continue
        begin = starts[token.start[0] - 1] + token.start[1]
        end = starts[token.end[0] - 1] + token.end[1]
        spans.append(escape(source[cursor:begin], quote=False))
        spans.append(f'<span class="{kind}">{escape(source[begin:end], quote=False)}</span>')
        cursor = end
    spans.append(escape(source[cursor:], quote=False))
    return "".join(spans)


def split_solution(page, no):
    """A question, three choices and the answer live in one Markdown source."""
    heading = page.h2
    prompt = heading.find_next_sibling("p")
    options = prompt.find_next_sibling("ul")
    hint = options.find_next_sibling("details")
    answer = hint.find_next_sibling("details")
    letter = answer.strong.get_text(strip=True)
    choices = []
    for li in options.find_all("li"):
        key, label = li.decode_contents().split(" · ", 1)
        choices.append((key, label))
    if letter not in "ABC" or [k for k, _ in choices] != list("ABC"):
        raise ValueError(f"W{no} 需要三个选项和一个正确选项")
    answer.strong.decompose()
    quiz = template(
        "quiz",
        no=no,
        question=prompt.decode_contents(),
        choices=choices,
        letter=letter,
        hint=hint.p.get_text(strip=True),
        explanation=answer.p.decode_contents().strip(),
    )
    title = page.h1.get_text().split(" · ", 1)[1]
    for element in [
        page.h1.find_next_sibling("p"),
        page.h1,
        heading,
        prompt,
        options,
        hint,
        answer,
    ]:
        element.decompose()
    source = (ROOT / f"solutions/w{no}/solution.py").read_text(encoding="utf-8")
    colored = highlight_python(source)
    content = template(
        "answer",
        no=no,
        title=title,
        quiz=quiz.replace('<h3 class="quiz-question"', '<h2 class="quiz-question"').replace(
            "</h3>", "</h2>"
        ),
        highlighted=colored,
        lesson=str(page),
        next_no=f"{int(no) + 1:02}",
    )
    return quiz, content


def playlist(heading, clips):
    items = heading.find_next_sibling("ul")
    items["class"] = "playlist"
    for row, clip in zip(items.find_all("li"), clips, strict=True):
        link = row.a.extract()
        span = row.strong.extract().get_text()
        if (link["href"], span) != (clip["href"], clip["span"]):
            raise ValueError(f"核对周计划与视频表的时间区间 {clip['name']}")
        cue = row.get_text(strip=True)
        illustrated = clip["id"] == CLIPS[clip["week"][1:]]
        row.replace_with(html(template("clip", clip=clip, cue=cue, illustrated=illustrated)))


def first_lesson(page):
    """Group the existing 45-minute walkthrough with A, so its sequence is explicit."""
    start = next(h for h in page.select("h3") if h.get_text().startswith("今天的前"))
    command = start.find_next_sibling("div", class_="cmd")
    intro = template("intro", command=str(command))
    part = start
    while part.name != "details":
        next_part = part.find_next_sibling()
        part.decompose()
        part = next_part
    # Keep the original tensor example directly in the lesson.
    lead = page.h2
    definition = lead.find_next_sibling("p")
    prompt = definition.find_next_sibling("p")
    matrix = prompt.find_next_sibling("pre")
    explanation = html(
        '<details class="first-diagram"><summary>认识输入、标签和词表</summary></details>'
    ).details
    explanation.append(definition.extract())
    explanation.append(prompt.extract())
    explanation.append(matrix.extract())
    explanation.append(
        html(
            '<a href="#w01-labels" data-labels aria-haspopup="dialog">填写标签与形状，核对预测</a>'
        )
    )
    lead.insert_after(explanation)
    return intro


def weekly_page(page, week, next_short, quiz, clips):
    no = week["no"]
    heading = page.h1
    heading.find_next_sibling("p").decompose()
    heading.find_next_sibling("p").decompose()
    heading.string = week["title"]
    heading.insert_after(html(template("lesson-nav", no=no, week=week)))
    intro = first_lesson(page) if no == "01" else None
    page.h2["class"] = "focus-question"
    practice = next(p for p in page.select("p") if p.get_text().startswith("先做后看"))
    practice.replace_with(html(template("practice", no=no)))
    checklist = next(h for h in page.select("h2") if h.get_text() == "本周进度")
    tasks = checklist.find_next_sibling("ul")
    task_texts = [li.get_text(strip=True).removeprefix("[ ] ") for li in tasks.select("li")]
    checklist.find_next_sibling("p").decompose()
    tasks.decompose()
    checklist.decompose()

    lessons = []
    for h in page.select("h2,h3"):
        label = h.get_text()
        if label == "带着问题看视频":
            h.decompose()
        if not re.match(r"[ABCD] 课 ·", label):
            continue
        letter = label[0]
        if letter in "AB":
            playlist(h, [v for v in clips if v["week"] == "w" + no and v["lesson"] == letter])
        h.name = "h2"
        h["id"] = "w" + no + letter
        h["tabindex"] = "-1"
        h["class"] = "lesson"
        name = {"A": "视频学习", "B": "精听与复述", "C": "对照实验", "D": "独立练习"}[letter]
        index = "ABCD".index(letter)
        time = week["minutes"][index]
        h.clear()
        h.append(
            html(
                f'<span class="lesson-letter">{letter}</span><span>{name}</span><small>{time} 分钟</small>'
            )
        )
        if letter in "AB":
            h.small.insert_before(html(f'<small data-video-count="w{no}{letter}"></small>'))
            if not (no == "01" and letter == "A"):
                reserve = week["reserves"][index]
                h.find_next_sibling("ul").insert_before(
                    html(
                        f'<p class="watch-time">按原速播放，预留 {reserve} 分钟回想、暂停和复述。片段题可以并入复述。</p>'
                    )
                )
        lessons.append(h)
    glossary = next(
        item
        for item in page.select("details")
        if item.summary and item.summary.get_text().startswith("听课前速查")
    )
    glossary["class"] = "terms"
    if intro:
        lessons[0].insert_after(html(intro))
        first_list = page.select_one(".playlist")
        first_list.insert_before(
            html(
                '<h3 id="w01-step6" tabindex="-1">后 45 分钟 · 看完两段视频</h3><p class="tiny">从 34:53 继续第一段，再看 CMU。每段看完后可做下面的小题。最后完成复述并勾选 A 课。</p>'
            )
        )
        page.select_one("#begin > p").insert_after(glossary.extract())
        first_list.find_next_sibling("p").replace_with(
            html(
                "<p><strong>合上视频</strong>　画出请求经过分词器、模型、采样和回传的四个位置。</p>"
            )
        )
    else:
        lessons[0].insert_after(glossary.extract())
    if no in {"09", "11"}:
        lessons[2].find_next_sibling("details", class_="recall").insert_after(
            html(template("kv" if no == "09" else "batch"))
        )
    connect_lessons(page, no, lessons, week["lab"]["prediction"])
    lessons[0].insert_before(html(lesson_figure(no, clips, template, highlight_python)))
    lessons[3].insert_after(html(quiz))
    page.select_one(".starter-links").insert_before(
        html(template("hand-check", example=HAND_CHECKS[no]))
    )
    page.select_one(".lab-links").insert_after(
        html(template("readout", no=no, lab=week["lab"]))
    )
    for lesson, task, following in zip(lessons, task_texts, "BCDN", strict=True):
        key = lesson["id"][-1]
        gate = int(no) // 4 if int(no) % 4 == 0 else None
        if gate and key == "D":
            task = "D 课完成，已独立自测并做完阶段验收"
        lesson.find_next_sibling("h2").insert_before(
            html(template("lesson-end", no=no, key=key, next=following, task=task, gate=gate))
        )
    return str(page) + template(
        "notes", no=no, next_no=f"{int(no) + 1:02}", next_short=next_short
    )


def build(*, check=False):
    files = {}
    docs = {slug: path for slug, (path, _) in DOCUMENTS.items()}
    titles = {slug: title for slug, (_, title) in DOCUMENTS.items()}
    # Generate the SVG targets before read_page verifies the relative Markdown links.
    terms = html(MARKDOWN.render((ROOT / docs["topics"]).read_text(encoding="utf-8")))
    pictures = render_cards(*catalog(terms), check=check)
    videos = read_page(docs["videos"], files)
    clips = parse_clips(videos)
    notebooks = sync_notebooks(check, clips)
    source = {
        slug: videos if slug == "videos" else read_page(file, files)
        for slug, file in docs.items()
    }
    knowledge = Knowledge(source, template)
    di_clips = []
    qwen_clips = []
    papers = {}
    ascend = {}
    for slug, page in source.items():
        format_tables(page, slug)
        anchor_sections(page, slug)
    connect_review(source["review"])
    home = source["home"]
    roadmap = home.find_all("table")[1]
    weeks = [
        week_info(i, tr, source[f"w{i:02}"], clips)
        for i, tr in enumerate(roadmap.select("tbody tr"), 1)
    ]
    if len(weeks) != 12:
        raise ValueError("总指南应包含 12 行课程")
    # The generated pathway replaces the Markdown table. Keep the learning and evidence sections.
    roadmap.find_parent("div").decompose()
    next(h for h in home.select("h2") if h.get_text() == "12 周路线").decompose()
    start = next(h for h in home.select("h2") if h.get_text().startswith("先写自己的答案"))
    more = str(start) + "".join(str(sibling) for sibling in start.next_siblings)
    pages = {"home": template("home", weeks=weeks, more=more, project=PROJECT)}
    pages["figures"] = template("workbook", weeks=weeks, readings=READINGS)
    pages["topics"] = template(
        "knowledge-index", fields=knowledge.fields, concepts=knowledge.concepts
    )
    pages["notebook"] = template("notebook", weeks=weeks)
    docs["notebook"] = "review.md"
    titles["notebook"] = "学习笔记"
    for i, week in enumerate(weeks):
        no = week["no"]
        w, s = "w" + no, "s" + no
        week["starter"] = starter_info(source[w], ROOT, w)
        week["lab"] = lab_info(no)
        task = next(p for p in source[w].select("p") if p.strong and p.strong.get_text() == "昇腾场景")
        task["class"] = "as-week-focus"
        case = task.a["href"].removeprefix("#ascend-")
        week["ascend"] = {"id": case, "label": JOBS[case].short, "task":task.a.get_text(strip=True)}
        titles[w] = f"W{no}　{week['short']}"
        titles[s] = f"W{no}　{week['short']} · 题解"
        quiz, pages[s] = split_solution(source[s], no)
        following = weeks[i + 1]["short"] if i + 1 < len(weeks) else ""
        pages[w] = weekly_page(source[w], week, following, quiz, clips)
    for slug, part in source.items():
        if slug not in pages:
            part.h1.find_next_sibling("p").decompose()
            if slug == "ascend":
                ascend = render_ascend(part, template, files, weeks)
            if slug == "deepinfer":
                di_clips = render_deepinfer(part, template, files)
            if slug == "qwen":
                qwen_clips = render_qwen(part, template, files)
            if slug == "frontier":
                papers = render_frontier(part, template, files, highlight_python)
            if slug == "videos":
                part.select_one(".tbl").insert_before(html(template("clip-tools", weeks=weeks)))
            if slug == "review":
                part.h1.find_next_sibling(
                    "p"
                ).string = "看完视频标记 A、B，运行对照标记 C，独立写完作业并能解释结果再标记 D。点击周记可回到该周。"
            if slug == "resources":
                part.select_one('a[href="#home"]')["data-current"] = ""
            pages[slug] = str(part)
    clip_map = {clip["id"]: clip for clip in [*clips, *di_clips, *qwen_clips]}
    for slug, markup in pages.items():
        page = html(markup)
        if slug in {"resources", "maintain", "review", "evidence", "figures"}:
            headings = (
                page.select(".exercise-volume h2")
                if slug == "figures"
                else page.find_all("h2", recursive=False)
            )
            for number, header in enumerate(headings, 1):
                if not header.has_attr("id"):
                    header["id"] = f"{slug}-section{number}"
                    header["tabindex"] = "-1"
        knowledge.attach(page, slug, weeks, clip_map)
        if re.fullmatch(r"w\d{2}", slug):
            no = slug[1:]
            tags = READINGS[no].tags
            page.select_one(".mini-files").append(knowledge.strip(tags))
            group = f"W{no} · {weeks[int(no) - 1]['short']}"
            knowledge.register(tags, f"{slug}-figure", group, "随堂图解")
        locate_files(page, slug, files, ROOT)
        pages[slug] = str(page)
    data = {
        "project": PROJECT,
        "legacy": LEGACY,
        "titles": titles,
        "docs": docs,
        "weeks": weeks,
        "files": files,
        "notebooks": notebooks,
        "clips": clips,
        "diClips": di_clips,
        "qwenClips": qwen_clips,
        "concepts": knowledge.concepts,
        "domains": knowledge.fields,
        "papers": papers,
        "ascend": ascend,
    }
    for key, suffix in [("trace", "base"), ("sortedTrace", "sorted")]:
        path = ROOT / f"examples/w11/w11-{suffix}.json"
        data[key] = json.loads(path.read_text(encoding="utf-8"))["result"]
    packed = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return (
        template(
            "shell",
            project=PROJECT,
            legacy=LEGACY,
            favicon=base64.b64encode((HERE / "templates/brand.svg").read_bytes()).decode(
                "ascii"
            ),
            weeks=weeks,
            titles=titles,
            pages=pages,
            pictures=pictures,
            data=packed,
            font=base64.b64encode((HERE / "fonts/latin.woff2").read_bytes()).decode("ascii"),
            license=(HERE / "fonts/OFL.txt").read_text(encoding="utf-8").strip(),
            css=diagram_styles()
            + "\n"
            + "\n".join(
                (HERE / name).read_text(encoding="utf-8")
                for name in (
                    "style.css",
                    "lessons.css",
                    "responsive.css",
                    "activities.css",
                    "path.css",
                    "plan.css",
                    "deepinfer.css",
                    "qwen.css",
                    "knowledge.css",
                    "frontier.css",
                    "workbook.css",
                    "contents.css",
                    "ascend.css",
                )
            ),
            javascript="\n".join(
                (HERE / name).read_text(encoding="utf-8")
                for name in (
                    "knowledge.js",
                    "workbook.js",
                    "contents.js",
                    "ascend.js",
                    "reader.js",
                    "widgets.js",
                    "readout.js",
                    "deepinfer.js",
                    "qwen.js",
                )
            ),
        )
        + "\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="仅检查，不覆盖现有指南")
    output = ROOT / "index.html"
    args = parser.parse_args()
    text = build(check=args.check)
    sync_paper_images(args.check)
    if args.check:
        if not output.exists() or output.read_text(encoding="utf-8") != text:
            raise SystemExit("指南需要同步，请运行 python3 guide/build.py")
        print("指南与课程、题解、代码和样例一致")
    else:
        output.write_text(text, encoding="utf-8")
        print("已生成 index.html")


if __name__ == "__main__":
    main()
