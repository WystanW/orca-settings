# orca-settings

跨机器可复用的 **Orca 通用设置、插件清单、Bot 人设**（私有仓库）。仅含白名单内容。

## 🤖 AI Agent / Orca Bot 快速执行指南（先读这里）

**这是什么**：本机 Orca 导出的可移植配置。你的任务是把它**安全合并**到当前机器的 Orca。

**红线（零例外）**
1. 绝不修改当前机器的 CLI / Agent / Model / Provider 配置，包括任何 Bot 的 `bot.json`（含 agent、launch、model、ID 绑定）。
2. 绝不修改或导入任何本地项目、仓库列表、worktree、工作区路径。
3. 绝不直接写 Orca 数据库（`profile-state.db`）或 `plugins.lock.json`。
4. 只处理本仓库列出的文件/字段；仓库里没有的，一律保持原样。

**执行步骤（在仓库根目录）**
```sh
git pull                                  # 确保最新
python3 sync.py apply --dry-run           # 1. 预演：只打印将写入的文件，不改动任何东西
python3 sync.py apply                     # 2. 覆盖 Bot 人设 + 检查插件
```
然后：
- **Bot**：脚本按 `dot-orca/bots/*/bot.json` 的 `name` 匹配本机 `~/.orca/bots/*/bot.json` 的 `name`，仅覆盖该 Bot 目录下的 `SOUL.md` 与 `avatar.png`。
  - 同名 Bot 存在 → 自动覆盖。
  - 缺失 → 脚本打印 `skip Bot '<name>'`。**不要**自己伪造 `bot.json`；请先在 Orca 里创建同名 Bot（CLI/模型由当前机器自行选择），再重跑 `apply`。
  - 本机多出的 Bot → 不动。
- **插件**：脚本对照 `settings/plugins.json` 与 `orca plugin list`，缺失的会打印 `plugin MISSING ... 手动执行: orca plugin install <id> --catalog <official|community>`。执行该命令，核对 Orca 给出的 fingerprint 后再按提示加 `--approve <fingerprint>`；不要对不认识的插件盲目 `--approve`。`enabled:false` 的插件安装后用 `orca plugin disable <id>`。
- **全局设置**：Orca 没有可直接覆盖的设置文件。读取 `settings/orca-settings.json`，在 Orca Settings 界面里**只**改动该文件列出的键为对应值，其余保持不变。主题类键（`pluginAppThemeDark`、`terminalThemeDark`、`terminalPluginPalettes`）依赖插件 `cuni0716.monokai-pro-ce-theme`；插件未装好时跳过这几项。
- **回传本机更新**（可选）：`python3 sync.py export --dry-run` → `git diff` 检查 → 提交。

## 文件与本机映射
| 仓库路径 | 含义 | 本机对应 |
|---|---|---|
| `settings/orca-settings.json` | 外观/主题/字体、终端外观、编辑器、界面与通用行为偏好 | Orca 设置（存于 Orca userData 下 `profiles/local-default/profile-state.db` 的 `settings` 文档；仅经 Settings 界面修改） |
| `settings/plugins.json` | 从市场安装的插件：`id`、`version`、`catalog`（official/community）、`enabled`；内置插件随 Orca 自带，不列 | `orca plugin list` 的结果 |
| `dot-orca/bots/<folder>/SOUL.md` | Bot 人设 | `~/.orca/bots/<folder>/SOUL.md` |
| `dot-orca/bots/<folder>/avatar.png` | Bot 头像 | `~/.orca/bots/<folder>/avatar.png` |
| `dot-orca/bots/<folder>/bot.json` | 仅 `{"name": ...}`，用于按名称匹配 | 与本机 `bot.json.name` 比对，不写入 |
| `sync.py` | 白名单导出/应用脚本（仅需 python3） | — |

当前 Bot：Coordinator(`tech-lead`)、Builder(`developer`)、Reviewer(`qa-cr`)、Planner(`architect`)。

## 明确排除
- Project/仓库列表/worktree/任务/automations、任何本地绝对路径
- CLI/Agent/Model/Provider 配置、Bot 的 agent 绑定与模型、权限模式
- 凭据、登录态、代理、遥测、会话历史、缓存、日志、`*.db*`、`MEMORY.md`/`memory/`
- Orca 自动生成的 Agent 说明文件、空 `skills/`
