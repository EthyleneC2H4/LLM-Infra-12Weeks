"""Read the lessons and their tested solutions. Build one offline HTML reader."""

import argparse
import json
import keyword
import posixpath
import re
import tokenize
from html import escape
from io import StringIO
from pathlib import Path

from bs4 import BeautifulSoup
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markdown_it import MarkdownIt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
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
    "videos": ("videos.md", "视频顺序表"),
    "resources": ("resources.md", "资料索引"),
    "labs": ("labs/README.md", "实验手册"),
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


def read_page(path, files):
    """Check per-document relative links before moving a page into index.html."""
    document = html(MARKDOWN.render((ROOT / path).read_text(encoding="utf-8")))
    for a in document.select("a[href]"):
        href = a["href"]
        if href.startswith("https://"):
            a["target"] = "_blank"
            a["rel"] = "noopener noreferrer"
            continue
        ref = posixpath.normpath(posixpath.join(posixpath.dirname(path), href))
        if ref == "index.html":
            a["href"] = "#home"
        elif ref in ROUTES:
            a["href"] = "#" + ROUTES[ref]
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
                and local.suffix in {".json", ".py", ".csv", ".txt"}
            ):
                files[ref] = local.read_text(encoding="utf-8")
                a["data-file"] = ref
    for pre in document.find_all("pre"):
        if pre.select_one("code.language-bash"):
            wrap = pre.wrap(document.new_tag("div", attrs={"class": "cmd"}))
            wrap.insert(0, html('<button class="copy" type="button">复制命令</button>'))
    return document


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
        elif slug == "home" and index == 0:
            table["class"] = "rhythm"
        elif "TTFT P95" in headings:
            table["class"] = "data"
        else:
            for row in table.select("tbody tr"):
                for cell, label in zip(row.select("td"), headings, strict=True):
                    cell["data-label"] = label


def week_info(number, row, page):
    """Use the plan table and each week’s own links as the course metadata."""
    cells = row.select("td")
    first_videos = []
    for heading in page.select("h3"):
        if heading.get_text().startswith(("A 课", "B 课")):
            first = heading.find_next_sibling("ul").find("a")
            first_videos.append([{"href": first["href"]}])
    if len(first_videos) != 2:
        raise ValueError(f"W{number:02} 缺少 A 或 B 课视频")
    return {
        "no": f"{number:02}",
        "title": page.h1.get_text().split(" · ", 1)[1],
        "stage": STAGES[(number - 1) // 4],
        "short": cells[1].get_text(strip=True),
        "focus": page.h2.get_text(strip=True),
        "duration": cells[2].get_text(strip=True),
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
        quiz=quiz,
        highlighted=colored,
        lesson=str(page),
        next_no=f"{int(no) + 1:02}",
    )
    return quiz, content


def playlist(heading):
    items = heading.find_next_sibling("ul")
    items["class"] = "playlist"
    for row in items.select("li"):
        link = row.a.extract()
        span = row.strong.extract().get_text()
        cue = row.get_text(strip=True)
        title = link.get_text()
        link.clear()
        link.append(html('<span class="playicon" aria-hidden="true">▶</span>'))
        link.append(html('<span class="vname"></span>').span)
        link.select_one(".vname").string = title
        link.append(html('<span class="timing"></span>').span)
        link.select_one(".timing").string = span
        row.clear()
        row.append(link)
        row.append(html('<div class="cue"></div>').div)
        row.div.string = cue


def weekly_page(page, week, next_short, quiz):
    no = week["no"]
    heading = page.h1
    heading.find_next_sibling("p").decompose()  # Markdown navigation
    heading.find_next_sibling("p").decompose()  # Time budget, repeated above the title
    heading.string = week["title"]
    heading.insert_before(
        html(
            f'<div class="kicker">第 {no} 周　/　{week["stage"]}　·　原速视频 {week["duration"]}</div>'
        )
    )
    buttons = "".join(
        f'<button type="button" data-jump="w{no}{k}"><span>{k}</span>{label}</button>'
        for k, label in zip("ABCD", ["看片", "精听", "实验", "独立题"], strict=True)
    )
    heading.insert_after(html(f'<div class="steps">{buttons}<a href="#s{no}">题解 →</a></div>'))
    practice = next(p for p in page.select("p") if p.get_text().startswith("先做后看"))
    practice.replace_with(html(template("practice", no=no, quiz=quiz)))
    checklist = next(h for h in page.select("h2") if h.get_text() == "本周进度")
    tasks = checklist.find_next_sibling("ul")
    task_texts = [li.get_text(strip=True).removeprefix("[ ] ") for li in tasks.select("li")]
    checklist.find_next_sibling("p").decompose()
    tasks.decompose()
    checklist.decompose()

    lessons = []
    for h in page.select("h2,h3"):
        label = h.get_text()
        if label.startswith("今天的前"):
            h["id"] = "begin"
        if label == "带着问题看视频":
            h.decompose()
        if re.match(r"[ABCD] 课 ·", label):
            h.name = "h2"
            h["id"] = f"w{no}{label[0]}"
            h["class"] = "lesson"
            if label[0] in "AB":
                playlist(h)
            lessons.append(h)
    if no in {"09", "11"}:
        widget = "kv" if no == "09" else "batch"
        lessons[2].insert_after(html(template(widget)))
    for lesson, task in zip(lessons, task_texts, strict=True):
        boundary = lesson.find_next_sibling("h2")
        boundary.insert_before(
            html(
                f'<label class="check"><input type="checkbox" data-check="{lesson["id"]}"><span>{task}</span></label>'
            )
        )
    return str(page) + template(
        "notes", no=no, next_no=f"{int(no) + 1:02}", next_short=next_short
    )


def build():
    files = {}
    docs = {slug: path for slug, (path, _) in DOCUMENTS.items()}
    titles = {slug: title for slug, (_, title) in DOCUMENTS.items()}
    source = {slug: read_page(file, files) for slug, file in docs.items()}
    for slug, page in source.items():
        format_tables(page, slug)
    home = source["home"]
    roadmap = home.find_all("table")[1]
    weeks = [
        week_info(i, tr, source[f"w{i:02}"])
        for i, tr in enumerate(roadmap.select("tbody tr"), 1)
    ]
    if len(weeks) != 12:
        raise ValueError("总指南应包含 12 行课程")
    # The generated pathway replaces the Markdown table. Keep the learning and evidence sections.
    roadmap.find_parent("div").decompose()
    next(h for h in home.select("h2") if h.get_text() == "12 周路线").decompose()
    start = next(h for h in home.select("h2") if h.get_text().startswith("先交自己的答案"))
    more = str(start) + "".join(str(sibling) for sibling in start.next_siblings)
    pages = {"home": template("home", weeks=weeks, more=more)}
    for i, week in enumerate(weeks):
        no = week["no"]
        w, s = "w" + no, "s" + no
        titles[w] = f"W{no}　{week['short']}"
        titles[s] = f"W{no}　{week['short']} · 题解"
        quiz, pages[s] = split_solution(source[s], no)
        following = weeks[i + 1]["short"] if i + 1 < len(weeks) else ""
        pages[w] = weekly_page(source[w], week, following, quiz)
    for slug, part in source.items():
        if slug not in pages:
            part.h1.find_next_sibling("p").decompose()
            pages[slug] = str(part)
    data = {"titles": titles, "docs": docs, "weeks": weeks, "files": files}
    for key, suffix in [("trace", "base"), ("sortedTrace", "sorted")]:
        path = ROOT / f"examples/w11/w11-{suffix}.json"
        data[key] = json.loads(path.read_text(encoding="utf-8"))["result"]
    packed = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return (
        template(
            "shell",
            weeks=weeks,
            titles=titles,
            pages=pages,
            data=packed,
            css=(HERE / "style.css").read_text(encoding="utf-8"),
            javascript=(HERE / "reader.js").read_text(encoding="utf-8"),
        )
        + "\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="仅检查，不覆盖现有指南")
    output = ROOT / "index.html"
    args = parser.parse_args()
    text = build()
    if args.check:
        if not output.exists() or output.read_text(encoding="utf-8") != text:
            raise SystemExit("指南需要同步，请运行 python3 guide/build.py")
        print("指南与课程、题解、代码和样例一致")
    else:
        output.write_text(text, encoding="utf-8")
        print("已生成 index.html")


if __name__ == "__main__":
    main()
