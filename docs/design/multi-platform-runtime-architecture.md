# 《云间城记》全主流热门平台架构设计（3 大运行时底座 + `IPlatformService` 适配层）

> 客户端仓库：`luhailong-python/yunjian-client`（Unity `6000.6.0f1`）
> 核心原则：全部城建玩法、联机同步与守城战局代码只面向 `IPlatformService` 与 `IRealtimeTransport` 编程，零平台 SDK 硬耦合、零裸 TCP Socket、零运行期本地文件 IO。

---

## 一、三大运行时底座 + 主机预留矩阵

| 运行时底座 | 适配器实现 | 覆盖平台与渠道 | 关键工程策略 |
| :--- | :--- | :--- | :--- |
| **PC / 桌面端底座** | `DesktopPlatformService` | Steam（含 Steam Deck 16:10）、WeGame、Epic Games Store、TapTap PC、itch.io、Windows / macOS | 键鼠 + 手柄双输入、`#if STEAMWORKS_NET` 等渠道条件编译接缝、16:10 掌机安全边距、系统剪贴板/SDK 好友邀请 |
| **原生移动端底座** | `MobilePlatformService` | TapTap、好游快爆、B 站游戏中心、4399、App Store（国区/海外）、Google Play、华为/小米/OPPO/vivo/应用宝、鸿蒙原生（HarmonyOS NEXT） | 触控平移+双指缩放、`Screen.safeArea` 刘海屏/折叠屏适配、ASTC 6x6 压缩、`medium` 档远端 CDN 分包 |
| **WebGL / WASM 小游戏底座** | `WebMiniGamePlatformService` + `YunjianWebSocket.jslib` + `YunjianPlatformBridge.jslib` | 微信(`wx`) / 抖音(`tt`) / 快手(`ks`) / QQ(`qq`) / B站(`bl`) / 支付宝(`my`) / 厂商快游戏(`qg`)；Discord Activities / YouTube Playables / Poki / CrazyGames / Telegram Mini Apps | 统一 HTTPS + WSS（自动识别各宿主 `connectSocket` 或标准 `WebSocket`）、胶囊按钮顶部安全区自动让位、小游戏/浏览器存储零文件 IO、4 MB / 20 MB 首包远端分包约束 |
| **主机平台预留** | `ConsolePlatformService` + `GamepadNavigationController` | Nintendo Switch（含 Switch 2）、PlayStation 5、Xbox Series X\|S | TV Overscan 3% 标题安全区、左摇杆平移 + LB/RB 缩放 + 全界面手柄/Tab 焦点导航，不写死鼠标交互 |

---

## 二、服务端双节点与跨平台解耦契约

1. **局外平台与大区城建服 (`server/go/city_node`, `:18080`)**：
   - 基于 `luyuan-cpp/xuanming-server-mmo` Fork，零上游核心文件改动，保留 `upstream` 远程低冲突跟进上游严重 Bug 修复。
   - 负责统一登录与 HMAC-SHA256 跨服令牌、城池模拟、防拆权限、在线头像与光标、大区地图、托管防双花商贸与邻城驰援。
2. **独立实时多人战斗服 (`server/go/defense_node`, `:18081`)**：
   - 零依赖上游旧回合制 `battle` 节点，采用 10 Hz Go Actor 房间模型，支持 **1–4 人协同守城** 与 **PvP 城主攻防演武**。
   - 通过共享 HMAC-SHA256 验签与 `/api/v1/internal/defense-settle` 幂等结算回调与平台服轻量解耦。
