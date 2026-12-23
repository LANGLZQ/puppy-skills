"""v1.3.0 B组测试：工程技能包 / 组合流水线 / 质量检查（skillcore/packs.py）。"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from skillcore.core import Skill, SkillLibrary
from skillcore.packs import (ENGINEERING_TEMPLATES, PIPELINES, build_pipeline,
                             install_engineering_pack, list_pipelines,
                             quality_check, quality_report, run_pipeline)


class PackTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.lib = SkillLibrary(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def test_templates_self_written_with_attribution(self):
        self.assertEqual(len(ENGINEERING_TEMPLATES), 8)
        names = {t["name"] for t in ENGINEERING_TEMPLATES}
        self.assertTrue({"req-grill", "tdd-loop", "diagnose-loop",
                         "review-two-axis", "retro-notes"} <= names)
        for t in ENGINEERING_TEMPLATES:
            self.assertIn("灵感来源", t["body"])  # 署名灵感，文字自写
            self.assertIn("时使用", t["description"])
            self.assertGreaterEqual(len(t["triggers"]), 2)

    def test_install_pack_and_skip_existing(self):
        out = install_engineering_pack(self.lib)
        self.assertEqual(len(out["installed"]), 8)
        out2 = install_engineering_pack(self.lib)
        self.assertEqual((len(out2["installed"]), len(out2["skipped"])), (0, 8))
        # 装好的技能能被触发词测试命中
        hits = self.lib.trigger_test("帮我拷问需求，先问清楚")
        self.assertEqual(hits[0]["name"], "req-grill")

    def test_templates_quality_full_marks(self):
        for t in ENGINEERING_TEMPLATES:
            row = quality_check(t)
            self.assertEqual(row["score"], 100, f"{t['name']}: {row['issues']}")


class PipelineTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.lib = SkillLibrary(Path(self.tmp.name))
        install_engineering_pack(self.lib)

    def tearDown(self):
        self.tmp.cleanup()

    def test_list_and_build(self):
        self.assertIn("feature-flow", list_pipelines())
        text = build_pipeline(self.lib, "feature-flow", "加导出功能")
        for stage in ("需求拷问", "规格说明", "TDD实现", "双轴审查", "完成验证"):
            self.assertIn(stage, text)
        self.assertIn("加导出功能", text)
        with self.assertRaises(ValueError):
            build_pipeline(self.lib, "不存在的流水线", "x")
        with self.assertRaises(ValueError):
            build_pipeline(self.lib, "feature-flow", "  ")

    def test_artifact_passing_with_executor(self):
        out = run_pipeline(self.lib, "bugfix-flow", "登录闪退",
                           executor=lambda stage, prompt: f"产出:{stage['stage']}")
        self.assertEqual([s["status"] for s in out["stages"]], ["done"] * 4)
        # 上一阶段产出物真的进了下一阶段提示
        self.assertIn("产出:诊断定位", out["stages"][1]["prompt"])
        self.assertIn("产出:TDD修复", out["stages"][2]["prompt"])

    def test_run_without_executor_is_honest_pending(self):
        out = run_pipeline(self.lib, "quick-flow", "小改动")
        self.assertTrue(all(s["status"] == "待执行" for s in out["stages"]))
        self.assertTrue(all(s["prompt"] for s in out["stages"]))

    def test_executor_failure_stops_pipeline(self):
        def boom(stage, prompt):
            raise RuntimeError("模型挂了")
        out = run_pipeline(self.lib, "quick-flow", "小改动", executor=boom)
        self.assertEqual(len(out["stages"]), 1)
        self.assertEqual(out["stages"][0]["status"], "failed")

    def test_pipeline_works_without_install(self):
        # 没装包也能生成（用内置模板原文，并标注未安装）
        with tempfile.TemporaryDirectory() as d:
            lib = SkillLibrary(Path(d))
            text = build_pipeline(lib, "quick-flow", "主题")
            self.assertIn("内置模板（未安装）", text)


class QualityTest(unittest.TestCase):
    def test_bad_skill_scores_low_with_issues(self):
        row = quality_check(Skill(name="Bad Name", description="短", body="随便写"))
        self.assertLess(row["score"], 40)
        self.assertEqual(row["grade"], "待改进")
        self.assertTrue(row["issues"])

    def test_quality_report_sorted_worst_first(self):
        with tempfile.TemporaryDirectory() as d:
            lib = SkillLibrary(Path(d))
            lib.seed_builtins()
            install_engineering_pack(lib)
            out = quality_report(lib)
            self.assertEqual(out["total"], 30)  # 22 内置 + 8 工程包
            scores = [r["score"] for r in out["skills"]]
            self.assertEqual(scores, sorted(scores))
            self.assertIn("不等于真实模型路由", out["note"])


if __name__ == "__main__":
    unittest.main()
