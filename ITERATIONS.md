# 迭代记录

10 轮自主迭代，每轮按「发现 → 改动 → 验证」记录。版本号对应 `SKILL.md` 的 `metadata.version`。

## 1. 基线落地与规范校验（v0.1.0）

- **发现**：初稿需要一个可重复的规范检查手段，否则后续迭代只能靠肉眼。按 Agent Skills 规范逐条核对：frontmatter 必填字段、`name` 字符集与目录名一致、`description` 长度与使用时机、正文 500 行 / 5000 tokens 预算、引用一层深。
- **改动**：
  - 新建 `SKILL.md`：铁律、输入与模式、7 步流程、八维度表、输出要求、失败与边界。
  - 新建 `references/planning.md`、`references/report.md`、`references/safety.md`。
  - 新建 `scripts/validate.py`：只依赖标准库，除规范检查外，额外校验「SKILL.md 正文不得出现具体工具链专属词」。
  - 新建 `evals/cases.md` 与 `README.md`。
- **验证**：`python3 scripts/validate.py` → 19 passed, 0 failed；SKILL.md 正文 105 行，估算 1563 tokens。

## 2. 触发与描述审计（v0.1.0）

- **发现**：
  - 原 `description` 只有中文触发说法，英文提示词（如 "set up java env"）命中率低；缺少「体检」「新电脑/换机器」「环境变量 / PATH」等常见说法。
  - 缺少 `compatibility` 字段，宿主无法提前知道需要 shell 工具。
  - 正文用了 `[八个通用维度](#八个通用维度)` 锚点链接，部分 Markdown 渲染器不支持中文锚点，改为纯文本更稳。
- **改动**：
  - 重写 `description`（212 → 约 330 字符）：补齐中英文触发词与典型场景，保留「不用于业务代码调试」的负向边界。
  - 新增 `compatibility` 字段，说明需要 shell、写操作需确认、联网可选。
  - 去掉中文锚点链接。
  - `validate.py` 增加 `compatibility` 长度校验（≤500）。
- **验证**：`python3 scripts/validate.py` → 20 passed, 0 failed。
