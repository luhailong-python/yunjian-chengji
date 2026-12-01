# 云间城记（Yun Jian Cheng Ji）全栈总集成仓

跨平台多人道家 Q 版城市经营游戏总仓，支持 **PC + Android + iOS + 微信小游戏 / WebGL**，全仓库 **Public 且零 Git LFS**。

## 仓库结构（Submodules）

| 目录 | 仓库 | 定位 |
|---|---|---|
| `server/` | [luhailong-python/yunjian-server](https://github.com/luhailong-python/yunjian-server) | Fork 自 [luyuan-cpp/xuanming-server-mmo](https://github.com/luyuan-cpp/xuanming-server-mmo)，保留上游底座便于随时合并上游严重 Bug 修复；新增完全独立的 Go 联机城建节点 `go/city_node`（**不依赖也不启动原回合制战斗服**） |
| `client/` | [luhailong-python/yunjian-client](https://github.com/luhailong-python/yunjian-client) | **Unity `6000.6.0f1`** 跨平台客户端（HTTP + WebSocket + WebGL/微信小游戏 `.jslib` 桥接 + 等距 2.5D 城建渲染 + 道家纸面 UGUI + 自动美术导入器） |
| `art/` | [luhailong-python/OpenSC2K_20261026_061035](https://github.com/luhailong-python/OpenSC2K_20261026_061035) | 精简运行期美术交付仓（~549 MiB，无 Git LFS，包含 329 世界资产 + UI 散件 + 图标 + 字体 + 交付清单） |
| `scripts/` | 本仓内置 | 美术一键同步脚本 `sync_art_to_client.py` 与联调工具 |
| `docs/` | 本仓内置 | 联调说明与 [Codex 新增美术需求规格书](docs/codex-art-requests.md) |

## 快速启动

### 1. 同步美术到 Unity 客户端
```bash
python scripts/sync_art_to_client.py medium
```
然后在 Unity `6000.6.0f1` 打开 `client/`，点击菜单 **`云间城记 -> 1. Apply Imported Art Settings`**（已自动化配置过一次），打开 `Assets/Scenes/Main.unity` 即可运行。

### 2. 启动独立多人城建服（无需原回合制战斗服）
```bash
cd server/go/city_node
go run .
```
默认监听 `http://127.0.0.1:18080`（HTTP API + `/ws/city` WebSocket，原生支持 PC / Android / iOS / WebGL / 微信小游戏）。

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
