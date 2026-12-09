# photo-to-bilingual-reader

把「课本照片」变成「离线双语电子课本」的 Agent Skill。别人拿自己的课本照片，在一个空目录里也能生成同样可用的阅读页。

## 能做什么

- **把这批照片做成电子课本**：读照片 → 转写课文与词表 → 生成单文件 HTML 阅读页。
- **给已有电子课本追加一个单元**：只导入新单元，旧页面自动能查到新词并跳到新页。

成品阅读页的特性（均已实测）：

- 按印刷页码、标题、栏序、段号还原正文；跨页段落拼接；缺页与模糊处显式标记
- 每段默认显示英文，中文译文折叠，可单独展开
- 点词查义、变形词还原、短语优先匹配、英文/中文搜索、原句定位与高亮
- 词条卡片在「正文点词」和「搜索结果」两种入口显示相同的音标
- 结果行明确写出搜的是「本单元词表」还是「全部单元词表」
- 单文件、零外部引用，双击即可离线使用

## 安装（已在本机验证）

Qoder 的 Skill 安装位置：

- 用户级（推荐）：`~/.qoder-cn/skills/photo-to-bilingual-reader/`
- 项目级：`<项目根>/.qoder/skills/photo-to-bilingual-reader/`

把本仓库克隆或复制到其中一个目录即可，仓库根目录就是 Skill 根目录（含 `SKILL.md`）。安装后执行 `/skills reload`，用 `/skills list` 确认，再以 `/photo-to-bilingual-reader` 调用。

用户级一键安装：

```bash
git clone https://github.com/jddmhwwgny-netizen/photo-to-bilingual-reader.git ~/.qoder-cn/skills/photo-to-bilingual-reader
```

本次验证：把仓库复制到 `~/.qoder-cn/skills/photo-to-bilingual-reader/`，核对了 `SKILL.md` 的 `name` / 单行 `description`，并从该目录直接运行 `examples/run_example.sh`，构建与校验全部通过。

## 调用示例

- 「把这批照片做成电子课本，照片在 `~/Desktop/photos`，输出到 `~/Desktop/reader`，单元名 U1」
- 「给已有电子课本追加一个单元 U2，照片在 `~/Desktop/photos-u2`，词库沿用 `~/Desktop/reader/lexicon.json`」
- 「把这些课本照片转成双语对照阅读页」

输入目录、输出目录、单元名称都可以指定；照片文件名可以完全随机，页序以照片上印刷的页码为准。

## 所需工具

**制作时**（生成阅读页的过程）：

- 具备读图能力的助手：识图、翻译、歧义判断都由它完成
- Python 3.8+，只用标准库
- 可选 Pillow：仅在重新渲染示例照片时需要
- 可选系统词表：macOS 自带 `/usr/share/dict/words`；Debian/Ubuntu 可装 `wamerican`；也可以用环境变量 `PBR_WORDLIST=/path/to/wordlist.txt`，或把词表放到 `assets/wordlist.txt`。没有词表时脚本会提示，词形还原质量会下降（`python3 scripts/lemma.py` 可查看当前使用的词表）

**成品使用**（读电子课本）：

- 任意现代浏览器，双击 HTML 打开
- 不需要网络、不需要本地服务器、不需要安装任何东西

## 最短步骤：从示例照片到打开 HTML

```bash
git clone https://github.com/jddmhwwgny-netizen/photo-to-bilingual-reader.git photo-to-bilingual-reader
cd photo-to-bilingual-reader
./examples/run_example.sh          # 导入两个示例单元 → 构建 → 校验
open examples/out/U1-reader.html   # macOS；其他系统用浏览器打开该文件
```

想从照片完整走一遍流程：把 `examples/photos-unit1/`（3 张、文件名已打乱、故意缺 p.13）交给装了本 Skill 的助手，说「把这批照片做成电子课本，单元名 U1」，再用 `examples/photos-unit2/` 追加 U2。`examples/work/` 里保留了这次示例运行的转写结果，可用来对照。

## 目录结构

```
SKILL.md                    Skill 入口：触发条件与执行步骤
scripts/
  import_lexicon.py         校验并合并单个单元的词表（重复导入不产生重复词条）
  build_reader.py           生成阅读页与 manifest.json（每次重建全部单元）
  check_reader.py           离线验收检查
  lemma.py                  词形还原
  make_sample_photos.py     渲染示例照片（需要 Pillow）
assets/                     页面模板、页面样式、查词引擎样式与脚本
references/
  photo-reading.md          读照片的规则：页码、栏序、跨页、缺页、音标
  data-formats.md           全部文件格式
templates/                  空白 passages.json、words.tsv、补充释义模板
examples/
  photos-unit1/ photos-unit2/   原创示例照片（文件名已打乱）
  sample-src/                   示例照片的源文本与文件名对照表
  work/                         示例转写结果（passages.json、words.tsv）
  run_example.sh                一键复现
```

## 本次验收结果

示例内容为原创（一个夜间修理铺、一个工具图书馆），不是任何教材的原文。

| 项目 | 结果 |
| --- | --- |
| 页序 | 照片按印刷页码排序后还原，U1 段落 1→2→3 顺序正确 |
| 跨页接段 | 第 2 段跨 p.11–12，页面合并为一段并标注「跨页接段：p.11–12」 |
| 缺页标记 | p.13 未拍摄，页面显示「缺页：p.13 未拍摄，其后的段落待补拍」 |
| 译文折叠 | 3 段中文默认全部折叠，展开只影响本段 |
| 点词与音标 | 点 `charges` → `charges → charge` `/tʃɑːdʒ/` 收费；搜索结果卡片显示相同音标 |
| 短语优先 | 点 `hands` 显示短语 `hands over → hand over`「交给；移交」 |
| 中文反查 | 搜「移交」命中词表 1 条、正文 1 处，点击跳回原句并高亮 `hands over` |
| 追加单元 | 在 U1 页面切到「全部单元词表」搜 `drill`，命中 U2 词条并给出「打开 U2 原文」；点击后落到 U2 页面并高亮 `drills` |
| 重复导入 | 重复导入 U1 后词库仍为 25 条（U1 15 + U2 10），无重复 |
| 构建可重复 | 同一输入多次构建（不同 `PYTHONHASHSEED`）产出字节一致 |
| 离线 | 页面无外部引用，浏览器网络请求为 0，无本机绝对路径 |
| 静态校验 | `check_reader.py` 对两页均输出 `ALL PASS` |

未在本次会话验证：真实手机宽度下的卡片排版（浏览器面板隐藏时拿不到真实视口宽度）。卡片宽度由引擎按视口计算（上限 330px），该引擎与已验证的 U1–U6 阅读页相同。

## 许可证

MIT，见 `LICENSE`。
