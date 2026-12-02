# Aurum 网页部署

采用 **GitHub Pages 静态前端 + Cloudflare Workers 行情 API**。无需购买 VPS，也无需自有域名；需要 GitHub 和 Cloudflare 账号。GitHub Pages 不能执行行情采集服务。

本仓库实例已发布，地址及验证结果见 [部署记录](deployment-status.md)。以下步骤用于重新部署或部署到其他账号。桌面程序仍由 Rust 直接采集，不依赖此 API。网页规则和缓存属于当前浏览器，不会自动同步桌面 SQLite。

## 本机体验

Node.js 22.18+，在项目根目录执行：

```sh
npm ci
npm run service:dev
```

另开终端：

```sh
npm run web:dev
```

打开终端显示的网页地址（默认 `http://127.0.0.1:1420`），进入偏好设置，把“网页行情服务”设为 `http://127.0.0.1:8787`。本机 HTTP 仅允许 localhost / 127.0.0.1；公网 API 必须 HTTPS。URL 填根地址，不含 `/api`、查询参数或账号密码。不要同时运行占用 1420 端口的桌面开发服务器。

也可在构建前设置 `VITE_MARKET_API_URL`；网页设置中保存的地址优先于构建配置。未配置地址时会提示连接服务，不展示模拟价格。

## 1. 发布行情服务

1. 修改 `service/wrangler.toml` 的 `ALLOWED_ORIGINS`，允许你的网页来源。例如仓库网页为 `https://alice.github.io/aurum/`，这里填 **`https://alice.github.io`**，不带路径或末尾斜杠。自定义域名也按实际 HTTPS origin 填写；多项用英文逗号分隔。
2. 在项目根目录运行 `npm run service:deploy`。首次 Wrangler 会提示登录 Cloudflare，由账号所有者在浏览器授权。此命令不会部署 GitHub Pages。
3. 保存返回的 `https://aurum-market-api.<你的子域>.workers.dev`。如果账号没有启用 workers.dev，按 Cloudflare 控制台提示启用后再部署。
4. 访问 `<API 地址>/health`，应返回 `ok: true`、`version: "0.5.1"`；访问 `/api/quotes` 检查六家银行的报价与错误字段。
5. 在实际网页来源测试访问。健康检查成功仅证明 API 在运行；还要检查 Worker 所在网络是否能访问京东接口。上游可能限频、变更或拒绝特定出口，本地通过不代表云端必然可用。

不需要银行账号、Cookie、登录令牌或第三方 API 密钥。不要把 Cloudflare 凭证放进 Vite 环境变量、网页代码或仓库。`ALLOWED_ORIGINS` 是浏览器跨域限制，不是 API 身份认证；公开链接仍可能被非浏览器客户端访问。

## 2. 发布 GitHub Pages

将源码放入自己的 GitHub 仓库后：

1. 仓库 **Settings → Pages → Build and deployment → Source** 选择 **GitHub Actions**。
2. **Settings → Secrets and variables → Actions → Variables** 新建仓库变量 `AURUM_API_URL`，值为上一步 Worker 根地址。
3. 默认分支为 `main` 时推送代码，或在 Actions 中手动运行 **Publish Aurum Web**。分支名不同时修改 `.github/workflows/pages.yml` 的分支配置。
4. 等待 workflow 完成，从 Pages 设置页打开网址。工作流会安装依赖、校验服务类型、运行数据与提醒测试、构建 `dist-web` 并发布。
5. 从网页进入偏好设置确认服务连接。在手机上打开同一地址，检查底部导航、图表、历史筛选和提醒弹窗。

Vite 使用相对资源路径，页面使用 hash 导航，可运行于 `/<仓库名>/` 子路径。浏览器直接打开 `index.html` 文件不能替代 HTTP/HTTPS 站点。

如使用发行版静态 ZIP，解压后的 `index.html`、`assets/` 和 `favicon.svg` 是部署根内容；该包未内置你的 API 地址，需在网页偏好设置中填写。推荐从源码通过上述 workflow 发布，统一配置默认地址。

## 数据刷新、缓存与提醒边界

- 默认刷新 **2 秒**，也可选 1／5／10／30 秒。网页请求六家银行合并接口；报价服务缓存 2 秒，所以选择 1 秒不保证每秒收到新报价。来源时间始终独立展示。
- 分时服务缓存 10 秒，五日缓存 60 秒，历史缓存 15 分钟。浏览器优先更新关注银行图表；后台页面暂停自动采集，回到前台建立提醒基线，不补发后台漏过的穿越事件。
- Worker 采用同实例合并请求、内存缓存和尽力写入的边缘 Cache API。边缘缓存按数据中心分布，不是全球唯一采集器，也不是永久历史库；命中缓存仍会执行 Worker，仍计入请求配额。
- Cloudflare 当前 Free 计划为每日 100,000 请求、每次 10ms CPU。单页持续前台按 2 秒请求约 43,200 次报价/日，另有图表请求；多人使用可能超额，历史解析也需在实际云端观察 CPU 使用。超额或限时需调整刷新间隔或服务计划，不能承诺永久免费无限量。
- 网页在当前浏览器 IndexedDB 保存规则、最近事件和行情缓存。桌面版使用本机 SQLite。两者没有账号同步或跨设备提醒。
- 网页仅在前台运行时判断阈值；系统通知需要授权和浏览器支持，部分手机浏览器不支持当前的直接通知方式，仍可看页面内记录。关闭网页后不会远程常驻监控。邮件、Webhook、Service Worker 推送和服务端规则执行未包含在 0.5。
- 行情失败保留最后有效数据和时间；过期数据不触发提醒。长期赎回 K 线没有可靠来源，不生成替代 OHLC。

## 检查与排障

```sh
npm run check:web
npm run web:build
npm run web:preview
```

网页报 CORS 时核对浏览器地址栏的 **origin** 与 Worker 白名单；`localhost` 和 `127.0.0.1` 是不同来源。报 502 时查看接口错误及 Cloudflare 日志。报价可以部分成功，失败银行有独立错误；不要把其他银行的报价当作替代数据。

默认接口：`GET /health`、`GET /api/quotes`、`GET /api/trend?bank=cgb&side=buy`、`GET /api/five?bank=cgb`、`GET /api/history?bank=cgb`。仅支持预设银行和方向，不接受任意上游 URL，也不转发访问者 Cookie、Origin 或凭证。

参考：[GitHub Pages 静态托管](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)、[Workers 配额](https://developers.cloudflare.com/workers/platform/limits/)、[Cache API 的数据中心范围](https://developers.cloudflare.com/workers/runtime-apis/cache/)。平台规则和配额以部署时官方说明为准。
