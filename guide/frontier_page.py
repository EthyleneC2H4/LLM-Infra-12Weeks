"""Turn the six Markdown readings and tested CPU examples into an offline study route."""

import ast
import base64
import json
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree as ET

from frontier_figures import DRAW, mechanism, spread
from lesson_links import anchor, fragment, link, write

ROOT = Path(__file__).resolve().parents[1]
LAB = "labs/frontier.py"
REPORT = "examples/frontier/cases.json"

# Short label, related week, teaching function, question shown on the map.
PAPERS = {
    "fa4": ("注意力算子", "06", "rescale", "什么时候可以跳过缩放？"),
    "fsdp": ("参数分片", "07", "shard", "等分参数会切开哪些块？"),
    "moe": ("专家通信", "08", "overlap", "能否边传数据边计算？"),
    "roll": ("长尾采样", "04", "tail_batches", "怎样减少长回答带来的等待？"),
    "rag": ("检索复用", "11", "reuse", "文档见过，缓存为什么没命中？"),
    "pd": ("分离部署", "12", "capacity", "预填充和解码各分几张卡？"),
}
LANES = [
    ("训练集群", ["fa4", "fsdp", "moe"]),
    ("强化学习", ["roll"]),
    ("在线服务", ["rag", "pd"]),
]
PREREQUISITES = {
    "fa4": ("B", "在线 softmax"),
    "fsdp": ("A", "集合通信"),
    "moe": ("B", "专家路由"),
    "roll": ("B", "在线采样"),
    "rag": ("A", "前缀缓存"),
    "pd": ("B", "分离部署"),
}

# Each condition points to the line that explains it. Compare the same output field.
TRACE = {
    "fa4": (("old_sum =", "anchor = score if", "old_scale ="), "probability"),
    "fsdp": (("left = max(", "b_start =", "aligned = left %"), "aligned"),
    "moe": (("free = 0 if stream", "start = max(ready, free)", "idle_ms +="), "idle_ms"),
    "roll": (("barriers =", "deferred.append(", "total = sum("), "total"),
    "rag": (("if old != new:", "candidate =", "if same_header:"), "uncached"),
    "pd": (("prefill =", "decode =", "rate = min("), "rate"),
}
# Each wrong choice points to the specific step to reconsider.
PREDICTIONS = {
    "fa4": [
        ("变小", "分母和分子会一起缩放，试着把两者都乘 8。"),
        ("不变", "新权重和总权重的比值不变。两次都得到 16/19。"),
        ("变大", "新项权重变大时，分母也会变大。别只看分子。"),
    ],
    "fsdp": [
        ("B1", "左卡只能放 B 的前 4 格，第一块还差 2 格。"),
        ("B2", "B1 需要 6 格。切线左侧留给 B 的 4 格能装下它吗？"),
        ("都完整", "看 B 的切口。总长能被 6 整除，不代表切口也对齐。"),
    ],
    "moe": [
        ("9 ms", "第三块在第二块计算时已经开始传输了。"),
        ("0 ms", "第二块第 8 ms 算完。第三块那时传完了吗？"),
        ("5 ms", "第二块第 8 ms 算完，第三块第 13 ms 才就绪。"),
    ],
    "roll": [
        ("三短一长", "长轮的重跑已计入 27，额外开销还要另加。"),
        ("固定批次", "原来只省了 10 个时间单位，新增开销 12 抵消了节省。"),
        ("一样快", "先算 37 减 27。新增开销为多少时才刚好打平？"),
    ],
    "rag": [
        ("520 枚", "系统提示位于文档前面。它变化后，原来的 AB 还能接上吗？"),
        ("2,500 枚", "即使没有命中，已经加上的排名说明仍要计算。"),
        ("2,520 枚", "文档部分没有命中，2,500 枚加上 20 枚排名说明。"),
    ],
    "pd": [
        ("8 条/秒", "两池各能处理 12 条/秒，但链路每秒只能交接 8 条。"),
        ("12 条/秒", "两池各能处理 12 条/秒。再查每条请求必经的中间链路。"),
        ("24 条/秒", "同一条请求要经过两个池，不能把它计两次。"),
    ],
}
CORRECT = {"fa4": 1, "fsdp": 0, "moe": 2, "roll": 1, "rag": 2, "pd": 0}
# Keep chart and explanation side by side. Explicitly name the variable that changed.
CHOICES = {
    "fa4": [
        ("阈值 0", "分数从 2 到 5。基准提高 3，旧值乘 2 的 −3 次方。"),
        ("阈值 8", "输入不变。差值 3 没超过 8，旧值乘 1。概率与第一组相同。"),
        ("新分数 11", "仍用阈值 8。差值 9 已越界，基准换成 11。新输入也改变了概率。"),
    ],
    "fsdp": [
        ("ACB · 块长 4", "左卡留给 B 的格数为 10 − 6 − 2 = 2。切口穿过第一块。"),
        ("ABC · 块长 4", "只交换 B 和 C。10 − 6 = 4，正好放下 B1。"),
        ("ABC · 块长 6", "只改块长。切口左边只能放下 B1 的前 4 格，还有 2 格在右卡。"),
    ],
    "moe": [
        ("全部到齐再算", "传输合计 6 ms，再计算 9 ms。这里的空等只统计开算之后的空档。"),
        ("边传边算", "同样三块输入，第一块第 2 ms 就开算。计算结束时刻为 5、8、11 ms。"),
        ("末块传 9 ms", "第 13 ms 才能接着算。与相同慢链路的 22 ms 比，仍节省 6 ms。"),
    ],
    "roll": [
        ("每轮固定 3 题", "每轮等最慢一题，四轮时间相加。题号旁的条形表示整轮耗时。"),
        ("三短一长", "每轮四选三，推迟的第 3、5、12 题在长轮重跑。12 题都被保留。"),
        ("再加开销 12", "保持分组不变，额外开销使总计从 27 变成 39，比固定批次多 2。"),
    ],
    "rag": [
        ("按排名拼接", "首篇不同，文档命中为零。待算 1,200 + 800 + 500 枚。"),
        ("对齐前缀", "复用 A 和 B。只需处理 D 的 500 枚和 20 枚排名说明。"),
        ("再换系统提示", "文档仍是 ABD。开头变了，文档从头算，另加 20 枚排名说明。"),
    ],
    "pd": [
        ("P 4 ＋ D 4", "P 池最多每秒读入 4 × 2 = 8 条，D 池有余量。"),
        ("P 6 ＋ D 2", "只调整卡数。6 × 2 和 2 × 6 都是 12，两池能力匹配。"),
        ("链路限 8 条/秒", "保持 6 + 2 张卡，传输先到上限。继续加 P 卡也无法提速。"),
    ],
}


def metrics(key, row):
    if key == "fa4":
        return [
            ("当前基准", row["anchor"]),
            ("旧值乘数", str(Fraction(row["old_scale"]))),
            ("新项概率", f"{row['probability']:.4f}"),
        ]
    if key == "fsdp":
        return [
            ("左卡存 B", f"{row['b_parts'][0]} 格"),
            ("右卡存 B", f"{row['b_parts'][1]} 格"),
            ("块边界", "对齐" if row["aligned"] else "被切开"),
        ]
    if key == "moe":
        return [
            ("开算 / ms", " · ".join(map(str, row["starts"]))),
            ("块间空等", f"{row['idle_ms']} ms"),
            ("总用时", f"{row['finish']} ms"),
        ]
    if key == "roll":
        return [
            ("四轮等待", sum(row["barriers"])),
            ("额外开销", row["overhead"]),
            ("总用时", row["total"]),
        ]
    if key == "rag":
        return [
            ("命中前缀", row["prefix"] or "无"),
            ("命中 token", f"{row['hit']:,}"),
            ("待算 token", f"{row['uncached']:,}"),
        ]
    if key == "pd":
        return [
            ("P 池 / 秒", row["prefill"]),
            ("D 池 / 秒", row["decode"]),
            ("吞吐上限", f"{row['rate']} 条/秒"),
        ]
    raise ValueError(key)


def sync_paper_images(check):
    """GitHub reads the paired diagrams. The single-file app embeds panels separately."""
    samples = json.loads((ROOT / REPORT).read_text(encoding="utf-8"))
    for key in PAPERS:
        path = ROOT / f"guide/figures/frontier/{key}.svg"
        content = spread(key, samples[key])
        if path.exists() and path.read_text(encoding="utf-8") == content:
            continue
        if check:
            raise SystemExit(f"请运行 python3 guide/build.py 更新 {path.name}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def image_url(svg):
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode("ascii")


def panel_image(panel):
    return {"src": image_url(panel.svg()), "alt": panel.title}


def hotspots(svg):
    """Numbered boxes supply the link geometry, even when the diagram is resized."""
    width, height = float(svg.get("width")), float(svg.get("height"))
    spots = {}
    for block in svg.findall("{*}rect[@data-lesson]"):
        key = block.get("data-lesson")
        x, y, w, h = (float(block.get(attr)) for attr in ("x", "y", "width", "height"))
        if key in spots or not (0 <= x < x + w <= width and 0 <= y < y + h <= height):
            raise ValueError(f"总图中的位置有误 {key}")
        spots[key] = (
            f"left:{x / width:.4%};top:{y / height:.4%};"
            f"width:{w / width:.4%};height:{h / height:.4%}"
        )
    return spots


def map_pictures(image):
    path = "guide/figures/frontier/map.svg"
    if image["src"] != path:
        raise ValueError("缺少系统总图")
    root = ET.parse(ROOT / path).getroot()
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    panels = []
    for (_, keys), svg in zip(LANES, root.findall("{*}svg"), strict=True):
        svg.attrib.pop("x", None)
        svg.attrib.pop("y", None)
        spots = hotspots(svg)
        if set(keys) != set(spots):
            raise ValueError("请核对架构图上的编号和对应课程")
        panels.append(
            {
                "alt": svg.findtext("{*}title"),
                "src": image_url(ET.tostring(svg, encoding="unicode")),
                "spots": spots,
            }
        )
    return panels


def result_lines(text):
    """Use the exact call as the key so identical scalar values never cross scenarios."""
    by_call = {}
    for no, line in enumerate(text.splitlines(), 1):
        if line.startswith('      "call":'):
            name = json.loads(line.split(":", 1)[1].rstrip(","))
            if name in by_call:
                raise ValueError(f"两组实验使用同一条件 {name}")
            by_call[name] = {}
        elif line.startswith('      "'):
            field = line.split('"')[1]
            by_call[name][field] = no
    return by_call


def make_frames(key, rows, locations):
    _, field = TRACE[key]
    frames = []
    for (label, clue), row in zip(CHOICES[key], rows, strict=True):
        call = row["call"]
        if not call.startswith(PAPERS[key][2] + "("):
            raise ValueError(f"算例调用的函数与课文不符 {key}")
        frames.append(
            {
                "label": label,
                "clue": clue,
                "metrics": metrics(key, row),
                "call": f"print({call})",
                "img": panel_image(DRAW[key](row)),
                "line": locations[call][field],
                "field": field,
            }
        )
    return frames


def extract_unit(marker):
    key = marker["name"]
    heading = marker.find_next("h2")
    anchor(heading, "frontier-" + key)
    unit = fragment(f'<section class="paper-unit" data-paper="{key}" hidden></section>').section
    elem = heading
    while elem and elem.name != "hr" and not elem.select_one("a[name]"):
        following = elem.find_next_sibling()
        unit.append(elem.extract())
        elem = following
    return unit


def attach_code(detail, key, source, template, highlight, frames):
    """Keep the original standalone function intact, including the highlighted line."""
    markers, _ = TRACE[key]
    func = PAPERS[key][2]
    original = detail.select_one(f'a[href="{LAB}"]')
    original["data-find"] = "def " + func + "("
    all_results = detail.select_one(f'a[href="{REPORT}"]')
    all_results["data-find"] = '"' + key + '": ['
    all_results["class"] = "paper-all"
    # The Markdown reader needs three jump links. The interactive reader shows
    # just the matching link alongside each plot, resolved from the recorded call.
    jumps = all_results.parent.find_next_sibling("p")
    if [a.get_text(strip=True) for a in jumps.select("a")] != [f["label"] for f in frames]:
        raise ValueError(f"请核对 {key} 的条件名称和顺序")
    jumps.decompose()
    lines = highlight(source).split("\n")
    for i, marker in enumerate(markers):
        indices = [n for n, s in enumerate(source.splitlines()) if s.strip().startswith(marker)]
        if len(indices) != 1:
            raise ValueError(f"请核对 {func} 中以 {marker} 开头的语句")
        target = indices[0]
        frames[i]["statement"] = source.splitlines()[target].strip()
        active = " data-current-line" if i == 0 else ""
        # A soft break after "(" keeps long calls readable without inserting a newline.
        marked = lines[target].replace("(", "(<wbr>")
        lines[target] = f'<span data-trace-line="{i}" tabindex="-1"{active}>{marked}</span>'
    command = detail.select_one(".cmd")
    base = f"python3 {LAB} {key} --case "
    raw = command.code.get_text(strip=True)
    if raw not in [base + str(i + 1) for i in range(len(frames))]:
        raise ValueError(f"请核对 {key} 的运行命令")
    command.insert_before(
        fragment(template("frontier-code", code="\n".join(lines), first=frames[0]))
    )
    for i in range(len(frames)):
        local = deepcopy(command)
        local.code.string = base + str(i + 1)
        local["data-paper-command"] = str(i)
        if i:
            local["hidden"] = ""
        command.insert_before(local)
    command.decompose()
    detail.append(fragment('<button type="button" data-back-case>↑ 返回条件对照</button>'))
    return int(raw[-1]) - 1


def render_frontier(page, template, files, highlight):
    script = files[LAB]
    definitions = {
        node.name: ast.get_source_segment(script, node)
        for node in ast.parse(script).body
        if isinstance(node, ast.FunctionDef)
    }
    data = json.loads(files[REPORT])
    locations = result_lines(files[REPORT])
    markers = page.select("a[name]")
    if list(data) != list(PAPERS) or [a["name"] for a in markers] != list(PAPERS):
        raise ValueError("请同步论文目录、锚点和实验样例")
    lead = page.h1.find_next_sibling("p")
    overview = map_pictures(page.img)
    info = {}
    units = []
    for i, marker in enumerate(markers):
        key = marker["name"]
        name, week, func, prompt = PAPERS[key]
        unit = extract_unit(marker)
        references = unit.h2.find_next_sibling("p")
        references["class"] = "paper-refs"
        info[key] = {
            "no": f"{i + 1:02}",
            "name": name,
            "question": prompt,
            "week": week,
            "paper": references.a.get_text(strip=True),
            "href": references.a["href"],
        }
        # Let a reference move to the next line as a unit on a narrow screen.
        for sep in references.find_all(string=True, recursive=False):
            sep.extract()
        lesson, subject = PREREQUISITES[key]
        references.append(link(f"#w{week}-{lesson}", f"回看 W{week} {lesson} · {subject}"))
        img = unit.img
        if img["src"] != f"guide/figures/frontier/{key}.svg":
            raise ValueError(f"本节配图与讲次不符 {key}")
        intro = img.parent.find_previous_sibling("p").extract()
        cue = img.parent.find_next_sibling("p").extract()
        fig = fragment(
            template(
                "frontier-figure",
                pic=panel_image(mechanism(key)),
                intro=intro.decode_contents(),
                cue=cue.decode_contents(),
            )
        )
        img.parent.replace_with(fig)
        reading, detail, answer = unit.find_all("details", recursive=False)
        reading["class"] = "paper-reading"
        detail["class"] = "paper-implementation"
        answer["class"] = "paper-answer"
        frames = make_frames(key, data[key], locations)
        case = attach_code(detail, key, definitions[func], template, highlight, frames)
        guess = reading.find_next_sibling("p")
        if not guess.strong or guess.strong.get_text() != "先猜":
            raise ValueError(f"请在论文和代码之间保留预测题 {key}")
        guess.replace_with(
            fragment(
                template(
                    "frontier-experiment",
                    key=key,
                    frames=frames,
                    question=guess.decode_contents(),
                    statement=frames[0]["statement"],
                    guesses=PREDICTIONS[key],
                    correct=CORRECT[key],
                    case=case,
                    report=REPORT,
                )
            )
        )
        recall = detail.find_next_sibling("p")
        review = fragment('<div class="paper-review"></div>').div
        recall.wrap(review)
        review.append(
            write(
                "w" + week,
                "写下判断",
                recall.get_text().removeprefix("带走一问").strip(),
                "frontier-" + key,
                "前沿精读 · " + name,
            )
        )
        review.append(answer.extract())
        # In Markdown the week link opens the chapter; the reader returns to the entry itself.
        back = review.find_next_sibling("p").a
        if back["href"] != f"#w{week}":
            raise ValueError(f"回到主课的周次不符 {key}")
        back["href"] += "-extra"
        back.string = f"回到第 {int(week)} 周进阶"
        following = markers[i + 1]["name"] if i + 1 < len(markers) else None
        unit.append(
            fragment(
                template(
                    "frontier-end",
                    key=key,
                    following=following,
                    next_title=PAPERS[following][0] if following else "",
                )
            )
        )
        units.append(unit)
    main = fragment(
        template(
            "frontier-map",
            info=info,
            lanes=LANES,
            images=overview,
            intro=lead.decode_contents(),
            note=page.hr.find_next_sibling("p").get_text(),
        )
    )
    for node in list(page.h1.next_siblings):
        node.extract()
    page.append(main)
    for unit in units:
        page.append(unit)
    return info
