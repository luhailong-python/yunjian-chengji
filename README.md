# 云间城记（Yun Jian Cheng Ji）全栈总集成仓

跨平台多人道家 Q 版城市经营游戏总仓，支持 **PC + Android + iOS + 微信小游戏 / WebGL**，全仓库 **Public 且零 Git LFS**。

## 仓库结构（Submodules）

| 目录 | 仓库 | 定位 |
|---|---|---|
| `server/` | [luhailong-python/yunjian-server](https://github.com/luhailong-python/yunjian-server) | 局外平台与多人城建服（Fork 自 [luyuan-cpp/xuanming-server-mmo](https://github.com/luyuan-cpp/xuanming-server-mmo)，`upstream` 低冲突同步上游修复，新增独立 `go/city_node` 零上游改动） |
| `battle/` | [luhailong-python/yunjian-battle](https://github.com/luhailong-python/yunjian-battle) | **独立实时多人战斗服**（协同守城 + PvP 攻防演武，纯 Go 零外部依赖，完全脱离原回合制战斗服，经 HMAC 票据与平台服解耦对接） |
| `client/` | [luhailong-python/yunjian-client](https://github.com/luhailong-python/yunjian-client) | **Unity `6000.6.0f1`** 全平台客户端（3 大运行时底座 + `IPlatformService` + 全小游戏/海外网页 `.jslib` 桥接 + 手柄焦点导航 + 539 张道家 Q 版与春节 UI 精灵） |
| `art/` | [luhailong-python/OpenSC2K_20261026_061035](https://github.com/luhailong-python/OpenSC2K_20261026_061035) | 精简运行期美术交付仓（无 Git LFS，含城建/联机/守城与 13 张春节主题 UI 正式资产） |
| `deploy/` | 本仓内置 | 双节点编排 [docker-compose.yml](deploy/docker-compose.yml)（相对路径，换机即用） |
| `scripts/` | 本仓内置 | 美术一键同步 `sync_art_to_client.py` 与一键拉起双服 `start_local_servers.ps1` |
| `docs/` | 本仓内置 | 策划案、全平台架构文档与 UI 交接归档 |

## 快速启动（换电脑克隆即用）

### 1. 克隆全套仓库并同步美术到客户端
```bash
git clone --recurse-submodules https://github.com/luhailong-python/yunjian-chengji.git
cd yunjian-chengji
python scripts/sync_art_to_client.py medium
```

### 2. 一键启动局外平台城建服 (:18080) + 独立多人战斗服 (:18081)
```powershell
pwsh scripts/start_local_servers.ps1
```
或使用 Docker Compose：`docker compose -f deploy/docker-compose.yml up --build`。

### 3. 同步上游 `xuanming-server-mmo` 严重 Bug 修复
```bash
cd server
git fetch upstream
git merge upstream/main
```
由于 `go/city_node`、`proto/yunjian/` 与 `deploy/yunjian/` 完全独立于上游核心文件，合并上游修复基本零冲突。

<!-- multiplatform-targets:start -->
## 全主流热门平台支持目标与 Unity 跨端规范

客户端统一采用 **Unity** 开发，按 **3 大运行时底座 + 1 层 `IPlatformService` 平台适配接口** 解耦设计，一套核心代码覆盖国内外主流热门平台：

1. **PC / 桌面端底座（Windows / macOS）**
   - 目标平台：**Steam（含 Steam Deck）**、**WeGame**、**Epic Games Store**、**TapTap PC**、**itch.io**。
   - 适配要点：原生键鼠 + 手柄双输入，预留 Steamworks 适配（票据登录、好友联机邀请、成就、云存档）及 16:9 / 16:10 宽屏安全区。
2. **原生移动端底座（Android / iOS / 鸿蒙）**
   - 目标平台：**TapTap**、**好游快爆**、**B 站游戏中心**、**4399**、**App Store（国区/海外）**、**Google Play**、国内主流安卓商店（华为/小米/OPPO/vivo/应用宝），以及 **鸿蒙原生（HarmonyOS NEXT）**。
   - 适配要点：触控虚拟摇杆与按钮手势、刘海屏/折叠屏安全区适配、ASTC 贴图压缩与分包热更。
3. **WebGL / WASM 小游戏与网页底座**
   - 国内小游戏：**微信小游戏（`wx.*`）**、**抖音小游戏（`tt.*`）**、**快手小游戏**、**QQ 小游戏**、**B 站小游戏**、**支付宝小游戏**、**手机厂商快游戏（华为/OPPO/vivo/小米）**。
   - 海外网页与社交小游戏：**Discord Activities**、**YouTube Playables**、**Poki**、**CrazyGames**、**Telegram Mini Apps**。
   - 适配要点：严禁使用裸 TCP Socket，统一走 **WSS / HTTPS**；JS 桥接层自动识别 `wx.connectSocket` / `tt.connectSocket` / `ks` / 标准 `WebSocket`；运行时美术与源图严格分离，走 Addressables / CDN 远端分包加载，严控首包体积与 WASM 内存上限。
4. **主机平台预留（后期移植）**
   - 目标平台：**Nintendo Switch（含 Switch 2）**、**PlayStation 5**、**Xbox Series X|S**。
   - 适配要点：首版即做好统一手柄映射与 UI 焦点导航抽象，避免强绑定纯鼠标操作。
5. **统一解耦红线**
   - 登录、账号票据、好友邀请、支付、广告、云存档与上报统一收口至 `IPlatformService` 适配层，核心玩法与联机同步逻辑零平台耦合。
<!-- multiplatform-targets:end -->
