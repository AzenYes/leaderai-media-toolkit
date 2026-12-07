# 第三方资源与依赖

本仓库的 MIT 许可覆盖项目原创部分。下列第三方内容保留其原有许可。

## 随仓库分发：world-atlas 地图数据

- 文件：`motion-template/examples/格陵兰没那么大/world.json`
- 来源：[world-atlas 2 / countries-50m.json](https://cdn.jsdelivr.net/npm/world-atlas@2/countries-50m.json)
- 上游：[topojson/world-atlas](https://github.com/topojson/world-atlas)
- 许可：[ISC](https://github.com/topojson/world-atlas/blob/master/LICENSE)
- 发布时已核对随附数据与上述 `countries-50m.json` 的 JSON 内容一致。

上游许可原文：

```text
Copyright 2013-2019 Michael Bostock

Permission to use, copy, modify, and/or distribute this software for any purpose
with or without fee is hereby granted, provided that the above copyright notice
and this permission notice appear in all copies.

THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH
REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF MERCHANTABILITY AND
FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY SPECIAL, DIRECT,
INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS
OF USE, DATA OR PROFITS, WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER
TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF
THIS SOFTWARE.
```

## 随仓库分发：Inter 字体

`assets/fonts/` 随剪辑 skill 分发 Inter Medium、SemiBold 两个 TTF（约 0.6 MB，未子集化），并附三份字体许可原文：

| 字体 | 文件 | 上游 | 随附完整许可 |
| --- | --- | --- | --- |
| Inter | Medium、SemiBold（2 个 TTF） | [rsms/inter](https://github.com/rsms/inter) | [OFL-Inter.txt](assets/fonts/OFL-Inter.txt) |

## 不随仓库分发：剪辑 skill 所需的大体积字体

`assets/fonts/fonts.json` 仅记录下载地址；字体在使用者安装工具包后由 `scripts/setup.py`（或用到时由 `scripts/fetch_fonts.py`）下载到本地 `~/.claude/skill-data/lead-media-edit/fonts/`，不进入本仓库：

| 字体 | 版本 / 文件 | 上游 | 随附完整许可 |
| --- | --- | --- | --- |
| IBM Plex Sans SC | 1.1.0；Thin、ExtraLight、Light、Regular、Text、Medium、SemiBold、Bold（8 个 OTF，默认只下载 Medium、SemiBold） | [IBM/plex](https://github.com/IBM/plex/releases/tag/%40ibm%2Fplex-sans-sc%401.1.0) | [OFL-IBM-Plex.txt](assets/fonts/OFL-IBM-Plex.txt) |
| Noto Serif SC | 2.003；NotoSerifSC-VF.ttf（可变 TTF，200–900） | [notofonts/noto-cjk](https://github.com/notofonts/noto-cjk/tree/Serif2.003/Serif/Variable/TTF/Subset) | [OFL-Noto-Serif.txt](assets/fonts/OFL-Noto-Serif.txt) |

以上字体采用 SIL Open Font License 1.1，不适用本项目 MIT。完整许可文件包含字体内部的版权声明及上游许可原文。再分发字体或子集时保留对应许可与版权声明，并遵守 Reserved Font Name 条件。

## 不随仓库分发：音效素材

- **音效包**：使用者首次需要音效时，由 `scripts/sfx_pack.py ensure` 从 [AzenYes/free-video-assets](https://github.com/AzenYes/free-video-assets)（固定 commit `4cd83c7`）下载「音效包合集」到本地 `~/.claude/skill-data/lead-media-edit/sfx-pack/`，不进入本仓库。合集共 344 条，全部为 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)（可商用、可再分发、无需署名）。每条音效的作者、来源与许可，见下载后的 `~/.claude/skill-data/lead-media-edit/sfx-pack/manifest.json` 及各分类目录的 `SOURCES_CC0.md`。
- **在线开放音效**：`assets/sfx-map.json` 只记录 [Openverse](https://openverse.org/) 音频 id，当前映射表全部为 CC0 1.0；仅在音效包不可用时作兜底。用户通过 `sfx_pack.py search` / `fetch` 检索、或用 `pick --file` 纳入的其他素材可能采用其他许可（如 CC BY 4.0）。这些音频使用时下载到本地 `assets/sfx-online/`（来源多为 Freesound），不进入本仓库。
- 素材许可要求署名的，须按许可署名。`sfx_pack.py` 会把每条音效的作者、来源、许可和署名文本写入项目的 `工作素材/素材来源.md`。
- `references/免费素材来源.md` 同步自 free-video-assets 的 `README.md`（commit `4cd83c7`），其中各外部网站的素材按各站许可使用。

## 运行时另行安装或获取

- [Remotion](https://www.remotion.dev/docs/license)：按上游许可及适用商业条款使用。
- [FFmpeg](https://ffmpeg.org/legal.html)：按实际使用构建及编解码器的许可使用。
- Python 和 npm 依赖：按其各自发布包中的许可证使用。

这些依赖不因被工具包引用而改为 MIT。
