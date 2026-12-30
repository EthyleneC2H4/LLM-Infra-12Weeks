"""Use the visible Markdown labels for the reader, the video schedule and the recall cards."""

import re
from collections import defaultdict

from lesson_links import fragment

LESSON = {
    "A": "A 视频",
    "B": "B 复述",
    "C": "C 实验",
    "D": "D 作业",
    "transfer": "变式",
    "extra": "进阶",
}
SPECIAL = {"qwen": "Qwen", "deepinfer": "DeepInfer", "frontier": "前沿精读", "ascend": "昇腾实战"}


def catalog(document):
    areas, concepts = {}, {}
    for heading in document.select("h2"):
        field = heading.find("a", attrs={"name": True})["name"]
        areas[field] = heading.get_text(strip=True)
        for row in heading.find_next_sibling("table").select("tbody tr"):
            term, alias, ask, answer, source = row.select("td")
            key = term.find("a", attrs={"name": True})["name"]
            if not re.fullmatch("[a-z][a-z0-9]*", key) or key in areas or key in concepts:
                raise ValueError(f"需要唯一的知识标签锚点 {key}")
            if not source.a:
                raise ValueError(f"缺少课程出处 {key}")
            concepts[key] = {
                "label": term.get_text(strip=True),
                "field": field,
                "alias": alias.get_text(),
                "ask": ask.get_text(),
                "answer": answer.get_text(),
                "evidence": [
                    {
                        "path": a["data-file"],
                        "line": int(a["data-line"]),
                        "label": a.get_text(strip=True),
                    }
                    for a in source.select('a[data-file^="examples/"][data-line]')
                ],
                "links": {},
                "resources": {},
            }
    return areas, concepts


def location(slug, paragraph):
    if slug in SPECIAL:
        section = paragraph.find_previous("a", attrs={"name": True})["name"]
        if slug == "qwen" and paragraph.find_parent("details"):
            return "task" + section
        return section
    if paragraph.find_parent("details", class_="transfer"):
        return "transfer"
    if paragraph.find_parent("details", class_="deepening"):
        return "extra"
    heading = paragraph.find_previous(["h1", "h2", "h3"])
    if heading.name == "h1":
        return ""
    return heading.get_text(strip=True)[0]


class Knowledge:
    """Extract before the lesson transformations. Reattach at the final, navigable targets."""

    def __init__(self, source, template):
        self.fields, self.concepts = catalog(source["topics"])
        self.bands = defaultdict(dict)
        self.segments = {}
        self.template = template
        for slug, page in source.items():
            if slug in SPECIAL or re.fullmatch("[ws][0-9]{2}", slug):
                for label in page.select('p > strong > a[href^="#topics-"]'):
                    paragraph = label.find_parent("p")
                    part = location(slug, paragraph)
                    field = label["href"].split("-")[1]
                    if part in self.bands[slug] or label.get_text() != self.fields.get(field):
                        raise ValueError(f"重复的课次或未知领域 {slug} {part}")
                    keys = self.keys(paragraph.select('a[href^="#topics-"]')[1:], 2, 3)
                    self.bands[slug][part] = (field, keys)
                    paragraph.decompose()
            if slug in (*SPECIAL, "videos", "resources"):
                self.collect_short_labels(page, slug)

    def keys(self, links, minimum, maximum):
        terms = []
        for a in links:
            key = a["href"].removeprefix("#topics-")
            if key not in self.concepts or self.concepts[key]["label"] != a.get_text(
                strip=True
            ):
                raise ValueError(f"知识标签与索引不符 {a}")
            terms.append(key)
        if len(terms) != len(set(terms)) or not minimum <= len(terms) <= maximum:
            raise ValueError(f"此处需要 {minimum}–{maximum} 个不重复的知识点 {terms}")
        return terms

    def strip(self, terms, field=None):
        return fragment(
            self.template(
                "knowledge-strip",
                terms=terms,
                field=field,
                concepts=self.concepts,
                fields=self.fields,
            )
        )

    def collect_short_labels(self, page, slug):
        resource = 0
        for marker in page.find_all("br"):
            links = marker.find_next_siblings("a", href=re.compile("^#topics-"))
            if not links:
                continue
            keys = self.keys(links, 1, 2)
            cell = marker.parent
            # A segment is identified by its original URL including its playback start.
            for sibling in list(marker.next_siblings):
                sibling.extract()
            marker.decompose()
            if slug == "resources":
                resource += 1
                tr = cell.find_parent("tr")
                tr["id"] = f"resources-ref{resource}"
                tr["tabindex"] = "-1"
                name = cell.get_text(" ", strip=True)
                if re.fullmatch("W[0-9]{2}", name):
                    name = tr.a.get_text(strip=True)
                for term in keys:
                    self.concepts[term]["resources"][tr["id"]] = name
                cell.append(self.strip(keys))
            else:
                self.segments[slug, cell.a["href"]] = keys

    def register(self, terms, target, group, caption):
        for term in terms:
            self.concepts[term]["links"][target] = [group, caption]

    def attach(self, page, slug, weeks, clips):
        if slug == "home":
            for entry in page.select(".topic[data-week]"):
                _, terms = self.bands["w" + entry["data-week"]][""]
                caption = self.strip(terms).div
                caption["class"].append("route-keywords")
                entry.select_one(".topic-name").append(caption)
        if slug == "videos":
            for tr in page.select("tr[data-video-row]"):
                clip = clips[tr["data-video-row"]]
                tr.select("td")[1].append(self.strip(self.segments["videos", clip["href"]]))
        if slug not in self.bands:
            return
        if slug in SPECIAL:
            parts = [
                h["id"].removeprefix(slug + "-") for h in page.select('h2[id^="ascend-"]' if slug == "ascend" else "h2[id], .q-work[id]")
            ]
        else:
            no = slug[1:]
            group = f"W{no} · {weeks[int(no) - 1]['short']}"
            parts = ["", *LESSON] if slug.startswith("w") else [""]
        if self.bands[slug].keys() != set(parts):
            raise ValueError(f"请检查 {slug} 课程标签位置，应覆盖 {parts}")
        for part in parts:
            field, keys = self.bands[slug][part]
            route = slug + "-" + part if part else slug
            if slug in SPECIAL:
                target = page.find(id=route)
                if part.startswith("task"):
                    group = (
                        SPECIAL[slug] + " · " + target.find_previous("h2").get_text(strip=True)
                    )
                    target = target.summary
                    caption = "手写题"
                else:
                    group = SPECIAL[slug] + " · " + target.get_text(strip=True)
                    caption = "本节"
            elif part:
                target = (
                    page.find(id=slug + part) if part in "ABCD" else page.find(id=route).summary
                )
                caption = LESSON[part]
            else:
                target = page.h1
                caption = "本周" if slug[0] == "w" else "题解"
            target.insert_after(self.strip(keys, field))
            self.register(keys, route, group, caption)

        for item in page.select("li[data-clip-key]"):
            clip = clips[item["data-clip-key"]]
            track = slug if slug in SPECIAL else "videos"
            keys = self.segments[track, clip["href"]]
            item.select_one(".video-link").insert_after(self.strip(keys))
            if slug in SPECIAL:
                group = SPECIAL[slug] + " · " + item.find_previous("h2").get_text(strip=True)
                if slug == "qwen":
                    self.register(keys, clip["target"], group, clip["action"])
                else:
                    self.register(keys, f"deepinfer-lab{clip['start']}", group, "片段练习")
            self.register(keys, item["id"], group, "视频 · " + clip["name"])
            clip["concepts"] = keys
