# 口播动效模板

这是剪辑 skill 的 Remotion 工程模板。先将整个目录复制到工作项目的 `.code/<项目名>/motion/`，在副本中编辑，避免把用户素材提交到工具包。

## 通用模板

- `src/engine/`：人物全屏与圆环切换（横版右下、竖版上部一角）、缓动、字体加载、配色、颗粒及音效类型；`theme.ts` 给出画布尺寸与人物、字幕、平台界面的占位区，随 `ORIENTATION` 切换。
- `src/project.ts`：视频文件名、帧率、时长、画幅 `ORIENTATION`（`"landscape"` / `"vertical"`）、竖版圆环位置 `PIP_CORNER`（`"tr"` / `"tl"`）、人物位置与人物状态切换时间。
- `src/scenes/`：当前视频的讲解场景；`Example.tsx` 为最小示例。
- `src/sfx.json`：音效时间表。最终音频按 skill 的 Python 脚本离线混合。

环境：Node.js 22+、npm，以及可用于 Remotion 的 Chromium。安装并检查：

```bash
npm ci
npm run typecheck
```

在 `public/` 放入 `rough.mp4`。以下字体中，Inter 随 skill 分发在 `assets/fonts/`，其余在 `~/.claude/skill-data/lead-media-edit/fonts/`（工具包安装或更新后在后台预先下载，缺失时脚本也会自动补下载），由 skill 的 `scripts/subset_fonts.py` 按当前工程用字生成到 `public/fonts/`：

```text
NotoSerifSC-VF.ttf
IBMPlexSansSC-Medium.otf
IBMPlexSansSC-SemiBold.otf
Inter-Medium.ttf
Inter-SemiBold.ttf
```

在任意工作目录运行（两个路径均使用实际绝对路径）：

```bash
python <已安装skill目录>/scripts/subset_fonts.py <动效工程目录>
```

脚本默认从 `~/.claude/skill-data/lead-media-edit/fonts/` 和 skill 的 `assets/fonts/` 查找 `src/engine/fonts.ts` 登记的文件，缺失的会先下载，无需传字体参数。官方来源：[IBM Plex](https://github.com/IBM/plex)、[Noto CJK](https://github.com/notofonts/noto-cjk)、[Inter](https://github.com/rsms/inter)。完整许可附在 `assets/fonts/OFL-*.txt`；分发字体或子集时保留相关许可及声明。增加字重时先在 `src/engine/fonts.ts` 登记，再重新子集化。字体下载失败或缺失会中止，不会静默换字体；网络不通时见 `assets/fonts/README.md` 手动安装。

修改 `src/project.ts` 和场景后，可运行 `npm run studio` 预览。仍需先准备视频与字体。实际视频制作、静帧检查、音效混合与最终导出按上一级 `SKILL.md` 执行。

## 启用「格陵兰没那么大」案例

案例包含地图投影、三维地球与持续镜头场景，是代码示例；口播视频和最终成片需自行提供，动效字体按上面的步骤生成。地图与示例数字在制作真实内容时仍应核实。

在**工作副本**中按此映射复制并覆盖模板文件：

| 案例源文件 | 工作副本目标 |
| --- | --- |
| `examples/格陵兰没那么大/Story.tsx` | `src/Story.tsx` |
| `examples/格陵兰没那么大/project.ts` | `src/project.ts` |
| `examples/格陵兰没那么大/sfx.json` | `src/sfx.json` |
| `examples/格陵兰没那么大/scenes/` 中全部文件 | `src/scenes/` |
| `examples/格陵兰没那么大/world.json` | `src/data/world.json` |

案例代码与模板共用 `src/engine/`。复制后重新运行 `npm run typecheck`，并按自己原片调整时长、帧率、人物位置和切换时间。示例地图来源与许可见仓库根目录 `THIRD_PARTY_NOTICES.md`。
