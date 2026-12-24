# 九宫格参考图：要求、提示词、质检

参考图就是真值。它错，量得越准错得越准。宁可多出几张挑，也不要拿将就的图往下做。

## 版式
```
左上(-1,1)   上(0,1)    右上(1,1)
左(-1,0)     正(0,0)    右(1,0)
左下(-1,-1)  下(0,-1)   右下(1,-1)
```
- 左右指**画面**的左右，不是角色自己的左右。“左”= 脸朝画面左边。
- 一张方图，正好 3×3 等分，格子之间没有边框、缝隙、文字、编号。
- 总尺寸 4096² 最好，不低于 3072²。每格里两眼间距至少 110 像素，250 左右最好。
- 每格都画到帽子或头顶完整、下面到锁骨，头不许被裁。

## 硬要求（缺一条就重出）
1. **中心格就是正面立绘原样**：同一张脸、同样大小、同样的发丝走向。它用来定尺度，画走样了后面全偏。
2. **九格同一比例、同一机位**。不许某格放大特写。
3. **身体不动，只有头动**。脖子、领口、肩膀在九格里位置一致。身体跟着转一点可以量出来扣掉（`neck_offset`），转多了不行。
4. **不歪头**（角度 Z = 0）。正左、正右、正上、正下四格的两眼连线要水平；四个角允许 5° 以内的透视斜度。
5. **角度够而且一致**：左右 30°，上下 30°（二次元画法上下看起来约 15～20° 就对）。左右两列要像镜像，幅度一样大。
6. **表情完全一样**：睁眼、看正前方（视线跟着脸走）、闭嘴、同样的嘴型。眼睛开合不同就没法量。
7. **同一个角色、同一套东西**：发饰在同一侧，左右不同的饰物不许镜像翻过去，发束数量不变。
8. **同样的线条、上色、光**，背景纯色，和头发、皮肤都分得开。阴影不许糊住下颌线。
9. 下颌线要看得见：至少有一侧从耳下到下巴没被头发盖住。

## 画得对不对（给人看的标准）
- **远眼**变窄，约为正面的 0.75，近眼基本不变；两眼间距约为正面的 0.85～0.92。
- **鼻子走得最多**（约是眼睛的 1.3 倍），嘴和眼差不多，耳朵走得少。五官一起平移就是纸片脸。
- **转头**：远侧轮廓是“额头 → 眼窝略收 → 颧颊鼓起 → 下颌收”的一条圆滑线；近侧露出耳朵和一点下颌角。
- **抬头**：下巴变短变圆，看得到一点下颌底面；眼、眉、嘴往上走，嘴到下巴的距离变小。
- **低头**：额头和头顶变大，眉眼靠近，下巴短而圆，**不是变尖**。
- **后发**在脖子轴后面，转头时往反方向走。
- 每格单独裁出来，都要像一张正常的角色特写。

## 提示词模板
附上正面立绘，再发下面这段（按角色改方括号）。中英文都行，模型听不懂“左”就用“画面左边”。

> Using the attached front view as the exact character, draw one square image divided into an exact 3×3 grid of equal cells, no borders, no gaps, no text. Every cell shows the same head and collar at the same scale and the same position: camera, neck, collar and shoulders do not move at all, only the head turns. Columns: face turned 30° toward the LEFT edge of the picture / straight ahead / 30° toward the RIGHT edge. Rows: looking up / level / looking down, about 30°. The centre cell is the attached picture, unchanged. The head never tilts sideways: in the middle row and the middle column the line through both eyes is horizontal. Same open eyes looking where the face points, same closed mouth, same hair strands, same line work, colours and light in all nine cells. [Hat, bow and earrings] stay on the same side of the head as in the attached picture. When looking up the chin becomes short and round; when looking down the chin stays round, not pointed. The jaw line stays visible in every cell. Flat [light lavender] background. 4K.

这段是照上面的要求整理的，不保证一次成。常见走样和补一句话的改法：

| 走样 | 补一句 |
|---|---|
| 某格放大、位置乱跳 | “All nine cells use the same camera; the collar is at the same pixel position in every cell.” |
| 头歪了 | “No head tilt, no roll. Eyes level.” |
| 左右两列转得不一样多 | 拿较好的那列，要求“redraw the other column as the mirrored angle, keep [bow] on its side” |
| 中心格和原图不一样 | 用真的原图替换：缩放到相同大小贴进去再继续；其余八格要和它同尺度 |
| 只有一两格坏 | 只重画那一格，再按同尺度拼回去，不要整张重抽 |
| 身体跟着转 | “Shoulders and collar face the viewer in every cell.” 转得不多就用 `neck_offset` 扣 |

出图模型的额度有限：一次说清、挑最好的一张、只补坏格。遇到限流就停下告诉用户，不要自己换账号。

## 质检
跑完 `align.py`、`features.py` 后运行 `check_sheet.py`。它查：格子是方的、眼距够大、中心格和正面重合、方向没反、没歪头、左右像镜像、四角约等于“转 + 抬”、下颌线读得出。FAIL 先看 `work/features.png` 排除认错，再决定重出图。

它查不出来的，自己看：发饰换边、多一撮头发、表情变了、下巴变尖、光变了。**最后给用户看原图，用户认可才能当真值。**

## 没有参考图时
不要拿别的角色、别的模型的数值顶替，那正是最初失败的原因。先出图。确实出不了，就只做小角度（±15° 以内），并告诉用户大角度没有依据。
