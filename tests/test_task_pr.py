"""驗收契約：task-pr skill（來源：PlanningStation PS-19 送審，2026-12-15）。

需求：
- 不拿 dev 分支直接開 PR，一律切固定快照分支 pr/<名稱>（dev 可繼續前進）。
- push 前做資安掃描；push 要使用者明說。
- 遠端有 PR 功能（GitHub／GitLab）→ gh／glab；沒有（檔案伺服器、裸 repo）→ Gmail 草稿＋Google Chat 文字。
- 信件只建草稿、不代寄；不合併 PR、不動目標分支。
- 設定範本有「PR 目標分支」「PR 通知方式」；README、plugin.json 登記 task-pr。

執行：python -m pytest -q -p no:cacheprovider tests/
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "task-workflow"
SKILL = PLUGIN / "skills" / "task-pr" / "SKILL.md"
TEMPLATE = PLUGIN / "templates" / "CLAUDE.md.section"


def _text():
    return SKILL.read_text(encoding="utf-8")


def _frontmatter():
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", _text(), re.S)
    assert m, "SKILL.md 缺 YAML frontmatter"
    return m.group(1)


def test_skill_exists_with_name_and_version():
    fm = _frontmatter()
    assert re.search(r"^name:\s*task-pr\s*$", fm, re.M)
    assert re.search(r'version:\s*"\d+\.\d+\.\d+"', fm)
    assert "description:" in fm


def test_description_has_triggers():
    fm = _frontmatter()
    for trigger in ["開 PR", "送審", "/task-pr"]:
        assert trigger in fm, f"description 缺觸發詞 {trigger}"


def test_snapshot_branch_rule():
    t = _text()
    assert "pr/<名稱>" in t
    assert re.search(r"git branch pr/<名稱> <commit>", t)
    assert "不拿 dev 分支直接開 PR" in t


def test_push_requires_user_and_security_scan_first():
    t = _text()
    assert "push 要使用者明說" in t
    assert "資安掃描" in t
    scan = t.index("## 步驟 4")
    push = t.index("## 步驟 5")
    assert scan < push, "資安掃描必須在 push 之前"
    assert "git ls-remote" in t


def test_platform_and_no_platform_paths():
    t = _text()
    assert "gh pr create" in t and "glab" in t
    assert "create_draft" in t
    assert "Google Chat" in t


def test_never_sends_or_merges():
    t = _text()
    assert "不用 `send_message` 代寄" in t
    assert "不合併 PR" in t


def test_template_has_pr_settings():
    tpl = TEMPLATE.read_text(encoding="utf-8")
    assert "- PR 目標分支：" in tpl
    assert "- PR 通知方式：" in tpl


def test_registered_in_readme_and_plugin_json():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "| skill | `task-pr` |" in readme
    pj = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    assert "task-pr" in pj["description"]
    major, minor, _ = (int(x) for x in pj["version"].split("."))
    assert (major, minor) >= (1, 13)
