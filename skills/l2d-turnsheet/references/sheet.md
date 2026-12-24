# 九宫格参考图：样图、要求、提示词、质检

参考图就是真值。它错，量得越准错得越准。宁可多出几张挑，也不要拿将就的图往下做。

## 样图
[sheet_example.jpg](sheet_example.jpg)（4096²）。**你要的图就是这个版式、这个画质、这个角度。** 它是 Nano Banana 3 出的，用户本人确认过，拿它做出来的模型一轮过关。动手前先打开看。

不要拿 `example/` 里代码画的角色当样子：那是验算法用的，线条和光影都很简陋，照它要求会把出图模型带低。

## 版式
```
左上(-1,1)   上(0,1)    右上(1,1)
左(-1,0)     正(0,0)    右(1,0)
左下(-1,-1)  下(0,-1)   右下(1,-1)
```
- 左右指**画面**的左右（viewer's left），不是角色自己的左右。
- 一张 4096² 方图，正好 3×3 等分，没有边框、缝隙、文字、编号。样图每格 1365 像素，两眼间距 278 像素；少于 110 像素不能用。
- 每格从头顶（帽子、发饰完整）画到胸口，头不许被裁。

## 硬要求（缺一条就重出）
1. **画质和正面立绘同级**：线条粗细、赛璐璐或厚涂的上色、眼睛高光、布料褶皱都不许变糊、变简单。发丝要一根根看得清，量头发靠的就是它。
2. **中心格就是正面立绘原样，1:1**。它用来定尺度，画走样后面全偏。样图的中心格和立绘有 812 个点对得上，没有歪。
3. **九格同一比例、同一机位、同一颈肩位置**，只有头绕脖子转。样图里身体也跟着转了一点（颈扣偏了约 0.15 个眼距），这个程度可以用 `neck_offset` 扣掉，再多就重出。
4. **不歪头**（角度 Z = 0）。中间一行、中间一列两眼连线水平；四个角允许 5° 以内的透视斜度。
5. **角度够而且一致**：左右 ±30°，上下 ±30°，左右两列幅度一样大，像镜像。
6. **表情完全一样**：和正面图同样的睁眼程度、同样的嘴。不同就没法量。
7. **不对称的东西留在原来那一侧**：样图的大蝴蝶结九格都在画面左边。
8. 光、颜色、背景一致。背景是单一浅色，和头发、皮肤、白帽子都分得开；样图用 `#E8E6EE`。
9. 下颌线看得见，没被头发或阴影糊住。

## 画得对不对：样图的实测值
单位是正面的两眼间距，表里是和正面比走了多少。

| | 转头 ±30° | 抬头 30° | 低头 30° |
|---|---|---|---|
| 两眼中点 | 横 0.37 | 上 0.14 | 下 0.09 |
| 鼻尖 | 横 0.54～0.59，**最多** | 上 0.22 | 下 0.08 |
| 嘴 | 横 0.40 | 上 0.17 | 下 0.06 |
| 下巴尖 | 横 0.34，最少 | 上 0.05，**几乎不动** | 下 0.04 |
| 远眼宽 / 近眼宽 | 0.78 / 1.0 | 1.0 | 1.0 |
| 两眼间距 | 0.89 | 1.0 | 1.0 |
| 嘴到下巴 | 1.0 | **1.4 倍** | 0.93 倍 |

- 四个角约等于“转 + 抬”，抬头的角上嘴到下巴到 1.5 倍。这是因为嘴上去了、下巴没动，露出一点下颌底面；**不是把下巴拉长**，下颌线仍然小而圆。
- 上下的幅度比左右小得多，看着只像转了十几度，这是对的。
- 远侧轮廓是“额头 → 眼窝略收 → 颧颊鼓起 → 下颌收”的一条圆滑线。近侧露出整只耳朵，远侧耳朵只剩一点尖。
- 帽檐、刘海、鬓发绕着头转，不是整块平移；后发、帽顶走得比帽檐少。
- 五官走一样多就是纸片脸，重出。

这些数用来判断图合不合格。**不要拿去当系数套在别的角色上**，那正是最初失败的做法；每个角色量自己的图。

## 怎么出图
1. **附图只要一张**：正面立绘裁成 1024² 的头胸特写，叠在参考图同样的底色上，头完整、居中、正对。文件名起得清楚，提示词里按文件名点名。
2. 模型用 Nano Banana 3，画幅 1:1，输出 4K。样图那次用了 47 秒，那个对话里只生成了这一张。
3. 用下面的提示词，把方括号换成角色自己的特征，**写具体**：颜色、材质、在哪一侧。

样图用的就是这段原文，只把角色特征换成了方括号：

```text
Reference image by filename: "front_crop.png" is the exact 2D anime character design, art style, lineart weight, shading, color palette, hairstyle, [HAT / HAIR ORNAMENTS], [EARS], and [EYES] of [CHARACTER].
Create a clean, ultra-precise 3x3 Live2D 9-axis head rotation reference sheet (3 rows by 3 columns, 9 equally sized portrait cells arranged in a strict 3x3 grid on a uniform pale lavender-grey background #E8E6EE, with NO grid lines, NO borders, NO text, NO labels, NO numbers).
The character's identity, art style, painterly anime shading, soft colored lineart, [HAIR], [HAT, with the side each ornament is on, "on viewer's left"], [EARS], [NECKWEAR], collar, and [BROOCH] MUST remain 100% identical to "front_crop.png" in all 9 views. Same [EXPRESSION OF THE FRONT VIEW] in all 9 views. Zero head tilt/roll (angleZ = 0) in every single cell. Same head scale, camera distance, and neck/shoulder anchor position across all 9 cells (the neck and shoulders stay fixed facing forward while ONLY the head rotates naturally on the neck pivot).
Strict 3x3 grid layout (exact ±30 degree yaw and ±30 degree pitch, natural appealing 2D anime face anatomy at every angle):
Top row (looking UP +30 degrees pitch):
1. Top-Left: Head turned 30 degrees to viewer's left AND tilted UP 30 degrees.
2. Top-Center: Head facing straight forward (0° yaw) AND tilted UP 30 degrees.
3. Top-Right: Head turned 30 degrees to viewer's right AND tilted UP 30 degrees.
Middle row (eye-level 0 degrees pitch):
4. Middle-Left: Head turned 30 degrees to viewer's left, level pitch (0°).
5. Middle-Center: Exact straight-on front view (0° yaw, 0° pitch), matching "front_crop.png" 1:1.
6. Middle-Right: Head turned 30 degrees to viewer's right, level pitch (0°).
Bottom row (looking DOWN -30 degrees pitch):
7. Bottom-Left: Head turned 30 degrees to viewer's left AND tilted DOWN 30 degrees.
8. Bottom-Center: Head facing straight forward (0° yaw) AND tilted DOWN 30 degrees.
9. Bottom-Right: Head turned 30 degrees to viewer's right AND tilted DOWN 30 degrees.
Critical anime facial anatomy rules (every single cell must look like a naturally hand-drawn anime character close-up):
Keep the chin small, cute, delicate, and softly rounded at all angles—NEVER stretch, flatten, or elongate the lower jaw/chin into a blocky or banana-like shape when looking up.
Keep the eyes, eyebrows, nose, and mouth cohesively anchored to the 3D facial plane with natural anime perspective foreshortening; keep the [EARS] firmly attached to the sides of the head behind the jaw/cheekbone.
Keep the neck, [NECKWEAR], and collar anchored steadily upright without twisting or stretching sideways.
Keep the bangs, side curls, back hair, and [HAT] wrapping naturally in 3D around the cranium at every 30-degree angle.
```

样图填的内容，照这个细度写：

| 方括号 | 样图 |
|---|---|
| `[CHARACTER]` | Remilia Scarlet |
| `[HAT / HAIR ORNAMENTS]`、`[EARS]`、`[EYES]` | mob cap, red ribbon bow；elf ears；red-gold slit-pupil eyes |
| `[HAIR]` | pastel blue-violet curly hair |
| `[HAT, …]` | white ruffled mob cap with the large crimson ribbon on viewer's left |
| `[NECKWEAR]`、`[BROOCH]` | lace choker；ruby brooch |
| `[EXPRESSION …]` | calm gentle smile expression |

没有的东西（帽子、尖耳朵、项圈）整个删掉，别留空括号。

**可选：把样图当第二张附图。** 出来的角度或画质不行时再试，并加一句：`The second image shows only the grid layout, the head angles and the finish. Do not copy its character, clothes or colors.` 这个用法没有实测过，要防它把样图的角色画进来。

## 走样了补哪句
| 走样 | 补一句 |
|---|---|
| 某格放大、位置乱跳 | `All nine cells use the same camera; the collar is at the same pixel position in every cell.` |
| 头歪了 | `No head tilt, no roll. Eyes level.` |
| 抬头时下巴拉长 | 原文里 `NEVER stretch, flatten, or elongate` 那句不能删；再加 `The chin tip stays almost where it is in the front view.` |
| 左右两列转得不一样多 | 留好的那列，要求 `redraw the other column as the mirrored angle, keep [ORNAMENT] on its side` |
| 画质掉了、线条变简单 | `Same rendering quality and hair strand detail as the reference image in every cell.` |
| 中心格和原图不一样 | 把真的原图缩放到同样大小贴进中心格；其余八格要和它同尺度 |
| 只有一两格坏 | 只重画那一格，按同尺度拼回去，不要整张重抽 |
| 身体转多了 | `Shoulders and collar face the viewer in every cell.` |

补的这些句子也没有逐条实测。出图模型的额度有限：一次说清、挑最好的一张、只补坏格。遇到限流就停下告诉用户，不要自己换账号。

## 质检
跑完 `align.py`、`features.py` 后运行 `check_sheet.py`。它查：格子是方的、眼距够大、中心格和正面重合、方向没反、没歪头、左右像镜像、四角约等于“转 + 抬”、下颌线读得出。样图的结果是“可用”，只有一条要人看的提示（中间一行左右差 0.105 个眼距）。FAIL 先看 `work/features.png` 排除认错，再决定重出图。

它查不出来的，和样图并排自己看：画质、发饰换边、多一撮头发、表情变了、光变了。**最后给用户看原图，用户认可才能当真值。**

## 没有参考图时
先出图。不要拿别的角色、别的模型的数值顶替。确实出不了，就只做小角度（±15° 以内），并告诉用户大角度没有依据。
