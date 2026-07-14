---
name: lab305-deploy
description: 将本地 Web 项目部署或更新到 <YOUR_SERVER_NAME> 上单一长期 Zeabur Project，通过 Lab305 router 统一映射为单域名 /<slug>/ 路径。用户提到部署到 Lab305、Zeabur 单项目、统一域名、子路径部署、更新已有 Lab305 服务时使用。
---

# Lab305 Deploy

## 目标架构

始终使用 <YOUR_SERVER_NAME> 上的单一长期 Zeabur Project `Lab305`。每个应用是独立 Service，只有名为 `router` 的 Caddy Service 绑定公开域名；业务 Service 仅通过 `<service-name>.zeabur.internal:<port>` 被 router 访问。

公开路径固定为：

- `/`：Lab305 应用目录
- `/<slug>/`：一个业务应用

不要为了新应用创建新 Project，不要给业务 Service 单独创建域名或子域名。

## 前置依赖

本 Skill 与 Zeabur 官方 Agent Skills 配合使用。优先使用官方 `zeabur-auth`、`zeabur-deploy`、`zeabur-project-create`、`zeabur-service-list`、`zeabur-domain-url` 和日志相关 Skill 的当前指令。

解析本 Skill 文件所在目录，并将向上两级目录视为 `PLUGIN_ROOT`。本地辅助脚本是：

```bash
python3 "$PLUGIN_ROOT/scripts/lab305.py" --help
```

不要假定插件仍位于原始源码目录，因为 Codex 和 Claude 安装后可能把它复制到缓存。

## 安全边界

- Zeabur 登录令牌只交给官方 CLI 管理，不得保存到 Lab305 config、apps registry、项目文件、日志或 Git。
- 不得保存名称含 `token`、`secret`、`password`、`api_key`、`credential`、`private_key` 的字段；辅助脚本会再次拒绝。
- 首次部署后必须保存 CLI 返回的 `service_id`。任何更新都必须携带 `--service-id`，否则会创建重复 Service。
- `variable update` 只更新显式键；`variable env` 会替换全部变量。除非用户明确要求全量替换并已有备份，否则不要使用 `variable env`。
- 同一路径换绑另一个 Service 前必须显式 `unregister`，不得静默覆盖。
- 未识别框架的 `routing_mode` 是 `manual`。在验证静态资源、API、重定向和 WebSocket 之前，不得加入公开 router。
- 修改 router 前保留旧的 `apps.json` 和生成目录，以便失败时回滚。

## 执行流程

### 1. 读取项目状态

遵循目标仓库自己的 `AGENTS.md`。如仓库使用 `LOG.md`、`CONTEXT.md`、`Progress.md`、`bugs.md`，先读取并按仓库规范留痕。检查工作树，不覆盖用户现有修改。

### 2. 校准 Zeabur CLI

先比较镜像源和官方源的版本：

```bash
npm view zeabur version --registry=https://registry.npmmirror.com
npm view zeabur version --registry=https://registry.npmjs.org
```

版本相同时沿用 npmmirror；镜像滞后时，仅为 Zeabur CLI 临时使用 npm 官方源：

```bash
npm_config_registry=https://registry.npmjs.org npx -y zeabur@latest version
```

不要安装全局包。确认登录态，并以非交互 JSON 方式列出 server/project。精确匹配服务器名称 `<YOUR_SERVER_NAME>`，同时验证 Project 的 `Region.ID` 等于 `server-<server-id>`。

### 3. 识别框架和路径

```bash
python3 "$PLUGIN_ROOT/scripts/lab305.py" detect "$PROJECT_DIR" --slug "$SLUG"
```

路径使用小写 ASCII kebab-case。`router`、`index`、`health` 是保留名。

- Next.js：使用 `basePath: '/<slug>'`，通常不额外设置 `assetPrefix`。
- Vite：使用 `base: '/<slug>/'`。
- Vue Router：使用 `createWebHistory('/<slug>/')`。
- React Router：使用 `basename="/<slug>"`。
- FastAPI、Flask、Django 或普通 API：优先 `strip`，由 Caddy `handle_path` 去掉前缀。
- 其他服务：先私有部署和人工验证，再决定 `preserve` 或 `strip`。

修改框架配置后必须先运行目标项目已有的测试、lint 和 build。

### 4. 复用 Lab305 Project 部署业务 Service

优先从 `~/.config/lab305/config.json` 读取 `server_id` 和 `project_id`，再用 Zeabur CLI 重新核验资源仍存在且仍属于 <YOUR_SERVER_NAME>。

首次部署使用官方 Skill 给出的 `deploy --project-id <project-id> --json`，立即记录返回的 `service_id`。更新时必须使用同一个 Project 且添加 `--service-id <service-id>`。

部署完成后读取 Service 列表，使用 Zeabur 返回的真实 Service 名称作为内部 DNS 名；不要从展示名称猜测。

### 5. 登记应用并生成 router

```bash
python3 "$PLUGIN_ROOT/scripts/lab305.py" register \
  --slug "$SLUG" \
  --name "$DISPLAY_NAME" \
  --service-id "$SERVICE_ID" \
  --service-name "$SERVICE_NAME" \
  --port "$PORT" \
  --routing-mode "$ROUTING_MODE" \
  --framework "$FRAMEWORK"

python3 "$PLUGIN_ROOT/scripts/lab305.py" render-router \
  --output "$ROUTER_BUILD_DIR"
```

首次部署 router 时保存它的 `service_id` 并写回 config。后续更新 router 必须传该 ID。只有 router 使用 Zeabur 生成域名，首选前缀 `lab305`；如果平台提示已占用，停止并向用户报告候选前缀，不要擅自改名。

### 6. 验证后交付

至少验证：

1. 业务 Service 部署状态成功，构建和运行日志无错误。
2. `/` 返回 Lab305 索引页。
3. `/<slug>` 以 308 跳转到 `/<slug>/`。
4. `/<slug>/` 返回成功页面或预期 API。
5. 至少一个 JS/CSS 静态资源通过同一路径加载成功。
6. 项目用到 API、重定向或 WebSocket 时逐项验证。
7. 注册表中只有一个相同 slug 和一个已保存的 `service_id`。

如果验证失败，恢复旧 registry、重新生成并用原 router `service_id` 部署回滚版本；业务 Service 保持私有，不暴露临时域名。

## 本地状态

- `~/.config/lab305/config.json`：server/project/router 的非敏感 ID 与域名前缀。
- `~/.config/lab305/apps.json`：slug 到业务 Service 的非敏感路由映射。
- Zeabur 凭据：仅由官方 CLI 自己管理，Lab305 不读取也不得保存。
