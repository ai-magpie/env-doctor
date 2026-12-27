#!/usr/bin/env python3
"""env-doctor 仓库自检：Agent Skills 规范 + 本仓库约定。

用法：python3 scripts/validate.py [--root DIR]
退出码：0 全部通过；1 存在不合规项。
只依赖 Python 标准库。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
REF_RE = re.compile(r"(?:references|scripts|evals|examples)/[A-Za-z0-9._/-]+")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
# SKILL.md 正文与 checks.md 里不允许出现具体主题的专属工具/命令，检查项必须由模型现场规划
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

    compat = fm.get("compatibility", "")
    if compat and len(compat) > 500:
        fail(f"compatibility 超过 500 字符（{len(compat)}）")
    elif compat:
        ok(f"compatibility 长度合法（{len(compat)} 字符）")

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
        if len(Path(ref).parts) > 2:
            fail(f"引用层级过深（应不超过一层）：{ref}")

    ref_dir = root / "references"
    if ref_dir.is_dir():
        for f in sorted(ref_dir.iterdir()):
            if f.is_file() and f.name not in body:
                fail(f"references/{f.name} 未被 SKILL.md 引用（孤立文件）")

    # 主题无关性：SKILL.md 正文与 checks.md 不得写死具体工具链
    topic_targets = [("SKILL.md 正文", body)]
    checks_md = root / "references" / "checks.md"
    if checks_md.is_file():
        topic_targets.append(("references/checks.md", checks_md.read_text(encoding="utf-8")))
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
        ok("SKILL.md 正文与 checks.md 均未写死具体工具链")

    for ph in PLACEHOLDERS:
        if ph.lower() in text.lower():
            fail(f"SKILL.md 含占位符：{ph}")

    required = [
        "README.md",
        "references/checks.md",
        "references/playbooks.md",
        "references/report.md",
        "references/safety.md",
        "evals/cases.md",
    ]
    for rel in required:
        p = root / rel
        if not p.is_file() or p.stat().st_size == 0:
            fail(f"缺少必需文件：{rel}")
        else:
            ok(f"必需文件存在：{rel}")

    examples_dir = root / "examples"
    examples = sorted(examples_dir.glob("*.md")) if examples_dir.is_dir() else []
    if len(examples) < 2:
        fail("examples/ 至少需要 2 份样例")
    else:
        ok(f"examples/ 有 {len(examples)} 份样例")

    # 仓库配置文件
    repo_config = [
        ".editorconfig",
        ".gitattributes",
        ".gitignore",
        ".markdownlint.json",
        ".prettierrc.json",
        "pyproject.toml",
        "Makefile",
        "SECURITY.md",
        "CONTRIBUTING.md",
        "AGENTS.md",
        ".github/workflows/validate.yml",
        ".github/dependabot.yml",
    ]
    missing_config = [rel for rel in repo_config if not (root / rel).is_file()]
    if missing_config:
        fail(f"缺少仓库配置文件：{', '.join(missing_config)}")
    else:
        ok(f"仓库配置文件齐全（{len(repo_config)} 个）")

    # Markdown 相对链接
    md_files = [root / "README.md", root / "SKILL.md"]
    for d in ("references", "evals", "examples"):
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

    for rel in ("references/checks.md", "references/playbooks.md", "references/report.md", "references/safety.md"):
        p = root / rel
        if p.is_file():
            n = len(p.read_text(encoding="utf-8").splitlines())
            if n > 400:
                fail(f"{rel} 超过 400 行（{n}）")
            else:
                ok(f"{rel} {n} 行")

    print("== env-doctor validate ==")
    for m in passes:
        print(f"PASS: {m}")
    for m in failures:
        print(f"FAIL: {m}")
    print(f"-- {len(passes)} passed, {len(failures)} failed --")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
