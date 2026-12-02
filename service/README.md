# Aurum 行情 API

默认入口为 <https://aurum-api.pages.dev>，通过 Cloudflare Pages Functions 提供报价、分时、五日与历史数据。

在项目根目录：

```sh
npm run service:dev
npm run service:deploy
```

开发服务使用 `worker.ts`；Pages 由 `pages.ts` 复用同一网关，并打包为 `_worker.js`。配置在 `pages/wrangler.toml`。独立 Worker 是可选目标 `npm run service:deploy-worker`，使用 `worker.wrangler.toml`。

服务不保存用户规则，不执行远程提醒；缓存只共享已完成 JSON，不复用其他请求创建的异步任务。部署步骤见 [网页部署](../docs/web-deployment.md)。
