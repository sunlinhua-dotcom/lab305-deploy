# 问题与风险记录

## 当前风险

### ZEABUR-RISK-001：环境变量更新语义可能造成覆盖
- 现象：当前 Zeabur 官方 Skill 明确区分 `variable update` 与 `variable env`：前者只更新指定键，后者替换全部变量。
- 影响：错误使用 `variable env` 仍可能删除未包含的生产变量。
- 状态：已确认。`lab305-deploy` 默认只允许 `variable update`；除非用户明确要求全量替换并已有备份，否则禁止使用 `variable env`。

### ZEABUR-RISK-002：单机多服务资源争用
- 现象：多个临时应用集中在单台 K3s 服务器时，构建与运行会共享 CPU、内存和磁盘。
- 影响：服务数量上升或同时构建时可能触发 OOM，导致 K3s 或多个服务一起离线。
- 状态：设计中加入部署前容量检查、默认资源限制、闲置服务暂停与磁盘清理策略；具体阈值待读取服务器规格后确定。

### ZEABUR-RISK-003：单主机名路径路由兼容性
- 现象：Zeabur Gateway 当前官方文档描述的是域名到服务/端口的映射，未声明原生支持按 URL path 分流。
- 影响：若采用 `example.com/app-a` 形式，需要额外反向代理，并逐个处理应用 base path、静态资源与回调 URL。
- 状态：用户已确认采用路径模式；设计采用常驻 Caddy `router`，并要求部署前检测 base path、静态资源、OAuth 与 WebSocket 兼容性。

### ZEABUR-RISK-004：npmmirror 的 Zeabur CLI 版本滞后
- 现象：2026-07-14 检查时，npmmirror 返回 0.5.4；npm 官方源与 Zeabur 官方 GitHub release 均为 0.20.0。
- 影响：按默认镜像执行 `npx zeabur@latest` 会拿到旧 CLI，缺少当前 server/workspace 等命令或语义。
- 状态：已在 Skill 中加入双源版本比较；仅当镜像滞后时为 Zeabur CLI 临时使用 npm 官方源，不修改全局 registry。

### ZEABUR-RISK-005：CLI 上传的 router 被误判为 static 构建
- 现象：首次上传目录虽然包含根级 `Dockerfile`，deployment 的 `planType` 仍为 `static`；空首页可访问，但自定义 Caddyfile 不会作为 router 配置加载。
- 影响：若直接加入业务路由，会出现首页正常但 `/<slug>/` 不能代理的假成功。
- 根因：当前 CLI/zbpack 自动检测在该上传场景回退到 static；仅存在 Dockerfile 不足以保证计划类型。
- 修复：router 生成器固定写入 `zbpack.json`，通过 `dockerfile.path` 显式指定 `Dockerfile`；新增单元测试并用同一 Service ID 重新部署。
- 状态：已修复。最新 deployment `planType=docker`，构建日志确认 Caddyfile 被复制到 `/etc/caddy/Caddyfile`。
