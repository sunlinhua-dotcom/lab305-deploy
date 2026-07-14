#!/usr/bin/env python3
"""Lab305 的本地状态、框架识别与 Caddy 路由生成器。"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import tempfile
import unicodedata
from pathlib import Path
from typing import Any


RESERVED_SLUGS = {"router", "index", "health", "api-health"}
SENSITIVE_KEY_PARTS = (
    "token",
    "secret",
    "password",
    "apikey",
    "credential",
    "privatekey",
)
DEFAULT_CONFIG = Path.home() / ".config" / "lab305" / "config.json"
DEFAULT_REGISTRY = Path.home() / ".config" / "lab305" / "apps.json"


def normalize_slug(value: str) -> str:
    """把展示名称转换成安全、稳定的 URL 路径片段。"""
    ascii_value = (
        unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    )
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_value.lower()).strip("-")
    slug = slug[:40].rstrip("-")
    if not slug:
        raise ValueError("路径名必须至少包含一个英文字母或数字")
    if slug in RESERVED_SLUGS:
        raise ValueError(f"路径名 {slug!r} 为 Lab305 保留名称")
    return slug


def _read_package_json(root: Path) -> dict[str, Any]:
    package_path = root / "package.json"
    if not package_path.exists():
        return {}
    try:
        data = json.loads(package_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"无法读取 {package_path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{package_path} 的顶层必须是 JSON 对象")
    return data


def detect_project(root: str | Path, slug: str) -> dict[str, Any]:
    """识别常见框架并给出 Lab305 路径路由建议。"""
    root_path = Path(root).expanduser().resolve()
    normalized = normalize_slug(slug)
    package = _read_package_json(root_path)
    dependencies: dict[str, Any] = {}
    for key in ("dependencies", "devDependencies", "peerDependencies"):
        value = package.get(key, {})
        if isinstance(value, dict):
            dependencies.update(value)

    if "next" in dependencies:
        framework, mode, port = "nextjs", "preserve", 3000
    elif "vite" in dependencies:
        framework, mode, port = "vite", "preserve", 4173
    elif "nuxt" in dependencies:
        framework, mode, port = "nuxt", "preserve", 3000
    elif "vue" in dependencies:
        framework, mode, port = "vue", "preserve", 3000
    elif "react" in dependencies:
        framework, mode, port = "react", "preserve", 3000
    elif package:
        framework, mode, port = "node", "strip", 3000
    else:
        requirements = root_path / "requirements.txt"
        pyproject = root_path / "pyproject.toml"
        python_text = ""
        for candidate in (requirements, pyproject):
            if candidate.exists():
                python_text += candidate.read_text(encoding="utf-8", errors="ignore").lower()
        if "fastapi" in python_text:
            framework, mode, port = "fastapi", "strip", 8000
        elif "django" in python_text:
            framework, mode, port = "django", "strip", 8000
        elif "flask" in python_text:
            framework, mode, port = "flask", "strip", 8000
        elif (root_path / "Dockerfile").exists():
            framework, mode, port = "docker", "strip", 8080
        else:
            framework, mode, port = "unknown", "manual", 8080

    return {
        "framework": framework,
        "routing_mode": mode,
        "base_path": f"/{normalized}",
        "port": port,
    }


def _normalized_key(key: Any) -> str:
    return re.sub(r"[^a-z0-9]", "", str(key).lower())


def assert_no_sensitive_keys(value: Any, trail: tuple[str, ...] = ()) -> None:
    """阻止密钥、令牌和密码进入 Lab305 本地状态文件。"""
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = _normalized_key(key)
            if any(part in normalized for part in SENSITIVE_KEY_PARTS):
                location = ".".join((*trail, str(key)))
                raise ValueError(f"拒绝保存敏感字段：{location}")
            assert_no_sensitive_keys(child, (*trail, str(key)))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            assert_no_sensitive_keys(child, (*trail, str(index)))


def save_json(path: str | Path, data: Any) -> None:
    """以 0600 权限原子写入 JSON，同时拒绝敏感字段。"""
    assert_no_sensitive_keys(data)
    target = Path(path).expanduser()
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    file_descriptor, temp_name = tempfile.mkstemp(
        prefix=f".{target.name}.", dir=str(target.parent), text=True
    )
    try:
        with os.fdopen(file_descriptor, "w", encoding="utf-8") as handle:
            handle.write(payload)
        os.chmod(temp_name, 0o600)
        os.replace(temp_name, target)
    except BaseException:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise


def load_json(path: str | Path, default: Any) -> Any:
    target = Path(path).expanduser()
    if not target.exists():
        return default
    try:
        return json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"无法读取 {target}: {exc}") from exc


def _validate_app(app: dict[str, Any]) -> dict[str, Any]:
    required = {
        "slug",
        "name",
        "service_id",
        "service_name",
        "port",
        "routing_mode",
        "framework",
    }
    missing = sorted(required - set(app))
    if missing:
        raise ValueError(f"应用记录缺少字段：{', '.join(missing)}")

    validated = dict(app)
    validated["slug"] = normalize_slug(str(app["slug"]))
    service_name = str(app["service_name"]).lower()
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", service_name):
        raise ValueError("service_name 必须是有效的 Zeabur 内部 DNS 名称")
    validated["service_name"] = service_name
    try:
        port = int(app["port"])
    except (TypeError, ValueError) as exc:
        raise ValueError("port 必须是整数") from exc
    if not 1 <= port <= 65535:
        raise ValueError("port 必须位于 1..65535")
    validated["port"] = port
    if app["routing_mode"] not in {"preserve", "strip"}:
        raise ValueError("routing_mode 必须是 preserve 或 strip")
    if not str(app["service_id"]).strip():
        raise ValueError("service_id 不能为空")
    return validated


def register_app(registry: dict[str, Any], app: dict[str, Any]) -> dict[str, Any]:
    """按 slug 幂等登记服务；同一路径禁止悄悄换绑其他服务。"""
    validated = _validate_app(app)
    result = json.loads(json.dumps(registry))
    apps = result.setdefault("apps", [])
    if not isinstance(apps, list):
        raise ValueError("registry.apps 必须是数组")

    for index, existing in enumerate(apps):
        if existing.get("slug") != validated["slug"]:
            continue
        if existing.get("service_id") != validated["service_id"]:
            raise ValueError(
                f"路径 /{validated['slug']}/ 已绑定另一个服务；请先显式 unregister"
            )
        apps[index] = validated
        break
    else:
        apps.append(validated)

    apps.sort(key=lambda item: item["slug"])
    return result


def unregister_app(registry: dict[str, Any], slug: str) -> dict[str, Any]:
    normalized = normalize_slug(slug)
    result = json.loads(json.dumps(registry))
    apps = result.setdefault("apps", [])
    result["apps"] = [app for app in apps if app.get("slug") != normalized]
    return result


def render_caddyfile(apps: list[dict[str, Any]]) -> str:
    """生成单域名路径路由；根路径由静态 Lab305 索引页接管。"""
    lines = [":8080 {", "\tencode zstd gzip"]
    for raw_app in sorted(apps, key=lambda item: item["slug"]):
        app = _validate_app(raw_app)
        slug = app["slug"]
        directive = "handle" if app["routing_mode"] == "preserve" else "handle_path"
        upstream = f"{app['service_name']}.zeabur.internal:{app['port']}"
        lines.extend(
            [
                "",
                f"\tredir /{slug} /{slug}/ 308",
                f"\t{directive} /{slug}/* {{",
                f"\t\treverse_proxy {upstream}",
                "\t}",
            ]
        )
    lines.extend(
        [
            "",
            "\thandle {",
            "\t\troot * /srv",
            "\t\tfile_server",
            "\t}",
            "}",
            "",
        ]
    )
    return "\n".join(lines)


def render_index(apps: list[dict[str, Any]]) -> str:
    cards = []
    for raw_app in sorted(apps, key=lambda item: item["slug"]):
        app = _validate_app(raw_app)
        name = html.escape(str(app["name"]), quote=True)
        framework = html.escape(str(app["framework"]), quote=True)
        slug = html.escape(app["slug"], quote=True)
        cards.append(
            f'<a class="card" href="/{slug}/"><strong>{name}</strong>'
            f'<span>/{slug}/ · {framework}</span></a>'
        )
    card_html = "\n        ".join(cards) or '<p class="empty">还没有已发布应用。</p>'
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Lab305</title>
  <style>
    :root {{ color-scheme: dark; font-family: ui-sans-serif, system-ui, sans-serif; }}
    body {{ margin: 0; min-height: 100vh; background: #0b0d12; color: #f3f5f7; }}
    main {{ width: min(920px, calc(100% - 40px)); margin: 0 auto; padding: 72px 0; }}
    h1 {{ margin: 0; font-size: clamp(42px, 8vw, 84px); letter-spacing: -0.06em; }}
    .lead {{ color: #9ba3af; margin: 12px 0 40px; }}
    .grid {{ display: grid; gap: 14px; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); }}
    .card {{ display: grid; gap: 8px; padding: 22px; color: inherit; text-decoration: none;
      border: 1px solid #252a34; border-radius: 18px; background: #11141b; }}
    .card:hover {{ border-color: #6ee7b7; transform: translateY(-2px); }}
    .card span, .empty {{ color: #8f98a6; font-size: 14px; }}
  </style>
</head>
<body>
  <main>
    <h1>Lab305</h1>
    <p class="lead">同一台服务器、同一个入口，装下每一个临时实验。</p>
    <section class="grid">
        {card_html}
    </section>
  </main>
</body>
</html>
"""


def materialize_router(registry: dict[str, Any], output_dir: str | Path) -> Path:
    output = Path(output_dir).expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    apps = registry.get("apps", [])
    if not isinstance(apps, list):
        raise ValueError("registry.apps 必须是数组")
    (output / "Caddyfile").write_text(render_caddyfile(apps), encoding="utf-8")
    (output / "index.html").write_text(render_index(apps), encoding="utf-8")
    (output / "Dockerfile").write_text(
        "FROM caddy:2-alpine\nCOPY Caddyfile /etc/caddy/Caddyfile\n"
        "COPY index.html /srv/index.html\nEXPOSE 8080\n",
        encoding="utf-8",
    )
    (output / "zbpack.json").write_text(
        json.dumps({"dockerfile": {"path": "Dockerfile"}}, indent=2) + "\n",
        encoding="utf-8",
    )
    (output / ".dockerignore").write_text(".git\n.env*\n", encoding="utf-8")
    return output


def _print_json(value: Any) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Lab305 本地部署辅助工具")
    subparsers = parser.add_subparsers(dest="command", required=True)

    detect = subparsers.add_parser("detect", help="识别项目框架和推荐路由模式")
    detect.add_argument("path")
    detect.add_argument("--slug", required=True)

    init_config = subparsers.add_parser("init-config", help="保存非敏感 Zeabur 资源 ID")
    init_config.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    init_config.add_argument("--server-id", required=True)
    init_config.add_argument("--server-name", required=True)
    init_config.add_argument("--project-id", required=True)
    init_config.add_argument("--project-name", default="Lab305")
    init_config.add_argument("--domain-prefix", default="lab305")
    init_config.add_argument("--router-service-id")

    register = subparsers.add_parser("register", help="登记或更新一个应用")
    register.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    register.add_argument("--slug", required=True)
    register.add_argument("--name", required=True)
    register.add_argument("--service-id", required=True)
    register.add_argument("--service-name", required=True)
    register.add_argument("--port", type=int, required=True)
    register.add_argument("--routing-mode", choices=("preserve", "strip"), required=True)
    register.add_argument("--framework", required=True)

    unregister = subparsers.add_parser("unregister", help="从路由表移除应用")
    unregister.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    unregister.add_argument("--slug", required=True)

    render = subparsers.add_parser("render-router", help="生成可部署的 Caddy 服务目录")
    render.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    render.add_argument("--output", type=Path, required=True)

    show = subparsers.add_parser("show", help="查看本地非敏感状态")
    show.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    show.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "detect":
        _print_json(detect_project(args.path, args.slug))
    elif args.command == "init-config":
        data = {
            "server_id": args.server_id,
            "server_name": args.server_name,
            "project_id": args.project_id,
            "project_name": args.project_name,
            "domain_prefix": normalize_slug(args.domain_prefix),
        }
        if args.router_service_id:
            data["router_service_id"] = args.router_service_id
        save_json(args.config, data)
        _print_json(data)
    elif args.command == "register":
        registry = load_json(args.registry, {"apps": []})
        updated = register_app(
            registry,
            {
                "slug": args.slug,
                "name": args.name,
                "service_id": args.service_id,
                "service_name": args.service_name,
                "port": args.port,
                "routing_mode": args.routing_mode,
                "framework": args.framework,
            },
        )
        save_json(args.registry, updated)
        _print_json(updated)
    elif args.command == "unregister":
        registry = load_json(args.registry, {"apps": []})
        updated = unregister_app(registry, args.slug)
        save_json(args.registry, updated)
        _print_json(updated)
    elif args.command == "render-router":
        registry = load_json(args.registry, {"apps": []})
        output = materialize_router(registry, args.output)
        _print_json({"output": str(output), "apps": len(registry.get("apps", []))})
    elif args.command == "show":
        _print_json(
            {
                "config": load_json(args.config, {}),
                "registry": load_json(args.registry, {"apps": []}),
            }
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
