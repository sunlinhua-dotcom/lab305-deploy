# Lab305 Deploy Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 创建可由 Codex 与 Claude Code 在同一台 Mac 上共享的 `lab305-deploy` 本地插件，并验证其配置、框架探测、路由生成和安装流程。

**Architecture:** 以 Zeabur 官方 Agent Skills/CLI 为底层资源操作层；个人插件提供一个纯 Python 标准库辅助工具管理非敏感配置、应用注册表和 Caddy 路由。插件与两个 marketplace 清单全部保存在当前仓库，Codex/Claude 通过本地路径加载同一份源码。

**Tech Stack:** Python 3 标准库、`unittest`、JSON、Caddyfile、Codex Plugin、Claude Code Plugin、Zeabur CLI。

---

### Task 1: 建立版本基线与文档

**Files:**
- Create: `.gitignore`
- Create: `docs/plans/2026-07-14-lab305-deploy-design.md`
- Create: `docs/plans/2026-07-14-lab305-deploy-implementation.md`
- Modify: `LOG.md`
- Modify: `CONTEXT.md`
- Modify: `Progress.md`

**Step 1:** 初始化 Git，并创建忽略本地运行态、缓存、密钥和 worktree 的规则。

**Step 2:** 验证设计与实施计划文件存在且不包含 Token 模式。

**Step 3:** 提交文档基线。

### Task 2: 安装 Zeabur 官方底层插件并核对 CLI

**Files:**
- Modify: `LOG.md`

**Step 1:** 在 Codex 与 Claude Code 中添加 `zeabur/agent-skills` marketplace。

**Step 2:** 安装并列出 `zeabur@zeabur`。

**Step 3:** 读取官方 `zeabur-deploy`、`zeabur-project-create`、`zeabur-variables`、`zeabur-domain-url` Skills 的当前命令。

**Step 4:** 使用 npmmirror 执行 Zeabur CLI 只读帮助与认证状态检查。

### Task 3: 用 TDD 实现 Lab305 辅助工具

**Files:**
- Create: `tests/test_lab305.py`
- Create: `plugins/lab305-deploy/scripts/lab305.py`

**Step 1: 写失败测试**

覆盖 slug 规范化、保留字拒绝、Next/Vite/FastAPI 识别、敏感字段拒绝、幂等注册、冲突检测和 Caddy 路由渲染。

**Step 2: 验证测试失败**

Run: `python3 -m unittest tests/test_lab305.py -v`

Expected: 因 `lab305.py` 尚不存在或目标 API 缺失而失败。

**Step 3: 实现最小代码**

提供 `normalize_slug`、`detect_project`、`load_config`、`save_config`、`register_app`、`render_caddyfile`、`render_index` 与 CLI 子命令。

**Step 4: 验证测试通过**

Run: `python3 -m unittest tests/test_lab305.py -v`

Expected: 全部 PASS。

**Step 5:** 运行 `python3 -m py_compile plugins/lab305-deploy/scripts/lab305.py`。

### Task 4: 创建路由资产与双端插件清单

**Files:**
- Create: `.agents/plugins/marketplace.json`
- Create: `.claude-plugin/marketplace.json`
- Create: `plugins/lab305-deploy/.codex-plugin/plugin.json`
- Create: `plugins/lab305-deploy/.claude-plugin/plugin.json`
- Create: `plugins/lab305-deploy/skills/lab305-deploy/SKILL.md`
- Create: `plugins/lab305-deploy/assets/router/Dockerfile`
- Create: `plugins/lab305-deploy/assets/router/Caddyfile`
- Create: `plugins/lab305-deploy/assets/router/index.html`
- Create: `tests/test_manifests.py`

**Step 1: 写失败测试**

验证 marketplace 名称、plugin 名称、必需 policy、技能路径和所有相对资源路径。

**Step 2: 验证测试失败**

Run: `python3 -m unittest tests/test_manifests.py -v`

Expected: 因清单文件不存在而失败。

**Step 3:** 使用 `plugin-creator` 脚本生成 Codex 基础结构，再用 `apply_patch` 补齐双端清单、Skill 和 router 资产。

**Step 4:** 运行 manifest 测试直到通过。

**Step 5:** 运行 Claude 严格验证和 JSON 解析检查。

### Task 5: 安装本地插件并完成集成验证

**Files:**
- Modify: Codex 用户级 marketplace 配置（通过 CLI）
- Modify: Claude Code 用户级 marketplace 配置（通过 CLI）

**Step 1:** 添加 `<path-to>/lab305-deploy` 为 Codex 本地 marketplace。

**Step 2:** 安装 `lab305-deploy@lab305` 并确认状态为 enabled。

**Step 3:** 添加相同路径为 Claude Code user-scope marketplace。

**Step 4:** 安装 `lab305-deploy@lab305` 并确认状态为 enabled。

**Step 5:** 核对两端解析到同一插件源码。

### Task 6: Lab305 初始化检查与收口

**Files:**
- Modify: `LOG.md`
- Modify: `CONTEXT.md`
- Modify: `Progress.md`
- Modify: `bugs.md`

**Step 1:** 运行全量单元测试、Python 编译、JSON/插件验证。

**Step 2:** 检查 Zeabur 登录态、workspace、服务器和 Project 列表；不得打印 Token。

**Step 3:** 若当前登录态和 CLI 能力允许，生成非敏感本机配置草案；线上创建动作必须逐项记录结果。

**Step 4:** 运行 `git diff --check`、敏感信息扫描与 `git status --short`。

**Step 5:** 补全项目日志和三件套，记录验证证据与未执行的线上步骤。

