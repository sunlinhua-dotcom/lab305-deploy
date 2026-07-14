# Lab305 快速部署插件设计

## 目标

在同一台 Mac 上提供一个可被 Codex、Claude Code 和兼容 `SKILL.md` 的 Agent 共用的部署能力。用户只需表达“把当前项目部署到 Lab305”，Agent 就能把应用部署到 `<YOUR_SERVER_NAME>` 服务器上的同一个长期 Zeabur Project，并通过 `<your-app>.zeabur.app/<应用路径>/` 访问。

## 已确认约束

- 所有临时应用进入同一个 Zeabur Project，不为每个应用新建 Project。
- 每个应用保持独立 Service，以便独立更新、暂停、查看日志和回滚。
- 统一入口优先使用 `<your-app>.zeabur.app`；实际可用性以创建时为准。
- 统一入口采用单域名路径模式，不为每个应用分配子域名。
- 仅 `router` Service 对公网开放；应用 Service 默认只通过 Zeabur 私有网络访问。
- Zeabur Token 不写入仓库、Skill、日志或本地项目配置。

## 总体架构

```text
<YOUR_SERVER_NAME> K3s Server
└── Lab305 Project
    ├── router (Caddy, public: <your-app>.zeabur.app)
    ├── app-a (private: app-a.zeabur.internal)
    ├── app-b (private: app-b.zeabur.internal)
    └── shared services (optional)

<path-to>/lab305-deploy
├── .agents/plugins/marketplace.json
├── .claude-plugin/marketplace.json
└── plugins/lab305-deploy
    ├── .codex-plugin/plugin.json
    ├── .claude-plugin/plugin.json
    ├── skills/lab305-deploy/SKILL.md
    ├── scripts/lab305.py
    └── assets/router/
```

Zeabur 官方 Agent Skills/CLI 负责底层资源操作；`lab305-deploy` 只负责固定目标、框架路径适配、应用身份映射、路由生成、容量保护、验证与回滚。

## 本机共享方式

`<path-to>/lab305-deploy` 是唯一真实源码。Codex 和 Claude Code 分别把该目录登记为本地 marketplace，再安装同一个 `lab305-deploy@lab305`。其他兼容 Agent 读取同一插件中的 `skills/lab305-deploy/SKILL.md`，禁止复制出多份后各自修改。

非敏感运行配置保存在 `~/.config/lab305/config.json`，应用注册表保存在 `~/.config/lab305/apps.json`。认证由 Zeabur CLI 自己管理，配置文件不保存 Token。

## 部署数据流

1. 检查 Zeabur CLI 登录态和本机 Lab305 配置。
2. 识别当前项目框架、构建命令、监听端口和建议路径名。
3. 对常见框架生成最小 base path 修改建议：Next.js 使用 `basePath`，Vite 使用 `base`，Vue/React Router 同步 history base/basename。
4. 对普通 API 服务使用 Caddy `handle_path` 剥离前缀；对已配置 base path 的应用保留前缀。
5. 运行项目自身测试与构建。失败时停止，不创建或切换公网路由。
6. 使用 Zeabur 官方 CLI 部署或更新固定 Project 中的 Service，并保存 Service ID，避免重复创建。
7. 在私有网络上检查 Service 健康状态和运行日志。
8. 原子更新本地应用注册表，生成新的 Caddyfile 与根路径应用索引页。
9. 更新 `router` Service；只有新路由公开验证通过才确认成功。
10. 若公开验证失败，恢复上一版路由构建物，应用 Service 保留为未公开状态供排障。

## 路径兼容策略

### 框架原生 base path（优先）

适用于 Next.js、Vite、Vue Router、React Router 等。浏览器生成的静态资源、客户端跳转和回调地址都带 `/应用名/` 前缀。Caddy 保留请求路径转发。

### 代理层剥离前缀

适用于 Express、FastAPI、Flask 等以 API 或服务端路由为主的应用。Caddy 使用 `handle_path`，应用内部仍按 `/` 运行。

### 未知框架

先按剥离模式部署到私有网络并探测。HTML、静态资源、API、重定向或 WebSocket 任一关键路径异常时，不注册公网路由，并输出具体失败项。

## 安全与错误处理

- 配置写入采用临时文件加原子替换，避免注册表或 Caddyfile 半写入。
- 路径名必须规范化为小写短横线格式，拒绝空值、`router`、`api` 等保留名称和重复路径。
- 更新环境变量前先读取完整变量集、合并、显示 key 数量，再整体提交；禁止按“单变量补丁”心智直接写入。
- Service ID 是应用身份主键；重复部署必须更新原 Service，不能只按显示名盲目创建。
- 删除 Service、数据库、持久卷或路由前必须明确确认。
- 日志和错误输出自动隐藏疑似 Token、API Key、密码与连接串。

## 测试与验收

### 自动化测试

- 框架识别：Next.js、Vite、FastAPI、Docker、未知项目。
- slug：规范化、保留字、冲突和幂等注册。
- 路由：保留前缀、剥离前缀、根路径索引、WebSocket 透传。
- 配置：拒绝敏感字段、原子写入、缺失字段报错。
- 清单：Codex/Claude marketplace 与 plugin manifest 格式、相对路径存在性。

### 本机集成验证

- Codex 能列出并安装 `lab305-deploy@lab305`。
- Claude Code 能列出并安装 `lab305-deploy@lab305`。
- 两端加载的是同一个真实插件目录。
- Zeabur 官方插件可用，CLI 登录态检查不泄露 Token。

### 线上验收

- `<your-app>.zeabur.app/` 返回应用索引页。
- 示例应用路径返回 2xx，关键静态资源、客户端跳转和 API 正常。
- 构建或公开验证失败时，已有路由不受影响。
- 服务器容量不足时拒绝继续部署并给出暂停旧 Service 或提升资源的建议。

## 首版范围

首版实现本地双端插件、框架探测、注册表、Caddy 路由与索引生成、安装验证和 Zeabur 初始化检查。实际业务应用的首次部署作为端到端验收样本；数据库自动创建、批量清理、计费管理和多服务器调度不进入首版。

