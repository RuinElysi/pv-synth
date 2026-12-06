# 贡献指南

## 提交前必须做

```bash
ruff check src tests
pytest -q
```

两个都过了再提 PR。

## 提交信息格式

```
feat: 添加自动去重
fix: 修复断点续跑重复生成
docs: 补充 iPad 设置说明
test: 补 prompts 边界用例
chore: 升级依赖
```

## 代码约定

- Python 3.10+，类型注解尽量写全
- 行宽 100（ruff 已配）
- 面向用户的输出用 `rich.console`，日志用 `logging`
- 不引入重量级依赖（不要为了一行功能拉一个框架）

## 领域包约定

新增或修改 `src/pv_synth/prompts.py` 里的缺陷描述时，PR 里必须附上：

1. **依据**：参考了哪个公开数据集 / 论文 / 课程资料
2. **对比图**：生成图与真实图的并排截图（放 `docs/images/`）

原因：提示词不是玄学，它应该能追溯到真实的视觉特征。

## 不要提交

- `done.json`、`output/`、`logs/`
- 含你家庭网络 IP 的 `config.json`
- 有版权问题的数据集原图
