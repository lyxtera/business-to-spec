"""Integration tests for plugin registration (no Hermes runtime)."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from _plugin_loader import load_plugin

plugin = load_plugin()
register = plugin.register


class MockCtx:
    def __init__(self):
        self.tools = []
        self.hooks = []
        self.commands = []
        self.skills = []

    def register_tool(self, name, toolset, schema, handler):
        self.tools.append({"name": name, "toolset": toolset, "handler": handler})

    def register_hook(self, event, handler):
        self.hooks.append({"event": event, "handler": handler})

    def register_command(self, name, handler, description="", args_hint=""):
        self.commands.append({"name": name, "handler": handler})

    def register_skill(self, name, path):
        self.skills.append({"name": name, "path": path})

    def dispatch_tool(self, name, args):
        for tool in self.tools:
            if tool["name"] == name:
                return tool["handler"](args)
        return json.dumps({"success": False, "error": f"tool not found: {name}"})


class TestPluginRegistration(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self._prev = os.environ.get("BUSINESS_TO_SPEC_DATA_DIR")
        os.environ["BUSINESS_TO_SPEC_DATA_DIR"] = self._tmpdir.name
        self.ctx = MockCtx()
        register(self.ctx)

    def tearDown(self):
        if self._prev is None:
            os.environ.pop("BUSINESS_TO_SPEC_DATA_DIR", None)
        else:
            os.environ["BUSINESS_TO_SPEC_DATA_DIR"] = self._prev
        self._tmpdir.cleanup()

    def test_registers_fdd_tools(self):
        names = {t["name"] for t in self.ctx.tools}
        expected = {
            "b2s_init_project",
            "b2s_add_evidence",
            "b2s_import_web_snapshot",
            "b2s_extract_menu",
            "b2s_mine_reviews",
            "b2s_build_competitor_matrix",
            "b2s_build_offer_map",
            "b2s_build_service_blueprint",
            "b2s_estimate_unit_economics",
            "b2s_generate_spec",
            "b2s_validate_claims",
            "b2s_export_project",
            "b2s_generate_fdd_grade_spec",
            "b2s_gap_check_fdd_grade",
            "b2s_generate_opening_playbook",
            "b2s_build_fdd_models",
            "b2s_estimate_unit_economics_fdd",
            "b2s_build_fdd_guardrails",
        }
        self.assertEqual(names, expected)

    def test_handlers_return_json_strings(self):
        init_handler = next(t["handler"] for t in self.ctx.tools if t["name"] == "b2s_init_project")
        result = init_handler(
            {
                "reference_business": "Test Cafe",
                "business_type": "cafe",
            }
        )
        self.assertIsInstance(result, str)
        data = json.loads(result)
        self.assertTrue(data["success"])
        project_id = data["project_id"]

        add_handler = next(t["handler"] for t in self.ctx.tools if t["name"] == "b2s_add_evidence")
        add_result = add_handler(
            {
                "project_id": project_id,
                "source_type": "WEBSITE",
                "raw_text": "Public website content about breakfast service.",
            }
        )
        add_data = json.loads(add_result)
        self.assertTrue(add_data["success"])

    def test_registers_nine_skills(self):
        self.assertEqual(len(self.ctx.skills), 9)
        names = {s["name"] for s in self.ctx.skills}
        self.assertIn("business-to-spec", names)
        self.assertIn("b2s-cafe", names)
        self.assertIn("b2s-fdd-grade-spec", names)
        self.assertIn("b2s-refresh-monitor", names)
        # Every registered skill must point at a real SKILL.md file.
        for skill in self.ctx.skills:
            self.assertTrue(Path(skill["path"]).is_file(), f"missing SKILL.md for {skill['name']}")

    def test_malformed_input_returns_json_error(self):
        init_handler = next(t["handler"] for t in self.ctx.tools if t["name"] == "b2s_init_project")
        result = json.loads(init_handler({}))
        self.assertFalse(result["success"])
        self.assertIn("error", result)

    def test_b2s_help_command(self):
        handler = next(c["handler"] for c in self.ctx.commands if c["name"] == "b2s")
        text = handler("help")
        self.assertIn("/b2s start", text)

    def test_quick_command_runs_full_loop_and_generates_spec(self):
        handler = next(c["handler"] for c in self.ctx.commands if c["name"] == "b2s")
        text = handler('quick "Quick Cafe" --type cafe --location "Seminyak"')
        self.assertIn("quick spec generated", text)
        self.assertIn("Spec:", text)

    def test_spec_command_standard_depth_returns_loop_steps_not_empty_spec(self):
        handler = next(c["handler"] for c in self.ctx.commands if c["name"] == "b2s")
        text = handler('spec "Standard Cafe" --type cafe --depth standard')
        self.assertIn("requires real evidence collection", text)
        self.assertIn("b2s_build_offer_map", text)

    def test_pre_llm_hook_injects_active_project(self):
        hook = next(h["handler"] for h in self.ctx.hooks if h["event"] == "pre_llm_call")
        init_handler = next(t["handler"] for t in self.ctx.tools if t["name"] == "b2s_init_project")
        init_handler({"reference_business": "Hook Cafe", "business_type": "cafe"})
        ctx = hook(session_id="s1", user_message="hello")
        self.assertIsNotNone(ctx)
        self.assertIn("context", ctx)
        self.assertIn("Hook Cafe", ctx["context"])


if __name__ == "__main__":
    unittest.main()
