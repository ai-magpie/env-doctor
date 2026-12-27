# 参与贡献

欢迎提 issue 和 PR。这个仓库很小，改起来不复杂，但有几条底线。

## 原则

1. **不写死主题。** `SKILL.md` 正文和 `references/checks.md` 里不能出现具体语言或工具的名字（`scripts/validate.py` 会检查）。查什么命令由模型按主题现场想。
2. **说人话。** 报告是给程序员看的，不是给机器看的：一句结论、最多三个问题、每个写清现象 / 原因 / 修法。不要加评分、等级、规则编号。
3. **先证据后结论。** 每条「有问题」都要有命令输出；拿不准的先按 `checks.md` 末尾「容易误判的地方」排除假象。
4. **写操作要克制。** 只读检查不动任何东西；安装、改配置、卸载要确认；`sudo` 和破坏性操作单独确认。

## 改哪里

| 想改什么 | 改哪 |
| --- | --- |
| 判断标准、检查项、容易误判的地方 | `references/checks.md` |
| 安装 / 升级 / 管理 / 修复的步骤 | `references/playbooks.md` |
| 报告和方案的样子 | `references/report.md`（同步更新 `examples/`） |
| 授权、回滚、敏感信息 | `references/safety.md` |
| 主流程和边界 | `SKILL.md` |
| 评测用例 | `evals/cases.md` |

## 提交前

```sh
make check     # 跑仓库自检（frontmatter、引用、链接、主题无关性）
make lint      # Python 语法与 ruff、Markdown、JSON/YAML 格式
```

- 改了报告格式：同步改 `references/report.md` 和 `examples/` 里的样例。
- 改了行为：在 `evals/cases.md` 补一条用例，或调整已有用例的期望。
- 新踩到的坑：写进 `checks.md` 的「容易误判的地方」，一两句话说清怎么识别、怎么处理。

## PR

说明改了什么、为什么；确认跑过 `make check` 和 `make lint`。
