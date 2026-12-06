"""Domain prompt packs.

A *pack* is a list of defect classes with a visual description and an English
prompt template. The English prompt is what the diffusion model actually reads.

NOTE (important):
    The `pv` pack below is a STARTING POINT written from general visual
    appearance only. Before you publish results, verify every class against a
    real public dataset (see docs/DATASETS.md) and correct the descriptions.
    Do not present these as expert-validated until you have done that.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DefectClass:
    key: str  # short id, used in file names
    label_zh: str  # Chinese label for humans
    visual: str  # what it looks like (this is the part you must verify)
    prompt: str  # English prompt template
    negative: str = "blurry, lowres, watermark, text, cartoon, illustration"


def _common_negative() -> str:
    return (
        "blurry, lowres, watermark, text, signature, cartoon, painting, "
        "oversaturated, deformed, duplicate"
    )


# --- generic pack: works with any subject, good for testing the pipeline ----
GENERIC: list[DefectClass] = [
    DefectClass(
        key="plain",
        label_zh="通用测试",
        visual="任意主体，用来验证链路是否通",
        prompt="a photo of {subject}, natural light, sharp focus",
        negative=_common_negative(),
    ),
]

# --- photovoltaic pack: the domain hook -----------------------------------
PV: list[DefectClass] = [
    DefectClass(
        key="hotspot",
        label_zh="热斑",
        visual="局部异常高温区域，通常表现为亮斑/暗斑或色差块（需按真实数据集校正）",
        prompt=(
            "close-up photo of a photovoltaic module surface with a localized "
            "hot spot defect, uneven brightness, thermal-looking bright patch, "
            "realistic solar panel texture, visible cell grid lines"
        ),
        negative=_common_negative(),
    ),
    DefectClass(
        key="microcrack",
        label_zh="隐裂",
        visual="细线状裂纹，常呈分支或网状，肉眼不易察觉（需按真实数据集校正）",
        prompt=(
            "close-up photo of a multicrystalline silicon solar cell with fine "
            "hairline micro-cracks, thin branching dark lines across the cell, "
            "grey-blue cell surface, visible busbars"
        ),
        negative=_common_negative(),
    ),
    DefectClass(
        key="soiling",
        label_zh="积灰/污渍",
        visual="表面覆盖不均匀的灰尘、鸟粪或水渍，造成局部遮挡（需按真实数据集校正）",
        prompt=(
            "close-up photo of a dusty photovoltaic module, uneven layer of dust "
            "and dirt on the glass, streaks of dried water spots, realistic "
            "outdoor lighting, solar cell grid visible underneath"
        ),
        negative=_common_negative(),
    ),
    DefectClass(
        key="snail_trail",
        label_zh="蜗牛纹",
        visual="沿电池片边缘或栅线分布的深色细线状痕迹（需按真实数据集校正）",
        prompt=(
            "close-up photo of a solar module showing snail trail discoloration, "
            "dark thin discolored lines along the cell edges, silvery grey glass, "
            "realistic photovoltaic texture"
        ),
        negative=_common_negative(),
    ),
    DefectClass(
        key="delamination",
        label_zh="脱层",
        visual="封装材料与玻璃之间出现气泡或剥离区域（需按真实数据集校正）",
        prompt=(
            "close-up photo of a photovoltaic module with encapsulant "
            "delamination, milky white patches and bubbles under the glass, "
            "irregular boundaries, realistic solar panel"
        ),
        negative=_common_negative(),
    ),
]

PACKS: dict[str, list[DefectClass]] = {"generic": GENERIC, "pv": PV}


class UnknownPack(KeyError):
    pass


def get_pack(name: str) -> list[DefectClass]:
    if name not in PACKS:
        raise UnknownPack(f"unknown pack {name!r}, available: {', '.join(PACKS)}")
    return PACKS[name]


def render_prompt(template: str, subject: str = "solar panel") -> str:
    """Fill the {subject} placeholder without blowing up on other braces."""
    return template.replace("{subject}", subject)
