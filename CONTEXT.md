# 项目上下文

## 项目目标
- 建立一个可复用的 Zeabur 快速部署能力，让 AI 编程代理能从任意本地项目完成识别、配置、部署与验证。
- 所有临时应用默认部署到截图所示 `<YOUR_SERVER_NAME>` K3s 服务器上的同一个长期 Zeabur Project，不为每个应用新建 Project。
- 每个应用在长期 Project 内保持独立 Service，并通过同一域名的路径前缀访问，例如 `/app-a`、`/app-b`。

## 当前阶段
- 插件实现、本机双端安装和线上基础设施初始化完成，等待首个真实应用验收。

## 关键约束
- 默认使用简体中文。
- 凭据不得写入仓库或日志。
- 破坏性线上操作必须先确认。
- Zeabur API、CLI 和配置格式必须依据当前官方资料验证。

## 工作区状态
- 已建立 Git 仓库、设计文档、TDD 测试、双端 marketplace 与 `lab305-deploy` 插件。
- Codex 与 Claude Code 当前安装版本为 `lab305-deploy@lab305` 0.1.1。
- Zeabur CLI 登录态有效；Project、router Service 与免费域名均已创建并验证。

## 已确认的平台能力
- Zeabur 官方 Agent Skills 同时支持 Claude Code、OpenAI Codex 与兼容 `SKILL.md` 的代理。
- Zeabur CLI 支持本地项目自动识别与部署，GraphQL/Upload API 可用于非交互自动化。
- Zeabur Project 支持多个服务，并可在创建项目时选择现有 Server。
- Zeabur Gateway 可把不同域名路由到项目内的不同服务与端口。

## 已确认的目标架构
- 长期 Project 内保持一个常驻 `router` Service，优先使用 Caddy。
- 公网域名只指向 `router`；`router` 根据路径前缀把请求转发到其他 Service 的 Zeabur 内部地址。
- 根路径 `/` 预留为应用索引页。
- 部署 Skill 负责创建或更新应用 Service，并同步更新路由注册表与 Caddy 配置。
- 首版公网入口使用 Zeabur 免费生成的 `.zeabur.app` 域名，并且只绑定到 `router` Service。
- 免费域名首选确定为 `<your-app>.zeabur.app`，显示名使用 `Lab305`，可用性以实际创建为准。

## 路径兼容原则
- 部署 Skill 必须先识别框架，再决定是否修改 base path 配置或由 Caddy 剥离路径前缀。
- 常见前端框架使用官方 base path 能力；普通 API/后端服务优先使用代理层前缀剥离。
- 未知或不兼容应用在关键路径验证通过前不得发布公网路由。

## 推荐交付形态
- 以 Zeabur 官方 Agent Skills/CLI 作为底层能力。
- 新建窄职责个人插件 `lab305-deploy`，只封装本项目已确认的部署编排与安全护栏。
- 优先采用单一源码、Codex 与 Claude Code 双入口的跨代理结构，等待用户最终确认覆盖范围。

## 分发与安装原则
- 使用 `<path-to>/lab305-deploy` 作为 `lab305-deploy` 的唯一源码与本地 marketplace，不需要 GitHub。
- 同时提供 Codex、Claude Code 与通用 `SKILL.md` 安装入口。
- 插件不携带 Zeabur Token；同一 macOS 用户下复用 Zeabur CLI 本机登录态。
- 服务器、Project、router 等非敏感目标信息由首次初始化写入本机配置，避免硬编码到公开仓库。
- marketplace 名称为 `lab305`，插件名称为 `lab305-deploy`。

## 当前线上目标
> 以下为占位符，真实的服务器 / Project / Service ID 与域名不写入本仓库，只保存在本机 `~/.config/lab305/config.json`（该文件在仓库外、且不进版本库；仓库内运行态目录 `.lab305/` 已被 `.gitignore` 忽略）。首次初始化时由 `lab305.py init-config` 写入。
- Server：`<YOUR_SERVER_NAME>`，Server ID `<YOUR_SERVER_ID>`，Project Region ID 必须为 `server-<YOUR_SERVER_ID>`。
- Project：Zeabur 实际名称 `lab305`，Project ID `<YOUR_PROJECT_ID>`。
- Router：Service 名 `router`，Service ID `<YOUR_SERVICE_ID>`，必须用该 ID 更新，禁止重复创建。
- Domain：`https://<your-app>.zeabur.app/`，只绑定 router；2026-07-14 已正常 TLS 返回 HTTP/2 200。
- Server 当前规格约 2 vCPU、3.7 GB 内存、60 GB 磁盘；初始化时已使用约 2.6 GB 内存和 28 GB 磁盘，部署前必须继续做容量检查。

## Router 构建约束
- 生成目录除 Dockerfile、Caddyfile、index.html 外，必须包含 `zbpack.json` 并设置 `dockerfile.path=\"Dockerfile\"`。
- 每次更新后检查 deployment `planType=docker`，并在构建日志中确认 Caddyfile 被复制到 `/etc/caddy/Caddyfile`。
