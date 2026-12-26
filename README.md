# env-doctor

> 环境老中医：望闻问切，专治各种环境不服。

一个 Agent Skill：输入任意工具链主题，模型按八个通用维度**现场规划**检查项，只读探测、分级诊断；经确认后逐步安装或修复，并复验。

不预置任何语言或工具的检查清单——没有 `java.md`，也没有 `rust.md`。固定的是检查维度，命令由模型按主题生成。

## 安装

```sh
git clone https://github.com/ai-magpie/env-doctor.git
mkdir -p ~/.claude/skills
cp -r env-doctor ~/.claude/skills/env-doctor
```

- 目录名必须是 `env-doctor`，与 `SKILL.md` 里的 `name` 一致。
- 项目级安装：放到项目的 `.claude/skills/env-doctor/`。
- 其他宿主：放到各自约定的 skills 目录，格式遵循 [Agent Skills 规范](https://agentskills.io/specification)。

## 使用

在支持 skills 的 Agent 里直接说：

- 「帮我检查一下 rust 环境」
- 「帮我装 java 环境」
- 「node 环境怎么配比较好」
- 「我 cargo 版本不对」
- 「doctor go」

## 工作流

```text
输入 topic
  → 解析与基线（OS / 架构 / shell / 包管理器）
  → 规划检查项（八维度，6–12 条，展示给用户）
  → 只读探测（记录 命令 + 输出）
  → 诊断（OK / WARN / FAIL + 根因）
  → 出方案，等确认
  → 逐步执行，一步一验证
  → 复验对比 + 最佳实践
```

## 八个通用维度

1. 安装与版本
2. 版本管理
3. 路径与环境变量
4. 构建与包管理
5. 配置与网络
6. 项目级约束
7. 系统依赖
8. 一致性（IDE / CI / 容器）

## 设计取舍

- **不预置主题清单**：覆盖靠模型现场规划，不靠维护一张语言表。代价是一致性依赖模型能力，用八维度、计划自检、评测集来兜底。
- **诊断与修复分离**：默认只读；写操作分级授权；修复必须可回滚。
- **计划可沉淀但不预置**：`.envdoctor/<topic>.md` 是运行后的缓存，用户可改，不随仓库分发。

## 仓库结构

```text
.
├── SKILL.md                  # 主流程：铁律、步骤、输出要求、边界
├── references/
│   ├── planning.md           # 八维度详解、规划规则、平台差异
│   ├── report.md             # 体检报告、修复方案、复验模板
│   └── safety.md             # 写操作分级、确认、回滚、敏感信息
├── scripts/
│   └── validate.py           # 规范与主题无关性自检
├── evals/
│   └── cases.md              # 评测用例与评分表
├── .github/workflows/
│   └── validate.yml          # CI：push / PR 时跑校验
├── ITERATIONS.md             # 10 轮自主迭代记录
├── .gitignore
└── LICENSE
```

## 校验

```sh
python3 scripts/validate.py
```

检查 frontmatter 规范、name/description 约束、正文预算、引用完整性、Markdown 链接、以及 SKILL.md 正文是否写死了具体工具链。CI 在每次 push / PR 时运行同一脚本（`.github/workflows/validate.yml`）。

## 评测

见 [evals/cases.md](evals/cases.md)。

## License

MIT
