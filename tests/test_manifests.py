import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "lab305-deploy"


class ManifestTests(unittest.TestCase):
    def read_json(self, path: Path):
        return json.loads(path.read_text(encoding="utf-8"))

    def assert_no_todos(self, path: Path):
        self.assertNotIn("[TODO", path.read_text(encoding="utf-8"))

    def test_codex_plugin_manifest_is_complete(self):
        path = PLUGIN / ".codex-plugin" / "plugin.json"
        manifest = self.read_json(path)
        self.assertEqual(manifest["name"], "lab305-deploy")
        self.assertEqual(manifest["version"], "0.1.1")
        self.assertEqual(manifest["skills"], "./skills/")
        self.assertEqual(manifest["interface"]["displayName"], "Lab305 Deploy")
        self.assert_no_todos(path)

    def test_claude_plugin_manifest_is_complete(self):
        path = PLUGIN / ".claude-plugin" / "plugin.json"
        manifest = self.read_json(path)
        self.assertEqual(manifest["name"], "lab305-deploy")
        self.assertEqual(manifest["version"], "0.1.1")
        self.assert_no_todos(path)

    def test_marketplaces_point_to_the_same_local_plugin(self):
        codex_path = ROOT / ".agents" / "plugins" / "marketplace.json"
        claude_path = ROOT / ".claude-plugin" / "marketplace.json"
        for path in (codex_path, claude_path):
            with self.subTest(path=path):
                manifest = self.read_json(path)
                self.assertEqual(manifest["name"], "lab305")
                plugin = manifest["plugins"][0]
                self.assertEqual(plugin["name"], "lab305-deploy")
                source = plugin["source"]
                if isinstance(source, dict):
                    self.assertEqual(source["path"], "./plugins/lab305-deploy")
                else:
                    self.assertEqual(source, "./plugins/lab305-deploy")
                self.assert_no_todos(path)

    def test_skill_declares_safe_single_project_workflow(self):
        path = PLUGIN / "skills" / "lab305-deploy" / "SKILL.md"
        content = path.read_text(encoding="utf-8")
        self.assertIn("name: lab305-deploy", content)
        self.assertIn("单一长期 Zeabur Project", content)
        self.assertIn("service_id", content)
        self.assertIn("router", content)
        self.assertIn("不得保存", content)
        self.assert_no_todos(path)


if __name__ == "__main__":
    unittest.main()
