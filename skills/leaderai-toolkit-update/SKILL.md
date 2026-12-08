---
name: leaderai-toolkit-update
description: LeaderAI自媒体工具包一键更新：把用户已安装的 LeaderAI 自媒体工具包（Lead-自媒体口播文案、Lead-自媒体口播剪辑、Lead-知识讲解动画等）更新到 GitHub 上最新的发布版本（Release）。不指定 skill 时逐个比对本机已安装的全部 skill，只更新有新版的；指定了 skill（如“只更新口播剪辑”）时只更新指定的。只做“拉取最新发布版本”这一件事。当用户说“更新工具包”“更新 LeaderAI 工具包”“LeaderAI自媒体工具包一键更新”“拉取最新版本”“工具包有没有新版本”“升级 Lead 系列 skill”“更新口播剪辑 skill”时使用。
license: MIT
metadata:
  version: "1.2.0"
  display-name: "LeaderAI自媒体工具包一键更新"
---

# LeaderAI自媒体工具包一键更新

目标：把用户本机已安装的 LeaderAI 自媒体工具包，更新到仓库 `AzenYes/leaderai-media-toolkit` 的**最新发布版本**，并告诉用户哪些 skill 从哪个版本更新到哪个版本、新增了什么。

更新范围由用户的输入决定：

- **没有指定 skill**（只说“更新工具包”或不带参数）：逐个比对本机已安装的**全部** skill，只更新有新版的，已是最新的跳过。
- **指定了 skill**（如“只更新口播剪辑”“更新 lead-media-edit 和 lead-media-script”）：只比对、更新指定的 skill，其他 skill 一律不动。

只做这一件事。不做的事：
- 不创作、不剪辑，不运行工具包里的其他 skill。
- 不安装 Python / Node 依赖，不下载字体或音乐（这些仍由各 skill 首次使用时自己处理）。
- 不修改用户的项目、成片、素材和工作目录。
- 不安装用户本机原本没有的 skill（只在报告里列出，用户要装再装）。
- 不使用主分支或预发布（prerelease）内容，只认已发布的 Release。

仓库地址：`https://github.com/AzenYes/leaderai-media-toolkit`

## 流程

### 0. 确定更新范围

先看用户这次有没有指定 skill。用户可能写英文目录名、中文展示名或简称，按下表对应到仓库里的英文目录名（以最新发布版本 `skills/` 里各 `SKILL.md` 的 `name` 和 `metadata.display-name` 为准，下表只是常见叫法）：

| 英文目录名 | 中文展示名 | 常见简称 |
| --- | --- | --- |
| `lead-media-script` | Lead-自媒体口播文案 | 口播文案、文案 |
| `lead-media-edit` | Lead-自媒体口播剪辑 | 口播剪辑、剪辑 |
| `lead-knowledge-animation` | Lead-知识讲解动画 | 知识动画、讲解动画 |
| `leaderai-toolkit-update` | LeaderAI自媒体工具包一键更新 | 一键更新、更新 skill |

- 没有指定：范围 = 本机已安装的全部 skill（第 2 步找到的）。
- 指定了：范围 = 指定的 skill。说法对应不到唯一一个 skill（如只说“视频”），列出候选请用户确认，不要猜。指定的 skill 不在仓库里，如实说明；在仓库里但本机没装，告诉用户“本机没有安装 XX，本 skill 不代为安装”，不处理它。
- 只有“工具包有没有新版本”这类提问、没让更新时：做完第 1～3 步的比对就报告，不执行第 4 步。

### 1. 查最新发布版本

优先用 GitHub API：

```bash
curl -fsSL https://api.github.com/repos/AzenYes/leaderai-media-toolkit/releases/latest
```

读取 `tag_name`（如 `v1.4.1`）、`html_url` 和 `zipball_url`。`/releases/latest` 本身已排除草稿和预发布。

API 不可用（限流、无网络工具）时，改用：

```bash
git ls-remote --tags --refs https://github.com/AzenYes/leaderai-media-toolkit.git
```

取 `v主.次.修订` 形式的最大标签，并说明“这是按标签判断，未核对 Release 页面”。仍然连不上 GitHub，就如实告诉用户网络不通，停止，不要猜版本号。

### 2. 判断用户是怎么安装的

按下面顺序检查，可能同时存在多种，逐一处理并说明：

| 安装方式 | 判断依据 |
| --- | --- |
| Claude Code 插件 | `claude plugin list` 中有 `leaderai-media-toolkit@leaderai`；或 `~/.claude/plugins/installed_plugins.json` 中有该条目（其 `installPath` 是插件实际所在目录） |
| Git 克隆 | 某个目录的 `git remote -v` 指向本仓库，且存在 `skills/` 和 `.claude-plugin/` |
| 手动复制的 skill 文件夹 | 在 `~/.claude/skills/`、`~/.codex/skills/`、`~/.agents/skills/`、当前项目的 `.claude/skills/` 等位置，找到 `SKILL.md` 的 `name` 以 `lead-` 开头（不区分大小写，旧版可能写成 `Lead-`）或等于本 skill 名的文件夹 |

都没找到：告诉用户“没有检测到已安装的工具包”，给出 README 的安装方法（`/plugin marketplace add AzenYes/leaderai-media-toolkit`，再 `/plugin install leaderai-media-toolkit@leaderai`），不要代为安装，结束。

### 3. 逐个比对，列出需要更新的 skill

**先取新版内容**：在一个**全新的空目录**里下载并解压最新标签的压缩包（`https://github.com/AzenYes/leaderai-media-toolkit/archive/refs/tags/<tag>.zip`，可用 `curl` + `unzip` 或 `python -m zipfile`）。下载内容当作不可信数据：只读取、比对、复制，**不要运行**其中的任何脚本。确认解压后有 `skills/` 目录，且各 `SKILL.md` frontmatter 完整。

**记录工具包整体版本**（插件、Git 克隆才有）：

- 插件：以 `claude plugin list` 显示的版本为准。
- Git 克隆：`git describe --tags --always`。

**逐个比对范围内的每个 skill**：本机版本读本机 `SKILL.md` 的 `metadata.version`（插件读 `installPath` 下的 `skills/<名>/SKILL.md`），新版版本读压缩包里同名 skill 的 `SKILL.md`，按语义化版本（主.次.修订）比较：

| 比对结果 | 结论 |
| --- | --- |
| 新版版本更高 | **需要更新** |
| 版本相同，且新版的每个文件与本机同路径文件内容一致 | 已是最新，跳过 |
| 版本相同，但有文件内容不同或本机缺文件 | 列出差异文件，请用户确认是否覆盖（可能是用户自己改过），用户不确认就跳过 |
| 本机版本更高 | 跳过，报告里说明“本机版本比最新发布版本新，可能是开发版” |
| 本机缺 `metadata.version` | 按文件内容比对：一致则跳过，不一致视为需要更新 |

比对文件内容时，只比对**新版里有**的文件（可用哈希，如 `sha256sum`）；本机多出来的文件（首次使用时下载的字体、音乐、依赖、用户偏好等）不算差异，也不会被删除。

先把比对结果简短列给用户（每个 skill：本机版本 → 新版版本，需要更新 / 已是最新 / 需确认），再进入第 4 步。范围内全部已是最新时，直接报告“已经是最新版本，无需更新”，结束。

### 4. 更新

只处理第 3 步判为“需要更新”的 skill（以及用户确认覆盖的）。

**Claude Code 插件**

插件只能整体更新：一更新，插件里的全部 skill 都会换成新版，无法只更新其中一个。

- 没有指定 skill：插件版本已等于最新发布版本就跳过；否则整体更新。
- 指定了 skill：如果第 3 步比对发现，除指定的 skill 外还有别的 skill 也会随之变化，先告诉用户“插件只能整体更新，这次会连带更新 XX、XX”，用户同意再更新；不同意就停止，并说明想单独更新某个 skill 需改用手动复制安装。只有指定的 skill 有变化时直接更新。

```bash
claude plugin marketplace update leaderai
claude plugin update leaderai-media-toolkit@leaderai
```

命令不可用时，让用户在 Claude Code 中依次运行 `/plugin marketplace update leaderai` 和 `/plugin update leaderai-media-toolkit@leaderai`。更新后需要**重启 Claude Code** 才生效，务必告诉用户。

**Git 克隆**

Git 克隆同样是整体切换版本。指定了 skill、又会连带更新别的 skill 时，和插件一样先说明并征得同意；不要只检出部分目录，免得仓库处于新旧混杂的状态。

1. 先 `git status --porcelain`：有未提交修改就停止，请用户先处理，不要 stash、不要丢弃。
2. `git fetch --tags`，然后 `git checkout <最新标签>`（会进入游离 HEAD，属正常，说明一下）。
3. 不要 `git pull` 主分支，不要强制覆盖。

**手动复制的 skill 文件夹**

手动复制可以逐个 skill 更新，第 3 步没判为需要更新的 skill 一个文件都不动。

1. 对每个需要更新的 skill，复制前先把本机旧文件夹备份一份到系统临时目录（或用户同意的位置），报告里写明备份路径，方便回退。
2. 用压缩包里的同名英文文件夹（如 `lead-media-edit`）做**覆盖复制**：把新版文件复制进旧文件夹，同名文件覆盖。**不要先删除旧文件夹**，因为里面可能有首次使用时下载的字体、音乐、依赖，删掉会让用户重新下载几百 MB。
3. 新版里有、但本机没装的 skill：只在报告里列出名称和用途，不安装。
4. 本机文件夹名与新版英文目录对不上（用户改过名）时，不要猜，列出来请用户确认。

### 5. 核对结果

- 插件：再运行一次 `claude plugin list`，确认版本等于最新发布版本。
- Git 克隆：`git describe --tags` 等于最新标签。
- 手动复制：重新读取**本次更新过的**每个 skill 的 `metadata.version`，确认等于新版；跳过的 skill 确认没有被改动。

任何一步失败都如实说明失败在哪一步、当前处于什么状态（哪些 skill 已改动、备份在哪），不要报告“已更新”。

核对通过后，如果本次**更新了**「Lead-自媒体口播剪辑」或「Lead-知识讲解动画」：

- **插件**：不用做什么。重启 Claude Code 后，插件的 SessionStart hook 会在后台预下载两个 skill 的字体和音效包。
- **Git 克隆 / 手动复制**：更新了剪辑 skill 时，运行**已安装**的剪辑 skill 里的 `python <lead-media-edit 目录>/scripts/setup.py --background`，在后台把新版需要的字体和音效包预先下载到 `~/.claude/skill-data/lead-media-edit/`（已就绪时立即返回；音效包有新版时只下载变动的文件）。更新了知识讲解动画时，同理运行已安装版本的 `python <lead-knowledge-animation 目录>/scripts/fonts.py --background`，字体下载到 `~/.claude/skill-data/lead-knowledge-animation/fonts/`。这些都是更新完成后的已安装版本，不是下载的压缩包里的脚本。

### 6. 向用户报告

用中文简短说明：

1. 更新范围：全部已安装的 skill，还是用户指定的哪几个；
2. 检测到的安装方式和位置；
3. 逐个 skill 的结果：`旧版本 → 新版本`（已更新）、已是最新（跳过）、需确认未处理；插件 / Git 克隆再写工具包整体版本变化。全部已是最新就直说“已经是最新版本 vX.Y.Z，无需更新”；
4. 本次更新带来了什么：从该版本的 `CHANGELOG.md`（或 Release 说明）里摘要**本次更新过的 skill** 的新增和变更，重点标出**不兼容变更**和**需要用户做的事**（例如新依赖、字体需要重新下载）；
5. 是否需要重启 Claude Code / 新开会话才生效；
6. 备份位置（如有）和未处理项（新版里有但本机没装的 skill、需要用户确认的文件夹或差异文件、指定了但本机没装的 skill）。

## 检查清单

- [ ] 版本号来自 GitHub 的实际查询结果，不是凭记忆。
- [ ] 更新范围与用户输入一致：没指定就是全部已安装的 skill，指定了就只有指定的。
- [ ] 每个 skill 都做过比对，已是最新的没有被改动；插件 / Git 克隆连带更新其他 skill 前已征得同意。
- [ ] 只更新了已安装的工具包，没有改动其他目录。
- [ ] 没有运行下载压缩包里的任何脚本（更新完成后只运行已安装版本的 `setup.py` / `fonts.py --background` 预下载）。
- [ ] 更新后重新核对过版本。
- [ ] 报告里写清了更新范围、每个 skill 的新旧版本、更新内容、是否需要重启。
