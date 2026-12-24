# nine-faces

用一张 3×3 九宫格参考图，把 Live2D / 2D 立绘的九轴转头做准的一份 skill 和脚本。

![九宫格参考图样图，每格 ±30°](docs/img/sheet.jpg)

*参考图样图：Nano Banana 3 按 [sheet.md](skills/l2d-turnsheet/references/sheet.md) 里的提示词出的。东方Project 同人，[授权另算](CREDITS.md)。*

转头的位移不靠公式猜，从角色自己的九宫格图上量：五官、下颌线、头发、帽子各量八个角度，存成网格，中间角度双线性混合，和 Live2D 关键帧同一回事。

> 并非自制，claude和Gemini完成了九成九的工作，我负责指点江山

| 谁 | 干了什么 |
|---|---|
| Claude | 全部脚本和文档 |
| Gemini | 画九宫格参考图、逐轮验收 |
| 真人 | 圈出哪里不对，拍板 |

这套做法是在一张 5K 立绘上被打回几轮以后留下来的：球面公式不行，照别的模型抄数值也不行，量这个角色自己的参考图，一轮过关。

## 里面有什么

| 路径 | 内容 |
|---|---|
| [skills/l2d-turnsheet/SKILL.md](skills/l2d-turnsheet/SKILL.md) | 流程、合格线、交付要求。从这里开始读 |
| [references/sheet.md](skills/l2d-turnsheet/references/sheet.md) | **九宫格参考图的样图、要求、实际用过的提示词、质检** |
| [references/project.md](skills/l2d-turnsheet/references/project.md) | 工程文件怎么写 |
| [references/rigging.md](skills/l2d-turnsheet/references/rigging.md) | 接进网格绑定或 Cubism 关键帧 |
| [references/pitfalls.md](skills/l2d-turnsheet/references/pitfalls.md) | 症状 → 原因 → 改法 |
| [scripts/](skills/l2d-turnsheet/scripts) | 对位、量五官、质检、量头发、拟合、预览、量误差 |
| [runtime/turnfield.mjs](skills/l2d-turnsheet/runtime/turnfield.mjs) | 播放端取位移，无依赖；也能导出九个关键形状 |
| [example/](skills/l2d-turnsheet/example) | 代码画的测试角色，真值已知，一键自测 |

## 安装

```bash
pip install numpy scipy opencv-python
cp -r skills/l2d-turnsheet ~/.claude/skills/
python skills/l2d-turnsheet/example/run_all.py demo
```

最后一行约一分钟，结尾是 `all passed` 就装好了。自测用的角色是代码画的，只验算法，**不是参考图该有的样子**：

![自测：左边是真值，右边是量出来再画的](docs/img/side.jpg)

![自测：五官框、鼻尖、下颌线](docs/img/features.jpg)

跑通时的版本：Windows 11，Python 3.12，numpy 1.26，scipy 1.16，opencv 4.11，Node 24。别的系统没试过。

## 不包括什么

- 不拆图层，不做表情、口型、物理，不导出 `.moc3`。
- 除了一张参考图样图，不带角色的立绘、图层和模型。
- 只管 ±30°。更大的角度要换图，不是变形能做到的。
- 自测用的是简单角色。真实立绘上，太暗、太素、被挡住的地方要人读几个点。

## 授权

脚本和文档是 [MIT](LICENSE)，参考图样图除外。依赖、样图的出处见 [CREDITS.md](CREDITS.md)。
