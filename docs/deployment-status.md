# 已部署实例

2026-12-02 完成发布及公网接口验收。

- 源码：<https://github.com/woniu101/aurum>
- 网页：<https://woniu101.github.io/aurum/>
- 行情 API：<https://aurum-market-api.aurum-gold-workbench.workers.dev>
- 健康检查：<https://aurum-market-api.aurum-gold-workbench.workers.dev/health>
- 当前桌面／服务版本：0.5.1。

Pages 已启用 Actions 发布，仓库变量 `AURUM_API_URL` 已指向上述 API；已核对公网入口脚本内置正式地址。Cloudflare Worker `aurum-market-api` 已发布，workers.dev 路由已启用，CORS 白名单包含 `https://woniu101.github.io`。

## 验证结果

本机与 GitHub Actions 两个独立网络均通过正式 HTTPS 检查：健康检查 200、六家银行报价 200、广发分时／五日／历史 200，价格与时间字段有效，非白名单网页来源按预期返回 403。

网页 HTML、脚本、样式与图标均可访问；17 项 Node 测试和 11 项 Rust 测试通过，桌面安装包及便携版已生成。桌面视觉效果继续由用户人工验收，未使用 computer-use；手机实际触摸操作也需人工确认。

首次注册域名后曾短暂出现 TLS 握手失败，随后恢复；最终验收使用 HTTPS，没有在网页中改用 HTTP，也没有关闭证书验证。

公网检查记录：[Check live market service](https://github.com/woniu101/aurum/actions/runs/46841783492)。该工作流仅手动触发，没有定时任务。也可执行：

```powershell
$env:AURUM_API_URL='https://aurum-market-api.aurum-gold-workbench.workers.dev'
node scripts/check-public-api.mjs
```

## 本机维护

本次 CLI 授权文件保存在 `.runtime-auth/`，该目录被 Git 忽略，未上传；安装包和网页包均不含凭证。当前开发环境使用项目内配置目录，重新维护时先指定相应目录：

```powershell
# GitHub 仓库／Actions
$env:GH_CONFIG_DIR=Join-Path (Get-Location) '.runtime-auth/github'
gh run list --repo woniu101/aurum

# Cloudflare 服务
$env:XDG_CONFIG_HOME=Join-Path (Get-Location) '.runtime-auth/cloudflare'
$env:WRANGLER_LOG_PATH=Join-Path (Get-Location) '.runtime-auth/logs'
npm run service:deploy
```

在其他电脑部署时重新登录，不要复制或提交凭证目录。Worker 脚本发布需要 `workers_scripts:write`，仅有 `workers:write` 不足以完成本次部署；本次另有账号／用户读取及 Worker 日志读取权限。网页访客不需要 Cloudflare 或银行授权。

部署步骤、配额和前台提醒边界见 [网页部署说明](web-deployment.md)。
