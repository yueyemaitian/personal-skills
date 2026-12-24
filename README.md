# 个人技能库

> 个人 Claude Code / Codex 技能与工具集合，统一管理并通过符号链接部署到各工具目录。

[English version →](README.en.md)

---

## 技能列表

### english-coach（英语教练）

| | |
|---|---|
| **路径** | `skills/english-coach/` |
| **部署（Claude Code）** | `~/.claude/skills/english-coach` → （符号链接） |
| **部署（Codex）** | `~/.codex/skills/english-coach` → （符号链接） |
| **触发条件** | 用户消息中包含自然语言英文；没有语言错误的简单命令或应答（如 `commit, push`、`ok`）除外 |

针对重返英语职场的学习者设计的四步英语写作辅导技能，用户背景可通过配置文件个性化。

**功能说明：**
1. **纠错** — 改写用户消息，修正语法并逐条解释改动原因
2. **回答** — 完成实际任务，同时对生词和熟词新义进行行内标注（音标 + 中文翻译），并完整翻译结论、建议和风险警告，为其他要点和待回答的问题附上中文翻译
3. **词汇总结** — 以表格形式整理 3–6 个关键词汇（长回复最多 12 个，并附 0–2 个句型，其中最有用的 1 个存入生词本），优先收录用户消息中被纠正的词和短语，其次是结论和建议中的词，最后才是回答其他部分的生词
4. **保存生词** — 自动去重后存入生词本，重复出现时累加 `count`，并在状态栏轮播还没记住的词及其例句，其中被纠正过的词出现得更频繁

**个人配置（可选）** 保存在 `~/english-coach/config.json`。仓库中的 `skills/english-coach/config.json` 提供默认值，也可作为模板。无需自定义时可直接使用，个人配置只覆盖其中指定的字段。需要自定义时，在仓库根目录运行以下命令，然后编辑个人副本。已有配置不会被覆盖。升级时，若曾修改过仓库中的模板，请先将个人设置迁移到主目录。

```sh
mkdir -p ~/english-coach
cp -n skills/english-coach/config.json ~/english-coach/config.json
```

- `vocabulary_file` — 生词本路径，须以 `.jsonl` 结尾（默认：`~/english-coach/vocabulary.jsonl`）
- `user_background.english_level` — 用户当前英语水平
- `user_background.target` — 目标职场 / 使用场景
- `user_background.needs` — 纠错与标注的侧重方向

---

## 工具列表

### statusline（状态栏脚本）

| 文件 | 部署目标 | 说明 |
|---|---|---|
| `tools/statusline/claude.py` | `~/.claude/statusline.sh` | Claude Code 状态栏提供程序 |
| `tools/statusline/codex.py` | `~/.codex/statusline-codex.py` | Codex TUI 状态栏提供程序 |

[Claude Code 安装](tools/statusline/README.md#claude-code) · [Codex 安装](tools/statusline/README.md#codex) · [可选英语教练配置](tools/statusline/README.md#optional-english-coach)

---

## 项目结构

```
personal-skills/
├── config/
│   └── codex/AGENTS.md
├── skills/
│   └── english-coach/
│       ├── SKILL.md       # Skill 提示词与执行逻辑
│       ├── config.json    # 默认配置及模板
│       └── scripts/
│           └── vocab.py   # 生词本与轮播管理
└── tools/
    └── statusline/
        ├── common.py
        ├── claude.py
        ├── codex.py
        └── README.md
```

## 部署方式

### 英语教练

需要 Python 3.9 或更高版本。在仓库根目录运行以下命令，只需为使用的客户端创建链接，已存在的链接可跳过。

```bash
mkdir -p ~/.claude/skills ~/.codex/skills ~/english-coach
ln -s "$PWD/skills/english-coach" ~/.claude/skills/english-coach
ln -s "$PWD/skills/english-coach" ~/.codex/skills/english-coach
```

#### 生词本

在 Codex 或 Claude Code 对话中单独发送 `statusline --known`，让 english-coach 将当前显示的词标为已记住。使用同一生词本的会话共享轮播状态。若客户端未识别快捷指令，可在仓库根目录执行下表中的 `known` 命令，不带词参数。

| 命令 | 作用 |
|---|---|
| `python3 skills/english-coach/scripts/vocab.py known [词]` | 标为已记住，默认标当前词 |
| `python3 skills/english-coach/scripts/vocab.py unknown <词>` | 撤销标记 |
| `python3 skills/english-coach/scripts/vocab.py next` / `prev` | 手动切换 |
| `python3 skills/english-coach/scripts/vocab.py migrate [文件]` | 导入旧的 Markdown 生词表，原文件保留 |

`migrate` 默认读取生词本同目录下的 `english-vocabulary.md`。

#### Codex

如果 Codex 在 `workspace-write` 沙箱中运行，请在 `~/.codex/config.toml` 的 `[sandbox_workspace_write]` 中把 `~/english-coach` 的绝对路径加入 `writable_roots`，否则生词无法保存。

如需对每条英文消息进行辅导，请将[英语教练指令](config/codex/AGENTS.md)追加到 `~/.codex/AGENTS.md`，只需添加一次。如果只想在单个项目中启用，请改为追加到该项目根目录下的 `AGENTS.md`。

新建会话并输入 `Explain this project.`，检查回答前是否出现英语纠错。

### 状态栏

两个客户端共用 `common.py` 的格式化逻辑，只需 Python 3.9 或更高版本，不需要 jq。已有符号链接仍可使用，重启 Codex 即可加载新版服务。详见[安装、配置和测试说明](tools/statusline/README.md)。
