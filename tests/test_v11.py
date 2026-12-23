import json, os, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from skillcore.core import (SkillLibrary, Skill, BUILTIN_TEMPLATES, NEW_TEMPLATES_V11,
                            validate_package, parse_skill_md)

ROOT = Path(__file__).parent.parent

def make_pkg(base, name="demo-skill", version="1.0.0", desc="做演示时使用：演示技能包安装流程。",
             body="# 演示\n步骤一。", triggers="演示一下", extra=None, folder=None):
    d = Path(base) / (folder or name); d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {desc}\ncategory: 编程\ntags: 演示\n"
        f"version: {version}\ntriggers: {triggers}\n---\n\n{body}\n", encoding="utf-8")
    for rel, content in (extra or {}).items():
        p = d / rel; p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    return d

class TestV11(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.lib = SkillLibrary(self.base / "lib")
    def tearDown(self): self.tmp.cleanup()

    # 1) 校验
    def test_validate_good_package(self):
        d = make_pkg(self.base)
        issues = validate_package(d)
        self.assertEqual([i for i in issues if i.level == "error"], [])

    def test_validate_bad_package_graded(self):
        d = self.base / "Bad_Name"; d.mkdir()
        (d / "SKILL.md").write_text("---\nname: Bad_Name\ndescription: x\n---\n", encoding="utf-8")
        issues = validate_package(d)
        codes = {i.code for i in issues if i.level == "error"}
        self.assertIn("name-format", codes)
        self.assertIn("body-empty", codes)
        self.assertTrue(any(i.level == "warning" for i in issues))  # 分级

    def test_validate_missing_fields_and_mismatch(self):
        d = make_pkg(self.base, folder="other-folder")
        self.assertIn("name-folder-mismatch", {i.code for i in validate_package(d)})
        d2 = self.base / "no-desc"; d2.mkdir()
        (d2 / "SKILL.md").write_text("---\nname: no-desc\n---\n正文", encoding="utf-8")
        self.assertIn("description-missing", {i.code for i in validate_package(d2)})
        d3 = self.base / "empty"; d3.mkdir()
        self.assertIn("missing-skill-md", {i.code for i in validate_package(d3)})

    def test_validate_zip_slip_and_long_desc(self):
        bad = self.base / "bad.zip"
        with zipfile.ZipFile(bad, "w") as z:
            z.writestr("../evil/SKILL.md", "---\nname: evil\ndescription: x\n---\nbody")
        self.assertIn("zip-slip", {i.code for i in validate_package(bad)})
        d = make_pkg(self.base, name="long-desc", desc="长" * 1100 + "时使用")
        self.assertIn("description-too-long", {i.code for i in validate_package(d)})

    # 2) 模板扩充
    def test_new_templates_at_least_8_and_install(self):
        self.assertGreaterEqual(len(NEW_TEMPLATES_V11), 8)
        cats = {t["category"] for t in NEW_TEMPLATES_V11}
        self.assertTrue({"编程", "写作", "数据", "办公", "生活"} <= cats)
        for t in BUILTIN_TEMPLATES:  # 每个模板都自带触发词且格式合格
            self.assertTrue(t["triggers"], t["name"])
        out = self.lib.install_builtin_templates()
        self.assertEqual(len(out["installed"]), len(BUILTIN_TEMPLATES))
        out2 = self.lib.install_builtin_templates()  # 已装跳过
        self.assertEqual(out2["installed"], [])
        self.assertEqual(len(out2["skipped"]), len(BUILTIN_TEMPLATES))
        with self.assertRaises(ValueError):
            self.lib.install_builtin_templates(["no-such-template"])

    def test_template_generated_skill_validates(self):
        self.lib.install_builtin_templates(["test-first"])
        d = self.lib.export_dir("test-first", self.base / "out")
        self.assertEqual([i for i in validate_package(d) if i.level == "error"], [])
        self.assertIn("先写测试", self.lib.get("test-first").triggers)

    # 3) 安装/卸载/版本/回滚
    def test_install_list_upgrade_rollback_uninstall(self):
        d1 = make_pkg(self.base / "v1", version="1.0.0", body="# 演示\n第一版。",
                      extra={"references/notes.md": "参考资料"})
        out = self.lib.install_package(d1)
        self.assertEqual(out[0]["action"], "installed")
        self.assertTrue((self.lib.root / "skills/demo-skill/references/notes.md").exists())
        self.lib.toggle_favorite("demo-skill")
        # 重名默认拒绝
        with self.assertRaises(ValueError): self.lib.install_package(d1)
        # 升级提示
        d2 = make_pkg(self.base / "v2", version="2.0.0", body="# 演示\n第二版。")
        chk = self.lib.check_update(d2)
        self.assertEqual(chk[0]["status"], "upgrade-available")
        out = self.lib.install_package(d2, overwrite=True)
        self.assertEqual((out[0]["action"], out[0]["from_version"]), ("upgraded", "1.0.0"))
        self.assertTrue(self.lib.get("demo-skill").favorite)  # 本机数据保留
        installed = {o["name"]: o for o in self.lib.installed_list()}
        self.assertEqual(installed["demo-skill"]["version"], "2.0.0")
        self.assertEqual(installed["demo-skill"]["previous_version"], "1.0.0")
        self.assertTrue(installed["demo-skill"]["can_rollback"])
        # 回滚
        rb = self.lib.rollback("demo-skill")
        self.assertEqual(rb["to_version"], "1.0.0")
        self.assertIn("第一版", self.lib.get("demo-skill").body)
        # 卸载需确认
        with self.assertRaises(ValueError): self.lib.uninstall("demo-skill")
        self.assertTrue(self.lib.uninstall("demo-skill", confirm=True)["uninstalled"])
        self.assertFalse(self.lib.exists("demo-skill"))
        self.assertNotIn("demo-skill", {o["name"] for o in self.lib.installed_list()})

    def test_install_zip_and_reject_slip_and_invalid(self):
        d = make_pkg(self.base / "src")
        z = self.base / "demo.zip"
        with zipfile.ZipFile(z, "w") as zf:
            zf.write(d / "SKILL.md", "demo-skill/SKILL.md")
        self.assertEqual(self.lib.install_package(z)[0]["action"], "installed")
        bad = self.base / "evil.zip"
        with zipfile.ZipFile(bad, "w") as zf:
            zf.writestr("../evil/SKILL.md", "---\nname: evil\ndescription: 做坏事时使用\n---\nbody")
        with self.assertRaises(ValueError): self.lib.install_package(bad)
        self.assertFalse((self.base / "evil").exists())
        invalid = self.base / "invalid"; invalid.mkdir()
        (invalid / "SKILL.md").write_text("没有 frontmatter", encoding="utf-8")
        with self.assertRaises(ValueError): self.lib.install_package(invalid)

    def test_downgrade_and_up_to_date_hints(self):
        self.lib.install_package(make_pkg(self.base / "a", version="2.0.0"))
        self.assertEqual(self.lib.check_update(make_pkg(self.base / "b", version="2.0.0"))[0]["status"], "up-to-date")
        self.assertEqual(self.lib.check_update(make_pkg(self.base / "c", version="1.0.0"))[0]["status"], "downgrade")
        self.assertEqual(self.lib.check_update(make_pkg(self.base / "d", name="brand-new"))[0]["status"], "new")

    # 4) 触发词测试
    def test_trigger_hit_and_miss(self):
        self.lib.seed_builtins()
        hits = self.lib.trigger_test("帮我审查代码，看看有没有问题")
        self.assertTrue(hits and hits[0]["name"] == "code-review")
        self.assertEqual(hits[0]["level"], "强命中")
        self.assertIn("审查代码", hits[0]["matched_triggers"])
        hits2 = self.lib.trigger_test("我要写周报了")
        self.assertEqual(hits2[0]["name"], "weekly-report")
        self.assertEqual(self.lib.trigger_test("今天天气怎么样"), [])
        self.assertEqual(self.lib.trigger_test(""), [])

    def test_triggers_roundtrip(self):
        s = parse_skill_md("---\nname: demo\ndescription: 做演示时使用\ntriggers: 演示一下, demo please\n---\n正文", "demo")
        self.assertEqual(s.triggers, ["演示一下", "demo please"])
        self.assertIn("triggers: 演示一下", s.to_skill_md())

    # CLI 全流程（临时目录）
    def test_cli_validate_install_trigger(self):
        env = dict(os.environ, PUPPY_SKILLS_HOME=str(self.base / "clilib"))
        def run(*args):
            return subprocess.run([sys.executable, str(ROOT / "puppy_skills.py"), *args],
                                  capture_output=True, text=True, env=env, cwd=ROOT)
        d = make_pkg(self.base / "pkg")
        r = run("validate", str(d)); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        bad = self.base / "badpkg"; bad.mkdir()
        (bad / "SKILL.md").write_text("---\nname: BAD\n---\n", encoding="utf-8")
        self.assertEqual(run("validate", str(bad)).returncode, 2)
        self.assertIn("installed", run("install", str(d)).stdout)
        self.assertIn("demo-skill", run("installed").stdout)
        self.assertIn("code-review", run("template-install").stdout)
        self.assertIn("code-review", run("trigger-test", "帮我审查代码").stdout)
        self.assertIn("未命中", run("trigger-test", "今天天气怎么样").stdout)
        self.assertEqual(run("uninstall", "demo-skill").returncode, 1)  # 无 --yes 拒绝
        self.assertIn("已卸载", run("uninstall", "demo-skill", "--yes").stdout)
        self.assertIn("1.2.0", run("version").stdout)
        r = run("validate", str(d), "--json")
        self.assertTrue(json.loads(r.stdout)["ok"])

if __name__ == "__main__":
    unittest.main()
