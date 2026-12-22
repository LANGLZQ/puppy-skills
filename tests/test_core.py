import sys, tempfile, unittest, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from skillcore.core import SkillLibrary, Skill, parse_skill_md

class TestSkills(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.lib = SkillLibrary(Path(self.tmp.name) / "lib")
    def tearDown(self): self.tmp.cleanup()

    def test_seed_and_search(self):
        names = self.lib.seed_builtins()
        self.assertGreaterEqual(len(names), 10)
        self.assertEqual(self.lib.seed_builtins(), [])  # 不重复装
        self.assertTrue(any(s.name == "code-review" for s in self.lib.search("代码 审查")))
        self.assertTrue(all(s.category == "编程" for s in self.lib.search("", category="编程")))
        self.assertTrue(self.lib.search("", tag="周报"))

    def test_crud_history_favorite_use(self):
        self.lib.save(Skill("my-skill", "测试技能，何时用", "其他", ["a"], "1.0.0", "第一版"))
        s = self.lib.get("my-skill"); s.body = "第二版"; s.version = "1.1.0"; self.lib.save(s)
        self.assertEqual(self.lib.get("my-skill").body, "第二版")
        self.assertEqual(len(self.lib.history("my-skill")), 1)
        self.assertTrue(self.lib.toggle_favorite("my-skill").favorite)
        self.lib.use("my-skill"); self.lib.use("my-skill")
        self.assertEqual(self.lib.get("my-skill").uses, 2)
        self.assertEqual(self.lib.stats()["total_uses"], 2)
        self.lib.delete("my-skill"); self.assertFalse(self.lib.exists("my-skill"))

    def test_validate(self):
        with self.assertRaises(ValueError): self.lib.save(Skill("Bad Name", "x"))
        with self.assertRaises(ValueError): self.lib.save(Skill("ok-name", ""))

    def test_export_import_zip_and_dir(self):
        self.lib.save(Skill("exp-skill", "导出测试", "写作", ["t"], "2.0.0", "正文内容"))
        z = self.lib.export_zip("exp-skill", Path(self.tmp.name))
        lib2 = SkillLibrary(Path(self.tmp.name) / "lib2")
        self.assertEqual(lib2.import_path(z), ["exp-skill"])
        self.assertEqual(lib2.get("exp-skill").body, "正文内容")
        with self.assertRaises(ValueError): lib2.import_path(z)  # 重复不覆盖
        d = self.lib.export_dir("exp-skill", Path(self.tmp.name) / "out")
        lib3 = SkillLibrary(Path(self.tmp.name) / "lib3")
        self.assertEqual(lib3.import_path(d.parent), ["exp-skill"])

    def test_import_rejects_zip_slip(self):
        bad = Path(self.tmp.name) / "bad.zip"
        with zipfile.ZipFile(bad, "w") as z:
            z.writestr("../evil/SKILL.md", "---\nname: evil\ndescription: x\n---\nbody")
        with self.assertRaises(ValueError): self.lib.import_path(bad)

    def test_skill_md_compat(self):
        s = parse_skill_md("---\nname: demo\ndescription: 做演示时使用\n---\n\n# 步骤\n做事", "demo")
        self.assertEqual((s.name, s.category), ("demo", "其他"))
        self.assertIn("name: demo", s.to_skill_md())

if __name__ == "__main__":
    unittest.main()
