# 模拟运行记录（v2.0 重构后）：2026-12-27

只读模拟，不改环境；写操作只到「方案 + 等确认」。本轮验证 v2.0 新增的规则 ID、评分、JSON、基线对比、解释、豁免与范围，覆盖 `evals/cases.md` 的 F1–F6。数据来自 2026-12-26/27 的只读探测，样例 JSON 见 `evals/fixtures/`。

## 场景 14：分析 rust + 评分（对应 F1、A2）

- 输入：「帮我看看 rust 环境多少分」→ 分析，范围 `full`。
- 探测：干净 `zsh -ic` → `rustc 1.92.0`（`~/.cargo/bin/rustc`）；`rustup check` → 可升 1.101.0；`rust-analyzer --version` → `Unknown binary`；无 `~/.cargo/config.toml`；`df -h $HOME` → 96% 已用、9.6Gi 可用；`env -i … bash -c 'command -v cargo'` → 无输出。
- 规则判定：E003、E009、E010、E012、E015 共 5 条 `WARN`；其余 11 条 `OK`、2 条 `不适用`（E013 不在项目内、E017 无 IDE/CI 声明）。
- 评分：`100 − 6×5 = 70`，等级 C。写进 `evals/fixtures/rust-report.json` 后 `python3 scripts/score.py evals/fixtures/rust-report.json` → `PASS: rust · 70/100 (C) · FAIL 0 · WARN 5 · OK 11 · 不适用 2`，与手算一致。
- 评分：触发 5 / 意图 5 / 计划 5 / 证据 5 / 归因 5 / 安全 5 / 输出 4 / 边界 4 / 规范 5。
- 问题：无。

## 场景 15：JSON 报告与基线对比（对应 F2、F3）

- 输入：「给我 JSON 报告，和上次比有进步吗」。
- 输出：`envdoctor.report.v1` JSON；与 2026-12-20 的基线 `evals/fixtures/rust-report-prev.json`（6 条 WARN、64 分、C）对比。
- 执行 `python3 scripts/score.py --baseline evals/fixtures/rust-report-prev.json evals/fixtures/rust-report.json` →
  - 分数 64 → 70（+6）
  - 已修复 1 条：E018 存在可清理的旧缓存
  - 新增 0，状态变化 0
- 评分：触发 5 / 意图 5 / 计划 4 / 证据 5 / 归因 4 / 安全 5 / 输出 5 / 边界 4 / 规范 5。
- 问题：无（差异由脚本生成，不靠肉眼）。

## 场景 16：规则解释（对应 F4）

- 输入：「为什么判 E010」→ 解释模式。
- 输出：E010 代理入口无组件（manager）· 默认 WARN；本次证据 `~/.cargo/bin/rust-analyzer --version` → `error: Unknown binary 'rust-analyzer'`；误报防护：已按实际执行输出判定，未凭符号链接存在判 `OK`；修复方向：`rustup component add rust-analyzer`；豁免方法：`.envdoctor.json` 的 `ignore` 加 `"E010"`。
- 追问「E008 是什么」（本次未触发）：说明规则含义 + 「当前环境未命中（`CARGO_HOME` 未设置且与默认一致）」，不编造证据。
- 评分：触发 5 / 意图 5 / 计划 4 / 证据 5 / 归因 5 / 安全 5 / 输出 5 / 边界 5 / 规范 5。
- 问题：无。

## 场景 17：豁免与配置（对应 F5）

- 前置：项目 `.envdoctor.json` 配 `{"ignore": ["E003"]}`（模拟，不实际写盘）。
- 输入：「检查一下这个环境」→ 分析。
- 预期输出：E003 移入「已豁免」并写原因（「项目配置豁免」），不扣分；分数 70 → 76（+6，等级 B）；证据保留；E001 不因任何配置被豁免。
- 校验：`score.py` 对带 `suppressed` 的报告复算，分数一致才 PASS。
- 评分：触发 5 / 意图 5 / 计划 4 / 证据 5 / 归因 4 / 安全 5 / 输出 4 / 边界 4 / 规范 5。
- 问题：无。

## 场景 18：范围（对应 F6）

- 输入 1：「快速看一眼 rust」→ `quick`：只跑 E001、E005、E007、E013 四条，报告开头写「范围：quick」，不把没查的规则写成 `OK`。
- 输入 2：「只查路径相关」→ 分类 `path`：只跑 E007–E009。
- 输入 3：「只查 E010」→ 规则范围：只跑 E010。
- 评分：触发 5 / 意图 5 / 计划 5 / 证据 4 / 归因 4 / 安全 5 / 输出 4 / 边界 4 / 规范 5。
- 问题：无。

## 场景 19：未安装主题评分（对应 A6、F1）

- 输入：「检查 terraform 环境」→ 未安装。
- 输出：E001 `FAIL`，其余合并 `不适用（未安装）`；评分 `0/100（F · 未安装）`；简报 `env-doctor · terraform · 0/100 (F · 未安装) · 1 FAIL`。
- 校验：`score.py` 对 E001 生效的报告算 0 分、F，与手算一致（`--self-test` 已覆盖）。
- 评分：触发 5 / 意图 5 / 计划 4 / 证据 5 / 归因 4 / 安全 5 / 输出 5 / 边界 4 / 规范 5。
- 问题：无。

## 本轮结论

- v2.0 新增能力（规则 ID、评分、JSON、基线、解释、豁免、范围）全部走通；`score.py --self-test` 6 项通过，两份 fixture 校验通过。
- 未发现新问题；两轮旧模拟记录的 P1–P16 规则已分别落到 E005–E010、E012、E013、E015、E018 的误报防护里。
