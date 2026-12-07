# pv-synth

[![CI](https://github.com/RuinElysi/pv-synth/actions/workflows/ci.yml/badge.svg)](https://github.com/RuinElysi/pv-synth/actions/workflows/ci.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)

**把一台 iPad 变成局域网里的图片生成节点，为光伏缺陷检测批量生产合成样本。**

Batch synthetic image generation for photovoltaic defect datasets, driven by a
local [Draw Things](https://drawthings.ai/) server running on an iPad.

![example](docs/images/example.jpg)

<sub>↑ 链路验证图：512×512，12 步，冷启动 18.2 秒 / 模型驻留后 6.5 秒。</sub>

![draft quality](docs/images/pv-draft-example.jpg)

<sub>↑ `pv_hotspot` 提示词的**当前**产出：电池片、栅线与反光都在，但**没有清晰的热斑**。
这就是「领域包仍是草稿」的具体含义 —— 提示词还没对照真实数据集校正。
放在这里，是为了不让任何人误以为 v0.1 已经能产出可用的缺陷样本。</sub>

> 状态：`v0.1.0` — 队列 / 断点续跑 / 重试 / 日志已可用。
> **已端到端验证**：`pv-synth gen` 真实调用 iPad（M5）+ Draw Things 出图，单张 9.7 秒（含网络往返）。
> 但领域包 `pv` 仍是草稿（见上图），生成结果**还不能当训练数据用**。

---

## 为什么做这个

光伏组件的缺陷检测模型需要大量标注数据，但真实的缺陷样本（热斑、隐裂、积灰…… ）
**获取成本高、类别极不平衡**。合成数据是一种低成本的补充手段。

这个工具解决的是「最后一公里」的工程问题：

- 手动一张张出图 → 没法批量
- 批量脚本跑一半断了 → 全部重来
- 生成 500 张 → 不知道哪张能用

它把这些包成了**可重复、可中断、可续跑**的流程。

## 谁适合用

| 适合 | 不适合 |
|---|---|
| 工科学生 / 研究生，想把 AI 用到本专业 | 只想要「一句话出大片」的纯用户 |
| 数据稀缺领域的算法同学（缺陷、遥感、工业） | 需要文字准确出图（海报排版、证书） |
| 小团队 / 独立开发者，要大量配图但预算有限 | 需要精确尺寸、工程图纸 |
| 素材不能上传云端的团队 | 需要成片级视频 |

> 判断标准：**你要的是「大量、可控、重复的视觉数据」，还是「一张好看的图」？**
> 前者适合，后者不如直接用云端服务。详见 [docs/APPLICATIONS.md](docs/APPLICATIONS.md)。

## 它不做什么

- ❌ 不训练检测模型（只生产数据）
- ❌ 不保证合成数据一定能提升下游精度（那是需要实验验证的研究问题）
- ❌ 不能替代真实数据（合成数据是补充，不是替代）

---

## 安装

```bash
git clone https://github.com/RuinElysi/pv-synth.git
cd pv-synth
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -e ".[dev]"
```

## 快速开始

**1. 在 iPad 上打开渲染服务**（详见 [docs/IPAD-SETUP.md](docs/IPAD-SETUP.md)）

**2. 检查是否连得上**

```bash
pv-synth doctor --url http://192.168.1.50:7860
```

**3. 生成任务表，跑起来**

```bash
pv-synth template --pack pv --out prompts.csv   # 生成可直接编辑的任务表
pv-synth gen -p prompts.csv -c examples/config.example.json --out output
```

跑完看 `output/`，没有的图再跑一次即可 —— **已完成的会自动跳过**。

---

## 命令

| 命令 | 作用 |
|---|---|
| `pv-synth doctor` | 测试渲染节点是否可达，并打印排查清单 |
| `pv-synth packs` | 列出所有领域包 |
| `pv-synth template --pack pv` | 导出该包的任务表 CSV |
| `pv-synth gen -p a.csv -c b.json` | 批量生成（幂等、可中断续跑） |

`gen` 的关键参数：

| 参数 | 含义 |
|---|---|
| `--limit N` | 只跑前 N 条，用来试水 |
| `--attempts N` | 每条任务失败重试次数（默认 3） |
| `--cooldown S` | 两条任务之间的间隔秒数（默认 3，防过热降频） |
| `--no-check` | 跳过开跑前的连通性探测 |
| `--verbose` | 打开调试日志 |
| `DT_URL` 环境变量 | 默认的服务器地址，等价于 `--url` |

---

## 文档

| 文档 | 内容 |
|---|---|
| [docs/IPAD-SETUP.md](docs/IPAD-SETUP.md) | iPad 端 API Server 配置 + 真实排障记录（含 5 个坑） |
| [docs/APPLICATIONS.md](docs/APPLICATIONS.md) | 应用场景与能力边界：这套东西还能干什么 |
| [docs/DATASETS.md](docs/DATASETS.md) | 公开数据集起点与许可注意事项 |
| [CHANGELOG.md](CHANGELOG.md) | 版本变更记录与已知限制 |

## 设计说明（为什么这么写）

**为什么先用 HTTP 而不是 gRPC？**
一个 POST 请求 + base64 返回，用 `curl` 就能验证。出问题时能立刻区分「网络问题」还是「参数问题」。gRPC 可以在后面加，不影响队列逻辑。

**为什么要有 `done.json`？**
幂等。跑 200 张中途断掉，重启后只补没做的。没有它，每次中断都要从头再来。

**为什么每张之间要 sleep 3 秒？**
设备会过热降频。连续满载反而更慢 —— 让它喘口气，总时长更短。

**为什么领域包是独立模块？**
这样「工程」和「专业知识」解耦。工程部分可以稳定迭代，领域知识等你学了专业课再往里填。

---

## 路线图

- [x] v0.1 批量队列 / 幂等 / 重试 / 日志 / CI
- [ ] v0.2 领域包校正（对照公开数据集）+ LoRA 挂载说明
- [ ] v0.3 自动筛图（去重 / 纯色检测 / CLIP 相似度）+ 数据集导出（COCO / YOLO）
- [ ] v0.4 gRPC 后端

## 贡献

见 [CONTRIBUTING.md](CONTRIBUTING.md)。最低要求：`ruff check` 和 `pytest` 通过。

## License

MIT
