# 自建 Aurum 行情服务

Windows 和 Android 通过本机网络访问京东公开行情即可独立运行。网页需要浏览器能访问的 HTTPS 行情服务，默认入口可在部署时指定。自建服务复用仓库的行情网关和缓存逻辑。

## 选择连接方式

| 方式 | 获取行情 | 发生故障时 |
| --- | --- | --- |
| 本机直连（默认） | 直接请求京东公开行情 | 保留上次报价并退避重试，不访问公共网关 |
| 自定义服务 | 仅请求指定的 HTTPS 服务 | 保留上次报价并重试，不自动转发到其他服务 |
| 智能切换 | 优先直连，备用地址由用户填写 | 关注银行连续 3 次网络故障后切换，每隔至少 60 秒检查一次直连，连续成功两次后恢复 |

网络故障包括连接失败、超时等。休市、未变动的价格、旧报价及 HTTP 限流不计入自动切换次数。检测只在程序采集时进行，重启会重新优先尝试直连。选择本机直连并保存会清除原来填写的地址。

在「采集与提醒」中输入根地址，如 `https://prices.example.com`。不要附带账号、密码、路径、查询参数或令牌。「测试连接」只检查可达性和报价格式，测试不会新增提醒。智能切换下「测试备用」检查填写的服务。保存后再观察当前连接及来源报价时间。仅使用可信任的服务器，网关可以看到请求的 IP、银行和方向，也会影响显示价格及本机判断的提醒。

## 在自己的服务器运行

准备 Node.js 22.18 或更新版本，以及能访问京东公开行情的网络。在项目根目录或解压后的 Service 包根目录运行以下命令。服务只依赖 Node.js 内置功能，无需桌面开发环境。

```sh
ALLOWED_ORIGINS=https://woniu101.github.io PORT=8787 node --experimental-strip-types service/dev.mjs
curl -fsS http://127.0.0.1:8787/health
curl -fsS http://127.0.0.1:8787/api/quotes
```

将 ALLOWED_ORIGINS 换成实际站点的协议和域名，不带项目路径，多个来源用英文逗号分隔。服务监听本机环回地址。建议用非特权账号和进程管理器运行，在反向代理上配置证书、请求限流和日志轮转。浏览器跨域白名单不能限制原生客户端访问。

例如，已有域名解析到服务器时，可使用下列 Caddy 配置。将示例域名替换为自己的域名。

```caddyfile
prices.example.com {
    reverse_proxy 127.0.0.1:8787
}
```

从外网检查 HTTPS 的健康检查与四个行情接口，观察报价是否过期。部署 GitHub Pages 时修改仓库变量 `AURUM_API_URL`，同时检查 `AURUM_API_FALLBACKS`，重新构建网页。已手动保存旧地址的浏览器可以在行情连接中恢复默认入口。Windows 和 Android 只需在本机设置中填写新地址。回退时恢复原网页变量并重新构建，两端可切回本机直连。

## 接口约定

| GET 路径 | JSON 内容 |
| --- | --- |
| /health | ok 为 true |
| /api/quotes | quotes 是以银行 ID 为键的对象，允许部分银行失败，errors 记录失败原因 |
| /api/trend?bank=cgb&side=buy | points 按时间升序排列，每项含 time、price |
| /api/five?bank=cgb | points 同上，表示五日参考价格 |
| /api/history?bank=cgb | bars 按日期升序排列，每项含 date、open、high、low、close、change、weekend |

银行 ID 为 cgb、czb、cib、cmbc、cncb、icbc。报价项包含 bankId、buy、sell、previous、sellPrevious、timestamp、receivedAt，后两项为毫秒时间戳。客户端用来源 timestamp 判断新鲜度和去重，接收时间不能替代来源时间。价格以元/克为单位，必须大于零且不超过 1,000,000。分时用北京时间 YYYY-MM-DD HH:mm:ss，日线用 YYYY-MM-DD。

超过 120 秒的旧报价不参与触发，超前 30 秒以上或比已有报价更早的数据不予采用。提醒和偏好留在本机，服务无需接收用户的阈值或个人账号。客户端切换时保留已有提醒判断记录，避免同一条报价重复触发。
