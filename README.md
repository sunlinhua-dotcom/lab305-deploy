# Lab305 Deploy

![lab305-deploy](assets/hero.png)

Lab305 Deploy 是一个仅在本机使用的 Codex + Claude 双端插件。它把多个临时 Web 应用部署到 <YOUR_SERVER_NAME> 上同一个 `Lab305` Zeabur Project，并通过一个 Caddy router 暴露为同一域名下的不同路径。

![工作流程](assets/how-it-works.png)

## 本机安装

在同一台 Mac 上，Codex 与 Claude 都直接订阅这个目录，因此源码只维护一份。将 `<path-to>` 换成你 clone 本仓库的实际路径。

```bash
codex plugin marketplace add <path-to>/lab305-deploy --json
codex plugin add lab305-deploy@lab305 --json

claude plugin marketplace add <path-to>/lab305-deploy --scope user
claude plugin install lab305-deploy@lab305 --scope user
```

同时需要安装 Zeabur 官方插件：

```bash
codex plugin marketplace add zeabur/agent-skills --json
codex plugin add zeabur@zeabur --json

claude plugin marketplace add zeabur/agent-skills --scope user
claude plugin install zeabur@zeabur --scope user
```

安装后，对任意 agent 直接说：

> 把当前项目部署到 Lab305，路径叫 demo。

更新时可说：

> 更新已部署的 Lab305 demo，不要创建重复 Service。

## 本地测试

```bash
python3 -m unittest discover -s tests -v
```

所有 Zeabur 凭据都由官方 CLI 管理；本插件只保存非敏感资源 ID 和路由映射。
