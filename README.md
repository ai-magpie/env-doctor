# env-doctor

> 环境老中医：望闻问切，专治各种环境不服。

一个 Agent Skill：输入任意工具链主题，模型按八个通用维度**现场规划**检查项，用 18 条**通用规则**判定，给出 0–100 健康分与可执行建议；分析、安装、升级、管理、修复五类意图各有规范，像人处理环境问题一样一步步来——确认后执行，做完复验。

不预置任何语言或工具的检查清单——没有 `java.md`，也没有 `rust.md`。固定的是**维度、规则、评分公式**，命令由模型按主题生成。

> 设计上借鉴了 [react-doctor](https://github.com/millionco/react-doctor) 的产品思路：确定性的规则 ID、可解释的判定、误报防护优先、可复算的评分、结构化输出与基线对比；针对「开发环境」而不是「React 代码」重做。

## 能做什么

- **体检打分**：18 条规则覆盖安装与版本、版本管理、路径与环境变量、构建与包管理、配置与网络、项目级约束、系统依赖、一致性；输出 `0–100` 分与 A–F 等级。
- **五种意图**：分析（只读）/ 安装 / 升级 / 管理（切默认、项目固定、配镜像、清缓存、卸载）/ 修复，各有逐步规范、停止条件与交付物。
- **四种输出**：默认体检报告（≤60 行）、一句话简报、`envdoctor.report.v1` JSON、规则解释（为什么判 E007）。
- **基线对比**：把上次结果存为 `.envdoctor/<topic>.json`，下次看「分数 64 → 70，修复了哪条、新增了哪条」。
- **范围可控**：`full` 全量 18 条 / `quick` 核心 4 条 / `project` 只看项目约束 / 分类 / 指定规则 ID。
- **误报防护**：宿主注入、shell 场景、shim 代理、离线、多份安装……每条规则都有 FP guard，过不了就降级或标「待确认」，不冤枉环境。
- **豁免**：`.envdoctor.json` 或口头豁免，不扣分但保留证据；E001 不可豁免。

## 安装

```sh
git clone https://github.com/ai-magpie/env-doctor.git
mkdir -p ~/.claude/skills
cp -r env-doctor ~/.claude/skills/env-doctor
```

- 目录名必须是 `env-doctor`，与 `SKILL.md` 的 `name` 一致。
- 项目级安装：放到项目的 `.claude/skills/env-doctor/`。
- 其他宿主：放到各自约定的 skills 目录，格式遵循 [Agent Skills 规范](https://agentskills.io/specification)。

## 使用

在支持 skills 的 Agent 里直接说，或用命令式说法：

| 意图 | 示例 |
| --- | --- |
| 分析 | 「帮我检查一下 rust 环境」「doctor go」「我的 node 环境多少分」 |
| 安装 | 「帮我装 java 环境」「新电脑怎么配 rust」 |
| 升级 | 「帮我升级 rust」「版本太旧了要不要升」 |
| 管理 | 「切换 java 版本到 21」「配一下 npm 镜像」「卸载旧版 node」 |
| 修复 | 「我 bash 里找不到 cargo」「命令找不到」「装不上」 |
| 解释 | 「为什么判 E007」「E010 是什么规则」 |
| 结构化 | 「给我 JSON 报告」「和上次比有进步吗」「快速看一眼」 |

命令式说法同样识别：`doctor <topic>`、`doctor <topic> --scope project`、`doctor <topic> --json`、`doctor <topic> --baseline`、`doctor --explain E007`。

## 工作流

```text
输入 topic + 意图 + 范围
  → 明确范围与基线（OS / 架构 / shell 场景 / 包管理器）
  → 看现状（装了吗？什么版本？怎么装的？有几份？项目要求什么？）
  → 定方案（八维度规划 + 规则 ID，展示给用户）
  → 确认（分析只读直接探测；写操作等授权）
  → 逐步执行，一步一验证
  → 复验 + 评分对比 + 改动清单 + 回滚方式 + 最佳实践
```

## 规则目录（18 条）

规则固定、主题无关；完整判定、误报防护与修复方向见 [references/rules.md](references/rules.md)。

| ID | 规则 | 分类 | 默认 | 查什么 |
| --- | --- | --- | --- | --- |
| E001 | 缺失工具链 | install | FAIL | 命令不存在或版本命令不可用 |
| E002 | 版本不满足 | install | FAIL | 低于用户指定、项目声明或受支持范围 |
| E003 | 版本落后 | install | WARN | 低于官方最新稳定（`[联网]` 核对） |
| E004 | 安装方式不理想 | install | WARN | 手工安装、无版本管理器接管 |
| E005 | 多份安装 | manager | WARN | 多处各装一份，即使解析正确 |
| E006 | 版本管理器缺失或未初始化 | manager | WARN | 没接管，或目标 shell 场景未初始化 |
| E007 | 路径抢占 | path | FAIL | 解析到的不是预期那份 |
| E008 | 环境变量指错 | path | FAIL | 根目录类变量指错或不存在 |
| E009 | shell 场景不一致 | path | WARN | 交互 / 登录 / 非交互结果不同 |
| E010 | 代理入口无组件 | manager | WARN | shim 存在但组件未装 |
| E011 | 构建链路缺失 | build | FAIL | 构建工具 / 包管理器 / 锁文件 / 缓存 |
| E012 | 镜像或代理配置 | config | WARN | 源、代理、证书 |
| E013 | 项目约束不匹配 | project | FAIL | 项目声明与本机不符 |
| E014 | 系统依赖缺失 | system | FAIL | 链接器、编译器、头文件、证书 |
| E015 | 磁盘空间不足 | system | WARN | 剩余空间阈值 |
| E016 | 权限或属主异常 | system | FAIL | 目录不可写或属主异常 |
| E017 | 一致性漂移 | consistency | WARN | IDE / CI / 容器与本机不同 |
| E018 | 缓存或残留 | build | WARN | 缓存过大或旧版本残留 |

## 评分

- 公式：`score = clamp(0, 100, 100 − 20 × FAIL 数 − 6 × WARN 数)`；豁免、待确认、`OK`、`不适用` 不扣分。
- 等级：A ≥ 90，B 75–89，C 60–74，D 40–59，F < 40。
- E001（缺失工具链）生效时记 `0/100（F · 未安装）`。
- 分数不心算：JSON 报告交给 `scripts/score.py` 复算校验，`--self-test` 内置 6 组用例。

## 配置与豁免

项目根目录 `.envdoctor.json`（可选，skill 只读）：

```json
{
  "rules": { "E003": "warn", "E013": "off" },
  "ignore": ["E018"],
  "baseline": ".envdoctor/rust.json",
  "scope": "full"
}
```

- `rules` 改单条级别（`warn` / `fail` / `off`）；`ignore` 豁免并写原因；被豁免项不扣分，但证据保留。
- 口头豁免（「我知道有旧版本，别报」）同样记入报告「已豁免」。
- 离线未核对的项移入「待确认」，不扣分，联网后补查。

## 脚本

```sh
python3 scripts/score.py report.json                      # 校验 + 复算评分
python3 scripts/score.py --baseline prev.json report.json # 基线对比
python3 scripts/score.py --self-test                      # 评分自测
python3 scripts/validate.py                               # 仓库自检
```

`validate.py` 检查：frontmatter 规范、name/description 约束、正文预算、引用完整性、Markdown 链接、SKILL.md 与规则目录主题无关性、规则目录（rules.md / SKILL.md / score.py / schema）交叉一致、`score.py --self-test`、`evals/fixtures/` JSON 报告校验、运行记录与 38 条用例覆盖矩阵。CI 在每次 push / PR 时运行（`.github/workflows/validate.yml`）。

## 设计取舍

- **规则固定，命令现场生成**：18 条规则是通用判定标准，不绑定语言；检查命令由模型按主题推导。覆盖靠模型能力，用八维度、计划自检、评测集兜底。
- **误报防护优先**：每条规则写死 FP guard（干净 shell 复测、同场景验证、实际执行输出、离线降级），宁可标「待确认」也不误报。
- **评分确定**：固定公式 + `score.py` 复算，模型不心算；豁免与待确认不扣分但必须列出。
- **五种意图分离**：分析只读；安装 / 升级 / 管理 / 修复都要先看现状、先确认、可回滚。
- **计划可沉淀但不预置**：`.envdoctor/<topic>.json` 是运行后的基线，用户可改，不随仓库分发。

## 仓库结构

```text
.
├── SKILL.md                  # 主流程：铁律、输入、流程、规则表、评分、输出模式、边界
├── references/
│   ├── rules.md              # 18 条规则：判定、误报防护、修复方向
│   ├── playbooks.md          # 分析 / 安装 / 升级 / 管理 / 修复 的逐步规范
│   ├── planning.md           # 八维度详解、范围、shell 场景、平台差异
│   ├── report.md             # 报告、简报、JSON、基线、解释、操作方案模板
│   └── safety.md             # 写操作分级、确认、回滚、豁免、敏感信息
├── assets/
│   └── report.schema.json    # envdoctor.report.v1 JSON Schema
├── scripts/
│   ├── score.py              # 评分复算、报告校验、基线对比
│   └── validate.py           # 仓库与规则一致性自检
├── evals/
│   ├── cases.md              # 38 条评测用例与评分表
│   ├── fixtures/             # JSON 报告样例（含基线）
│   └── runs/
│       ├── INDEX.md          # 运行记录索引与覆盖矩阵
│       └── 2026-12-*.md      # 三轮只读模拟记录
├── .github/workflows/
│   └── validate.yml          # CI：push / PR 时跑校验
├── ITERATIONS.md             # 迭代与实测修复记录
├── .gitignore
└── LICENSE
```

## 评测

见 [evals/cases.md](evals/cases.md)。只读模拟与覆盖矩阵见 [evals/runs/INDEX.md](evals/runs/INDEX.md)：38 条用例中 23 条已模拟通过、10 条走到方案层、5 条需容器或断网环境补跑。

## License

MIT
