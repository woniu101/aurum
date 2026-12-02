# Aurum 行情 API

`worker.ts` 是 Cloudflare Workers 入口；`dev.mjs` 用相同代码提供本机 HTTP 网关。仅允许六家银行和固定京东公开行情路由，不需要银行登录信息。

在完整项目根目录运行 `npm run service:dev` / `npm run service:deploy`。若仅使用此服务 ZIP，安装 Node.js 22.18+ 后，在本目录运行：

```sh
node --experimental-strip-types dev.mjs
# 修改 wrangler.toml 的 ALLOWED_ORIGINS 后部署：
npx wrangler@4 deploy --config wrangler.toml
```

本机默认端口 8787。公网部署、CORS、免费额度、网页配置及提醒边界见 [部署说明](web-deployment.md)（源码项目内为 `docs/web-deployment.md`）。服务不执行用户提醒，也不存储用户规则；实时接口缓存不是持续采集历史数据库。
