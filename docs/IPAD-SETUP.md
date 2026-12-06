# iPad 端设置（Draw Things API Server）

> 界面措辞会随版本微调，按关键词找即可。

## 1. 打开 API Server

1. iPad 打开 **Draw Things**。
2. 进入 **Settings（设置）** → **Advanced（高级）** 标签页。
   找不到就用 **All（全部）** 标签页，搜 `API`。
3. 打开 **API Server** 开关。
4. 协议选 **HTTP**（先走这条，简单）或 **gRPC**。
5. 端口：
   - HTTP 常见 **7860**
   - gRPC 默认 **7859**
   - **以界面实际显示的为准**，后面脚本里填同一个。
6. 打开 **Transport Layer Security** 和 **Response Compression**（gRPC 需要）。
7. 打开 **Enable Model Browsing**（让客户端能查到设备上有哪些模型）。
8. 回到主界面，确认状态显示 **Server Online**。

## 2. 保证它不会睡着（关键）

iPadOS 不允许后台常驻服务，**锁屏或切 App 服务就停**。

1. **设置 → 显示与亮度 → 自动锁定 → 永不**
2. **设置 → 辅助功能 → 引导式访问 → 打开**
3. 回到 Draw Things，三击侧边键开启引导式访问，把设备锁在这个 App 里
4. **插上电源**，拿掉保护壳（散热）

## 3. 查到 iPad 的 IP

- **设置 → 无线局域网 → 当前网络右侧的 ⓘ** → 看「IP 地址」，形如 `192.168.1.50`
- 建议在路由器里给它做 **DHCP 静态绑定**，否则重启后 IP 会变

## 4. 在电脑上验证

```bash
# 先 ping
ping 192.168.1.50

# 再打接口
curl -X POST http://192.168.1.50:7860/sdapi/v1/txt2img ^
  -H "Content-Type: application/json" ^
  -d "{\"prompt\":\"a cat\",\"steps\":10,\"width\":512,\"height\":512}"
```

看到一长串 base64 就是通了。

## 5. 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| 连不上 | 不同网段 / 路由器开了 AP 隔离 | 关掉 AP 隔离；确认两台在同一个 SSID |
| 连上一次就不通了 | iPad 锁屏了 | 自动锁定设「永不」 |
| 返回空图 | 模型名写错 / 设备上没有该模型 | 打开 Model Browsing，核对模型名 |
| 越来越慢 | 过热降频 | 降分辨率、加大间隔、加散热 |
| 出全黑图 | 缺少配套文本编码器 | 回 App 里补下载 text encoder |

## 6. 安全

这是**内网明文接口，没有鉴权**。

- ✅ 只在家里局域网用
- ❌ 不要在路由器上做端口转发
- ❌ 不要在公共 Wi-Fi 下开

---

## 7. 实战排障记录（2026-12-06，真实踩坑）

### 🕳 坑 1：`IP` 设成 `127.0.0.1（仅本地）` ← 最坑的一个

**症状**：App 显示 `Server Online` 绿点，开关是开的，iPad 上 Safari 打开
`http://127.0.0.1:7860` 有响应，但**局域网 IP 打不开，电脑永远 `REFUSED`/`TIMEOUT`**。

**根因**：`127.0.0.1` 是回环地址，只有本机能连。外部设备一律进不来。

**正确设置**：

| 值 | 含义 | 能不能被外部访问 |
|---|---|---|
| `127.0.0.1 (仅本地)` | 只监听回环 | ❌ 不能 |
| `0.0.0.0 (允许所有连接)` | 监听全部网卡 | ✅ **要选这个** |
| `192.168.x.x`（具体 IP） | 只监听该网卡 | ✅ 可以，但换网络就失效 |

**判断口诀**：能本机访问、不能被别人访问 → 先看 IP 是不是 `127.0.0.1`。

### 🕳 坑 2：把 `REFUSED` 和 `TIMEOUT` 混为一谈

**这是排障的关键区分**：

| 结果 | 含义 | 排查方向 |
|---|---|---|
| `REFUSED`（连接被拒绝） | 主机在线，但**该端口没有监听** | 服务没起 / 端口错 / 只绑了回环 |
| `TIMEOUT`（超时） | 包根本没到，或**被中间设备丢弃** | 不同网段 / 权限拦截 / 隔离 / 防火墙 |
| `OPEN`（成功） | 全部正常 | 继续下一步 |

用 PowerShell 快速区分：

```powershell
function Test-Port($ip,$port,$ms) {
    $c = New-Object System.Net.Sockets.TcpClient
    $res = "TIMEOUT"
    try {
        $ar = $c.BeginConnect($ip,$port,$null,$null)
        if ($ar.AsyncWaitHandle.WaitOne($ms)) {
            try { $c.EndConnect($ar); $res = "OPEN" } catch { $res = "REFUSED" }
        }
    } catch { $res = "ERROR" }
    finally { $c.Close() }
    return $res
}
```

### 🕳 坑 3：`Test-NetConnection` 里的 `SourceAddress` 别忽略

它告诉你**电脑用了哪块网卡、哪个 IP 发出去的**：

```
SourceAddress : 10.170.162.176   ← 对，是热点网段
SourceAddress : 10.254.174.165   ← 错，走的是另一个网络（校园网）
```

**两台设备不在同一网段时，`TcpTestSucceeded` 必然是 `False`**，再怎么改端口都没用。

### 🕳 坑 4：iPad 一切到后台，服务就停

iPadOS 不让 App 常驻后台。**锁屏、切 App、划回桌面 → 服务立刻停。**

必须：

```
设置 → 显示与亮度 → 自动锁定 → 永不
设置 → 辅助功能 → 引导式访问 → 打开（锁在 Draw Things 里）
插电源 + 拿掉保护壳
```

### 🕳 坑 5：没装模型时，"Server Online" 不代表服务可用

`Server Online` 只表示功能已启用。**必须先在 iPad 本地成功出一张图**，
再去测远程——否则出问题时分不清是模型问题还是网络问题。

### ✅ 最终验证清单

```
1. iPad 本地能出图（模型正常）
2. IP = 0.0.0.0（允许所有连接）
3. 端口 = 7860，协议 = HTTP
4. iPad 与电脑在同一网段（IPv4 前三段一致）
5. Test-Port 返回 OPEN
6. POST /sdapi/v1/txt2img 返回 images
```

实测：冷启动约 18 秒（首次加载模型），模型驻留后约 6.5 秒。
