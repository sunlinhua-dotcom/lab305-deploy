import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "plugins"
    / "lab305-deploy"
    / "scripts"
    / "lab305.py"
)


def load_module():
    spec = importlib.util.spec_from_file_location("lab305", MODULE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载模块：{MODULE_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Lab305Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lab305 = load_module()

    def test_normalize_slug(self):
        self.assertEqual(self.lab305.normalize_slug("My Demo 站点"), "my-demo")
        self.assertEqual(self.lab305.normalize_slug("  alpha_beta  "), "alpha-beta")

        for reserved in ("router", "index", "health"):
            with self.subTest(reserved=reserved):
                with self.assertRaises(ValueError):
                    self.lab305.normalize_slug(reserved)

        with self.assertRaises(ValueError):
            self.lab305.normalize_slug("中文项目")

    def test_detect_next_vite_and_fastapi(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            next_dir = root / "next-app"
            next_dir.mkdir()
            (next_dir / "package.json").write_text(
                json.dumps({"dependencies": {"next": "15.0.0"}}),
                encoding="utf-8",
            )
            self.assertEqual(
                self.lab305.detect_project(next_dir, "next-demo"),
                {
                    "framework": "nextjs",
                    "routing_mode": "preserve",
                    "base_path": "/next-demo",
                    "port": 3000,
                },
            )

            vite_dir = root / "vite-app"
            vite_dir.mkdir()
            (vite_dir / "package.json").write_text(
                json.dumps({"devDependencies": {"vite": "7.0.0"}}),
                encoding="utf-8",
            )
            self.assertEqual(
                self.lab305.detect_project(vite_dir, "vite-demo")["framework"],
                "vite",
            )
            self.assertEqual(
                self.lab305.detect_project(vite_dir, "vite-demo")["routing_mode"],
                "preserve",
            )

            api_dir = root / "api"
            api_dir.mkdir()
            (api_dir / "requirements.txt").write_text(
                "fastapi==0.116.0\nuvicorn==0.35.0\n", encoding="utf-8"
            )
            self.assertEqual(
                self.lab305.detect_project(api_dir, "api"),
                {
                    "framework": "fastapi",
                    "routing_mode": "strip",
                    "base_path": "/api",
                    "port": 8000,
                },
            )

    def test_save_json_rejects_sensitive_keys_recursively(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "config.json"
            safe = {"project_id": "project-1", "nested": {"domain": "lab305.test"}}
            self.lab305.save_json(output, safe)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")), safe)

            for key in ("token", "api_key", "password", "clientSecret"):
                with self.subTest(key=key):
                    with self.assertRaises(ValueError):
                        self.lab305.save_json(output, {"nested": {key: "do-not-write"}})

    def test_register_app_is_idempotent_and_rejects_route_collision(self):
        registry = {"apps": []}
        app = {
            "slug": "demo",
            "name": "Demo",
            "service_id": "service-1",
            "service_name": "demo",
            "port": 3000,
            "routing_mode": "preserve",
            "framework": "nextjs",
        }

        updated = self.lab305.register_app(registry, app)
        updated = self.lab305.register_app(updated, {**app, "name": "Demo v2"})
        self.assertEqual(len(updated["apps"]), 1)
        self.assertEqual(updated["apps"][0]["name"], "Demo v2")

        with self.assertRaises(ValueError):
            self.lab305.register_app(
                updated,
                {**app, "service_id": "service-2", "service_name": "other-demo"},
            )

    def test_render_caddyfile_supports_preserve_and_strip(self):
        apps = [
            {
                "slug": "web",
                "name": "Web",
                "service_id": "service-web",
                "service_name": "web-app",
                "port": 3000,
                "routing_mode": "preserve",
                "framework": "nextjs",
            },
            {
                "slug": "api",
                "name": "API",
                "service_id": "service-api",
                "service_name": "api-app",
                "port": 8000,
                "routing_mode": "strip",
                "framework": "fastapi",
            },
        ]

        rendered = self.lab305.render_caddyfile(apps)
        self.assertIn("redir /web /web/ 308", rendered)
        self.assertIn("handle /web/*", rendered)
        self.assertIn("reverse_proxy web-app.zeabur.internal:3000", rendered)
        self.assertIn("redir /api /api/ 308", rendered)
        self.assertIn("handle_path /api/*", rendered)
        self.assertIn("reverse_proxy api-app.zeabur.internal:8000", rendered)
        self.assertIn("file_server", rendered)

    def test_render_index_escapes_user_controlled_values(self):
        rendered = self.lab305.render_index(
            [
                {
                    "slug": "safe",
                    "name": "<script>alert(1)</script>",
                    "service_id": "service-safe",
                    "service_name": "safe",
                    "port": 3000,
                    "routing_mode": "preserve",
                    "framework": "vite",
                }
            ]
        )
        self.assertNotIn("<script>alert(1)</script>", rendered)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", rendered)
        self.assertIn('href="/safe/"', rendered)

    def test_materialize_router_forces_dockerfile_build(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = self.lab305.materialize_router({"apps": []}, temp_dir)
            zbpack = json.loads((output / "zbpack.json").read_text(encoding="utf-8"))
            self.assertEqual(zbpack, {"dockerfile": {"path": "Dockerfile"}})
            self.assertIn("EXPOSE 8080", (output / "Dockerfile").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
