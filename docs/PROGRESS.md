# 《云间城记》全栈开发进度与换机无缝接续手册

> 本文档随主控仓 `yunjian-chengji` 持续追加维护；仓库内所有代码、脚本与配置均采用**仓库相对路径**，换电脑只需 `git clone --recurse-submodules` 即可直接开发、编译与联调。

---

## 一、环境依赖清单（新电脑前置）

| 工具 | 推荐版本 | 用途 |
| :--- | :--- | :--- |
| Git | `>= 2.40` | 克隆主控仓及 4 个子模块（**全仓零 Git LFS**，无需额外 LFS 配额） |
| Go | `>= 1.24` | 编译与运行局外平台服 `server/go/city_node` 及独立战斗服 `battle/`（纯标准库零第三方依赖） |
| Python | `>= 3.10` | 运行 `scripts/sync_art_to_client.py` 同步运行时美术到客户端 |
| Unity Editor | `7000.0.0a22`（Unity 7 系列） | 打开 `client/` 工程、打包 PC / Android / iOS / 鸿蒙 / WebGL / 小游戏 |
| 可选：Docker / `protoc` | 任意近期稳定版 | 容器编排 `deploy/docker-compose.yml`、协议语法校验 |
| 可选：本机 OpenAI Images API 密钥库 | `%LOCALAPPDATA%\DaoGameImageApi\` | 仅新增 AI 生图时配置，DPAPI 加密存在仓外（严禁写入仓库） |

---

## 二、新电脑一键拉取、同步与联调命令

```bash
# 1. 拉取主控仓及全部 4 个子模块（server / battle / client / art）
git clone --recurse-submodules https://github.com/luhailong-python/yunjian-chengji.git
cd yunjian-chengji

# 2. 将运行时美术同步到客户端（539 张 medium 档精灵，client/.gitignore 自动隔离二进制）
python scripts/sync_art_to_client.py medium

# 3. 自动化回归测试（两套 Go 服务均纯标准库零外依）
(cd server/go/city_node && go test -v ./...)
(cd battle && go test -v ./...)

# 4. 一键拉起双服（城建平台服 :18080 + 独立多人战斗服 :18081）
pwsh scripts/start_local_servers.ps1
# 或容器编排：
docker compose -f deploy/docker-compose.yml up --build
```

客户端启动：使用 Unity 打开 `client/`，打开场景 `Assets/Scenes/Main.unity` 点击 Play（不启服时也可点「本地离线预览」直接体验全部城建、大地图、商贸、权限、协同守城与 PvP 演武及新春/经典一键换肤）。

---

## 三、开发进度流水账（按时间追加）

### 2026-11-29 · 阶段零（建仓、美术零 LFS 瘦身与 V0.1 MVP）
- 美术仓 `OpenSC2K_20261026_061035` 完成去重瘦身（由 4.78 GiB 压缩至 ~549 MiB 纯运行时资产，全仓零 Git LFS）。
- 建立主控仓 `yunjian-chengji`、平台服 Fork `yunjian-server`（保留 `upstream -> luyuan-cpp/xuanming-server-mmo`）、客户端 `yunjian-client`。
- 落地 `server/go/city_node` V0.1 与 Unity 客户端基础联机城建骨架。

### 2026-11-29 · 阶段一（V2 深度多人城建模拟）
- `server/go/city_node` 实现 4 向自动连格（道路/电线/地下水管）、供电 BFS 与地下供水 BFS、RCI 需求与自然成长、财政税率/债券、地形编辑、火灾/旋风与报刊事件；`go test` 双端 E2E 通过。
- Unity 客户端接入地表/地下双视角（快捷键 `U`）、流动水体、断电告警、供水覆地、四模式热力小地图、财政预算与报刊插画弹窗（482 张精灵，0 Error / 0 Warning）。

### 2026-11-30 · 阶段二（联机大区 + 独立实时多人战斗服 + 44 张联机守城新图）
- 美术仓合入 44 张道家 Q 版联机与守城正式 PNG（`assets/multiplayer-defense/`，验收记录 `assets/multiplayer-defense/DELIVERY_QA.md`，提交 `423d785`）。
- 平台服 `go/city_node` 新增城主防拆权限（`owner/builder/visitor` + 开放共建）、在线头像与同屏光标、`RegionWorldActor` 大区地图/繁荣榜/托管防双花跨城商贸/邻城驰援，以及 HMAC-SHA256 幂等战果结算接口。
- 新建独立实时多人战斗服节点（支持 1–4 人协同守城 `coop_wave` + PvP 城主攻防演武 `pvp_duel`，零依赖上游旧回合制战斗服）。
- 客户端完成 44/44 新图全接线，修复 `footprint_hover`，补齐路网车辆动画与 `range_ring` 覆盖圈（526 张精灵，0 Error / 0 Warning）。

### 2026-11-30 · 阶段三（13 张道家 Q 版春节主题 UI 全量接入）
- 美术仓合入 13 张春节主题 UI 焕新套件（`designs/yunjian-spring-festival-ui/`，提交 `0ae31a0`）。
- 客户端 `TaoistUiFactory` 升级双主题实时无刷新切换（默认「新春主题」，顶栏一键切换「新春/经典」），完成 13/13 全部接线（含主/次按钮 `SpriteSwap` 按下态与精确九宫格切边，539 张精灵，0 Error / 0 Warning）。

### 2026-12-01 · 阶段四（全主流热门平台底座 + 独立战斗服第 4 Submodule 拆分 + 零硬编码路径收口）
- 客户端落地 **3 大运行时底座 + `IPlatformService` 适配层 + 主机预留**（桌面端 Steam/Steam Deck/WeGame/Epic/TapTap PC/itch.io、移动端 Android/iOS/鸿蒙 HarmonyOS NEXT、WebGL/WASM 国内外全小游戏 `wx/tt/ks/qq/bl/my/qg` + Discord/YouTube Playables/Poki/CrazyGames/Telegram、主机 Switch/PS5/Xbox 手柄焦点导航），8 套平台宏 Roslyn 编译 **0 Error / 0 Warning**，两份 `.jslib` 经 Node 语法校验通过，运行期 0 裸 TCP / 0 文件 IO。
- 将独立战斗服正式拆分建仓为 `luhailong-python/yunjian-battle` 并纳入主控仓第 4 个 submodule `battle/`，从 `yunjian-server` 移除重复副本，补充根目录 `deploy/docker-compose.yml` 与 `scripts/start_local_servers.ps1`。
- 双子模块连续 3 轮自动化测试全通过 + 真进程跨子模块联调 `LIVE_DUAL_SUBMODULE_OK`。
- 清除 `scripts/sync_art_to_client.py` 最后一处本机盘符回退路径，改为环境变量 `YUNJIAN_ART_ROOT` + 仓库相对路径，确保换电脑零依赖无缝接续。

### 2026-12-01 · 阶段五（不肝不氪良心商业化预留 + 深度玩法咬合 + 零包体手感打磨）
- **局外平台服 (`server/go/city_node`)**：新增 `ProfileActor` 与 `fair_commerce.go`（全目录强校验 `ZeroPayToWin: true`、永不过期「云间游历」通行证、一次性永久免广告特权卡直通自愿激励视频、多人房主主题视觉共享）、城建→守城实时联动词条 `CityDefenseSynergy`、6 阶一次性城主里程碑（无每日任务）及邻城串门贴招财符 `/api/v1/world/charm`；3 轮自动化测试 + `go build` 全通过。
- **独立多人战斗服 (`battle/`)**：新增 6 位房间邀请码（按码查房与直连）、房主主题共享、城建建筑联动词条接入（PvP 演武强制对称公平归一化）、水雷感电/水火灼烧元素联动、每波结束二选一随机道家祝福及 1 次纯自愿/免广告卡直通重随；连续 10 轮压测 0 抖动通过。
- **跨平台客户端 (`client/`)**：`IPlatformService` 4 大底座与 `YunjianPlatformBridge.jslib` 补齐按端分层商业化策略（PC/主机买断+DLC、小游戏/移动纯自愿激励视频+永久免广告卡，全端强制禁止插屏广告）；新增 `FairCommercePanel`（里程碑/零数值外观铺/永不过期游历）与零包体五声音阶程序化音效+飘字组件 `YunjianAudioAndFeedback`；升级 `DefenseBattlePanel` / `DefenseBattleRenderer` / `WorldMapPanel`；9 套平台宏 Roslyn `-warnaserror+` 编译 **0 Error / 0 Warning**，双 `.jslib` 语法与纯净度检查全通过。
- **双服真实联调**：真实编译双进程跑通跨子模块全链路 `LIVE_DUAL_E2E_FAIR_COMMERCE_OK`，沉淀设计文档 `docs/design/fair-monetization-and-retention.md`。

### 2026-12-02 · 阶段六（`combatBonus==0` 硬校验 + 组合包/赠礼/快捷表情 + 无尽模式/词缀/跳过祝福 + 场景 `EventSystem` 预挂）
- **局外平台服 (`server/`)**：全目录与玩家档案强制校验 `combatBonus == 0`；新增 MVP 结算动作、聊天气泡、联机快捷表情包与 64 折全套外观组合包（`bundle_spring_full`）；新增好友纯外观赠礼 `POST /api/v1/profile/gift` 与城内快捷表情 `send_emote`；统一扁平 JSON 响应结构（无动态 map）；3 轮单测全通。
- **独立战斗服 (`battle/`)**：新增 **无尽妖潮（`endless_wave`，支持 `withdraw_endless` 随时见好就收领奖）**、**房间词缀（`normal` / `wealth_rain` / `thunder_storm`）**、**跳过祝福换 +35 灵力（`skip_blessing`）**、**任意队友共享房间节庆视觉主题（`sharedThemeBy`）**与战局快捷表情；10 轮连续压测 0 抖动通过。
- **跨平台客户端 (`client/`)**：`Main.unity` 与 `YunjianArtImporter.cs` 正式预挂 `EventSystem` + `StandaloneInputModule`；客户端全量接入无尽模式、词缀切换、跳过祝福、组合包折扣、好友纯外观赠礼与快捷表情；9 套运行时平台宏 + Unity Editor 脚本编译 **0 Error / 0 Warning**，双服真实 E2E `LIVE_DUAL_E2E_V2_PASS`（含双服 CORS `204` 预检验证）通过。

### 2026-12-05 · 阶段七（客户端原生升级 Unity 7 `7000.0.0a22` + 战斗服动态地址同步修复 + 5 仓全量推远端）
- **Unity 7 原生升级 (`client/`)**：升级 `ProjectSettings/ProjectVersion.txt` 至 `7000.0.0a22 (dbac4d68c4de)`，更新 `Packages/manifest.json` 至 Unity 7 原生内置包（`com.unity.ugui: 7.0.0`），通过真机 Unity 7 batchmode 零错零警告编译并原生重建 `Main.unity`。
- **联调修复**：修复 `DefenseBattlePanel.cs` 在登录动态下发战斗服地址后残留默认 `:18081` 的问题；补充忽略 `server/go/city_node/data/` 与 `client/ProjectSettings/PackageManagerSettings.asset`。
- **全仓同步**：`art` / `server` / `battle` / `client` 及主控仓全部推上 `luhailong-python` 远端 `main` 并核验 SHA 一致。

### 2026-12-07 · 阶段八（借鉴 `xuanming` 落地「技能阵法/公平秒排/周常天象与多季追忆」不肝不氪升级）
- **独立战斗服 (`battle/`)**：新增 5 套免费道家护城阵法（天覆/地载/风扬/云垂/虎翼 + PvP 5% 轻克制）、5 枚机制改造型五行奇策祝福（溅射/传染/回响/破盾焚天/危急玄盾）、全服确定性周常五行天象词缀（UTC+8 周一 05:00 自动轮换）、按参战人数动态缩放怪潮、一键秒排与开放中途补位（`/api/v1/defense/quickmatch`）、PvP 逐级放宽分差（±100/±200/±300 硬上限防炸鱼）、PvP 15 秒同步暗 Ban（基础三塔永久豁免）与残局体面投降，以及「瑞兽迎春」3 波节庆模式（年兽重踏预警 + 结界/集火破招）；5 轮全套测试 0 抖动通过。
- **局外平台服 (`server/go/city_node`)**：新增 5 季 28 天无限自动循环（`GET /api/v1/season/current`）、12 点无日上限轻进度 + 满级溢出免费「往季永久徽章追忆」（`POST /api/v1/profile/season/recall`，消除绝版焦虑）、瑞兽迎春 3 胜无体力永久徽章，以及纯自愿激励视频 3 周滚存蓄水池（每周 +14、封顶 42、抗时钟回拨、零每日打卡清零）；3 轮全套测试通过，零修改上游核心文件。
- **Unity 7 客户端 (`client/`)**：全量接入周常天象提示、一键秒排/瑞兽迎春入口、5 套免费阵法切换、年兽重踏预警横幅、PvP 暗 Ban 条与体面投降、往季徽章追忆目标切换与 3 周滚存池显示；4 平台宏（Windows/WebGL/Android/iOS）Unity 7 Roslyn `-warnaserror+` 编译 **0 Error / 0 Warning**。
