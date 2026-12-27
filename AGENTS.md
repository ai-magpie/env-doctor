# AGENTS.md

给在这个仓库里干活的编码 Agent 看的约定。人看 [CONTRIBUTING.md](./CONTRIBUTING.md)。

## 必做

- 改完跑 `python3 scripts/validate.py`；改了脚本或 Markdown 再跑 `make lint`。
- 保持「不写死主题」：`SKILL.md` 正文和 `references/checks.md` 不出现具体语言、工具名，命令用 `<tool>`、`<manager>` 这类占位符。`validate.py` 会检查。
- 报告用 `references/report.md` 的结构：一句结论 → 最多 3 个问题（现象 / 原因 / 修法）→ 正常项一句带过 → 问要不要修。改了格式就同步 `examples/`。
- 新踩到的坑写进 `references/checks.md` 末尾「容易误判的地方」，说清怎么识别、怎么处理。
- 改了行为就在 `evals/cases.md` 补用例或改期望。
- 写操作相关的规则改动，先看 `references/safety.md`：只读默认、确认后动手、`sudo` 与破坏性操作单独确认。

## 别做

- 不要重新引入评分、等级、规则编号、JSON 报告、基线对比这类机制——试过，用户觉得不像医生。
- 不要往仓库里提交过程记录（迭代日志、模拟运行记录、测试样例数据），它们在 `.gitignore` 里。
- 不要在文档里堆机制表；README 先给一段真实对话，再讲别的。
- 不要写「应该可以了」「理论上没问题」这类没有证据的结论。
