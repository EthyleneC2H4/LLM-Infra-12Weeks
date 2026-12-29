"""Compile the ten sets of original drawings for Markdown and the offline reader."""

from . import alignment, foundations, generation, service, systems
from .drawing import ROOT, chart_styles


def render_cards(domains, concepts, check=False):
    groups = {
        "model": foundations.draw(),
        "training": foundations.training(),
        "data": alignment.draw(),
        "post": alignment.post(),
        "gpu": systems.draw(),
        "parallel": systems.parallel(),
        "inference": generation.draw(),
        "precision": generation.precision(),
        "scheduling": service.draw(),
        "serving": service.serving(),
    }
    for area, drawings in groups.items():
        keys = {key for key, info in concepts.items() if info["field"] == area}
        if drawings.keys() != keys:
            raise ValueError(f"请核对 {area} 的图解与知识点：{sorted(keys ^ drawings.keys())}")
    dest = ROOT / "guide/figures/concepts"
    if not check:
        dest.mkdir(parents=True, exist_ok=True)
    templates = {}
    for key, info in concepts.items():
        picture = groups[info["field"]][key]
        templates[key] = picture.svg(info)
        target = dest / (key + ".svg")
        asset = picture.svg(info, domain=domains[info["field"]]) + "\n"
        if target.is_file() and target.read_text(encoding="utf-8") == asset:
            continue
        if check:
            raise SystemExit(f"图解 {key} 需要同步，请运行 python3 guide/build.py")
        target.write_text(asset, encoding="utf-8")
    return templates


def styles():
    return chart_styles() + "\n" + chart_styles(night=True)
