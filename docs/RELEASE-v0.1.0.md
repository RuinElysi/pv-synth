# v0.1.0 — 第一个能跑的版本

> 这是 `pv-synth` 的第一个可用版本，已在真实设备上验证过。

## 它是什么

把一台 iPad 变成局域网里的**图片生成节点**，为光伏缺陷检测批量生产合成样本。

```
电脑（写脚本、管文件）  ──HTTP──▶  iPad（Draw Things 渲染）
```

## 这个版本能做什么

- `pv-synth doctor` — 探测渲染节点是否可达，连不上时打印排查清单
- `pv-synth packs` — 列出内置的领域包（`generic`、`pv`）
- `pv-synth template` — 导出可直接编辑的提示词任务表
- `pv-synth gen` — 批量生成：幂等、可中断、可续跑

工程细节：

| 能力 | 实现 |
|---|---|
| 幂等 | `done.json` 记录已完成任务，重跑自动跳过 |
| 断点续跑 | 状态文件原子写入（`os.replace`），崩溃不会损坏进度 |
| 容错 | 单条任务失败不影响整批；每条任务可重试 |
| 散热保护 | 任务之间可配置冷却间隔（`--cooldown`） |
| 可观测 | 结构化日志 + 结束时的成功/跳过/失败统计 |

## 实测数据

iPad Pro（M5）+ Draw Things，512×512，12 步：

| 场景 | 耗时 |
|---|---|
| 冷启动（首次加载模型） | 约 18 秒 |
| 模型驻留后 | 约 6.5 秒 |

## 安装

```bash
git clone https://github.com/RuinElysi/pv-synth.git
cd pv-synth
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## 快速开始

```bash
pv-synth doctor --url http://192.168.1.50:7860
pv-synth template --pack pv --out prompts.csv
pv-synth gen -p prompts.csv -c config.json --limit 3
```

`config.json` 从 Draw Things 导出（⋯ 菜单 → 保存配置）。

## 已知限制（请务必读完再用）

1. **`pv` 领域包是草稿。** 提示词只按「肉眼可见特征」写，没有对照公开数据集校正，
   所以生成的图**不能当作已验证的合成数据**使用。
2. **只有 `prompt` / `steps` / `width` / `height` 四个字段在真机验证过。**
   其余键名沿用 Automatic1111 惯例，你的 Draw Things 版本可能忽略它们。
3. **还没有自动筛图。** v0.1 只负责生成，不负责判断好坏。
4. **只能出图，不能出数据集。** COCO / YOLO 导出在 v0.3。

## 配套文档

- [iPad 端配置与真实排障记录](docs/IPAD-SETUP.md) — 含 5 个坑，其中 `127.0.0.1` 那个卡了最久
- [应用场景与能力边界](docs/APPLICATIONS.md) — 这套东西还能干什么、谁适合用
- [公开数据集起点](docs/DATASETS.md) — 许可注意事项

## 验证

- CI：Ubuntu / Windows × Python 3.10 / 3.12，全部通过
- 测试：22 个用例（提示词包 5 + 队列 7 + HTTP 客户端 10）
- Lint：`ruff check` 零问题（ruff 0.17）

## 致谢

整个项目是在一台 8 年前的笔记本上写完的——渲染交给 iPad，笔记本只负责编辑和调度。
