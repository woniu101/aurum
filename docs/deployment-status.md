# 已部署实例

2026-12-03，服务及应用版本 v1.0.0。

- 源码：<https://github.com/woniu101/aurum>
- 网页：<https://woniu101.github.io/aurum/>
- 正式 API：<https://aurum-api.pages.dev>
- 健康检查：<https://aurum-api.pages.dev/health>

Pages Functions 提供完整行情接口，GitHub Pages 的仓库变量 `AURUM_API_URL` 指向该入口。手机已由用户确认新域名可访问。旧官方地址仅作为配置迁移标识，不再作为网络备用入口；生产网页验证仅请求新入口后，旧 `aurum-market-api` Worker 已删除，`aurum-api` Pages 保留。

## 验证

HTTPS 健康检查、六家报价、广发分时、五日及历史接口均通过，非白名单来源返回 403。此前报价接口跨请求共享 Promise 引发 Cloudflare 生命周期错误，现已只缓存完成后的 JSON，并增加阻塞请求回归测试。

网页在 360／390／430 像素宽度下检查了行情、走势、对比、日历、历史、提醒与设置，验证真实报价、触摸点位、单行周期栏、周末列、页头位置及无横向溢出。连接设置、旧地址迁移、断网提示及重试也已检查。28 项网页／数据测试和 16 项 Rust 测试通过。B 版提醒另检查了深浅主题、0／1／12／99+ 计数和四种 DPI 的原生离屏渲染，透明通道及抗锯齿覆盖率通过检查。桌面不使用 computer-use。用户已于 2026-12-03 确认本轮桌面人工验收完成；真实跨版本升级演练在后续实际版本更新时补验。v1.0.0 按最终签名构建、附件核对、正式发布、发布后渠道检查的顺序完成首发。

安装版已接入签名更新，正式发布后从 GitHub Release 获取安装包；更新清单由网页发布工作流同步到 `/updates/latest.json`。未正式发布时明确返回 `published:false`，不会推送草稿。发行包不包含 README 或 docs，附带 MIT 授权文本。详见 [桌面更新](desktop-updates.md)。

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

## 宣传片与图文介绍

README 按 60 秒宣传片的功能顺序介绍，配图由实际页面与组件在隔离夹具中生成，均标注演示数据。仓库仅保留 `docs/media/Aurum-Showcase.mp4` 最新视频及同目录字幕，封面保存在 `public/showcase/poster.webp`，均不放入正式 Release。Pages 工作流读取 `public/showcase/source.json`，校验仓库视频 SHA-256 后部署到 `/showcase/`；无需从 Release 下载宣传媒体。README 保留原生视频内嵌播放。

## v1.0.0 正式发行

2026-12-03 已发布 [v1.0.0](https://github.com/woniu101/aurum/releases/tag/v1.0.0)。云端最终构建通过 28 项网页／数据测试及 16 项 Rust 测试，候选安装包已验证签名、防篡改、SHA-256、MIT 授权和无 README/docs 的分发内容。

首发标签直接触发 Pages 时被仅允许 `main` 的环境规则拒绝。发布流程已拆分：正式发行触发 `Refresh Web After Release`，由它分派 `main` 分支的 Pages 工作流，不放宽环境部署范围。

发布后检查已通过：正式下载可访问；线上更新清单为 v1.0.0，签名与已核验的云端附件一致；宣传片视频 SHA-256 与固定配置一致，字幕可用。无界面浏览器在 1440px 与 390px 下验证 60 秒完整视频、8 个章节、字幕轨道、章节跳转及无横向溢出；README 的 16 个本地图像引用已逐项验证公网可达。

修复后的交接演练：[Refresh Web After Release #47021707245](https://github.com/woniu101/aurum/actions/runs/47021707245) 成功分派 [main 分支 Pages #47021720601](https://github.com/woniu101/aurum/actions/runs/47021720601)，两者均成功。首次标签部署失败的历史记录保留，不再由标签直接申请 Pages 环境部署。

更新签名公钥已与本机材料核对一致，云端发行实际签名验证通过；私钥仍仅保留在被 Git 忽略的本机目录及仓库加密 Actions Secret，未进入源码、视频或发行包。维护者应另行保管可恢复的离线副本。

## 1.0.0 再次收尾

2026-12-03 按维护者要求保持 1.0.0，同版本重新构建签名安装包、便携包、网页和服务分发文件。已通过 28 项网页／数据测试、20 项 Rust 测试，真实安装器签名验证和篡改拒绝检查，全部 ZIP CRC 与 SHA-256 校验。软件分发包不含 README、docs、CLI 凭证、个人数据库或宣传媒体。

本轮加入并收尾 Aurum 自绘桌面提醒、简短／详情展开、通知收起后的输入清理、窗口位置记忆和关闭方式选择。用户已确认通知残留导致的拖动问题修复，并确认新版宣传片可用；实际跨版本升级仍留待后续版本演练。

README 按宣传片顺序更新功能介绍与 16 张实际组件配图，新视频采用新的 GitHub 附件链接内嵌播放。仓库保留无版本号的最新版 MP4、字幕与封面，Release 仅保留 7 个软件及校验资源。网页分发压缩包排除宣传媒体，线上独立播放器仍由仓库视频部署。Pages 继续只从 main 分支部署，不改变环境权限。

已安装早期 1.0.0 的用户需要手动重新下载安装或覆盖便携包；版本比较不会对相同的 1.0.0 提示升级。后续常规发布仍应使用递增版本。
