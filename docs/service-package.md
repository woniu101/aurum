# Aurum 行情服务

解压后保留根目录 `package.json` 和 `service/` 目录结构，版本信息由该 JSON 提供。需要 Node.js 22.18+。

```sh
npm run service:dev
# 编辑 service/pages/wrangler.toml 的 ALLOWED_ORIGINS，并登录自己的 Cloudflare 账号后：
npm run service:deploy
```

无需安装前端依赖。此服务提供六家银行报价、分时、五日及历史接口，不保存用户账号或提醒规则，也不执行远程常驻提醒。

部署、CORS 和免费额度见 `docs/web-deployment.md`；已有公开实例见 `docs/deployment-status.md`。发行包不包含账号授权信息。

默认发布预构建的 Pages API，`pages-api/` 包含已编译的函数。修改 TypeScript 后应从源码运行 `npm run service:build-pages` 重新构建。独立 Worker 部署为可选的 `service:deploy-worker`，配置位于 `service/worker.wrangler.toml`。
