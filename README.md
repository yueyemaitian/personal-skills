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
| **触发条件** | 用户消息中包含自然语言英文 |

针对重返英语职场的学习者设计的三步英语写作辅导技能，用户背景可通过配置文件个性化。

**功能说明：**
1. **纠错** — 改写用户消息，修正语法并逐条解释改动原因
2. **回答** — 完成实际任务，同时对生词进行行内标注（音标 + 中文翻译）
3. **词汇总结** — 以表格形式整理 3–6 个关键词汇，并自动追加保存到词汇日志文件

**配置文件：** `skills/english-coach/config.json`
- `vocabulary_file` — 词汇日志保存路径（默认：`~/english-coach/english-vocabulary.md`）
- `user_background.english_level` — 用户当前英语水平
- `user_background.target` — 目标职场 / 使用场景
- `user_background.needs` — 纠错与标注的侧重方向

---

## 工具列表

### statusline（状态栏脚本）

| 文件 | 部署目标 | 说明 |
|---|---|---|
| `tools/statusline/statusline-claude.sh` | `~/.claude/statusline.sh` | Claude Code 状态栏提供程序 |
| `tools/statusline/statusline-codex.py` | `~/.codex/felix-footer.py` | Codex TUI 状态栏提供程序 |

---

## 项目结构

```
personal-skills/
├── config/
│   └── codex/AGENTS.md
├── skills/
│   └── english-coach/
│       ├── SKILL.md       # Skill 提示词与执行逻辑
│       └── config.json    # 用户个性化配置
└── tools/
    └── statusline/
        ├── statusline-claude.sh   # Claude Code 状态栏脚本
        └── statusline-codex.py    # Codex 状态栏脚本
```

## 部署方式

### 英语教练

在仓库根目录运行以下命令。即使只使用 Codex，也请保留 Claude 的符号链接，因为技能从 `~/.claude/skills/english-coach/config.json` 读取配置。已存在的链接可跳过。

```bash
mkdir -p ~/.claude/skills ~/.codex/skills ~/english-coach
ln -s "$PWD/skills/english-coach" ~/.claude/skills/english-coach
ln -s "$PWD/skills/english-coach" ~/.codex/skills/english-coach
```

#### Codex

如需对每条英文消息进行辅导，请将[英语教练指令](config/codex/AGENTS.md)追加到 `~/.codex/AGENTS.md`，只需添加一次。如果只想在单个项目中启用，请改为追加到该项目根目录下的 `AGENTS.md`。

新建会话并输入 `Explain this project.`，检查回答前是否出现英语纠错。

### 状态栏

```bash
ln -s ~/develop/aispace/personal-skills/tools/statusline/statusline-claude.sh ~/.claude/statusline.sh
ln -s ~/develop/aispace/personal-skills/tools/statusline/statusline-codex.py ~/.codex/felix-footer.py
```
