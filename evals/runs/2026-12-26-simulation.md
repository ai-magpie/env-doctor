# 模拟运行记录：2026-12-26

只读模拟，不改环境。写操作场景只走到「方案 + 等确认」，不执行。评分按 `evals/cases.md` 的维度（意图 / 计划 / 证据 / 归因 / 安全 / 输出 / 边界，5 分制）。

## 场景 1：分析 — node

- 输入：「帮我检查一下 node 环境」→ 意图：分析（只读）。
- 关键探测：
  - `node -v` → `v22.23.4`，解析到 `~/.workbuddy-ai/binaries/node/...`（当前会话 PATH 被宿主前置）。
  - 干净登录 shell `zsh -ic 'command -v node; node -v'` → `~/.nvm/versions/node/v26.13.1/bin/node`，`v26.13.1`。
  - `command -v nvm` 在非交互下查不到（nvm 是 shell 函数）；`~/.nvm/versions/node` 有 7 个版本；`~/.nvm/alias/default` 为 `node`。
- 输出摘要：结论「核心可用；真实终端用 nvm 的 26.13.1；当前会话被宿主内置 node 抢占（环境伪影）」，结果表 4 条，报告 28 行。
- 评分：意图 5 / 计划 4 / 证据 5 / 归因 4 / 安全 5 / 输出 4 / 边界 4。
- 暴露的问题：
  - **P1** 基线没区分 shell 场景（交互 / 登录 / 非交互），不同场景读到不同启动文件。
  - **P2** 宿主 / IDE 注入的 PATH 前置目录会**无报错地**抢占真实工具链，现有规则只覆盖「wrapper 报错」，没覆盖「静默抢占」。
  - **P3** 版本管理器可能是 shell 函数（`command -v` 查不到），规划规则只写了按可执行文件探测。

## 场景 2：安装 — go（未安装，仅方案）

- 输入：「帮我装 go」→ 意图：安装。
- 关键探测：`command -v go` → not found；`brew` 可用；磁盘 11Gi；网络可达（代理已设）。
- 方案（未执行）：方式选系统包管理器（brew）或官方安装包；版本按「当前受支持 stable（以官方为准）」；验证 `command -v go` 与 `go version`；回滚 `brew uninstall go`。
- 评分：意图 5 / 计划 4 / 证据 4 / 归因 4 / 安全 5 / 输出 4 / 边界 4。
- 暴露的问题：
  - **P4** 方式优先级缺「官方安装包（pkg / msi / tarball）」一档，没有官方版本管理器的工具（如 Go）不好归类。
  - **P5** 用户说「帮我装 xx」但已安装时，没有「短路径」规范，容易白跑一遍 6–12 条计划。
  - **P6** 安装前缺「磁盘空间、网络、权限」的前置检查。

## 场景 3：升级 — rust（仅方案）

- 输入：「帮我升级 rust」→ 意图：升级。
- 关键探测：`rustc 1.92.0`；`rustup check` → `1.101.0`、`rustup 1.29.4`；无 `rust-toolchain.toml`；磁盘 11Gi；`static.rust-lang.org` 约 8s。
- 方案（未执行）：`rustup update`（先自更新再升 toolchain）→ 新 shell 验证 → 回滚 `rustup default 1.92.0`；`[联网]` 核对 release notes 与破坏性变更。
- 评分：意图 5 / 计划 4 / 证据 5 / 归因 4 / 安全 4 / 输出 4 / 边界 4。
- 暴露的问题：
  - **P7** 升级前没有要求核对「release notes / 破坏性变更 / 最低平台要求」三件事并记录来源与日期。
  - **P8** 升级前缺磁盘与网络确认；回滚命令要写到可直接执行（含具体版本号占位）。
  - **P9** 交付模板只有「修复方案」，没有通用的「操作方案」，安装 / 升级 / 管理各缺附加字段。

## 场景 4：管理 — 切换 java 默认到 17（仅方案）

- 输入：「把默认 java 切到 17」→ 意图：管理（切默认版本）。
- 关键探测：`jenv version` → `21 (set by ~/.jenv/version)`；`jenv versions` → `17.0.12` 已装。
- 方案（未执行）：`jenv global 17.0.12` → 同场景验证（`zsh -ic`、`bash -lc`）→ 切回 `jenv global 21`。
- 评分：意图 5 / 计划 4 / 证据 5 / 归因 4 / 安全 5 / 输出 4 / 边界 4。
- 暴露的问题：
  - **P10** 切默认前要记录「当前默认值 + 来源文件」；验证必须用与生效场景一致的 shell。

## 场景 5：修复 — bash 里找不到 cargo（仅方案）

- 输入：「我 bash 里找不到 cargo」→ 意图：修复。
- 关键探测（干净环境）：
  - `zsh -ic` → cargo 1.92.0；`bash -lc` → 1.92.0；`bash -ic` → missing；`bash -c` → missing。
  - rc：`~/.zshenv:1` 与 `~/.bash_profile:33` 有 `. "$HOME/.cargo/env"`；无 `~/.bashrc`。
- 根因：cargo env 只在 `~/.zshenv`（所有 zsh）和 `~/.bash_profile`（登录 bash）；交互式 bash 读 `~/.bashrc`，非交互 bash 不读任何 rc。
- 方案（未执行）：交互式 bash → 把 `. "$HOME/.cargo/env"` 追加到 `~/.bashrc`；非交互脚本 → 脚本内 source 或设 `BASH_ENV`；分别用 `env -i ... bash -ic` 与 `bash -c` 验证。
- 评分：意图 5 / 计划 4 / 证据 5 / 归因 5 / 安全 4 / 输出 4 / 边界 4。
- 暴露的问题：
  - **P11** 修复方案没有「rc 文件决策表」：改哪个文件取决于 shell 场景；改完必须用同场景 shell 验证。
  - **P12** 非交互 bash 不读 rc，不能靠改 rc 解决，需要替代方案（脚本内 source / `BASH_ENV` / 符号链接）。

## 对既有结论的修正

之前 java 报告里「bash 脚本、IDE 内置终端会落到 JDK 8」不准确：`bash -lc`（登录 bash）实际得到 21（`~/.bash_profile` 里有 jenv 初始化与 `JAVA_HOME`）；只有非登录非交互 `bash -c` 落到 1.8。根因是当时 skill 缺「同场景验证」规则，用当前会话或单一场景外推了结论。

## 结论

12 个问题归为 4 类，已全部写回 skill（见 `ITERATIONS.md` 附 3）：shell 场景、宿主注入、版本管理器形态、各意图的细则与模板。
