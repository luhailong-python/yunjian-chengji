# 《云间城记》（OpenSC2K）公网生产部署指南

本指南覆盖城建平台服（`yunjian-city-node`）、独立实时战斗服（`yunjian-battle`）、HTTPS/WSS 反向代理（Caddy / Nginx）、Unity WebGL 静态托管以及定时数据备份恢复流程。

## 1. 架构与路由总览

| 路径前缀 | 上游服务 | 协议 | 说明 |
|---|---|---|---|
| `/api/v1/defense/*` | `yunjian-battle:18081` | HTTPS | 战斗房间、快速匹配、周常天象轮换 |
| `/ws/defense` | `yunjian-battle:18081` | WSS | 实时协同守城 / 瑞兽迎春 / 演武对战 |
| `/api/*`、`/healthz` | `yunjian-city-node:18080` | HTTPS | 登录、城池建设、地区贸易、工坊、商业化 |
| `/ws/city` | `yunjian-city-node:18080` | WSS | 城池实时状态同步 |
| `/` | `/srv/webgl` | HTTPS | Unity WebGL 静态资源（支持 `.br` / `.gz` / `.wasm`） |

> 生产环境下 `18080` 与 `18081` 端口仅暴露在 Docker 内网，不直接映射至公网 `0.0.0.0`，所有外部流量必须经由 Caddy 或 Nginx 的 443 端口进入。

## 2. DNS 与反向代理选型（Caddy vs Nginx）

1. **DNS 解析**：将公网域名（如 `play.example.com`）的 `A` / `AAAA` 记录指向服务器公网 IP，防火墙放行 `80/tcp`、`443/tcp`（若启用 HTTP/3 同步放行 `443/udp`）。
2. **方案 A：Caddy 自动 HTTPS（推荐，零证书维护）**
   - 直接使用 `deploy/docker-compose.prod.yml` 与 `deploy/Caddyfile`，Caddy 会自动完成 ACME 证书申请与续期，并自动转发 WebSocket Upgrade 与 `X-Forwarded-*`。
3. **方案 B：Nginx（适用于国内已完成 ICP 备案、需托管云厂商 SSL 证书的场景）**
   - 复制 `deploy/nginx/yunjian.conf` 至 `/etc/nginx/conf.d/yunjian.conf`，替换 `YOUR_DOMAIN` 与证书路径 `/etc/nginx/certs/*.pem`。
   - 若仅使用 Nginx 托管入口，可在启动 Compose 时只启动核心业务与备份服务（并将 `yunjian-city-node` / `yunjian-battle` 仅绑定 `127.0.0.1:18080` / `127.0.0.1:18081`）：
     ```bash
     nginx -t && systemctl reload nginx
     ```

## 3. 环境变量配置（零硬编码密钥）

在 `deploy/` 目录复制模板并填写真实配置（严禁提交 `.env.prod` 至 Git）：

```bash
cd deploy
cp .env.prod.example .env.prod
chmod 600 .env.prod
```

必填与渠道关键变量说明：

| 变量名 | 必填 | 说明 |
|---|---|---|
| `YUNJIAN_DOMAIN` | 是 | 公网业务域名（不含 `https://`） |
| `YUNJIAN_ENV` | 是 | 必须为 `production`（触发默认密钥与短密钥阻断） |
| `CITY_NODE_TOKEN_SECRET` | 是 | 城建服与战斗服共享 HMAC 密钥，**至少 24 位高熵随机串**（建议 `openssl rand -hex 32`） |
| `YUNJIAN_CORS_ORIGINS` | 是 | 逗号分隔的前端白名单源（如 `https://play.example.com`），禁止留空为 `*` |
| `YUNJIAN_TRUST_PROXY` | 是 | 位于 Caddy/Nginx 后必须为 `true`（仅此时信任 `X-Forwarded-For` / `X-Forwarded-Proto`） |
| `YUNJIAN_STRICT_PAYMENT` | 是 | 生产必须为 `true`，禁止跳过官方支付票据校验 |
| `YUNJIAN_RATE_LIMIT_RPS` / `BURST` | 否 | 单 IP HTTP 令牌桶限流（默认 `60` / `120`，超限返回 `429` + `Retry-After: 1`） |
| `WECHAT_APP_ID` / `WECHAT_APP_SECRET` / `WECHAT_MCH_ID` / `WECHAT_PAY_API_V3_KEY` | 微信渠道 | 微信小游戏登录与官方微信支付 v3 校验 |
| `DOUYIN_APP_ID` / `DOUYIN_APP_SECRET` / `DOUYIN_PAY_SALT` | 抖音渠道 | 抖音小游戏登录与担保支付签名校验 |
| `STEAM_APP_ID` / `STEAM_WEB_API_KEY` | Steam 渠道 | Steam 票据验证与 DLC/外观直购校验 |
| `APPLE_IAP_BUNDLE_ID` / `APPLE_IAP_SHARED_SECRET` | iOS 渠道 | App Store 官方内购收据校验 |
| `GOOGLE_PLAY_PACKAGE_NAME` / `GOOGLE_PLAY_SERVICE_ACCOUNT_JSON` | Android 渠道 | Google Play Billing 订单校验 |

## 4. 启动与运维命令

```bash
# 将 Unity WebGL 构建产物放至 deploy/webgl/（或修改 .env.prod 中 WEBGL_DIST_DIR）
cd deploy
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build

# 查看服务健康状态与日志
docker compose -f docker-compose.prod.yml --env-file .env.prod ps
curl -fsS "https://${YUNJIAN_DOMAIN}/healthz"
curl -fsS "https://${YUNJIAN_DOMAIN}/api/v1/defense/rotation"
```

## 5. 数据备份与恢复

`docker-compose.prod.yml` 内置 `yunjian-backup` 守护容器，默认每日 04:00 UTC 调用 `deploy/scripts/backup_data.sh` 归档 `/data/cities`（含城池 `*.json`、`profiles.json`、`workshop.json`/`puzzles.json`、`pay_orders.json`、`trade_orders.json`），生成 `.sha256` 校验并自动清理 14 天前旧备份。

- **Linux 手动触发一次备份**：
  ```bash
  DATA_DIR=./data BACKUP_DIR=./deploy/backups RETENTION_DAYS=14 sh deploy/scripts/backup_data.sh
  ```
- **Windows 手动触发一次备份**：
  ```powershell
  pwsh -NoProfile -File deploy/scripts/backup_data.ps1 -DataDir server/go/city_node/data -BackupDir deploy/backups -RetentionDays 14
  ```
- **从备份恢复（先停服再校验并解压）**：
  ```bash
  cd deploy
  sha256sum -c backups/yunjian-data-YYYYMMDD-HHMMSS.tar.gz.sha256
  docker compose -f docker-compose.prod.yml --env-file .env.prod stop yunjian-city-node yunjian-battle
  docker run --rm -v deploy_yunjian_city_data:/data/cities -v "$PWD/backups:/backups:ro" alpine:3.21 \
    sh -c 'rm -rf /data/cities/* && tar -xzf /backups/yunjian-data-YYYYMMDD-HHMMSS.tar.gz -C /data/cities'
  docker compose -f docker-compose.prod.yml --env-file .env.prod start yunjian-city-node yunjian-battle
  ```

## 6. 上线前安全检查清单（Go / No-Go）

- [ ] `YUNJIAN_ENV=production` 已开启，`CITY_NODE_TOKEN_SECRET` 已替换为 >= 24 位高熵随机串（城建服与战斗服一致）。
- [ ] `YUNJIAN_CORS_ORIGINS` 已锁定为正式域名白名单，使用非白名单 `Origin` 发起 `OPTIONS` 返回 `403` 且无 `Access-Control-Allow-Origin`。
- [ ] `YUNJIAN_STRICT_PAYMENT=true` 已启用，且全部发行渠道仅走官方支付接口（零外链/个人收款码、零 Pay-to-Win 数值售卖）。
- [ ] 公网仅开放 `80`/`443`，`18080`/`18081` 未暴露在宿主机公网网卡。
- [ ] `https://<domain>/healthz` 与 `https://<domain>/api/v1/defense/rotation` 均返回 `200 OK` 且包含 `X-Content-Type-Options: nosniff`、`X-Frame-Options: DENY`、`Referrer-Policy: no-referrer`。
- [ ] WebGL `.wasm.br` / `.wasm.gz` 响应头正确返回 `Content-Encoding` 与 `Content-Type: application/wasm`。
- [ ] 已手动执行一次 `backup_data.sh`（或 `backup_data.ps1`）并演练 `.sha256` 校验与恢复流程。
- [ ] 已配置离线/异地对象存储同步 `deploy/backups/`（避免单机磁盘故障丢档）。
