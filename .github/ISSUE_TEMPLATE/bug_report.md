---
name: Bug report
about: Something does not work as documented
title: "[bug] "
labels: bug
---

## 发生了什么

<!-- 一句话描述现象 -->

## 期望的行为

<!-- 你以为会发生什么 -->

## 复现步骤

```bash
# 贴出你执行的命令（去掉你的真实 IP / 路径）
```

## 报错信息

```
# 完整的报错或日志（verbose 模式：pv-synth gen -v ...）
```

## 环境

| 项 | 值 |
|---|---|
| pv-synth 版本 | `pv-synth version` 的输出 |
| 操作系统 | Windows / macOS / Linux + 版本 |
| Python | `python --version` |
| 渲染设备 | iPad 型号 / Mac 型号 |
| Draw Things 版本 | App 内设置里可见 |
| 连接方式 | HTTP / gRPC，端口号 |
| 网络 | 同一路由器 / 手机热点 / 其他 |

## 已排查

<!-- 勾选你做过的 -->

- [ ] `pv-synth doctor --url ...` 返回 OK
- [ ] iPad 上 Draw Things 在前台、屏幕未锁
- [ ] iPad 的 API Server 中 `IP` 设为 `0.0.0.0（允许所有连接）`
- [ ] 两台设备 IPv4 前三段一致
- [ ] 已阅读 `docs/IPAD-SETUP.md` 第 7 节排障记录

## 其他

<!-- 截图、日志片段等 -->
