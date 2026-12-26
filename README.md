# env-doctor

> 环境老中医：望闻问切，专治各种环境不服。

一个 Agent Skill：输入任意工具链主题，模型按八个通用维度**现场规划**检查项，先看现状再定方案；分析、安装、升级、管理、修复五类意图各有规范，像人处理环境问题一样一步步来——确认后执行，做完复验。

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

| 意图 | 示例说法 |
| --- | --- |
| 分析 | 「帮我检查一下 rust 环境」「node 环境怎么配比较好」「doctor go」 |
| 安装 | 「帮我装 java 环境」「新电脑怎么配 rust」 |
| 升级 | 「帮我升级 rust」「版本太旧了要不要升」 |
| 管理 | 「切换 java 版本到 21」「配一下 npm 镜像」「卸载旧版 node」 |
| 修复 | 「我 cargo 版本不对」「命令找不到」「装不上」 |

## 工作流

```text
输入 topic + 判定意图（分析 / 安装 / 升级 / 管理 / 修复）
  → 明确范围与基线（OS / 架构 / shell / 包管理器）
  → 看现状（装了吗？什么版本？怎么装的？有几份？项目要求什么？）
  → 定方案（八维度规划 / 对应意图的 playbook，展示给用户）
  → 确认（分析只读直接探测；写操作等授权）
  → 逐步执行，一步一验证
  → 复验对比 + 改动清单 + 回滚方式 + 最佳实践
```

### 五种意图

| 意图 | 做什么 | 写操作 |
| --- | --- | --- |
| 分析 | 只读体检 + 报告 + 下一步建议 | 否 |
| 安装 | 查有没有 → 选方式 → 安装 → 配置 → 验证 | 是 |
| 升级 | 看现状 → 看变更与兼容 → 留后路 → 升级 → 验证 | 是 |
| 管理 | 列版本 / 切默认 / 项目固定 / 配镜像 / 清缓存 / 卸载 | 视动作 |
| 修复 | 定位根因 → 方案 → 逐步修 → 复验 | 是 |

细则见 [references/playbooks.md](references/playbooks.md)。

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
- **五种意图分离**：分析只读；安装 / 升级 / 管理 / 修复都要先看现状、先确认、可回滚；升级前必须看兼容性与回滚路径。
- **计划可沉淀但不预置**：`.envdoctor/<topic>.md` 是运行后的缓存，用户可改，不随仓库分发。

## 仓库结构

```text
.
├── SKILL.md                  # 主流程：铁律、意图路由、通用步骤、输出要求、边界
├── references/
│   ├── playbooks.md          # 分析 / 安装 / 升级 / 管理 / 修复 的逐步规范
│   ├── planning.md           # 八维度详解、规划规则、平台差异
│   ├── report.md             # 体检报告、操作方案、复验模板、各意图交付物
│   └── safety.md             # 写操作分级、确认、回滚、敏感信息
├── scripts/
│   └── validate.py           # 规范与主题无关性自检
├── evals/
│   ├── cases.md              # 评测用例与评分表
│   └── runs/
│       ├── INDEX.md          # 运行记录索引与 32 条用例覆盖矩阵
│       └── 2026-12-26-*.md   # 两轮只读模拟记录（16 个问题与修正）
├── .github/workflows/
│   └── validate.yml          # CI：push / PR 时跑校验
├── ITERATIONS.md             # 10 轮自主迭代 + 实测修复记录
├── .gitignore
└── LICENSE
```

## 校验

```sh
python3 scripts/validate.py
```

检查 frontmatter 规范、name/description 约束、正文预算、引用完整性、Markdown 链接、SKILL.md 正文是否写死了具体工具链，以及 `evals/runs/` 运行记录与覆盖矩阵的完整性。CI 在每次 push / PR 时运行同一脚本（`.github/workflows/validate.yml`）。

## 评测

见 [evals/cases.md](evals/cases.md)。只读模拟与覆盖矩阵见 [evals/runs/INDEX.md](evals/runs/INDEX.md)：32 条用例中 17 条已模拟通过、10 条走到方案层、5 条需容器或断网环境补跑。

## License

MIT
