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

## 3. SOP 缺口审计（v0.1.0）

- **发现**：
  - **确认口径矛盾**：铁律写「写操作必须确认」，`safety.md` 却写「用户明确说帮我装 = 同意用户级步骤」。两者对不上，模型会摇摆。
  - 没写模式怎么判定（「看看」还是「帮我装」），也没写用户只问「怎么配最好」时的行为。
  - 目标版本、项目声明、当前受支持版本三者冲突时按哪个判，没有定义。
  - 缺口场景：命令交互挂起、用户禁止提权或联网、宿主没有 shell 工具。
- **改动**：
  - 统一为「授权」口径：明确要求安装/修复或确认方案后执行用户级步骤；`sudo` 与破坏性操作始终单独确认。
  - 输入与模式补判定规则：诊断词 vs 修复词，拿不准按诊断。
  - 版本优先级写入 `SKILL.md` 与 `planning.md`：用户指定 > 项目声明 > 当前受支持版本。
  - 失败与边界新增 3 行：命令挂起、禁止提权/联网、无 shell 工具；`planning.md` 补非交互命令要求。
- **验证**：`python3 scripts/validate.py` → 通过；SKILL.md 正文 112 行。
