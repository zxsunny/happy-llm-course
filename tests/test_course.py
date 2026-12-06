#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""课程站静态检查。

运行：
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import html
import json
import os
import pathlib
import re
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
BOOK = ROOT / "课本"


class GovernanceTests(unittest.TestCase):
    def test_required_governance_files_exist(self):
        required = ["AGENTS.md", "RULES.md", "MEMORY.md", "STUDY_PLAN.md", "opencode.json"]
        for name in required:
            self.assertTrue((ROOT / name).is_file(), f"缺少 {name}")
        logs = list((ROOT / "工作日志").glob("*.md"))
        self.assertTrue(logs, "缺少 工作日志/*.md")

    def test_agents_md_contains_global_rules(self):
        text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        for phrase in [
            "来源有依据",
            "严禁编造",
            "假设数据",
            "AGENTS.md",
            "RULES.md",
            "MEMORY.md",
            "工作日志",
            "commit",
            "测试",
        ]:
            self.assertIn(phrase, text, f"AGENTS.md 缺少关键规则：{phrase}")

    def test_opencode_loads_agents_and_rules(self):
        data = json.loads((ROOT / "opencode.json").read_text(encoding="utf-8"))
        instructions = data.get("instructions", [])
        self.assertIn("AGENTS.md", instructions)
        self.assertIn("RULES.md", instructions)

    def test_memory_has_verified_baseline(self):
        text = (ROOT / "MEMORY.md").read_text(encoding="utf-8")
        self.assertIn("1e0b3a1e6f8936b8ba4bbd0673e8e2227d196c96", text)
        self.assertIn("8899", text)


class BookTests(unittest.TestCase):
    EXPECTED = ["index", "c00", "c01", "c02", "c03", "c04", "c05", "c06", "c07",
                "c08", "c09", "c10", "c11", "c12", "c13", "c14", "c15", "c16",
                "cx1", "cx2", "cx3", "cx4", "cx5", "cx6", "cx7"]

    def test_expected_pages_exist(self):
        for page_id in self.EXPECTED:
            path = BOOK / f"{page_id}.html"
            self.assertTrue(path.is_file(), f"缺少页面 {path.name}")

    def test_no_template_tokens(self):
        token = re.compile(r"HAPPYLLM(?:MATH|CODE)TOKEN\d+END")
        for page in BOOK.glob("*.html"):
            text = page.read_text(encoding="utf-8")
            self.assertIsNone(token.search(text), f"{page.name} 有模板残留 token")

    def test_local_links_exist(self):
        for page in BOOK.glob("*.html"):
            text = page.read_text(encoding="utf-8")
            # 只检查正文 HTML 属性，跳过 <script>/<style> 里的模板字符串
            text = re.sub(r"(?is)<(script|style)\b.*?</\1>", "", text)
            for match in re.finditer(r'(?:href|src)=["\']([^"\']+)["\']', text):
                value = html.unescape(match.group(1))
                if re.match(r"^(https?:|data:|mailto:|#|//|javascript:)", value):
                    continue
                target = (page.parent / value.split("#")[0]).resolve()
                self.assertTrue(target.exists(), f"{page.name} 引用了不存在的 {value}")

    def test_google_theme_and_typography(self):
        text = (BOOK / "c03.html").read_text(encoding="utf-8")
        self.assertIn("#1a73e8", text)
        self.assertIn(".article-body p{font-size:22px}", text)
        self.assertIn(".nav-item{font-size:17px}", text)

    def test_jupyter_marker(self):
        marker = BOOK / ".jupyter-url"
        self.assertTrue(marker.is_file(), "缺少 课本/.jupyter-url")
        self.assertRegex(marker.read_text(encoding="utf-8").strip(), r"^http://localhost:\d+$")

    def test_recall_box_on_content_pages(self):
        for page_id in ["c00", "c03", "c11", "cx1"]:
            text = (BOOK / f"{page_id}.html").read_text(encoding="utf-8")
            self.assertIn('class="recall-box"', text, f"{page_id}.html 缺少闭卷回忆框")
        for page_id in ["c12", "c13", "c14", "c15", "c16"]:
            text = (BOOK / f"{page_id}.html").read_text(encoding="utf-8")
            self.assertNotIn('class="recall-box"', text, f"{page_id}.html 不应有闭卷回忆框")

    def test_method_and_checklist_pages(self):
        method = (BOOK / "c15.html").read_text(encoding="utf-8")
        self.assertIn("学习方法", method)
        self.assertIn("D1 / D3 / D7", method)
        checklist = (BOOK / "c16.html").read_text(encoding="utf-8")
        self.assertIn("代码验收清单", checklist)
        self.assertIn("RMSNorm", checklist)
        self.assertIn("GRPO", checklist)
        self.assertIn("ReTool", checklist)

    def test_error_book_template_exists(self):
        note = ROOT / "笔记" / "错题本.md"
        self.assertTrue(note.is_file(), "缺少 笔记/错题本.md")
        text = note.read_text(encoding="utf-8")
        self.assertIn("D1", text)
        self.assertIn("修正", text)


class ScriptTests(unittest.TestCase):
    def test_scripts_are_executable_and_valid(self):
        for name in ["开始学习.command", "停止学习.command"]:
            path = ROOT / name
            self.assertTrue(path.is_file(), f"缺少 {name}")
            self.assertTrue(os.access(path, os.X_OK), f"{name} 不可执行")
            result = subprocess.run(["bash", "-n", str(path)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, f"{name} 语法错误：{result.stderr}")

    def test_start_uses_dedicated_port(self):
        text = (ROOT / "开始学习.command").read_text(encoding="utf-8")
        self.assertIn("PORT=8899", text)
        self.assertIn("HAPPYLLM_JUPYTER_URL", (ROOT / "工具" / "生成课本.py").read_text(encoding="utf-8"))


class DesktopAppTests(unittest.TestCase):
    APP = pathlib.Path.home() / "Desktop" / "Happy-LLM 学习助手.app"

    def test_desktop_app_if_present(self):
        if not self.APP.exists():
            self.skipTest("桌面快捷方式不存在（可选）")
        self.assertTrue((self.APP / "Contents" / "Info.plist").is_file())
        launcher = self.APP / "Contents" / "MacOS" / "launcher"
        self.assertTrue(launcher.is_file())
        self.assertTrue(os.access(launcher, os.X_OK), "launcher 不可执行")
        self.assertTrue((self.APP / "Contents" / "Resources" / "appicon.icns").is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
