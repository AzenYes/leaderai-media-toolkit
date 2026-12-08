# 版本记录

工具包按 Git 标签和 GitHub Release 发布；各 skill 的版本分别记录在其 `SKILL.md` 的 `metadata.version` 中。仅修改工具包文档时，不必同步提升所有 skill 的版本。

## v1.7.7 — 2026-12-08

「LeaderAI自媒体工具包一键更新」**1.2.0**：更新前逐个比对 skill，只更新有新版的；可以指定只更新某几个 skill。「Lead-自媒体口播文案」**1.2.0**、「Lead-自媒体口播剪辑」**1.5.1**、「Lead-知识讲解动画」**1.3.0** 无变化。

**升级须知**：以插件方式安装的，更新后重启 Claude Code 生效。插件和 Git 克隆只能整体更新；想单独更新某个 skill，需用手动复制方式安装。

- 新增第 0 步“确定更新范围”：不指定 skill 时范围是本机已安装的全部 skill；指定时（英文目录名、中文展示名或简称都可以）只处理指定的，说法对应不到唯一 skill 时请用户确认，本机没装的不代为安装。
- 第 3 步改为逐个比对：先下载最新标签的压缩包，按 `metadata.version` 比较版本，版本相同时再比对新版文件内容；只有新版更高（或用户确认覆盖有差异的文件）才更新，已是最新的一个文件都不动，本机版本更高的视为开发版跳过。
- 手动复制方式只备份、覆盖需要更新的 skill；插件和 Git 克隆只能整体更新，指定了 skill 却会连带更新其他 skill 时，先说明并征得同意。
- 预下载字体 / 音效包只在本次更新了口播剪辑或知识讲解动画时运行；报告按 skill 列出新旧版本、跳过项和未处理项。
- 识别手动安装的 skill 时，`name` 前缀改为不区分大小写的 `lead-`（原写作 `Lead-`，与现行小写目录名不符）。
- 插件清单与市场清单版本升至 1.7.7。

验证：只改了 skill 流程文档，没有脚本改动；frontmatter 与 `agents/openai.yaml` 解析正常，`claude plugin validate` 通过。新流程尚未在真实安装环境中完整跑过一次更新。

## v1.7.6 — 2026-12-07

「Lead-知识讲解动画」**1.3.0**：字体移到 `~/.claude/skill-data/lead-knowledge-animation/fonts/`，安装或更新工具包后在后台预先下载，并与口播剪辑共用 IBM Plex。「Lead-自媒体口播剪辑」**1.5.1**：反过来也共用知识讲解动画下载的 IBM Plex。「LeaderAI自媒体工具包一键更新」**1.1.1**：Git 克隆 / 手动复制方式更新后，也为知识讲解动画预下载字体。「Lead-自媒体口播文案」**1.2.0** 无变化。

**升级须知**：以插件方式安装的，更新后重启 Claude Code，后台会预下载知识讲解动画的字体（已装口播剪辑时约 160MB，日志在 `~/.claude/skill-data/lead-knowledge-animation/.fonts-download.log`）。旧版存在 skill 目录 `assets/fonts/` 里的约 220MB 字体，首次运行时自动挪到 skill-data，口播剪辑已有的 IBM Plex 直接删掉重复文件，不会重新下载。

- 知识讲解动画 `fonts.py`：下载目录改为 `~/.claude/skill-data/lead-knowledge-animation/fonts/`，查找时再看口播剪辑的 `~/.claude/skill-data/lead-media-edit/fonts/`（同一版本、同一下载地址的 IBM Plex 8 个字重）。旧位置（skill 目录 `assets/fonts/`、更早的 `Lead-知识讲解动画/fonts/`）里的字体首次运行时自动挪入，已有的删掉重复文件。
- 新增 `fonts.py --background [--quiet]`：已就绪立即退出，否则起后台进程下载、立即返回；`--fetch`（`new_film.mjs` 调用）遇到后台下载未完成会等待。插件 `hooks/hooks.json` 增加这一条，开工检查也调用它。
- 字体校验在还没装 fontTools 时退回检查文件头；下载临时文件带进程号。
- 口播剪辑 `fetch_fonts.py` 查找时也看知识讲解动画的字体目录，两边谁先下载 IBM Plex，另一边都直接用。
- 一键更新 skill、README、两个 skill 的字体说明、`视觉系统.md` 同步更新；插件清单与市场清单版本升至 1.7.6。

验证：临时目录模拟三处旧位置——共用目录已有的 IBM Plex 被删除、思源宋体从 skill 目录和旧名目录挪入，找字体时 IBM Plex 指向口播剪辑目录；未装 fontTools 时真字体判为有效、网页错误页判为无效。本机手动安装版实测：旧 `assets/fonts/` 的 15 个字体挪入 7 个、删除 8 个重复的 IBM Plex，skill 目录从 216MB 降到约 0.7MB，15 个字体全部就绪；移走一个思源宋体后 `--background` 253ms 静默返回，后台 8 秒补下载完成，与原文件逐字节一致；就绪后两条 hook 命令各约 270ms、无输出。插件 hook 尚未在真实的插件更新流程中验证。

## v1.7.5 — 2026-12-07

「Lead-自媒体口播剪辑」**1.5.0**：音效偏好统一由 free-video-assets 的偏好文件决定；音效包和字体移到 `~/.claude/skill-data/lead-media-edit/`，安装或更新工具包后在后台预先下载，第一次剪辑不用再等。「LeaderAI自媒体工具包一键更新」**1.1.0**：Git 克隆 / 手动复制方式更新后调用剪辑 skill 的预下载。「Lead-自媒体口播文案」**1.2.0**、「Lead-知识讲解动画」**1.2.0** 无变化。

**升级须知**：以插件方式安装的，更新后需重启 Claude Code，后台会自动预下载（约 70MB，日志在 `~/.claude/skill-data/lead-media-edit/.setup.log`）。旧版放在 skill 目录里的字体、音效包和 `prefs import` 存的个人偏好，首次运行时自动迁到 skill-data，不用手动处理。音效包升级到 free-video-assets `4cd83c7`，已有旧版的只增量下载 1 个文件。

### 音效偏好

每个场景默认用哪条音效，统一只由 free-video-assets `口播偏好筛选.html` 导出的偏好文件决定，不再由 skill 的 `sfx-map.json` 另外维护一份。

- 偏好按顺序取一份：用户的个人偏好（音效包目录里的 `口播音效个人偏好.md`）→ 阿真推荐偏好（音效包自带的 `口播音效默认偏好参考.md`，由上游维护，skill 不另存副本）。选取顺序改为：偏好默认 → 偏好备选 → manifest 同场景其余条目 → 在线兜底，偏好里的淘汰项永远不用。
- `assets/sfx-map.json` 删去全部 `pack:` 精选候选，只保留截取时长、用途说明和音效包不可用时的 Openverse 在线兜底。
- `prefs` 首行显示偏好来源（个人偏好 / 阿真推荐偏好（用户已选择）/ 未设置）；新增 `prefs use-recommended`，记下用户选择用推荐偏好，以后不再提醒。`SKILL.md` 开工检查增加一步：未设置时提醒用户一次怎么设置自己的偏好，不想设置就推荐阿真推荐偏好；不阻塞粗剪，用户没回答时先用推荐偏好。
- 个人偏好只存一份：音效包目录里的 `口播音效个人偏好.md`，和 `口播偏好筛选.html` 同目录，导出后存进去就生效，不用再 `prefs import`（存在别处的仍可 import，会复制进来）。1.4.0 用 `prefs import` 存在 `~/.claude/skill-data/lead-media-edit/` 根目录的旧偏好，运行时自动挪进音效包目录（那里没有或更旧时）后删除。同时修正旧逻辑里 skill-data 根目录的偏好总是优先、用户重新导出到音效包目录后仍读旧偏好的问题。

### 音效包与字体的存放、更新

- 音效包安装改为先把旧目录改名备份，新目录到位后再删除；中途失败会放回原样，个人偏好不会跟着丢。
- 音效包升级改为增量更新：本地已有旧版时，按 GitHub 目录树逐个比对文件的 git blob sha，相同的直接复用，只从 `raw.githubusercontent.com` 下载新增或变动的文件（下载后再校验）；接口不可达、变动超过六成或任一步出错时，自动改为原来的整包下载。仍在临时目录组装、按 manifest 校验后原子替换，上游已删除的文件随之清掉，包目录里的个人偏好保留。从 `46fb341` 升到 `4cd83c7` 只需下载 1 个文件。
- 音效包改放到 `~/.claude/skill-data/lead-media-edit/sfx-pack/`（下载锁和日志也在这里），不再放在 skill 目录的 `assets/sfx-pack/`：升级 skill、插件换版本目录、重装或同时装了几份 skill 都共用同一份，不重复下载。首次运行时自动迁移旧位置：共享位置还没有就整个搬过去；已经有了就把旧位置里更新的个人偏好带过去，再删掉重复的旧副本；旧版脚本正在往旧位置下载时这次先不迁。
- 安装即预下载：新增插件 `hooks/hooks.json`（SessionStart，仅启动时，异步执行）和 `scripts/setup.py`。工具包安装或更新后重启 Claude Code，就在后台把默认字体（约 40MB）和音效包（约 28MB）下载到 `~/.claude/skill-data/lead-media-edit/`；已就绪时立即退出，不往会话里输出任何内容。开工检查改为运行 `setup.py --background`（字体和音效包一起），作为手动安装和其他 Agent 的兜底；一键更新 skill 在 Git 克隆 / 手动复制方式更新后也会调用它。
- 字体改放到 `~/.claude/skill-data/lead-media-edit/fonts/`（Inter、许可和清单仍随 skill 分发在 `assets/fonts/`），旧版下载在 skill 目录里的大字体首次运行时自动挪过去。字体校验在还没装 fontTools 时退回检查文件头，保证安装后的预下载不依赖 Python 依赖；下载临时文件带进程号，后台预下载和用到时的补下载同时进行也不冲突。

### 其他

- 来自推荐偏好的音效在 `素材来源.md` 里标为“音效包（阿真推荐偏好）”，不标“需人耳确认”；只有按场景补位的条目才标。
- `SKILL.md`、`broll动效设计.md` §6、`免费素材来源.md`、字体说明、动效模板说明与 README 同步更新；写明阿真更新推荐偏好时只改上游 free-video-assets，再升级 `sfx_pack.py` 的 `PINNED` 发版即可。
- `THIRD_PARTY_NOTICES.md` 的音效包许可口径更正为当前固定版本：344 条，全部 CC0 1.0。
- 插件清单与市场清单版本升至 1.7.5。

验证：音效包（`4cd83c7`，344 条）里推荐偏好的路径全部存在。增量更新实测：模拟旧版（缺新文件、一条音效损坏、多一个上游已删除的文件）升级时复用 362 个、只下载 2 个，约 3 秒完成，多余文件被清掉、个人偏好保留；文件全同时下载 0 个；接口不可达、首次安装、变动过大三种情况都改走整包下载并安装成功。模拟无偏好的新用户：`prefs` 显示“未设置”并给出两种做法，`pick-defaults` 使用推荐偏好且有提示，`use-recommended` 后状态变为“用户已选择”；已有个人偏好时仍优先个人偏好；变体 `pop.2` 取推荐偏好的备选，备选用完的 `whoosh_in.2` 由 manifest 补位并标“需人耳确认”。迁移：旧 skill 目录音效包整体搬迁、两边都有时去重删除、旧版脚本下载中不迁、1.4.0 旧偏好挪入、旧字体挪入或去重；替换音效包目录时模拟磁盘错误可恢复。预下载：用 hook 原命令实测退出码 0、无输出，后台约 16 秒下完 3 个字体；就绪后再跑 292ms 无输出；在本机手动安装版上运行后，skill 目录从 108MB 降到约 1MB。插件 hook 尚未在真实的插件更新流程中验证；默认音效仍需人耳试听。

## v1.7.4 — 2026-12-07

「Lead-自媒体口播剪辑」**1.4.0**：音效包升级到 [AzenYes/free-video-assets](https://github.com/AzenYes/free-video-assets) 重构后的版本（`46fb341`），改为开工时后台自动下载。「Lead-自媒体口播文案」**1.2.0**、「Lead-知识讲解动画」**1.2.0**、「LeaderAI自媒体工具包一键更新」**1.0.0** 无变化。

- 音效包固定到 `46fb341`：按用途分 14 个目录，344 条全部 CC0 1.0（可商用、可二次分发、免署名），体积从约 114MB 降到约 28MB。音效包仍不随工具包分发，保持仓库轻量。
- `sfx_pack.py ensure --background`：开工检查时调用，音效包未安装或版本过旧就起一个脱离终端的后台进程下载，命令立即返回，不阻塞粗剪；`status` 查看进度。`pick-defaults` / `pick --pack` 遇到下载未完成会等待，未开始则前台补下载；下载失败时只用映射表里的在线候选。已安装旧版的用户会自动更新到新版。
- 安装校验改用音效包的 `manifest.json`（逐条核对文件齐全）；作者、许可、来源也改从 manifest 读取，不再解析 README。
- 个人偏好：读取音效包内 `口播偏好筛选.html` 导出的 `口播音效个人偏好.md`，`prefs import` 存到 `~/.claude/skill-data/lead-media-edit/`。选取顺序为偏好默认 → 偏好备选 → `sfx-map.json` → manifest 同场景条目，偏好里的淘汰项永远不用；来自偏好的音效不再标“需人耳确认”。偏好里的 `role_gain` 口径不同，不直接用于混音。
- 变体轮换：cue 里写 `whoosh_in.2`、`whoosh_in.3` 等，自动取同场景的下一条素材，避免整条视频重复同一个声音。新增 `list <场景名>` 列出某场景的全部素材。
- `assets/sfx-map.json` 按新目录重写，17 个音效名默认全部来自本地包，在线 Openverse 素材只在音效包不可用时兜底。
- `references/免费素材来源.md` 重新同步到上游 `README.md`（`46fb341`），音效段的本地合集说明改写为本 skill 的用法；`broll动效设计.md` §6、`SKILL.md` 同步更新；`.gitignore` 忽略下载日志与锁文件 `assets/.sfx-pack-download.*`。
- 插件清单与市场清单版本升至 1.7.4。

验证：在本机安装版上实测 `ensure --background`（0.2 秒返回，宿主命令结束后后台进程继续下载，344 条与 manifest 逐条核对通过，锁文件自动清理）、下载途中启动的 `pick-defaults` 等待后完成、17 个默认音效全部从本地包生成、偏好的默认/备选/淘汰与变体轮换均按预期。默认音效尚未人耳试听。

## v1.7.3 — 2026-12-03

「Lead-自媒体口播剪辑」**1.3.0**：音效统一改用现成素材，并接入 [AzenYes/free-video-assets](https://github.com/AzenYes/free-video-assets) 的素材推荐。「Lead-自媒体口播文案」**1.2.0**、「Lead-知识讲解动画」**1.2.0**、「LeaderAI自媒体工具包一键更新」**1.0.0** 无变化。

- 新增 `scripts/sfx_pack.py`：首次需要音效时下载 free-video-assets 固定版本的「音效包合集」（382 条，约 114MB）到 `assets/sfx-pack/`；按 `assets/sfx-map.json` 把分镜用到的音效名转成 `public/sfx/<名字>.wav`（去开头静音、峰值 -3 dBFS），`sfx.json`、`mix_audio.py` 和动效工程无需改动。
- 音效选取顺序：本地音效包 → 素材库里能程序检索的在线来源（Freesound 经 Openverse 接口，免 key，`search`/`fetch`，缓存在 `assets/sfx-online/`）→ 请用户手动下载（`pick --file`）→ 最后才用 `sfx_synth.py` 程序生成兜底，并在剪辑说明注明。
- 每条音效的作者、来源、许可自动写入 `工作素材/素材来源.md`，CC BY 素材附署名文本；排除 NC/ND 许可。
- 新增 `references/免费素材来源.md`（同步自 free-video-assets 的 `免费视频素材库.md`）：找配乐、空镜、配图、历史影像、新闻原片时优先按其推荐来源，并标明哪些来源可自动检索、哪些只能手动下载。
- `broll动效设计.md` §6、`验收清单.md`、`THIRD_PARTY_NOTICES.md` 同步更新；`.gitignore` 忽略 `assets/sfx-pack/` 与 `assets/sfx-online/`。
- 插件清单与市场清单版本升至 1.7.3。

验证：在本机安装版上实测 `ensure`（382 条、授权解析 229 条 CC0 / 153 条 CC BY）、`pick-defaults`（16 个默认音效全部生成，缺失时退出码 2）、`search`/`fetch --remember`、`pick --file`，生成的 WAV 可直接被 `mix_audio.py` 混音。默认音效尚未人耳试听。

## v1.7.2 — 2026-11-30

四个 skill 的 `name` 改为目录 slug（`lead-media-script`、`lead-media-edit`、`lead-knowledge-animation`、`leaderai-toolkit-update`），`description` 开头补上原中文名。各 skill 的 `metadata.version` 无变化：「Lead-自媒体口播文案」**1.2.0**、「Lead-自媒体口播剪辑」**1.2.2**、「Lead-知识讲解动画」**1.2.0**、「LeaderAI自媒体工具包一键更新」**1.0.0**。

- `name` 改用目录 slug：DSH 等按通用语法（仅小写字母、数字、连字符）校验 `name` 的宿主，会直接忽略中文或大写名称的 skill，导致无法加载。中文展示名仍保留在 `metadata.display-name`、`agents/openai.yaml` 和正文标题。感谢 shaoqing404 的 PR #1 提出并验证了这个问题。
- `description` 开头补上「中文名：」，在技能菜单里仍能看到原来的中文名；触发词不变，自然语言触发不受影响。
- 调用名变化：手动调用从中文名改为英文名，例如 `/Lead-自媒体口播文案` 变为 `/lead-media-script`。目录结构、安装路径和插件清单不变。
- 「Lead-知识讲解动画」的用户数据目录改为 `~/.claude/skill-data/lead-knowledge-animation/`：`bgm.py`、`fonts.py` 优先查找新路径，**旧路径 `Lead-知识讲解动画/` 保留为查找回退**，已下载的音乐和字体不会丢；新的下载和安装默认写入新路径。
- `CONTRIBUTING.md` 的命名规则与示例同步为「`name` 用目录 slug，中文展示名放 `metadata.display-name`」。
- 插件清单与市场清单版本升至 1.7.2。

验证：`bgm.py`、`fonts.py` 通过语法检查，加载后查找顺序为环境变量、新路径、旧路径、skill 内目录；4 个 `SKILL.md` 的 `name` 与所在目录名一致。未在 DSH 中实际加载验证，该结论引用自 PR #1 作者的复现记录。

## v1.7.1 — 2026-11-06

「Lead-自媒体口播文案」**1.2.0**：交付文件的保存位置改为按情境判断，不再固定新建 `口播文案输出/YYYYMMDD 主题/`。「Lead-自媒体口播剪辑」**1.2.2**、「Lead-知识讲解动画」**1.2.0**、「LeaderAI自媒体工具包一键更新」**1.0.0** 无变化。

- 第 8 步保存位置：用户指定路径优先；只给想法时放在当前工作目录；提供了旧稿、素材等输入文件时放在输入文件所在目录；输入文件分散时由 AI 判断并在回复里用一句话说明；同一选题的后续版本沿用上一版目录。不再为交付文件额外创建 `口播文案输出/`、`YYYYMMDD 主题/` 子文件夹。
- 因为文件不再有独立子文件夹，要求文件名里的标题足够具体，避免和已有文件混淆。
- 交付回复在列出文件路径的同时，用一句话说明保存位置的判断依据。
- 四条铁律、工作流程其余步骤与交付格式无变化；README 的版本表与保存规则说明同步更新。
- 插件清单与市场清单版本升至 1.7.1。

验证：仅与作者本机正在使用的版本逐文件比对，`agents/openai.yaml` 与 4 份 `references/` 文档哈希一致，`SKILL.md` 正文与本机版本一致（公开版保留英文目录名下的 `license` 与 `metadata`）。本次未运行 `claude plugin validate`，仅修改了两份清单中的 `version` 字段。

## v1.7.0 — 2026-10-21

「Lead-知识讲解动画」**1.2.0**：每次交付成片都附带文案文档与两张 4K 代码封面。「Lead-自媒体口播文案」**1.1.1**、「Lead-自媒体口播剪辑」**1.2.2**、「LeaderAI自媒体工具包一键更新」**1.0.0** 无变化。

- 新增第 9 步「文案与封面」（`references/文案与封面.md`）：文案文档含分平台备选标题（B 站、抖音/视频号、小红书、可选 YouTube，各配首选与理由）、各平台发布文案、来源声明、封面说明与事实核对。
- 新增封面：`assets/starter/cover.html` 模板与 `scripts/cover.mjs` 渲染脚本，与成片共用字体、色彩和发光语言。横版 16:9 输出 3840×2160，核心内容只放中央 4:3 区域，两侧各 12.5% 只放氛围；竖版 3:4 输出 2160×2880。模板内置越界检查，文字或主体超出安全区会报错，金句过长自动缩小。
- 安全区检查图（`--guides`）是过程文件，写入 `work/封面检查/`，不进成果目录。
- `new_film.mjs` 新建工程时同时复制封面模板与 `work/文案与封面.md` 模板；SKILL 的交付清单、硬规则与美学底线同步补充文案与封面要求。
- 插件清单与市场清单版本升至 1.7.0。

验证：用《越走越远的星系》实际渲染了横版与竖版两张 4K 封面（核对尺寸与安全区），并在新建的空工程里跑通了封面模板。本次未重新渲染完整成片。

## v1.6.0 — 2026-10-20

「Lead-知识讲解动画」**1.1.0**：主体不再默认用全身小人，材质球边缘改为连续辉光。「Lead-自媒体口播文案」**1.1.1**、「Lead-自媒体口播剪辑」**1.2.2**、「LeaderAI自媒体工具包一键更新」**1.0.0** 无变化。

- 主体选择：全身线描小人（`K.figure`）不再是默认主体。SKILL、风格范式、主体与视觉想法、选题配方改为“按每句文案选最能说明它的东西”——人的故事画他手里的物、看的屏幕、眼睛或手；冷开场要“一个人的痕迹”。`K.figure` 仍保留，工程契约中标注为可选。
- `K.orb` 边缘：去掉膜上一圈零碎亮点（画面里读起来像毛刺），新增 `atmo` 大气辉光（默认 .6，贴着球缘一圈连续柔光）；`membrane` 改为一条连续的细亮膜线；`rim` 默认值 .8 → .6。丰富度与设计秩序新增“轮廓要干净”。
- 美学底线新增两条不合格信号：主体边缘撒满零碎亮点 / 毛刺；用全身小人代替文案里真正的信息。
- 起手件 `index.html` 的布线示例由三个人形改为三个材质球。
- 插件清单与市场清单版本升至 1.6.0。

验证：仓库内容与作者本机正在使用的 skill 逐文件比对一致（字体、音频等不入库文件除外）。本次未重新渲染完整成片。

## v1.5.0 — 2026-10-20

新增第四个 skill「LeaderAI自媒体工具包一键更新」**1.0.0**（`leaderai-toolkit-update`）；「Lead-自媒体口播文案」**1.1.1**、「Lead-自媒体口播剪辑」**1.2.2**、「Lead-知识讲解动画」**1.0.0** 无变化。

- 新增 `skills/leaderai-toolkit-update/`：只做一件事，把已安装的工具包更新到 GitHub 上最新的发布版本。先查最新 Release，再识别安装方式（Claude Code 插件、Git 克隆、手动复制的 skill 文件夹），按方式更新并重新核对版本，最后报告新旧版本、更新内容与是否需要重启。
- 安全边界：只认已发布的 Release，不用主分支和预发布；下载内容只读取、复制，不运行其中脚本；手动复制采用覆盖而非先删除，保留各 skill 首次使用时下载的字体与音乐，并先备份被覆盖的旧文件夹；Git 克隆有未提交修改时停止；不安装本机原本没有的 skill，也不安装依赖。
- 仅含 `SKILL.md`、`agents/openai.yaml` 与 `LICENSE`，无脚本和依赖。
- README 目录、安装与更新说明、项目结构同步；插件清单与市场清单版本升至 1.5.0，描述加入一键更新。

验证：`claude plugin validate` 对插件清单与市场清单通过；已检查 frontmatter 格式、中文名与 `metadata.display-name` 一致，以及 README 中的链接目标；查询最新发布版本的 GitHub API 与 `git ls-remote` 标签两条路径对本仓库均实际可用（当前最新为 v1.4.1）。本次未在真实的旧版本安装上完整跑一遍更新流程，该 skill 尚未经过真实更新演练。

## v1.4.1 — 2026-10-20

「Lead-自媒体口播剪辑」**1.2.2**：字体改为首次使用时在线下载，skill 目录从约 79 MB 缩到约 1.8 MB。「Lead-自媒体口播文案」**1.1.1**、「Lead-知识讲解动画」**1.0.0** 无变化。

- 从仓库移除 IBM Plex Sans SC 的 8 个 OTF 和 Noto Serif SC 可变字体（约 80 MB）；保留体积很小的 Inter（约 0.6 MB）和三份 OFL 许可原文。
- 新增 `assets/fonts/fonts.json`（下载清单）和 `scripts/fetch_fonts.py`（`--check` / `--fetch` / `--fetch --all` / `--install`）。IBM Plex Sans SC 固定为 1.1.0，Noto Serif SC 固定为 notofonts/noto-cjk 的 Serif2.003 标签；默认只下载 3 个必需字体（SemiBold、Medium、Noto Serif SC，约 40 MB），6 个备用字重用 `--all` 按需下载。
- `make_subtitles.py`、`final_compose.py`、`subset_fonts.py` 在字体缺失时自动下载；下载失败会列出地址并退出，不会静默换字体。`--font` / `--fonts-dir` 显式指定的用法不变。
- 字体来源变化：Noto Serif SC 原随附的是 2.02 构建，下载的是上游 Serif2.003 标签的同名可变字体（同为 200–900 字重轴、31058 个字形），但构建版本不同、文件哈希不同；IBM Plex 的 SemiBold 与 Medium 哈希与原随附文件一致。
- 同步更新 SKILL、字幕规范、动效模板 README、字体说明、两份 THIRD_PARTY_NOTICES、README 与 CONTRIBUTING；插件清单版本升至 1.4.1。

**注意**：已有提交历史仍含这些字体文件，所以 `git clone` 的体积不会因此变小，变小的是 skill 目录（插件安装与手动复制得到的内容）。没有改写历史，已发布的标签保持不变。使用前需要能访问 GitHub；网络不通时按 `assets/fonts/README.md` 手动安装。

验证：在清空字体的状态下运行 `make_subtitles.py`，自动下载 SemiBold 并成功生成字幕；运行 `subset_fonts.py` 自动下载 Medium 与 Noto Serif SC 并完成 5 个字体的子集化；`fetch_fonts.py --check` 输出正常；全部 Python 脚本语法检查通过。本次未重新运行原片到成片的完整剪辑，也未运行 Remotion 渲染与 `final_compose.py` 烧录（该脚本使用同一个 `ensure()`，改动同 `make_subtitles.py`）。

## v1.4.0 — 2026-10-20

新增第三个 skill「Lead-知识讲解动画」**1.0.0**（`lead-knowledge-animation`）；「Lead-自媒体口播文案」**1.1.1**、「Lead-自媒体口播剪辑」**1.2.1** 无变化。

- 新增 `skills/lead-knowledge-animation/`：从一个知识选题或一句想法，做出发光线描式知识讲解动画（MP4，无配音）。包含 `SKILL.md` 工作流、10 份参考文档（风格范式、叙事与字幕、视觉系统、丰富度与设计秩序、主体与视觉想法、运动语言、工程契约、审片与修改、声音、选题配方）、15 个脚本（建工程 `new_film.mjs`、渲染 `render.mjs`、时间轴 `timeline.py`、审片包 `review_pack.py`、音效与混音 `sfx.py` / `mix.py`、质检 `qa_video.py` 等）和起手件（`motion.js`、`kit.js`、`geo.js`、`index.html`）。
- 字幕规范固定：底部居中、单行、句末无标点；按内容在 IBM Plex Sans SC 与思源宋体之间二选一；开头 5 秒大字金句。
- 字体不随仓库分发：`assets/fonts/fonts.json` 只含下载清单，首次使用时 `fonts.py --fetch` 自动下载（约 220 MB，SIL OFL 1.1）；仓库及 skill 内 `.gitignore` 均不收录字体与音频文件。
- 配套 BGM 另行分发：skill 只带 `music.json` 与 `bgm.py`；本机没有配套曲时 skill 不会向用户提这首曲子。
- 新增 `skills/lead-knowledge-animation/requirements.txt`（numpy、scipy、fonttools）。内置 Natural Earth 110m 世界地图点阵数据（公有领域），已写入 THIRD_PARTY_NOTICES。
- README 新增该 skill 的介绍、使用示例、环境要求与目录结构，并把「两个 skill」的表述更新为三个；插件清单与市场清单版本升至 1.4.0，描述加入知识讲解动画；CONTRIBUTING 补充「字体与音频不入库、首次使用时下载」的约定。

验证：已核对随附文件无作者机器绝对路径和凭据；`fonts.json` 中抽查的 IBM Plex Sans SC 与思源宋体下载地址可访问（HTTP 200）；复制时仅统一了换行符为 LF，正文与脚本内容未改，仅在 `SKILL.md` frontmatter 中补充 `license` 与 `metadata.version`。本次未重新渲染完整成片，也未在隔离环境中重新运行 `claude plugin validate`。

## v1.3.0 — 2026-10-19

改为以中文名分发，安装方式从 Skills CLI 换成 Claude Code 插件市场与手动安装。Skill 正文与脚本无变化：文案 **1.1.1**、剪辑 **1.2.1**。

- 两个 skill 的 `name` 改为中文「Lead-自媒体口播文案」「Lead-自媒体口播剪辑」，文件夹名保持 `lead-media-script` / `lead-media-edit`。
- 新增 `.claude-plugin/plugin.json` 与 `marketplace.json`：Claude Code 可用 `/plugin marketplace add AzenYes/leaderai-media-toolkit` 后安装 `leaderai-media-toolkit@leaderai`。
- README 移除 Skills CLI（`npx skills add`）安装说明：该工具按 `name` 生成安装目录，中文名会使两个 skill 装进同一目录互相覆盖。Codex 及其他 Agent 改为手动复制英文文件夹。
- CONTRIBUTING 同步命名与插件版本约定。

**不兼容提示**：`npx skills add ... --skill lead-media-script` 等命令不再可用；已用 Skills CLI 安装的用户需删除旧目录后重装。

验证：`claude plugin validate` 对插件清单、插件市场清单和两个 skill 均通过；在隔离配置中从本地路径添加插件市场并安装，两个 skill 以英文目录被识别。

## v1.2.0 — 2026-10-19

以本地最新的「Lead-自媒体口播剪辑」同步更新至 **1.2.0**；「Lead-自媒体口播文案」本地无新改动，保持 **1.1.0**。

- 剪辑新增竖版（1080×1920 设计画布，`--scale=2` 输出 2160×3840）布局：素材检查阶段按显示方向（含旋转信息）判断画幅；人物圆环放在上部一角（默认右上，可选左上），字幕底边上移到距底部约 1/3 处；底部信息区、右侧按钮列和顶部栏不放关键信息。
- 动效模板：`src/project.ts` 新增 `ORIENTATION`、`PIP_CORNER`；`theme.ts` 按画幅给出 `W/H/PIP/PIP_KEEPOUT/SUB_BAND/PLATFORM_UI`，`PIP_KEEPOUT`、`SUB_BAND` 改为矩形/区间形式；`Root.tsx`、`Presenter` 不再写死 1920×1080。「格陵兰没那么大」案例的 `project.ts` 补充横版画幅配置。
- 字幕脚本 `make_subtitles.py` 新增 `--layout landscape|vertical` 与 `--pos-y`；竖版字号 144，单行最宽 1560px。横版默认的断句、对白坐标与字号均与之前一致（仅 ASS 样式的左右边距随单行宽度计算，因字幕用 `\pos` 定位而不影响画面）。
- 同步更新 B-roll 动效设计、字幕规范与验收清单中的竖版说明。

## v1.1.0 — 2026-10-17

以本地最新的「Lead-自媒体口播文案」与「Lead-自媒体口播剪辑」同步更新，两个 skill 均为 **1.1.0**。

- 文案：每次写稿、改稿和出新版本，保存纯口播 TXT 与执行方案 MD；默认使用项目内按日期与主题组织的输出目录，同名文件另存版本，交付可点击路径。
- 剪辑：内置 IBM Plex Sans SC 全部 8 个字重、Inter Medium / SemiBold、Noto Serif SC 可变字体，共 11 个完整字体文件，并附版权声明及 OFL 1.1 完整许可。
- 剪辑脚本：字幕与最终合成默认使用内置 SemiBold；字体子集化根据动效工程 `fonts.ts` 自动从字体库取所需字体，同时保留显式指定字体的用法。
- 同步字体相关规范、安装说明及第三方声明；保留公开版英文安装标识、许可文件、依赖锁文件、TypeScript 检查命令和案例装配说明。

验证：两个 skill 格式检查、Skills CLI 发现检查、相对文档链接与 Python 语法检查均通过；本地工作流正文、脚本及资源内容核对一致，11 个字体文件的 SHA-256 与本地源一致。用合成短片验证无字体参数的字幕生成、SemiBold 实际选中、最终烧录和完整解码，并验证工程登记的 5 个字体自动子集化及可变字体轴保留。本次未重复运行原片到成片的完整剪辑或 Remotion 渲染。

## v1.0.0 — 2026-10-16

首次公开发布 **LeaderAI自媒体工具包**。

### 包含的 Skill

- **Lead-自媒体口播文案 1.0.0**（`lead-media-script`）：口播稿、开头、标题封面、平台适配与审稿参考。
- **Lead-自媒体口播剪辑 1.0.0**（`lead-media-edit`）：粗剪、转写、字幕、音频、质量检查脚本，Remotion 动效模板及地图讲解案例。

### 首版打包调整

- 从原始本地 skill 复制完整工作流和资源；原始目录保持不变。
- 保留中文展示名称，以英文小写标识作为公开版目录和 frontmatter 名称。
- 补充版本元数据、安装说明、Python 依赖清单、动效依赖锁文件及案例装配说明。
- 增加工具包总览、后续扩展约定、MIT 许可和第三方地图许可声明；独立安装的 skill 也附带所需许可文件。

发布前完成 skill 格式校验、本地文档引用检查、Python 语法检查、动效依赖安装、通用模板与装配后案例的 TypeScript 检查、Remotion 模板打包，以及 Skills CLI 对两个 skill 的发现检查。视频实际成片效果仍取决于素材、字体、环境与 Agent 执行；本次发布不包含新的原片到成片测试。
