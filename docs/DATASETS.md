# 公开数据集起点（要自己核对）

> ⚠️ 下面只是**检索起点**，不是背书。用之前必须自己确认：许可协议、是否允许再分发、标注格式。
> 不要把你下载的原图直接提交到本仓库。

## 电致发光（EL）

- **ELPV / EL-IMAGE** — 单电池片 EL 图，多类别缺陷（功能性、裂纹、非活性区等）。
  常被引用于光伏电池片缺陷分类，适合起步。
- **PVEL-AD** — 近红外（NIR）组件级图像，缺陷类别较多，规模大。

## 红外热成像

- **InfraredSolarModules** — 红外组件图像，多类异常（热斑、二极管故障等）。

## 公开数据集的通用注意点

1. **许可**：很多数据集只允许学术研究，禁止商用或再分发。看清楚。
2. **格式**：有的是整块组件图，有的是单电池片；分辨率差异很大。
3. **类别定义不统一**：不同数据集的「隐裂」定义可能不同，别混着用。

## 学术检索关键词

```
photovoltaic defect detection synthetic data
PV module defect generation diffusion model
electroluminescence image augmentation GAN
solar cell defect dataset benchmark
```

去 **Google Scholar / Semantic Scholar / arXiv** 搜，比搜中文博客靠谱。

## 怎么用这些数据集（给还没上专业课的人）

**你不需要懂半导体物理，也能做这件事。**

需要搞清楚的只有一件事：**每一类缺陷在图像上长什么样**。

做法：
1. 下载一个数据集，按类别各挑 10 张存成文件夹。
2. 给每类写一句「肉眼可见的特征」（颜色、形状、位置、大小）。
3. 把这句话写进 `src/pv_synth/prompts.py` 的 `visual` 和 `prompt` 字段。
4. 生成一批，和真实图放一起比 —— 像不像，你自己就能判断。

物理原理（复合、漏电、PID 机理）是**加分项**，不是前置条件。等你上到专业课，再回来补
`visual` 字段的专业描述，那才是真正的升级。
