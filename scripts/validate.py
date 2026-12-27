#!/usr/bin/env python3
"""env-doctor 仓库自检：Agent Skills 规范 + 本仓库约定。

用法：python3 scripts/validate.py [--root DIR]
退出码：0 全部通过；1 存在不合规项。
只依赖 Python 标准库。
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
REF_RE = re.compile(r"(?:references|scripts|evals|assets|examples)/[A-Za-z0-9._/-]+")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
# SKILL.md 正文里不允许出现具体主题的专属工具/命令，检查项必须由模型现场规划
TOPIC_TOKENS = [
    "java", "javac", "jdk", "jre", "rust", "rustup", "cargo", "rustc",
    "node.js", "npm", "pnpm", "yarn", "python", "pip", "poetry", "mvn",
    "gradle", "sdkman", "nvm", "pyenv", "golang", "kubectl", "docker",
    "brew install", "apt install", "winget", "scoop",
]
PLACEHOLDERS = ["TODO", "TBD", "FIXME", "lorem ipsum", "<待补>"]

failures: list[str] = []
passes: list[str] = []


def ok(msg: str) -> None:
    passes.append(msg)


def fail(msg: str) -> None:
    failures.append(msg)


def estimate_tokens(text: str) -> int:
    cjk = len(CJK_RE.findall(text))
    words = len(re.findall(r"[A-Za-z0-9_./:-]+", text))
    return int(cjk + words * 1.3)


def parse_frontmatter(text: str) -> tuple[dict[str, str], str, list[str]]:
    errors: list[str] = []
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text, ["SKILL.md 首行必须是 ---"]
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return {}, text, ["frontmatter 缺少结束的 ---"]
    fm: dict[str, str] = {}
    for raw in lines[1:end]:
        if not raw.strip() or raw.startswith((" ", "\t")) or raw.lstrip().startswith("#"):
            continue
        if ":" not in raw:
            errors.append(f"frontmatter 无法解析的行: {raw!r}")
            continue
        key, value = raw.split(":", 1)
        fm[key.strip()] = value.strip().strip('"').strip("'")
    body = "\n".join(lines[end + 1 :])
    return fm, body, errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    args = parser.parse_args()
    root = Path(args.root).resolve()
    skill_dir = root
    skill_file = root / "SKILL.md"

    if not skill_file.is_file():
        print("FAIL: 缺少 SKILL.md")
        return 1
    text = skill_file.read_text(encoding="utf-8")
    fm, body, fm_errors = parse_frontmatter(text)
    for e in fm_errors:
        fail(e)
    if not fm_errors:
        ok("frontmatter 结构合法")

    allowed_keys = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
    unknown = sorted(set(fm) - allowed_keys)
    if unknown:
        fail(f"frontmatter 含未知字段：{', '.join(unknown)}")
    else:
        ok("frontmatter 无未知字段")

    # ---- name ----
    name = fm.get("name", "")
    if not name:
        fail("缺少 name")
    else:
        if len(name) > 64:
            fail(f"name 超过 64 字符（{len(name)}）")
        if not NAME_RE.match(name):
            fail(f"name 不是小写 kebab-case：{name}")
        if name != skill_dir.name:
            fail(f"name 与目录名不一致：{name} != {skill_dir.name}")
        else:
            ok(f"name 合法且与目录名一致（{name}）")

    # ---- description ----
    desc = fm.get("description", "")
    if not desc:
        fail("缺少 description")
    else:
        if not (1 <= len(desc) <= 1024):
            fail(f"description 长度越界（{len(desc)}，应在 1–1024）")
        else:
            ok(f"description 长度合法（{len(desc)} 字符）")
        if not re.search(r"(当用户|使用|Use when|use when)", desc):
            fail("description 缺少使用时机（如「当用户…时使用」）")
        else:
            ok("description 包含使用时机")

    # ---- compatibility（可选，若存在则 ≤500 字符）----
    compat = fm.get("compatibility", "")
    if compat and len(compat) > 500:
        fail(f"compatibility 超过 500 字符（{len(compat)}）")
    elif compat:
        ok(f"compatibility 长度合法（{len(compat)} 字符）")

    # ---- metadata ----
    meta_version = ""
    for raw in text.splitlines():
        m = re.match(r"^\s+version:\s*[\"']?([^\"']+)[\"']?\s*$", raw)
        if m:
            meta_version = m.group(1)
            break
    if not meta_version:
        fail("metadata.version 缺失")
    else:
        ok(f"metadata.version = {meta_version}")

    # ---- body budget ----
    body_lines = len(body.splitlines())
    if body_lines > 500:
        fail(f"SKILL.md 正文超过 500 行（{body_lines}）")
    else:
        ok(f"SKILL.md 正文 {body_lines} 行（上限 500）")
    body_tokens = estimate_tokens(body)
    if body_tokens > 5000:
        fail(f"SKILL.md 正文估算 {body_tokens} tokens，超过 5000")
    else:
        ok(f"SKILL.md 正文估算 {body_tokens} tokens（建议 < 5000）")

    # ---- file references ----
    refs = sorted(set(REF_RE.findall(body)))
    for ref in refs:
        if ref.endswith("/"):
            continue
        target = root / ref
        if not target.is_file():
            fail(f"引用了不存在的文件：{ref}")
        elif target.stat().st_size == 0:
            fail(f"引用的文件为空：{ref}")
        else:
            ok(f"引用存在：{ref}")
        depth = len(Path(ref).parts)
        if depth > 2:
            fail(f"引用层级过深（应不超过一层）：{ref}")

    for d in ("references", "scripts", "evals"):
        folder = root / d
        if not folder.is_dir():
            continue
        for f in sorted(folder.iterdir()):
            if f.is_file() and d == "references" and f.name not in body:
                fail(f"references/{f.name} 未被 SKILL.md 引用（孤立文件）")

    # ---- 主题无关性：SKILL.md 正文与规则目录不得写死具体工具链 ----
    topic_targets = [("SKILL.md 正文", body)]
    rules_path = root / "references" / "rules.md"
    if rules_path.is_file():
        topic_targets.append(("references/rules.md", rules_path.read_text(encoding="utf-8")))
    topic_ok = True
    for label, content in topic_targets:
        lower = content.lower()
        hits = [
            tok
            for tok in TOPIC_TOKENS
            if re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", lower)
        ]
        if hits:
            topic_ok = False
            fail(f"{label} 出现主题专属词（检查项应由模型现场规划）：{', '.join(hits)}")
    if topic_ok:
        ok(f"SKILL.md 正文与 {len(topic_targets) - 1} 个 references 文件均未写死具体工具链")

    # ---- 占位符 ----
    for ph in PLACEHOLDERS:
        if ph.lower() in text.lower():
            fail(f"SKILL.md 含占位符：{ph}")

    # ---- 必需文件 ----
    required = [
        "README.md",
        "references/rules.md",
        "references/playbooks.md",
        "references/planning.md",
        "references/report.md",
        "references/safety.md",
        "assets/report.schema.json",
        "scripts/score.py",
        "evals/cases.md",
    ]
    for rel in required:
        p = root / rel
        if not p.is_file() or p.stat().st_size == 0:
            fail(f"缺少必需文件：{rel}")
        else:
            ok(f"必需文件存在：{rel}")

    # ---- Markdown 相对链接 ----
    md_files = [root / "README.md", root / "SKILL.md"]
    for d in ("references", "evals", "evals/runs"):
        if (root / d).is_dir():
            md_files.extend(sorted((root / d).glob("*.md")))
    link_re = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
    checked_links = 0
    for md in md_files:
        if not md.is_file():
            continue
        for target in link_re.findall(md.read_text(encoding="utf-8")):
            target = target.strip().split()[0]
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path_part = target.split("#", 1)[0]
            if not path_part:
                continue
            checked_links += 1
            if not (md.parent / path_part).exists():
                fail(f"{md.relative_to(root)} 的链接指向不存在的路径：{target}")
    ok(f"Markdown 相对链接检查 {checked_links} 条")

    # ---- references 行数预算 ----
    for rel in ("references/rules.md", "references/playbooks.md", "references/planning.md", "references/report.md", "references/safety.md"):
        p = root / rel
        if p.is_file():
            n = len(p.read_text(encoding="utf-8").splitlines())
            if n > 400:
                fail(f"{rel} 超过 400 行（{n}）")
            else:
                ok(f"{rel} {n} 行")

    # ---- evals/runs 运行记录（本地过程记录，不入库；存在时才校验）----
    runs_dir = root / "evals" / "runs"
    cases_file = root / "evals" / "cases.md"
    case_ids = set()
    if cases_file.is_file():
        case_ids = set(re.findall(r"^\|\s*([A-F]\d+)\b", cases_file.read_text(encoding="utf-8"), flags=re.M))
    if not runs_dir.is_dir():
        ok("evals/runs/ 不存在（本地过程记录，不入库），跳过运行记录校验")
    else:
        run_files = sorted(p for p in runs_dir.glob("*.md") if p.is_file() and p.name != "INDEX.md")
        if not run_files:
            fail("evals/runs/ 下没有运行记录（除 INDEX.md 外的 *.md）")
        else:
            ok(f"evals/runs/ 有 {len(run_files)} 份运行记录")
        for rf in run_files:
            rt = rf.read_text(encoding="utf-8")
            for kw in ("评分", "问题"):
                if kw not in rt:
                    fail(f"{rf.relative_to(root)} 缺少「{kw}」段落")
            for cid in sorted(set(re.findall(r"(?<![A-Za-z0-9])([A-DF]\d{1,2}|E\d)(?![A-Za-z0-9])", rt))):
                if case_ids and cid not in case_ids:
                    fail(f"{rf.relative_to(root)} 引用了不存在的用例编号：{cid}")
        index_file = runs_dir / "INDEX.md"
        if not index_file.is_file():
            fail("缺少 evals/runs/INDEX.md（覆盖矩阵）")
        else:
            idx = index_file.read_text(encoding="utf-8")
            missing = sorted(c for c in case_ids if not re.search(rf"^\|\s*{c}\s*\|", idx, flags=re.M))
            if missing:
                fail(f"evals/runs/INDEX.md 未覆盖用例：{', '.join(missing)}")
            else:
                ok(f"evals/runs/INDEX.md 覆盖全部 {len(case_ids)} 条用例")

    # ---- 规则目录一致性：rules.md / SKILL.md / score.py / schema ----
    score_py = root / "scripts" / "score.py"
    rules_md = root / "references" / "rules.md"
    score_mod = None
    if score_py.is_file():
        spec = importlib.util.spec_from_file_location("envdoctor_score", score_py)
        if spec and spec.loader:
            score_mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(score_mod)
    if score_mod is None:
        fail("无法加载 scripts/score.py")
    else:
        ok(f"score.py 加载成功，规则目录 {len(score_mod.RULES)} 条")

    if rules_md.is_file():
        rules_text = rules_md.read_text(encoding="utf-8")
        overview: dict[str, tuple[str, str]] = {}
        for m in re.finditer(r"^\|\s*(E\d{3})\s*\|\s*[^|]+\|\s*([a-z]+)\s*\|\s*(FAIL|WARN)\s*\|", rules_text, flags=re.M):
            overview[m.group(1)] = (m.group(2), m.group(3))
        details: dict[str, tuple[str, str]] = {}
        current_cat = ""
        current_id = ""
        for line in rules_text.splitlines():
            cm = re.match(r"^### \d+\.\s+([a-z]+)\s", line)
            if cm:
                current_cat = cm.group(1)
                continue
            dm = re.match(r"^####\s+(E\d{3})\s", line)
            if dm:
                current_id = dm.group(1)
                continue
            vm = re.match(r"^- 默认：(FAIL|WARN)", line)
            if vm and current_id:
                details[current_id] = (current_cat, vm.group(1))
                current_id = ""
        if overview != details:
            fail(f"rules.md 总览表与详细条目不匹配：总览 {len(overview)} 条，详情 {len(details)} 条")
        elif score_mod and overview != score_mod.RULES:
            diff = sorted(set(overview) ^ set(score_mod.RULES)) or [
                k for k in overview if overview[k] != score_mod.RULES.get(k)
            ]
            fail(f"rules.md 与 score.py 规则目录不一致：{', '.join(diff)}")
        else:
            ok(f"rules.md 总览、详情与 score.py 规则目录一致（{len(overview)} 条）")

        skill_rules: dict[str, tuple[str, str]] = {}
        for m in re.finditer(r"^\|\s*(E\d{3})\s*\|\s*[^|]+\|\s*([a-z]+)\s*\|\s*(FAIL|WARN)\s*\|", body, flags=re.M):
            skill_rules[m.group(1)] = (m.group(2), m.group(3))
        if score_mod and skill_rules != score_mod.RULES:
            fail("SKILL.md 规则表与 score.py 规则目录不一致")
        elif skill_rules:
            ok(f"SKILL.md 规则表与规则目录一致（{len(skill_rules)} 条）")
        else:
            fail("SKILL.md 缺少规则目录表")

    schema_file = root / "assets" / "report.schema.json"
    if schema_file.is_file():
        try:
            schema = json.loads(schema_file.read_text(encoding="utf-8"))
            props = schema.get("properties", {})
            if props.get("schema", {}).get("const") != "envdoctor.report.v1":
                fail("report.schema.json 的 schema.const 不是 envdoctor.report.v1")
            else:
                ok("report.schema.json 是合法 JSON 且 schema 标识正确")
        except json.JSONDecodeError as exc:
            fail(f"report.schema.json 不是合法 JSON：{exc}")

    if score_mod is not None:
        # 评分脚本自测
        proc = subprocess.run(
            [sys.executable, str(score_py), "--self-test"],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            fail(f"score.py --self-test 失败：{proc.stdout.strip()[:200]}")
        else:
            ok("score.py --self-test 全部通过")

        # fixtures 校验：evals/fixtures/*.json（本地样例，不入库；存在时才校验）
        fixtures_dir = root / "evals" / "fixtures"
        if not fixtures_dir.is_dir():
            ok("evals/fixtures/ 不存在（本地样例，不入库），跳过 fixtures 校验")
        else:
            fixtures = sorted(fixtures_dir.glob("*.json"))
            if not fixtures:
                fail("evals/fixtures/ 下没有 JSON 报告样例")
            else:
                bad = 0
                for fx in fixtures:
                    try:
                        data = json.loads(fx.read_text(encoding="utf-8"))
                    except json.JSONDecodeError as exc:
                        fail(f"{fx.relative_to(root)} 不是合法 JSON：{exc}")
                        bad += 1
                        continue
                    errs = score_mod.validate_report(data)
                    for e in errs:
                        fail(f"{fx.relative_to(root)}：{e}")
                        bad += 1
                if bad == 0:
                    ok(f"evals/fixtures/ {len(fixtures)} 份 JSON 报告通过 score.py 校验")

    print("== env-doctor validate ==")
    for m in passes:
        print(f"PASS: {m}")
    for m in failures:
        print(f"FAIL: {m}")
    print(f"-- {len(passes)} passed, {len(failures)} failed --")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
