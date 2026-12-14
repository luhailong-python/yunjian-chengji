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

### 2026-12-08 · 阶段九（真·城建即战场 × 借鉴 `xuanming` V2 良心拉收货架 × 千城演阵坊全栈闭环）
- **策划设计落盘**：新增 [yunjian-stage9-city-battlefield-and-fair-revenue.md](planning/yunjian-stage9-city-battlefield-and-fair-revenue.md)，打穿“城建路网/阵眼直连守城战场”差异化王牌与 0 数值可持续拉收体系。
- **局外平台服 (`server/go/city_node`, `v0.5.0`)**：
  - 新增 `internal/sim/defense_topology.go`：4-邻接 BFS 真实道路连通寻路（保真拐点直通城主府）+ 城池电厂/水坊/地标实体阵眼提取 + 「烟火旺街」邻接彩蛋（住宅 2 格内同邻商肆与游园额外添税并登报）；
  - 新增 `internal/domain/commerce_v2.go` 与升级 `ProfileActor`：5 本永不绝版游历书架（单本注经 + 满级自动顺延 + 0 消耗切书，卷一 6 阶免费轨不再送穿主推春节主题）、Steam 式按缺口 8.5 折动态补齐包（报价防呆）、城池沙盘/奇观/舞狮花车/夜市花灯/八卦阵纹/御剑光标 0 数值外观、城池地契（免费 2 座扩至 6 座）与蓝图整理扩容、Steam 开山城主创始支持者 DLC、好友赠礼防重复送与渠道退款精准收回闸（`POST /api/v1/profile/gift/revoke`）、无版号小游戏物理隐藏真钱/赠礼合规策略及 2 项按需自愿激励（`city_quick_repair` 灾后一键快修 / `endless_clutch_shield` 单人无尽续命盾）；
  - 新增 `WorkshopActor`：「全城同乐」主城社交灵灯/烟花/仙茶席（单城并发上限 5 场 + 登《云间日报》头版 + 账号周封顶 300 纪念币防蹲点）与「千城演阵坊」UGC 城防考题（6 位分享码 + 作者亲自验题 HMAC 自动转正上架 + 最少灵力纪录 + 通关幂等点赞）；3 轮全套 `go test` 零抖动通过，零改上游核心文件。
- **独立战斗服 (`battle/`, `v0.4.0`)**：接入城池实体阵眼共鸣（电厂旁雷塔 +20% 伤、水坊旁寒水塔缓速 +35% 且扩冰圈、地标旁离火塔射程 +0.6/伤 +15%；PvP 模式强制清空城建阵眼保障绝对公平）、八卦大阵纹纯视觉透传、以及 `puzzle_challenge` 公平考题与自证通关 HMAC 结算回传；3 轮全套 `go test` 全通过。
- **Unity 7 客户端 (`client/`)**：`CityMapState` 升级同构 4-邻接 BFS 真实路网与实体阵眼提取；`DefenseBattleRenderer` 渲染三色城建阵眼共鸣环、核心八卦阵纹与共鸣塔高亮；`FairCommercePanel` 接入 5 本游历书架、8.5 折按缺口补齐包、全城同乐灵灯、自愿灾后快修与无版号合规隐藏闸；`DefenseBattlePanel` 接入千城演阵坊一键固化验题、6 位码挑战与点赞；Unity 7 (`7000.0.0a22`) Roslyn `-warnaserror+` 4 平台宏（Windows/WebGL/Android/iOS）全部 **0 Error / 0 Warning**，双服真进程跨子模块 E2E `LIVE_DUAL_E2E_STAGE9_PASS` 通过。


## 阶段补强：五维度深度审计与优化落地（结合 38 仓 GameDev Skills）

- **审计报告**：已新增 [docs/planning/yunjian-five-dimension-optimization-report.md](docs/planning/yunjian-five-dimension-optimization-report.md)（P0/P1/P2 分级与已验证/待实测边界说明）。
- **代码、联机安全与存档可靠性**：
  - `server/go/city_node/internal/server/json_limit.go` & `http_server.go`：全量 JSON POST 接口统一接入 `1 MiB` `http.MaxBytesReader` 限流并在 `handleProfileRevokeGift` 强制校验原赠礼方身份。
  - `server/go/city_node/internal/actor/profile_actor.go` & `workshop_actor.go`：收紧外观解锁来源枚举与考题仅作者验题转正，分享码增加碰撞重试；双档案落盘均切至 `SchemaVersion=1` + `Sync` + `.bak` 自动轮转备份与向后兼容恢复。
  - `server/go/city_node/internal/store/file_store.go` & `domain/models.go`：城池快照接入 `SchemaVersion=1`、`WriteFileAtomic` / `ReadFileWithBackup` 备份回退及单城坏档容错跳过（不阻塞其余城池加载）。
  - `server/go/city_node/internal/actor/city_actor.go`：修复 `PowerProduced == PowerDemand` 时错阻 RCI 生长的 `<=` 缺陷；区格遍历排序确定性化；`O(1)` 供水查找并减少单 Tick 重复重算；接通 `FundingServices` / `FundingTransport` 维护联动与拆除 30% 返还 / 极端赤字救济下限。
  - `battle/internal/actor/defense_actor.go` & `sim/strategy.go`：对局结束后停止模拟 Ticker 并在 `DefenseHub` 惰性回收超时空房；微调火塔伤害/射速/溅射范围保持与雷塔定位互补。
- **客户端性能、相机、光影、音频与 UI/UX**：
  - `client/Assets/Scripts/Yunjian/Platform/WebMiniGamePlatformService.cs`：修正 WebGL `_malloc` 字符串返回值签名由 `IntPtr` 改为 `string` 消除堆泄漏；`YunjianArtImporter.cs` 移除 WebGL 强制 `ASTC_6x6` 覆写。
  - `client/Assets/Scripts/Yunjian/World/CityWorldRenderer.cs` & `MinimapPanel.cs`：地下管网/供水/断电/灾情节点对象池化、脏标记缓存 `_roadCoords`、按色缓存占位精灵、复用小地图像素缓存并修正小地图点击调用 `PanToGrid`。
  - `client/Assets/Scripts/Yunjian/Camera/IsometricCameraController.cs`：加入帧率无关指数缩放/拖拽惯性、鼠标光标锚定缩放与棋盘边界钳制。
  - `client/Assets/Scripts/Yunjian/World/YunjianAtmosphereController.cs` & `Core/YunjianAudioAndFeedback.cs`：新增零后处理轻量化昼夜与节庆氛围循环；拆出 `Master/SFX/Ambience/UI` 四音频总线（平方曲线映射 + 静音/偏好持久化）及微风五声环境循环，并修复世界飘字 `TextMesh` 中文字体绑定。
  - `client/Assets/Scripts/Yunjian/UI/YunjianUiController.cs`、`SafeAreaFitter.cs`、`Platform/GamepadNavigationController.cs`：工具栏改横滑 `ScrollRect` 并展示建造成本角标；顶部动态统计拆入独立子 `Canvas`；完善分辨率/平台安全区变更检测与最顶层弹窗手柄焦点隔离。
  - `client/Assets/Editor/YunjianSpriteAtlasPrebuild.cs` & `WebOptimizer.cs`：新增构建期 `SpriteAtlasAsset` V2 自动合批预设与 WebGL Brotli/裁剪/包体巡检工具。


### 2026-12-13 · 阶段十（WebGL 真机出包与实测 × 全渠道真实 SDK 验单 × 公网 HTTPS/WSS 生产加固 × 四主题/¥6破冰包/VFX音频升级 × 万局数值仿真）
- **Unity 7 WebGL 正式出包与 Chrome 实机验收 (`client/Builds/WebGL`)**：
  - 使用 Unity `7000.0.0a22` 完成 `YunjianArtImporter.BuildWebGLDev` 真实出包（含 `SpriteAtlas V2` 自动合批与 Burst WASM 编译，实测未压缩开发包 `101.34 MB`：`WebGL.data 59.56 MB` + `WebGL.wasm 41.40 MB`）；新增零依赖静态服 [scripts/serve_webgl.py](../scripts/serve_webgl.py)（自动补齐 `application/wasm` 与 `.br`/`.gz` 头）。
  - 浏览器实机打开 `http://127.0.0.1:18088/` 跑通零报错登录（`POST /api/v1/auth/login 200` + `GET /api/v1/cities 200`）、WebSocket 进入「云岫仙城」实时渲染及四主题在线热切（新春招财 / 江南烟雨 / 蓬莱仙岛 / 经典道韵），并基于实机截屏当场修复登录页次按钮白底白字、新春底栏提示字深底暗字与城池列表行边距 3 项可读性缺陷。
- **真实渠道 SDK 鉴权与权威支付验单 (`server/go/city_node` + `client/`)**：
  - 新增 [server/go/city_node/internal/sdk/channel_sdk.go](../server/go/city_node/internal/sdk/channel_sdk.go)：接入微信 `jscode2session`、抖音 `jscode2session`、Steam `AuthenticateUserTicket`、移动端签名票据真实鉴权（`POST /api/v1/auth/channel-login`）；落地原子落盘支付订单账本（`POST/GET /api/v1/pay/orders`）与微信米大师/抖音加盐/Steam `FinalizeTxn`+DLC/AppStore+GooglePlay+TapTap 签名验单发货接口，内置 `YUNJIAN_STRICT_PAYMENT=true` 生产防绕过闸门；接入激励视频 S2S 回调与一次性 `adProof` 防重放（`POST /api/v1/ad/reward-callback`）。
  - 客户端 [YunjianPlatformBridge.jslib](../client/Assets/Plugins/WebGL/YunjianPlatformBridge.jslib) 与 [WebMiniGamePlatformService.cs](../client/Assets/Scripts/Yunjian/Platform/WebMiniGamePlatformService.cs) 补齐 `wx.login`/`tt.login`、`createRewardedVideoAd`（严格 `res.isEnded===true` 放行）与 `requestMidasPayment`/`requestGamePayment` 异步桥接；`FairCommercePanel` 接通权威下单流程。
- **公网生产部署加固 (`deploy/` + 双服安全中间件)**：
  - `city_node` 与 `battle` 双服接入每 IP 令牌桶限流（429 + `Retry-After`）、`YUNJIAN_CORS_ORIGINS` 白名单、安全响应头与 `YUNJIAN_ENV=production` 强密钥启动护栏；`RegionWorldActor` 跨城商贸挂单接入 `trade_orders.json` + `.bak` 原子持久化防重启丢银两。
  - 新增公网编排套件：[deploy/Caddyfile](../deploy/Caddyfile)（自动 HTTPS/WSS + WebGL Brotli/Gzip）、[deploy/nginx/yunjian.conf](../deploy/nginx/yunjian.conf)、[deploy/docker-compose.prod.yml](../deploy/docker-compose.prod.yml)、[deploy/.env.prod.example](../deploy/.env.prod.example)、带 SHA-256 校验与 14 天轮转的备份脚本 [deploy/scripts/backup_data.sh](../deploy/scripts/backup_data.sh) / [backup_data.ps1](../deploy/scripts/backup_data.ps1) 及 [deploy/PRODUCTION_DEPLOY_GUIDE.md](../deploy/PRODUCTION_DEPLOY_GUIDE.md)。
- **商业化内容资产、VFX 手感音频与万局蒙特卡洛仿真**：
  - 商城新增 **「江南烟雨城」(¥18)**、**「蓬莱云海仙岛」(¥28)** 两套全房共享整城主题包 + **「四海仙城全景主题集」8.5 折动态补齐包** + **「¥6 破冰首充纯外观礼盒」(`bundle_starter_lucky_6`)**（全项 `combatBonus == 0`）；`FairCommercePanel` 升级垂直 `ScrollRect` 展示全部商品并置顶 ¥6 破冰礼盒；因本机 OpenAI API Key 3 个 Slot 均 429 额度耗尽，已按规落盘纯功能 Codex 作图交接单至 [docs/codex-art-requests.md](codex-art-requests.md)。
  - 客户端 `DefenseBattleRenderer` / `IsometricCameraController` / `YunjianAudioAndFeedback` 升级多段折线天雷、抛物线离火弹道、命中扩散光环、受击闪白挤压、`trauma²` 震屏与抗叠加实时微顿帧、4 路池化 ±5% 变音五声古筝/玉磬/年兽铜锣音效、战斗自适应战鼓循环与爆发闪避（Ducking）。
  - 新增 [scripts/sim_defense_balance.py](../scripts/sim_defense_balance.py) 与 [docs/balance/monte-carlo-balance-report.md](balance/monte-carlo-balance-report.md)（10,000 局实盘基线 + 3,000 局高压探针：高压阵法极差 `6.84% <= 8%` PASS），并当场封堵仿真检出的 P0 `reinforce` 无限刷灵力冷却漏洞。
