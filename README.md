# 云间城记（Yun Jian Cheng Ji）全栈总集成仓

跨平台多人道家 Q 版城市经营游戏总仓，支持 **PC + Android + iOS + 微信小游戏 / WebGL**，全仓库 **Public 且零 Git LFS**。

## 仓库结构（Submodules）

| 目录 | 仓库 | 定位 |
|---|---|---|
| `server/` | [luhailong-python/yunjian-server](https://github.com/luhailong-python/yunjian-server) | 局外平台与多人城建服（Fork 自 [luyuan-cpp/xuanming-server-mmo](https://github.com/luyuan-cpp/xuanming-server-mmo)，`upstream` 低冲突同步上游修复，新增独立 `go/city_node` 零上游改动） |
| `battle/` | [luhailong-python/yunjian-battle](https://github.com/luhailong-python/yunjian-battle) | **独立实时多人战斗服**（协同守城 + PvP 攻防演武，纯 Go 零外部依赖，完全脱离原回合制战斗服，经 HMAC 票据与平台服解耦对接） |
| `client/` | [luhailong-python/yunjian-client](https://github.com/luhailong-python/yunjian-client) | **Unity `7000.0.0a22`** 全平台客户端（3 大运行时底座 + `IPlatformService` + 全小游戏/海外网页 `.jslib` 桥接 + 手柄焦点导航 + 539 张道家 Q 版与春节 UI 精灵） |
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

<!-- fair-monetization-design:start -->
## 游戏体验红线与良心商业化方案（不肝、不氪、不像上班、随时玩）

### 1. 玩家体验四条硬红线
- **不像上班（绝不逼打卡）**：不做定点领体力、不做强制每日一条龙、不做错过就血亏的限时日常、不做滚服与战力排行榜逼氪。
- **不氪（零 Pay-to-Win）**：绝不卖数值、不做概率抽卡赌数值、不做付费专属数值碾压；免费/买断玩家靠正常游玩即可体验全部核心玩法与流派毕业。
- **不肝（随时玩、随时停）**：单局节奏紧凑可控（3~12 分钟一局或随进随退）、无体力卡死限制；支持单人秒开与多人随时开黑，长时间不上线再回来也不掉队、零焦虑。
- **无痛成长**：局外养成随正常游玩自然积累，不设恶意卡点逼肝。

### 2. 按端分层的良心变现体系
- **PC / 主机端（Steam / WeGame / Epic / TapTap PC / Switch）**：低价买断制本体 + 高性价比内容扩展 DLC（新秘境、新角色合集、春节/国风主题扩展包）。
- **小游戏与网页端（微信 / 抖音 / 快手 / QQ / Poki / YouTube Playables 等）**：严禁强制插屏与误触诱导广告；仅提供**纯自愿点击的激励视频广告**（锦上添花奖励）＋**一次性低价「永久免广告特权卡」**（买断后直接跳过所有广告领奖励）。
- **全平台长期营收（明码标价纯外观直购）**：0 数值加成、拒绝概率抽卡，提供角色道家 Q 版/春节招财限定皮肤、技能/法阵/弹幕特效皮肤、入场战旗、结算 MVP 动作、头像框、称号、聊天气泡与联机快捷表情包（支持组合包折扣）。
- **「永不过期」轻量主题战令 / 游历通行证**：购买后**永久有效、绝不赛季清零逼肝**，随时上线打几把即可逐步领满外观与装饰奖励。
- **多人联机社交裂变**：联机房内一人拥有春节招财道场主题/队伍共鸣特效皮肤即可全队共享视觉氛围，并支持好友开黑拼团或外观赠礼，不破坏战力公平。
<!-- fair-monetization-design:end -->

<!-- fullstack-dev-workflow:start -->
## 全栈工程架构、AI 作图与换机无缝接续规范

1. **仓库与 Submodule + LFS 瘦身**：主控仓统一纳管美术、Unity 客户端、平台服、独立战斗服子模块；拆分大二进制与文本代码并控制 LFS 与小游戏首包体积。
2. **服务端解耦架构**：局外平台服基于 `luyuan-cpp/xuanming-server-mmo` 保留上游同步链路（业务增量隔离在独立目录，低冲突跟进上游 Bug 修复）；多人联机战斗使用**独立新建的本游戏专属战斗服**（不依赖原 MMO 回合制战斗服），通过轻量建房/票据/结算接口解耦对接。
3. **玩法核验与克制扩展**：所有核心玩法、UI 接线、服务端与客户端须通过实际编译与联调验证；仅扩展真正提升耐玩度与联机乐趣的内容，绝不硬扩展无玩点系统。
4. **Gemini 与作图两级自动兜底（首选 OpenAI API Key `gpt-image-2.6-sunburst / max` → 失效自动调用本机已登录 Codex 账号，换机可用）**：
   - 架构、协议、服务端/客户端代码、UI 接线、编译与测试全部由 **Gemini** 负责。
   - 新增/修补 UI 与美术统一调用 `%LOCALAPPDATA%\DaoGameImageApi\Invoke-ImageApi.ps1`（换新电脑可直接调用仓内 `tools/Invoke-ImageApi.ps1` 或主控工作区 `scripts/Invoke-ImageApi.ps1`，支持 Windows/macOS/Linux，严禁明文 Key 进 Git）：
     - **第一顺位**：轮换本机已配置 OpenAI API Key（DPAPI 密钥库或 `$env:OPENAI_API_KEY`），锁定 **`gpt-image-2.6-sunburst` + `max` 最高画质**，按需传入道家 Q 版标准参照原图自然融入春节元素；
     - **第二顺位（自动兜底）**：若 API Key 未配置、失效或额度耗尽，脚本自动调用**本机已登录的 Codex CLI 账号**（`codex exec --enable image_generation`，按 `gpt-image-2.6-sunburst / max` 最高规格生成并校验透明 PNG）；
     - **每次作图必须如实汇报四项来源**：① 实际生成通道（`OpenAI API Key Slot/掩码` 或 `本地已登录 Codex 账号 local_codex_cli`）；② 实际模型与画质；③ 参考图；④ 成图与 `.generation.json` 回执路径。
   - 仅当 OpenAI API Key 与本机 Codex CLI 均不可用（返回码 `2` 且 `fallback: "CODEX"`）时才停止生图并手动交接 **Codex**（Codex 只作图与切图；除本地 `.md` 外须在回复中直接贴可复制纯功能正文，不替 Codex 定画风，不含引擎/脚本/协议术语）。
5. **每完成一个功能立即 Commit + Push（换电脑无缝接续）**：
   - 每完成一个独立功能、修复、图片产出或文档交付并验证后，立即正常 `git commit` + `git push`（先推子模块及 Git LFS 实图，再更新并推主控仓指针；禁止强推）。
   - 仓内一律使用相对路径并随仓维护进度、依赖说明与 `.generation.json` 回执，确保换新电脑 `git clone --recurse-submodules` 后可直接继续开发。
<!-- fullstack-dev-workflow:end -->
