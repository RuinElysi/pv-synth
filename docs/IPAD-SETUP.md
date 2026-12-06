# iPad 端设置（Draw Things API Server）

> 本文按 **2026-12 实测界面**（iPadOS 中文版 Draw Things）整理，界面措辞会随版本微调，按关键词找即可。

## 0. 先记住一句话

> **`IP` 必须选 `0.0.0.0（允许所有连接）`。**
> 选成 `127.0.0.1（仅本地）` 时，iPad 自己能访问，**其他设备一律连不上**——这是最常见的坑。
> 详细排障见文末第 7 节。

## 1. 打开 API Server

1. iPad 打开 **Draw Things**。
2. 左侧栏点 **设置**（齿轮图标）→ 顶部选 **高级** 标签。
   找不到就用 **全部** 标签，在列表里搜 `API`。
3. 找到 **`HTTP API 服务器`** 这一块（切到 gRPC 协议后会显示为 `gRPC API 服务器`）。
4. 打开开关，确认左边出现绿点 **`Server Online`**。
5. **协议**：先选 **`HTTP`**（简单，能用一条命令验证）。
6. **端口**：`7860`（gRPC 默认是 `7859`，**以界面显示为准**）。
7. **IP**：选 **`0.0.0.0（允许所有连接）`** ← **关键，不要选 `127.0.0.1`**。
8. **桥接模式**：保持**关闭**（那是给付费云端计算用的）。

部分版本在高级设置里还有 `Transport Layer Security`、`Response Compression`、
`Enable Model Browsing` 三个开关；**HTTP 模式下不一定出现**，没有就不用管，
出现的话全部打开。

### 中英对照（界面是中文，但字段名常混用英文）

| 界面显示 | 含义 | 建议值 |
|---|---|---|
| `HTTP API 服务器` | API Server | —— |
| `Server Online` | 服务在线 | 有绿点 |
| `协议` | Protocol | `HTTP` |
| `端口` | Port | `7860` |
| `IP` | Listen address | **`0.0.0.0`** |
| `桥接模式` | Bridge Mode | 关闭 |

## 2. 保证它不会睡着（关键）

iPadOS 不允许后台常驻服务，**锁屏或切 App 服务就停**。

1. **设置 → 显示与亮度 → 自动锁定 → 永不**
2. **设置 → 辅助功能 → 引导式访问 → 打开**（并设一个密码，记住它）
3. 回到 Draw Things，**三击顶部按钮** → 点「开始」，把设备锁在这个 App 里
   （退出：再按三次 → 输密码 → 「结束」）
4. **插上电源**，拿掉保护壳（散热）

## 3. 查到 iPad 的 IP

- **设置 → 无线局域网 → 当前网络右侧的 ⓘ** → 看「IP 地址」，形如 `192.168.1.50`
- 建议在路由器里给它做 **DHCP 静态绑定**，否则重启后 IP 会变
- 手机热点下网段常见 `172.20.10.x`（iPhone）、`192.168.43.x`（安卓），
  也可能被运营商/路由器分配成其他网段——**以设备实际显示为准**

## 4. 在电脑上验证

### 4.1 先测端口（Windows PowerShell）

```powershell
Test-NetConnection -ComputerName 192.168.1.50 -Port 7860
```

看两行：

- `SourceAddress`：应该是**和 iPad 同网段**的地址；如果是别的网段，说明电脑走了另一块网卡
- `TcpTestSucceeded`：`True` 才算通

### 4.2 再发出图请求

```powershell
$ip   = "192.168.1.50"   # 改成你的 iPad IP
$port = 7860
$body = '{"prompt":"a red apple on a wooden table","steps":12,"width":512,"height":512}'

$r = Invoke-RestMethod -Uri "http://${ip}:${port}/sdapi/v1/txt2img" `
     -Method Post -ContentType "application/json" -Body $body -TimeoutSec 300

"收到图片数: " + $r.images.Count
```

> ⚠️ **PowerShell 里的 `curl` 是 `Invoke-WebRequest` 的别名**，参数和真正的 curl 完全不同。
> 要用 curl 必须写成 `curl.exe`。本文统一用 `Invoke-RestMethod`，最省事。

### 4.3 存图

```powershell
$b64 = ($r.images[0] -split ',')[-1]
[IO.File]::WriteAllBytes("$env:USERPROFILE\Desktop\first.png", [Convert]::FromBase64String($b64))
```

## 5. 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| 连不上 | 不同网段 / 路由器开了 AP 隔离 | 确认两台前三段 IP 一致；关掉 AP 隔离 |
| 只有自己能连，别人不行 | **`IP` 设成了 `127.0.0.1`** | 改成 `0.0.0.0（允许所有连接）` |
| 连上一次就不通了 | iPad 锁屏了 | 自动锁定设「永不」，或开引导式访问 |
| 返回空图 | 模型名写错 / 设备上没有该模型 | 先在 iPad 本地手动出一张图 |
| 越来越慢 | 过热降频 | 降分辨率、加大 `--cooldown`、加散热 |
| 出全黑图 | 缺少配套文本编码器 | 回 App 里补下载 text encoder |

## 6. 安全

这是**内网明文接口，没有鉴权**。

- ✅ 只在自己家里 / 宿舍的局域网用
- ❌ 不要在路由器上做端口转发
- ❌ 不要在公共 Wi-Fi 下开

---

## 7. 实战排障记录（真实踩坑，2026-12-06）

### 🕳 坑 1：`IP` 设成 `127.0.0.1（仅本地）` ← 最坑的一个

**症状**：App 显示 `Server Online` 绿点，开关是开的，iPad 上 Safari 打开
`http://127.0.0.1:7860` 有响应，但**局域网 IP 打不开，电脑永远 `REFUSED` / `TIMEOUT`**。

**根因**：`127.0.0.1` 是回环地址，只有本机能连，外部设备一律进不来。

| 值 | 含义 | 能否被外部访问 |
|---|---|---|
| `127.0.0.1 (仅本地)` | 只监听回环 | ❌ 不能 |
| `0.0.0.0 (允许所有连接)` | 监听全部网卡 | ✅ **选这个** |
| `192.168.x.x`（具体 IP） | 只监听该网卡 | ✅ 可以，但换网络就失效 |

**判断口诀**：能本机访问、不能被别人访问 → 先看 IP 是不是 `127.0.0.1`。

### 🕳 坑 2：把 `REFUSED` 和 `TIMEOUT` 混为一谈

| 结果 | 含义 | 排查方向 |
|---|---|---|
| `REFUSED`（连接被拒绝） | 主机在线，但**该端口没有监听** | 服务没起 / 端口错 / 只绑了回环 |
| `TIMEOUT`（超时） | 包没到，或**被中间设备丢弃** | 不同网段 / 权限拦截 / 隔离 / 防火墙 |
| `OPEN`（成功） | 全部正常 | 继续下一步 |

用 PowerShell 快速区分：

```powershell
function Test-Port($ip, $port, $ms) {
    $c = New-Object System.Net.Sockets.TcpClient
    $res = "TIMEOUT"
    try {
        $ar = $c.BeginConnect($ip, $port, $null, $null)
        if ($ar.AsyncWaitHandle.WaitOne($ms)) {
            try { $c.EndConnect($ar); $res = "OPEN" } catch { $res = "REFUSED" }
        }
    } catch { $res = "ERROR" }
    finally { $c.Close() }
    return $res
}
```

### 🕳 坑 3：`Test-NetConnection` 里的 `SourceAddress` 别忽略

它告诉你电脑用了哪块网卡、哪个 IP 发出去的：

```
SourceAddress : 10.170.162.176   ← 对，和 iPad 同网段
SourceAddress : 10.254.174.165   ← 错，走的是另一个网络
```

**两台设备不在同一网段时，`TcpTestSucceeded` 必然是 `False`**，改端口也没用。

### 🕳 坑 4：iPad 一切到后台，服务就停

锁屏、切 App、划回桌面 → 服务立刻停。必须做第 2 节的三件事。

### 🕳 坑 5：没装模型时，`Server Online` 不代表服务可用

`Server Online` 只表示功能已启用。**必须先在 iPad 本地成功出一张图**，
再测远程——否则出问题时分不清是模型问题还是网络问题。

### ✅ 最终验证清单

```
1. iPad 本地能出图（模型正常）
2. IP = 0.0.0.0（允许所有连接）
3. 端口 = 7860，协议 = HTTP
4. iPad 与电脑在同一网段（IPv4 前三段一致）
5. Test-Port 返回 OPEN
6. POST /sdapi/v1/txt2img 返回 images
```

实测数据（iPad Pro M5，512×512，12 步）：冷启动约 **18 秒**（首次加载模型），
模型驻留后约 **6.5 秒**。

