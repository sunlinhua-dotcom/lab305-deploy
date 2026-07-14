# 项目进度

## 已完成
- 建立 Zeabur 快速部署能力的独立工作区。
- 确认本轮处于需求探索阶段。
- 确认固定使用 `<YOUR_SERVER_NAME>` K3s 服务器和单一长期 Project。
- 完成 Zeabur 官方 CLI、API、MCP、Agent Skills 与 Gateway 调研。
- 用户确认采用单域名路径前缀模式。
- 初步选定常驻 Caddy `router` Service 作为项目级路径入口。
- 用户确认首版使用 Zeabur 免费 `.zeabur.app` 域名。
- 用户确认域名前缀应尽量简短，已形成三个短名称候选。
- 用户选择 `Lab305`，统一入口首选确定为 `<your-app>.zeabur.app`。
- 已形成常见框架自动适配、未知框架验证失败不发布的路径兼容方案。
- 用户确认路径兼容方案。
- 完成纯官方插件、纯个人 Skill、分层跨代理插件三种交付方式比较，推荐第三种。
- 完成其他 Agent 的 Git marketplace 分发与逐机认证方案。
- 用户确认其他 Agent 均位于同一台 Mac，方案简化为本地单源码 marketplace。
- 已验证本机 Codex 0.144.1 与 Claude Code 2.1.187 均支持本地路径 marketplace，并盘点现有配置。
- 已完成正式设计文档和分步实施计划，并初始化 Git 基线。
- 已同时安装 Zeabur 官方插件与 `lab305-deploy@lab305` 0.1.0，Codex/Claude 均启用。
- 已通过 TDD 完成 Lab305 辅助脚本、Caddy router 生成器和 10 项测试。
- 已通过 Claude marketplace/plugin 严格校验与 router 生成冒烟。
- 已用 Zeabur CLI 0.20.0 核验登录态、<YOUR_SERVER_NAME> 和现有 Project；尚无 Lab305 Project。
- 已在 <YOUR_SERVER_NAME> 创建唯一 `lab305` Project，并保存非敏感 Project ID。
- 已创建唯一 `router` Service，强制使用 Dockerfile 构建并保存 Service ID。
- 已创建并公网验证 `https://<your-app>.zeabur.app/`，正常 TLS 返回 HTTP/2 200。
- 已修复 CLI 上传时 router 被误判为 static 的问题，新增防回归测试并发布插件 0.1.1。

## 进行中
- 等待首个真实业务应用进行端到端路径部署验收。

## 下一步
- 用一个真实应用完成首次端到端路径部署验收。
- 根据应用框架设置 base path 或 strip 路由，验证静态资源、API、重定向和 WebSocket。
