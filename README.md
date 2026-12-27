# env-doctor

> 环境老中医：望闻问切，专治各种环境不服。

给开发环境看病的一个 Agent Skill。

你对它说「帮我看看 rust 环境」或「帮我装 rust」，它会自己跑几条只读命令，然后告诉你：现在用的是哪个版本、哪里不对、为什么、怎么修。你说修，它才动手。

不预置任何语言的检查清单——查什么由模型按主题现场想，判断标准写在 `references/checks.md` 里。

## 它给的结果长什么样

一段真实样例（macOS，zsh，用户名与路径已脱敏）：

```text
你：帮我看看 rust 环境

env-doctor：
能用，但有两个坑。

在用：rustc 1.92.0（rustup 装的，~/.cargo/bin/rustc），有新稳定版 1.101.0 可以升。

1. 终端里 cargo 正常，但脚本和 IDE 任务里找不到
   原因：cargo 的环境只在 ~/.zshenv 和 ~/.bash_profile 里加载；非交互 bash 不读启动文件。
   修法：脚本开头加 source ~/.cargo/env，或设 BASH_ENV=~/.cargo/env

2. IDE 补全用不了
   原因：~/.cargo/bin/rust-analyzer 只是指向 rustup 的空壳，组件没装。
   修法：rustup component add rust-analyzer

另外磁盘只剩 9.6G（96% 已用），升大版本前先清一下。

需要我修吗？
```

完整样例见 [examples/rust.md](examples/rust.md) 和 [examples/node.md](examples/node.md)（带项目锁版本的情况）。

## 它会做什么

- **看看环境**：只读检查，给结论、原因和修法
- **装**：先查有没有，选合适的方式装，装完验证
- **升级**：先看变更和兼容，留好退路再升
- **管**：切版本、项目内固定、配镜像、清缓存、卸载
- **修**：命令找不到、版本不对、装了两份、PATH 被抢

## 它有几条规矩

- 先看再说，不猜。
- 每条问题都有一条命令的输出作证据。
- 先排除假象（宿主注入的 PATH、不同 shell 读不同文件、空壳代理……），再判有问题。
- 只读检查不碰任何东西；安装、改配置、卸载要你确认；`sudo` 和破坏性操作单独确认。
- 不确定的就说没查，不编版本号。

## 安装

```sh
git clone https://github.com/ai-magpie/env-doctor.git
mkdir -p ~/.claude/skills
cp -r env-doctor ~/.claude/skills/env-doctor
```

目录名保持 `env-doctor`。其他宿主放到各自的 skills 目录，格式遵循 [Agent Skills 规范](https://agentskills.io/specification)。

## 怎么用

在支持 skills 的 Agent 里直接说：

| 你说 | 它做 |
| --- | --- |
| 帮我看看 java 环境 / doctor go | 只读检查，给报告 |
| 帮我装 rust | 先查有没有，再给方案，确认后装 |
| 帮我升级 rust | 看兼容性，留退路，再升 |
| 把默认 java 切到 17 / 配一下 npm 镜像 / 卸载旧版 node | 先看影响，确认后做 |
| 我 bash 里找不到 cargo / 版本不对 | 找根因，给修法 |

## 仓库里有什么

```text
SKILL.md                 主流程：心法、怎么做、边界
references/
  checks.md              每一类查什么、怎么判、容易误判的地方
  playbooks.md           安装 / 升级 / 管理 / 修复的步骤
  report.md              报告和方案怎么写
  safety.md              什么能做、什么要确认、什么不能做
examples/
  rust.md                真实样例：rust
  node.md                真实样例：node（带项目）
evals/
  cases.md               评测用例和打分标准
scripts/
  validate.py            仓库自检（给维护者用）
AGENTS.md / CLAUDE.md    给编码 Agent 的仓库约定
CONTRIBUTING.md          贡献指南
SECURITY.md              安全问题怎么报
```

仓库配置：`.editorconfig`（缩进与换行）、`.gitattributes`（LF 行尾）、`.gitignore`、`.markdownlint.json`、`.prettierrc.json`、`pyproject.toml`（ruff）、`Makefile`、`.github/`（CI、dependabot、issue 模板、PR 模板）、`.vscode/`（推荐扩展）。

## 自己改它

```sh
make check   # 跑仓库自检：frontmatter、引用、链接、主题无关性
make lint    # Python 语法与 ruff、Markdown（markdownlint）、JSON/YAML（prettier）
```

CI 在 push / PR 时跑同样的检查。贡献前看一眼 [CONTRIBUTING.md](CONTRIBUTING.md)。

## License

MIT
