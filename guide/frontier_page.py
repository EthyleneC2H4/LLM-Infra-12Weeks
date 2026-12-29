"""Build six short paper readings with local diagrams and recorded CPU examples."""

import ast
import base64
import json
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree as ET

from lesson_links import anchor, fragment, write

ROOT = Path(__file__).resolve().parents[1]
LAB = "labs/frontier.py"
REPORT = "examples/frontier/cases.json"
# Short label, prior week, teaching function, short diagnostic question.
PAPERS = {
    "fa4": ("注意力算子", "06", "rescale", "哪些缩放可以跳过？"),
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

# Names and explanation live next to the readout. Values come from the Python report.
CHOICES = {
    "fa4": [
        ("逐次缩放", "基准从 2 变到 5，旧分母和旧输出都要换算。"),
        (
            "阈值 8",
            "保留基准 2，旧值乘 1，新分数仍进入分母。分子和分母按同一比例变化，所以概率不变。",
        ),
        ("新分数 11", "差值 9 越过阈值，旧结果必须换基准。"),
    ],
    "fsdp": [
        ("A C B", "B 从第 9 格开始，切线落在第一块中间。"),
        ("A B C", "先让 B 占左卡最后 4 格，剩下两整块交给右卡。"),
        ("块长改为 6", "两卡仍各存 10 格，但 4 与 8 都不是 6 的倍数。"),
    ],
    "moe": [
        ("等全部到齐", "三块按顺序传 6 ms，再算 9 ms。"),
        ("分块交叠", "第一个块到达就开算，后两块的传输藏进计算时间。"),
        ("末块传 9 ms", "第二块在第 8 ms 算完，第三块到第 13 ms 才就绪。计算单元空等 5 ms。"),
    ],
    "roll": [
        ("固定批次", "每三题一组，耗时由该组最慢的提示决定。"),
        ("三短一长", "每个短轮四选三，三道落下的题在长轮重新采样。"),
        ("额外开销 +12", "等待省下 10 个时间单位，多花 12 个单位时反而更慢。"),
    ],
    "rag": [
        ("检索顺序", "B 和历史开头 A 不同，连续命中长度立即归零。"),
        ("对齐前缀", "复用 A 和 B，仍需处理 D 以及 20 枚排名提示。"),
        ("系统提示变化", "相同文档不能接在不同的历史状态上，盲目重排还多花了提示成本。"),
    ],
    "pd": [
        ("4 张 ＋ 4 张", "预填充最慢。解码池即使空闲，也要等请求送来。"),
        ("6 张 ＋ 2 张", "两池都能每秒完成 12 条，比平均分配多 4 条。链路暂时有余量。"),
        ("链路限 8 条/秒", "瓶颈移到 KV 传输。继续增加预填充卡也不会提高这个上界。"),
    ],
}


def columns(key, row):
    if key == "fa4":
        return [
            ("当前基准", row["anchor"]),
            ("旧值缩放倍数", str(Fraction(row["old_scale"]))),
            ("新项概率", f"{row['probability']:.4f}"),
        ]
    if key == "fsdp":
        left, right = row["b_parts"]
        return [
            ("卡 0 存 B", f"{left} 格"),
            ("卡 1 存 B", f"{right} 格"),
            ("块边界", "对齐" if row["aligned"] else "被切开"),
        ]
    if key == "moe":
        return [
            ("数据到齐 / ms", join(row["arrivals"])),
            ("开算时刻 / ms", join(row["starts"])),
            ("总用时", f"{row['finish']} ms"),
        ]
    if key == "roll":
        return [
            ("四轮等待", join(row["barriers"])),
            ("额外开销", row["overhead"]),
            ("合计时间", row["total"]),
        ]
    if key == "rag":
        return [
            ("输入次序", " → ".join(row["order"])),
            ("命中 token", f"{row['hit']:,}"),
            ("待算 token", f"{row['uncached']:,}"),
        ]
    if key == "pd":
        return [
            ("预填充能力", f"{row['prefill']} 条/秒"),
            ("解码能力", f"{row['decode']} 条/秒"),
            ("吞吐上界", f"{row['rate']} 条/秒"),
        ]
    raise ValueError(f"缺少本讲的对照指标 {key}")


def join(values):
    return " · ".join(map(str, values))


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


def diagrams(image, key):
    """Use the same vector images on GitHub. Split the SVG panels so they can stack on phones."""
    filename = f"guide/figures/frontier/{key}.svg"
    if image["src"] != filename:
        raise ValueError(f"本节需要对应架构图 {filename}")
    root = ET.parse(ROOT / filename).getroot()
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    parts = []
    for svg in root.findall("{*}svg"):
        alt = svg.findtext("{*}title")
        svg.attrib.pop("x", None)
        svg.attrib.pop("y", None)
        if not alt or svg.findall(".//{*}image") or svg.findall(".//{*}script"):
            raise ValueError(f"架构图应有标题且不依赖外部资源 {filename}")
        encoded = base64.b64encode(ET.tostring(svg, encoding="utf-8")).decode("ascii")
        parts.append(
            {"alt": alt, "src": "data:image/svg+xml;base64," + encoded, "spots": hotspots(svg)}
        )
    if len(parts) != (3 if key == "map" else 2):
        raise ValueError(f"{filename} 图板数有误")
    return parts


def render_frontier(page, template, files, highlight):
    script = files[LAB]
    definitions = {
        node.name: ast.get_source_segment(script, node)
        for node in ast.parse(script).body
        if isinstance(node, ast.FunctionDef)
    }
    data = json.loads(files[REPORT])
    markers = page.select("a[name]")
    if list(data) != list(PAPERS) or [a["name"] for a in markers] != list(PAPERS):
        raise ValueError("请同步论文目录、锚点和实验样例")
    lead = page.h1.find_next_sibling("p")
    overview = diagrams(page.img, "map")
    for (_, keys), picture in zip(LANES, overview, strict=True):
        if set(keys) != set(picture["spots"]):
            raise ValueError("请核对架构图上的编号和对应课程")
    info = {}
    units = []
    for i, marker in enumerate(markers):
        key = marker["name"]
        name, week, func, prompt = PAPERS[key]
        heading = marker.find_next("h2")
        anchor(heading, "frontier-" + key)
        unit = fragment(
            f'<section class="paper-unit" data-paper="{key}" hidden></section>'
        ).section
        elem = heading
        while elem and elem.name != "hr" and not elem.select_one("a[name]"):
            following = elem.find_next_sibling()
            unit.append(elem.extract())
            elem = following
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
        figure = unit.img
        figure.parent.replace_with(
            fragment(template("frontier-figure", img=diagrams(figure, key), alt=figure["alt"]))
        )
        details = unit.find_all("details", recursive=False)
        if len(details) != 3:
            raise ValueError("每讲应包含论文、源码和自测参考")
        source = details[1].select_one(f'a[href="{LAB}"]')
        source["data-find"] = "def " + func + "("
        report = details[1].select_one(f'a[href="{REPORT}"]')
        report["data-find"] = '"' + key + '": ['
        command = details[1].select_one(".cmd")
        if command.code.get_text(strip=True) != f"python3 labs/frontier.py {key}":
            raise ValueError(f"请核对 {key} 的运行命令")
        frames = [
            (label, columns(key, row), clue, f"print({row['call']})")
            for (label, clue), row in zip(CHOICES[key], data[key], strict=True)
        ]
        command.insert_before(
            fragment(
                template(
                    "frontier-code",
                    code=highlight(definitions[func]),
                    label=frames[0][0],
                    call=frames[0][3],
                )
            )
        )
        details[0].insert_before(
            fragment(template("frontier-experiment", key=key, frames=frames))
        )
        recall = details[1].find_next_sibling("p")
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
        details[2]["class"] = "paper-answer"
        review.append(details[2].extract())
        target = markers[i + 1]["name"] if i + 1 < len(markers) else None
        unit.append(fragment(template("frontier-end", key=key, following=target)))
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
