#!/usr/bin/env python3
"""env-doctor 确定性评分与报告校验。

用法：
  python3 scripts/score.py <report.json>                 # 校验报告并输出评分/等级/统计
  python3 scripts/score.py --baseline <prev.json> <report.json>   # 与基线对比
  python3 scripts/score.py --self-test                   # 跑内置自测

退出码：0 通过；1 报告不合规或自测失败。
只依赖 Python 标准库。评分公式固定：100 - 20*FAIL - 6*WARN，下限 0；
E001（缺失工具链）生效时记 0 分；豁免项与待确认项不扣分。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

SCHEMA_ID = "envdoctor.report.v1"
INTENTS = ("analyze", "install", "upgrade", "manage", "fix")
SCOPES = ("full", "quick", "project", "category", "rules")
STATUSES = ("OK", "WARN", "FAIL", "不适用")
CATEGORIES = ("install", "manager", "path", "build", "config", "project", "system", "consistency")

# 规则目录（与 references/rules.md 保持一致，validate.py 会交叉校验）
RULES: dict[str, tuple[str, str]] = {
    "E001": ("install", "FAIL"),
    "E002": ("install", "FAIL"),
    "E003": ("install", "WARN"),
    "E004": ("install", "WARN"),
    "E005": ("manager", "WARN"),
    "E006": ("manager", "WARN"),
    "E007": ("path", "FAIL"),
    "E008": ("path", "FAIL"),
    "E009": ("path", "WARN"),
    "E010": ("manager", "WARN"),
    "E011": ("build", "FAIL"),
    "E012": ("config", "WARN"),
    "E013": ("project", "FAIL"),
    "E014": ("system", "FAIL"),
    "E015": ("system", "WARN"),
    "E016": ("system", "FAIL"),
    "E017": ("consistency", "WARN"),
    "E018": ("build", "WARN"),
}

FAIL_PENALTY = 20
WARN_PENALTY = 6


def grade_for(score: int) -> str:
    if score >= 90:
        return "A"
    if score >= 75:
        return "B"
    if score >= 60:
        return "C"
    if score >= 40:
        return "D"
    return "F"


def effective_findings(data: dict) -> list[dict]:
    """去掉豁免项后的计分 findings。"""
    suppressed_rules = {s.get("rule") for s in data.get("suppressed", []) if isinstance(s, dict)}
    out = []
    for f in data.get("findings", []):
        if not isinstance(f, dict):
            continue
        if f.get("suppressed") is True or f.get("rule") in suppressed_rules:
            continue
        out.append(f)
    return out


def compute_score(data: dict) -> tuple[int, str]:
    eff = effective_findings(data)
    fails = sum(1 for f in eff if f.get("status") == "FAIL")
    warns = sum(1 for f in eff if f.get("status") == "WARN")
    if any(f.get("rule") == "E001" and f.get("status") == "FAIL" for f in eff):
        return 0, "F"
    score = max(0, min(100, 100 - FAIL_PENALTY * fails - WARN_PENALTY * warns))
    return score, grade_for(score)


def compute_summary(data: dict) -> dict:
    eff = effective_findings(data)
    suppressed = sum(1 for f in data.get("findings", []) if isinstance(f, dict) and f not in eff)
    return {
        "fail": sum(1 for f in eff if f.get("status") == "FAIL"),
        "warn": sum(1 for f in eff if f.get("status") == "WARN"),
        "ok": sum(1 for f in eff if f.get("status") == "OK"),
        "na": sum(1 for f in eff if f.get("status") == "不适用"),
        "suppressed": suppressed,
        "unknown": len(data.get("unknown", [])),
    }


def validate_report(data: object) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["报告必须是 JSON 对象"]

    required = ["schema", "topic", "intent", "generatedAt", "scope", "baseline", "score", "grade", "summary", "findings"]
    for key in required:
        if key not in data:
            errors.append(f"缺少字段：{key}")
    if errors:
        return errors

    if data["schema"] != SCHEMA_ID:
        errors.append(f"schema 必须是 {SCHEMA_ID}")
    if not isinstance(data["topic"], str) or not data["topic"].strip():
        errors.append("topic 必须是非空字符串")
    if data["intent"] not in INTENTS:
        errors.append(f"intent 非法：{data['intent']}")
    if data["scope"] not in SCOPES:
        errors.append(f"scope 非法：{data['scope']}")
    baseline = data["baseline"]
    if not isinstance(baseline, dict) or not baseline.get("os") or not baseline.get("arch"):
        errors.append("baseline 必须包含 os 与 arch")

    findings = data["findings"]
    if not isinstance(findings, list):
        errors.append("findings 必须是数组")
        return errors
    for i, f in enumerate(findings):
        where = f"findings[{i}]"
        if not isinstance(f, dict):
            errors.append(f"{where} 必须是对象")
            continue
        for key in ("rule", "category", "status", "title", "evidence"):
            if key not in f:
                errors.append(f"{where} 缺少字段：{key}")
        rule = f.get("rule")
        if rule not in RULES:
            errors.append(f"{where} 规则 ID 不在目录中：{rule}")
        else:
            cat, _ = RULES[rule]
            if f.get("category") != cat:
                errors.append(f"{where} 分类与规则目录不符：{rule} 应为 {cat}")
        if f.get("status") not in STATUSES:
            errors.append(f"{where} 状态非法：{f.get('status')}")
        if not isinstance(f.get("title"), str) or not f.get("title", "").strip():
            errors.append(f"{where} title 必须是非空字符串")
        ev = f.get("evidence")
        if not isinstance(ev, list):
            errors.append(f"{where} evidence 必须是数组")
            ev = []
        for j, e in enumerate(ev):
            if not isinstance(e, dict) or not e.get("cmd") or "out" not in e:
                errors.append(f"{where}.evidence[{j}] 必须是 {{cmd, out}}")
        if f.get("status") in ("FAIL", "WARN") and not f.get("suppressed") and not any(
            isinstance(e, dict) and e.get("cmd") for e in ev
        ):
            errors.append(f"{where} 为 {f.get('status')} 但缺少证据命令")

    for section in ("suppressed", "unknown"):
        for i, item in enumerate(data.get(section, []) or []):
            if not isinstance(item, dict) or item.get("rule") not in RULES or not item.get("reason"):
                errors.append(f"{section}[{i}] 必须是 {{rule, reason}} 且规则在目录中")

    expected_score, expected_grade = compute_score(data)
    if data["score"] != expected_score:
        errors.append(f"score 不符：报告写 {data['score']}，按公式应为 {expected_score}")
    if data["grade"] != expected_grade:
        errors.append(f"grade 不符：报告写 {data['grade']}，按公式应为 {expected_grade}")

    expected_summary = compute_summary(data)
    summary = data["summary"]
    if not isinstance(summary, dict):
        errors.append("summary 必须是对象")
    else:
        for key, val in expected_summary.items():
            if summary.get(key) != val:
                errors.append(f"summary.{key} 不符：报告写 {summary.get(key)}，实际应为 {val}")
    return errors


def diff_reports(prev: dict, cur: dict) -> dict:
    def keyed(report: dict) -> dict[tuple[str, str], str]:
        return {
            (f.get("rule", ""), f.get("title", "")): f.get("status", "")
            for f in effective_findings(report)
        }

    p, c = keyed(prev), keyed(cur)
    added = [k for k, s in c.items() if s in ("FAIL", "WARN") and (k not in p or p[k] not in ("FAIL", "WARN"))]
    fixed = [k for k, s in p.items() if s in ("FAIL", "WARN") and (k not in c or c[k] not in ("FAIL", "WARN"))]
    changed = [k for k in c if k in p and p[k] != c[k] and k not in added and k not in fixed]
    return {
        "score_before": prev.get("score"),
        "score_after": cur.get("score"),
        "delta": (cur.get("score") or 0) - (prev.get("score") or 0),
        "added": added,
        "fixed": fixed,
        "changed": changed,
    }


def render_diff(diff: dict) -> str:
    lines = [
        "== 基线对比 ==",
        f"分数：{diff['score_before']} → {diff['score_after']}（{diff['delta']:+d}）",
        f"新增问题：{len(diff['added'])}",
    ]
    for rule, title in diff["added"]:
        lines.append(f"  + {rule} {title}")
    lines.append(f"已修复：{len(diff['fixed'])}")
    for rule, title in diff["fixed"]:
        lines.append(f"  - {rule} {title}")
    lines.append(f"状态变化：{len(diff['changed'])}")
    for rule, title in diff["changed"]:
        lines.append(f"  ~ {rule} {title}")
    return "\n".join(lines)


def load_json(path: str) -> object:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def self_test() -> int:
    base = {
        "schema": SCHEMA_ID,
        "topic": "demo",
        "intent": "analyze",
        "generatedAt": "2026-01-01T00:00:00+08:00",
        "scope": "full",
        "baseline": {"os": "Darwin", "arch": "x86_64"},
        "findings": [],
    }

    def report(statuses: list[str], score: int, grade: str, rules: list[str] | None = None, **extra) -> dict:
        d = json.loads(json.dumps(base))
        d.update(extra)
        rules = rules or [f"E{i:03d}" for i in range(1, 1 + len(statuses))]
        d["findings"] = [
            {
                "rule": r,
                "category": RULES[r][0],
                "status": s,
                "title": f"t-{r}",
                "evidence": [{"cmd": "cmd", "out": "out"}],
            }
            for r, s in zip(rules, statuses)
        ]
        eff = effective_findings(d)
        d["score"] = score
        d["grade"] = grade
        d["summary"] = {
            "fail": sum(1 for f in eff if f["status"] == "FAIL"),
            "warn": sum(1 for f in eff if f["status"] == "WARN"),
            "ok": sum(1 for f in eff if f["status"] == "OK"),
            "na": sum(1 for f in eff if f["status"] == "不适用"),
            "suppressed": sum(1 for f in d["findings"] if f not in eff),
            "unknown": len(d.get("unknown", [])),
        }
        return d

    cases = [
        ("全 OK = 100 A", report(["OK"] * 3, 100, "A")),
        ("1 FAIL + 2 WARN = 68 C", report(["FAIL", "WARN", "WARN"], 68, "C", rules=["E002", "E003", "E004"])),
        ("E001 生效 = 0 F", report(["FAIL"], 0, "F")),
        ("4 WARN = 76 B", report(["WARN"] * 4, 76, "B")),
    ]
    failures = 0
    for name, rep in cases:
        errs = validate_report(rep)
        if errs:
            failures += 1
            print(f"SELFTEST FAIL: {name}: {errs}")
        else:
            print(f"SELFTEST PASS: {name}")

    bad = report(["FAIL"], 100, "A")
    if not validate_report(bad):
        failures += 1
        print("SELFTEST FAIL: 分数被篡改时应报错")

    suppressed = report(["OK", "WARN"], 100, "A", suppressed=[{"rule": "E002", "reason": "已知"}])
    suppressed["findings"][1]["suppressed"] = True
    suppressed["summary"]["suppressed"] = 1
    if validate_report(suppressed):
        failures += 1
        print(f"SELFTEST FAIL: 豁免后应 100 分: {validate_report(suppressed)}")
    else:
        print("SELFTEST PASS: 豁免项不扣分")

    prev = report(["WARN", "WARN"], 88, "B")
    cur = report(["WARN"], 94, "A")
    d = diff_reports(prev, cur)
    if d["delta"] != 6 or len(d["fixed"]) != 1:
        failures += 1
        print(f"SELFTEST FAIL: 基线对比异常: {d}")
    else:
        print("SELFTEST PASS: 基线对比")
    return 1 if failures else 0


def main(argv: list[str]) -> int:
    args = argv[1:]
    if not args:
        print(__doc__.strip())
        return 1
    if args[0] == "--self-test":
        return self_test()
    if args[0] == "--baseline":
        if len(args) != 3:
            print("用法：score.py --baseline <prev.json> <report.json>")
            return 1
        prev, cur = load_json(args[1]), load_json(args[2])
        for name, rep in (("prev", prev), ("report", cur)):
            errs = validate_report(rep)
            if errs:
                for e in errs:
                    print(f"FAIL[{name}]: {e}")
                return 1
        print(render_diff(diff_reports(prev, cur)))
        return 0
    if args[0].startswith("-"):
        print(f"未知参数：{args[0]}")
        return 1
    data = load_json(args[0])
    errors = validate_report(data)
    if errors:
        for e in errors:
            print(f"FAIL: {e}")
        print(f"-- {len(errors)} failed --")
        return 1
    score, grade = compute_score(data)
    s = compute_summary(data)
    print(f"PASS: {data['topic']} · {score}/100 ({grade}) · FAIL {s['fail']} · WARN {s['warn']} · OK {s['ok']} · 不适用 {s['na']} · 豁免 {s['suppressed']} · 待确认 {s['unknown']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
