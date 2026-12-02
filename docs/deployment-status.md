# 已部署实例

2026-12-02，服务版本 v1.0.0。

- 源码：<https://github.com/woniu101/aurum>
- 网页：<https://woniu101.github.io/aurum/>
- 正式 API：<https://aurum-api.pages.dev>
- 健康检查：<https://aurum-api.pages.dev/health>

Pages Functions 提供完整行情接口，GitHub Pages 的仓库变量 `AURUM_API_URL` 指向该入口。手机已由用户确认新域名可访问。旧官方地址仅作为配置迁移标识，不再作为网络备用入口；生产网页验证仅请求新入口后，旧 `aurum-market-api` Worker 已删除，`aurum-api` Pages 保留。

## 验证

HTTPS 健康检查、六家报价、广发分时、五日及历史接口均通过，非白名单来源返回 403。此前报价接口跨请求共享 Promise 引发 Cloudflare 生命周期错误，现已只缓存完成后的 JSON，并增加阻塞请求回归测试。

生产网页在 360／390／430 像素宽度下通过真实数据与无横向溢出检查；连接设置、旧地址迁移、断网提示及重试也已检查。26 项网页／数据测试和 11 项 Rust 测试通过。桌面不使用 computer-use，实际拖动、圆角和系统通知留给用户人工验收；GitHub v1.0.0 发行先保留为草稿。

源码发布后可在 Actions 手动执行 `Check live market service`，也可本机运行：

```powershell
$env:AURUM_API_URL='https://aurum-api.pages.dev'
node scripts/check-public-api.mjs
```

## 本机维护

CLI 授权保存在被 Git 忽略的 `.runtime-auth/`，发行包不包含授权或个人数据库。当前环境使用项目内配置目录：

```powershell
$env:GH_CONFIG_DIR=Join-Path (Get-Location) '.runtime-auth/github'
gh run list --repo woniu101/aurum
$env:XDG_CONFIG_HOME=Join-Path (Get-Location) '.runtime-auth/cloudflare'
$env:WRANGLER_LOG_PATH=Join-Path (Get-Location) '.runtime-auth/logs'
npm run service:deploy
```

其他电脑应重新登录自己的账号，不复制凭证目录。更多配置与配额见 [部署说明](web-deployment.md)。
