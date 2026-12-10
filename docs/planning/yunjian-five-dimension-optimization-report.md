# 《云间城记》（OpenSC2K）五维度深度审计与优化报告

> 审计依据：`AGENTS.md`（及 `gamedev-skills-hub` 关联 38 仓游戏开发 Skills：`game-perf-patterns`、`save-systems`、`optimize-web`、`gamedev-security-audit`、`gamedev-perf-profile`、`gamedev-soak-test`、`gamedev-balance-check`、`level-design`、`game-ui-ux`、`optimize-text-mesh-pro`、`manage-sprite-atlas`、`unity-tilemap-2d`、`pixelcore`、`sprite-stacking`、`configure-2d-pixel-perfect`、`camera-systems`、`shader-programming`、`audio-design`、`optimize-audio`、`route-audio-to-mixer-groups`、`game-feel`）。
>
> 测量口径说明：本文所有代码路径、数字与结构问题均基于仓库源码与资源目录实测；涉及真机帧率、WebGL 压缩后 `.wasm/.data` 体积、Browser Profiler GPU/DrawCall 与长跑压测曲线等需真实出包/浏览器运行的指标，在未完成对应打包与实测前统一标注为 **`NOT ASSESSED`**。

---

## 一、总控已完成项（本轮不重复施工）

1. `client/Assets/link.xml` 已补齐 `Assembly-CSharp` 与 `UnityEngine.JSONSerializeModule` 防 IL2CPP/WebGL 代码裁剪规则。
2. `battle/internal/server/http_server.go` 已为 `handleQuickMatch`（L121）与 `handleRooms`（L181）补齐 `http.MaxBytesReader(w, r.Body, 1<<20)` 1 MiB 请求体上限，并通过 `go test ./...`。

---

## 二、五维度 P0 / P1 / P2 问题清单与落地策略

### 维度 ①：代码质量、联机安全、存档可靠性与运行时性能

| 优先级 | 问题定位 | 风险与影响 | 处理方案（本轮动作） |
|---|---|---|---|
| **P0** | `server/go/city_node/internal/server/http_server.go` 全部 21 个 JSON POST 接口缺少请求体大小限制 | 恶意/异常超大请求体直接触发 `json.NewDecoder(r.Body)` 无上限内存分配（OOM / DoS） | **本轮修复**：抽离统一 `decodeLimitedJSON`（内置 `http.MaxBytesReader(w, r.Body, 1<<20)`）覆盖全部 POST 接口并新增单测验证 413 拒绝路径 |
| **P0** | `server/go/city_node/internal/server/http_server.go`（`handleProfileRevokeGift`）与 `profile_actor.go`（`handleRevokeGift`）未校验操作者是否为原赠礼方或授权管理员 | 任何持有效登录态玩家均可通过猜测 `targetPlayerId` + `giftId` 恶意回收他人已收到的外观赠礼 | **本轮修复**：将 `claims.PlayerID` 传入 `RevokeGift`，强制校验 `callerID == rec.FromPlayerID`（或目标档案校验签名链路） |
| **P0** | `server/go/city_node/internal/actor/workshop_actor.go`（`handleRecordPuzzleClear` L508）无条件信任 `m.isVerify`；`handleCreatePuzzle` 未对 6 位分享码做碰撞重试 | 非作者玩家创建验证房即可绕过作者自证将草稿考题强制转正；高并发或同秒创建存在分享码覆盖 `codeIndex` 风险 | **本轮修复**：收紧草稿转正为仅当 `m.playerID == rec.Puzzle.AuthorID` 且通过验题时上架，并在生成 6 位 `ShareCode` 时加入已存在键重试循环 |
| **P0** | `server/go/city_node/internal/actor/profile_actor.go`（`handleUnlock` / `handleBuySeries`）在 `Source != "cosmetic_coins"` 时直接发货且未校验支付回执 | 测试环境联调便捷，但正式上线若直接暴露外网可被伪造直购请求绕过付款（需对接微信/Steam/Tap/Apple/Google 服务端验单） | **本轮缓解+阻塞标注**：收紧 `Source` 白名单仅允许 `cosmetic_coins \| store_direct \| dlc_entitlement` 拒绝未知来源，保持既有联调测试通过，并将「平台支付回执验签对接」标记为 **上线阻塞项（P0 Blocker）** |
| **P0** | `client/Assets/Plugins/WebGL/YunjianPlatformBridge.jslib` 与 `WebMiniGamePlatformService.cs` 通过 `IntPtr` 返回 `_malloc` 字符串且 C# 侧仅用 `Marshal.PtrToStringUTF8` 读取 | WebGL 运行期每次调用渠道探测与 `LoadPreference` 都会永久泄漏 WASM 堆内存 | **本轮修复**：将 C# `DllImport` 签名返回类型改为 `string`，由 Unity WebGL/IL2CPP 互操作层按约定接管 `_malloc` 缓冲区释放 |
| **P0** | `client/Assets/Resources` 资源体积实测达 **111.69 MB / 1,110 个文件**（`fonts` 16.96 MB 含 `NotoSansSC-VF.ttf` 16.95 MB、`ui` 40.70 MB / 335 文件、`world` 53.80 MB / 764 文件），且工程内无 `SpriteAtlas` V2 与 WebGL 优化预设 | 严重超出微信/抖音小游戏 4 MB 首包与 20 MB 总包建议阈值；运行时散图加载与切图破坏合批 | **本轮部分落地+结构标注**：新增 `SpriteAtlas` V2 预构建脚本与 `WebOptimizer` WebGL 发布配置工具；真机压缩后 `.data/.wasm` 体积与冷启动耗时为 `NOT ASSESSED`（字体瘦身与远端分包/Addressables 拆包列为持续迁移项） |
| **P1** | `file_store.go`、`profile_actor.go`、`workshop_actor.go` 原子写缺少 `Sync()`、`.bak` 双备份、版本字段与单文件容错；`RegionWorldActor.orders` 商贸挂单未落盘 | 突发断电可能丢失数据；`FileStore.LoadAll` 任意一个城市 JSON 损坏会导致全部城池加载失败；重启后世界挂单与托管银两丢失 | **本轮修复存档层**：为 `FileStore`、`ProfileActor`、`WorkshopActor` 增加共享原子写 + `.bak` 自动轮转与回退恢复、`schemaVersion` 向下兼容字段，且 `LoadAll` 单城池损坏回退 `.bak` 而不中断其余城池；商贸挂单落盘记入后续演进 |
| **P1** | `battle/internal/actor/defense_actor.go` 房间结束后 `loop()` 高频 `time.NewTicker` 永久空转且 `DefenseHub.rooms` 永不清理 | 长跑开黑后积累大量已结束房间对象与空转协程（`gamedev-soak-test` 泄漏源） | **本轮修复**：对局 `finishMatch` 后关闭高频率模拟 Ticker，并在 `DefenseHub` 增加过期已完成房间惰性/周期清理 |
| **P1** | `client/Assets/Scripts/Yunjian/World/CityWorldRenderer.cs` 与 `MinimapPanel.cs` 热路径频繁 GC 分配 | 每 3 秒 `OnStatsUpdated` 全量销毁重建地下管网/供水/断电/灾情节点；每帧 `UpdateRoadVehicles` 重构 `_roadCoords`；`CreateFallbackDiamondSprite` 不复用贴图；`MinimapPanel.Redraw` 每次 `new Color[w*h]` | **本轮修复**：引入 `SpriteRenderer` 轻量对象池、脏标记缓存 `_roadCoords`、按颜色缓存占位菱形 `Sprite`，以及复用小地图像素缓冲区 |
| **P1** | `client/Assets/Editor/YunjianArtImporter.cs` L253-259 对 `WebGL` 平台硬锁 `TextureImporterFormat.ASTC_6x6` | 桌面浏览器普遍不支持 ASTC 硬件纹理解压，引发 CPU 软解与显存翻倍 | **本轮修复**：在 WebGL 平台关闭强制 ASTC 覆写并启用标准可读性/压缩兼容策略 |
| **P2** | 30 分钟长跑 Soak Test、多端 Profiler GPU FrameTime / Heap 曲线 | 未跑实机压测与浏览器抓帧 | **`NOT ASSESSED`**（本报告明确不编造基线数值，建议后续接入自动化机器人连播 30 分钟观测协程数与内存趋势） |

---

### 维度 ②：策划文档、城建经济与守城数值平衡

| 优先级 | 问题定位 | 数值/规则诊断 | 处理方案（本轮动作） |
|---|---|---|---|
| **P1** | `server/go/city_node/internal/actor/city_actor.go` L1361 `if a.stats.PowerProduced <= a.stats.PowerDemand` | 当发电与用电恰好平配（如 `60 == 60`、供电率 100%）时仍被判为“电力不足”从而阻断 R/C/I 区格生长，与直观预期相悖 | **本轮修复**：调整为 `<`（允许满负荷平配生长），并改用有序坐标遍历 + 每 Tick 复用供水哈希查表 + 仅在确有新建建筑后按需重算供电供水 |
| **P1** | `BudgetPolicy.FundingServices` / `FundingTransport` 在 `city_actor.go` 维护结算中未参与计算，且缺少财政防死锁安全阀 | 调高/调低公共服务与交通拨款拨杆在服务端经济上无真实影响；当债券利息（`BondDebt / 200` = 每 1 万两扣 50/Tick）或大量无电道路造成长期赤字时，国库负值后玩家连拆除/重建补救也缺乏回血缓冲 | **本轮修复**：让 `FundingTransport` / `FundingServices` 适度参与路网/市政维护成本与需求修正；拆除自建非区格建筑按原造价返还 30% 银两作为防死锁微调（同时在 `Treasury < 0` 且无产出时提供基础市政救急补贴下限，避免彻底锁死），核验既有全套服务端单测回归 |
| **P1** | `battle/internal/sim/strategy.go` 防御阵塔单体/溅射效率失衡：`thunder`（Cost 40，46 伤 / 0.75s = **61.33 DPS**，射程 4.5）显著压制 `fire`（Cost 45，30 伤 / 1.1s = **27.27 DPS**，射程 3.8，Splash 2.0） | 只有敌军 3 名以上紧贴时 `fire` 总 DPS 才反超 `thunder`，常规波次性价比明显偏弱 | **本轮调整**：维持造价 `45` 不变以保持既有开局灵力组合阈值，并将单发伤害提升至 `36`、冷却调快至 `1000ms`、溅射半径扩至 `2.2`（单体 `36.0` DPS、2 目标起反超雷塔），已通过全套 `battle` 测试 |
| **P2** | 良心商业化与反「像上班」红线复核（`fair_commerce.go`、`commerce_v2.go`、`season_rotation.go`） | 全目录维持 `ZeroPayToWin == true`、`CombatBonus == 0`、无强制插屏与每日打卡惩罚、支持无尽随时撤离与未领激励池结转 | **合规通过**；多玩家样本真实通关波次曲线与胜率分布为 **`NOT ASSESSED`** |

---

### 维度 ③：UI / UX 交互层级与文本排版

| 优先级 | 问题定位 | 体验与渲染问题 | 处理方案（本轮动作） |
|---|---|---|---|
| **P1** | `YunjianUiController.cs` 将 14 项建造工具直接平铺于同一横向布局且未展示银两造价；高频 Tick 数值与静态 UI 共用单张主 `Canvas` | 窄屏/小游戏端工具栏溢出或无法完整浏览；每 3 秒银两/人口/RCI 文本变动牵连全屏 UI 重建网格 | **本轮修复**：将建造工具栏包裹为支持平滑横滑的 `ScrollRect` 并为工具卡补齐造价角标；把顶部动态统计与 RCI 条拆入独立子 `Canvas` 隔离子树脏标记；新增快捷昼夜氛围/音量调节入口 |
| **P1** | `YunjianAudioAndFeedback.cs` 世界飘字（`SpawnWorldFloatText`）未绑定中文字体；`Resources/fonts/NotoSansSC-VF.ttf`（16.95 MB）体量过大 | WebGL/移动端缺乏系统字体回退时世界飘字中文乱码/空白；大可变字体拖累首包下载 | **本轮修复飘字+标注字体瘦身**：为飘字 `TextMesh` 显式绑定 `ArtCatalog.Instance.LoadPrimaryFont()`；将 TMP 常用字集静态图集拆包与可变字体裁剪列为首包瘦身专项 |
| **P1** | `SafeAreaFitter.cs` 仅监听 `Screen.safeArea`；`GamepadNavigationController.cs` 遍历 `Selectable.allSelectablesArray` | 横竖屏或 WebGL/小游戏窗口尺寸变更及顶栏胶囊避让未能触发重算；打开二级弹窗后手柄/Tab 焦点仍会落入被遮罩挡住的底栏按钮 | **本轮修复**：补充屏幕宽高与状态栏安全区双重监听；为焦点控制器增加最顶层可见弹窗作用域过滤，仅在当前活动界面层内循环导航 |

---

### 维度 ④：美术资产、角色、骨骼与合批

| 优先级 | 问题定位 | 影响 | 处理方案（本轮动作） |
|---|---|---|---|
| **P1** | 已启用 `com.unity.modules.spriteatlas` 模块但工程内缺少 `.spriteatlasv2` 与自动化构建管线 | `world`（764 资产）与 `ui`（335 资产）未合批成图集，同屏绘制产生大量零散材质切换 | **本轮落地配置工具**：新增 `Editor/YunjianSpriteAtlasPrebuild.cs` 实现构建期通过 `IPreprocessBuildWithReport` 自动生成与配置世界/UI `SpriteAtlasAsset` V2（含 Android/iOS ASTC 与 Default 平台设置，WebGL 不强锁 ASTC） |
| **P2** | 角色四向/状态动画与伪 3D 城建多层渲染合批 | 当前工程未引入 Spine/3D 骨骼模型（均以 2D 精灵与 `Tile/Building` 层为主），后续新增角色/建筑贴图需沿用单向规则 | 保持道家 Q 版 + 明亮日景 + 春节招财元素风格一致；如后续需要新生成或修图，必须严格通过 `Invoke-ImageApi.ps1`（`gpt-image-2.6-sunburst / max`）执行 |

---

### 维度 ⑤：等距相机、昼夜光影、Shader 与音频总线

| 优先级 | 问题定位 | 体验与性能缺陷 | 处理方案（本轮动作） |
|---|---|---|---|
| **P1** | `IsometricCameraController.cs` 缩放步进无惯性、无光标锚点、无棋盘边界钳制；`MinimapPanel.cs` L190 错误调用 `FocusOnGrid(gx*2, gy*2)` | 滚轮缩放生硬跳变且不围绕光标聚焦；拖拽易飞出棋盘外；点击小地图跳转坐标错乱并重置相机缩放 | **本轮修复**：改造为基于 `1 - Mathf.Exp(-rate * Time.unscaledDeltaTime)` 的帧率无关阻尼缩放与拖拽惯性、屏幕光标锚定缩放、棋盘安全边界钳制，并新增 `PanToGrid(float gx, float gy)` 供小地图精准平移定位 |
| **P1** | `DefaultVolumeProfile.asset` 为空，场景缺乏柔和昼夜与节庆氛围过渡 | 白天/傍晚/夜间与传统/新春主题之间视觉层次单一（且 WebGL 应避免重型后处理与刺眼光污染） | **本轮落地**：新增轻量化 `YunjianAtmosphereController.cs`，基于城池 `GameMonth`（昼/暮/灯笼夜/晨）与当前主题平滑插值主方向光色温、环境光与相机清屏底色，零全屏后处理开销 |
| **P1** | `YunjianAudioAndFeedback.cs` 仅有单个 `_sfxSource`，缺少总线分离、分贝音量曲线与环境音循环 | 无法独立静音/调节环境音、音效与界面音；线性音量滑动体感不均匀；城内缺少恬淡国风环境声 | **本轮修复**：拆分为 `Master` / `SFX` / `Ambience` / `UI` 四总线（采用 `gain^2` 分贝手感映射与 `PlayerPrefs` 持久化），新增极低开销程序化五声羽调风铃/流水环境微循环 |

---

## 三、待后续人工/真机阶段收尾项（清晰边界）

1. **生产支付回执验签（P0 上线阻塞）**：接入微信小游戏/Steam/TapTap/AppStore 正式支付订单回调与幂等发奖替换 `store_direct`/`dlc_entitlement` 联调入口。
2. **首包 4 MB / 20 MB 资源瘦身迁移（P0 发布阻塞）**：将 `NotoSansSC-VF.ttf`（16.95 MB）替换为按游戏汉字表生成的静态 TMP 子集图集，并将 `Resources/world` 与 `Resources/ui` 中的非首屏高频资产迁移至 Addressables / 远端分包（依赖 Unity Editor 实机出包实测压缩体积，当前标记为 `NOT ASSESSED`）。
3. **跨城商贸挂单持久化（P1）**：为 `RegionWorldActor` 增加原子 JSON 落盘，保证重启不丢失世界托管银两。
4. **30 分钟 Soak Test 与真实浏览器性能摸底（P2）**：当前运行态指标均标注 **`NOT ASSESSED`**，待 Unity WebGL 真实出包后补测帧率、WASM 内存曲线与 DrawCall。
