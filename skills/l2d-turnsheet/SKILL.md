---
name: l2d-turnsheet
description: 用一张画出来的 3×3 九宫格参考图，把 Live2D / 2D 立绘的九轴转头和面部做准：出参考图（要求、提示词、质检）、量五官和下颌线和头发帽子的位移、拟合成位移场、预览、量误差、接进自己的绑定。用户说到“九轴”“转头”“脸像纸片/没有体积”“大角度五官不对/飘了/位置错”“下巴太尖/鞋拔子脸/香蕉脸”“远侧脸瘪进去”“耳朵飞走/耳根不对”“脖子跟着扭”“帽子/头发和头分离”“面部精修”“九宫格参考图/角度参考/turnaround sheet”，或要求“照参考图对齐角度”“角度渐变对比”时，都先读这个 skill，即使没说 skill。只做立绘拆层、表情、桌宠动图用 l2d-pet-skin；三维头用 anime-head-style2。
---

# 照九宫格参考图做准九轴

一句话：**转头的位移不靠公式猜，从这个角色自己的九宫格图上量。** 八个角度各量一遍，存成网格，中间角度双线性混合，和 Live2D 关键帧同一回事。

为什么：用球面公式、调系数、照别的模型抄数值，都试过，都不行。每个画师对“转 30°”的画法不同，猜出来的数会让下巴拉长、嘴偏到一边、远侧脸颊瘪进去，而且改好一处坏另一处。换成量图以后一轮就对了。

## 需要什么
- 拆好层的正面立绘：合成图 `front.png`，每层一张 PNG 和位置（`layers.json`，从后往前）。拆层本身不归这里管。
- 一张 3×3 参考图，版式、画质、角度都照 [references/sheet_example.jpg](references/sheet_example.jpg)。没有就先出图：要求和实际用过的提示词在 [references/sheet.md](references/sheet.md)。**图不合格，后面全白做。**
- Python 3.10+，`numpy scipy opencv-python`（4.7 以上）。`runtime/turnfield.mjs` 要 Node 18+，没有别的依赖。

## 流程
每步都有一张要打开看的图。数字过了不代表图对。

| 步 | 命令 | 看什么 |
|---|---|---|
| 0 | 写 `project.json`，照 [references/project.md](references/project.md) | 坐标都是正面图的画布像素 |
| 1 | `python scripts/align.py project.json` | `work/align.png`：蓝线在九格里都要落在脖子正中 |
| 2 | `python scripts/features.py project.json` | `work/features.png`：框在五官上，绿点在下颌线上，紫圈在鼻尖 |
| 3 | `python scripts/check_sheet.py project.json` | 有 FAIL 就停：先看第 2 步是不是认错，不是就重新出图 |
| 4 | `python scripts/motion.py project.json` | `work/motion.png`：每个部件在每格都有点；没有就读图补 `hand` |
| 5 | `python scripts/fit.py project.json` | 每条 WARNING 都要处理或说明 |
| 6 | `python scripts/preview.py project.json` | 用图层直接画出九格，不需要绑定软件 |
| 7 | `python scripts/error.py project.json` | `work/side.jpg` 并排，`work/over.jpg` 叠图，加误差表 |
| 8 | `python scripts/preview.py project.json --ladder 1,1` | 0→30° 每 5° 一格：不许突跳，耳根不许张开 |

然后把 `work/field.json` 接进自己的绑定，见 [references/rigging.md](references/rigging.md)。接好以后用绑定的渲染图再跑一次第 7 步：`python scripts/error.py project.json <渲染图文件夹>`，同一把尺子量两边。

先想看一遍全过程：`python example/run_all.py demo`（约一分钟）。它画一个测试角色，把每一步跑完，再和已知的真值对。`demo/project.json` 就是配置的完整例子。这个角色只用来验算法，不是参考图该有的样子。改过脚本后也跑它。

## 合格线（眼距的倍数，八个角度平均）
眼 0.02，鼻和嘴 0.03，下巴 0.04，下颌线中位 0.015、九成以内 0.04。第一次用在 5K 立绘（眼距 327 像素）上，做到眼 2.4、鼻 4.4、嘴 3.0、下颌线 2.2 像素。

## 出了问题看哪里
[references/pitfalls.md](references/pitfalls.md) 按症状列出原因和改法。用户圈图说哪里不对时，先去那里对号，再看并排图，不要凭感觉调数。

## 交付
- 给用户看并排图、误差表、渐变长条、大角度叠表情（至少大笑、闭眼、鼓嘴、歪头）。
- 说清误差最大的几处、哪些地方参考图没画出来是补画的、有没有在真正的软件里加载过。
- 参考图要用户点头才算真值。别的 AI 说“过关”不算用户过关。
