# 《云间城记》不肝不氪良心商业化与深度玩法咬合架构

> 本文档对应已全栈落地的 `server/`（`yunjian-server`）、`battle/`（`yunjian-battle`）与 `client/`（`yunjian-client`）实现，确保零 Pay-to-Win、零强制插屏广告、零每日上班打卡与全主流平台换机可续。

---

## 一、四条玩家体验红线（代码级强制校验）

1. **不像上班**：全项目零每日签到、零定点领体力、零限时一条龙活跃度、零赛季清零通行证；所有新手成长目标均为**一次性城主晋升里程碑**（6 阶，永久保留），游历通行证为**永不过期轨道**（`NeverExpiresPass: true`）。
2. **不氪（零 Pay-to-Win）**：`server/go/city_node/internal/domain/fair_commerce.go` 强制每一项目录商品与玩家档案满足 **`CombatBonus == 0`（`combat_bonus == 0`）且 `ZeroPayToWin: true`**；任何外观/塔效皮肤/MVP 结算动作/聊天气泡/联机快捷表情包/组合包折扣/好友赠礼均不提供伤害、血量或攻速数值；PvP 城主攻防演武在 `battle/` 内强制做对称公平归一化，杜绝城建规模或付费碾压。
3. **随时玩、随时停（不肝）**：协同守城 5 波紧凑控制在 3–5 分钟，PvP 演武 90 秒短局博弈，**无尽妖潮（`endless_wave`）支持随时撤离全额结算领奖**，无体力卡死限制，波次二选一祝福支持「选 / 重随 / 跳过换 +35 灵力」（6 秒无操作自动续波不卡队友）。
4. **绝无强制插屏与误触广告**：`IPlatformService.Monetization.allowsForcedInterstitialAd` 全平台永久为 `false`；客户端纯净度巡检禁止出现 `createInterstitialAd`。

---

## 二、按端分层良心变现体系（已接入 `IPlatformService`）

| 运行底座 | 平台渠道 | 商业模式枚举 | 已落地核心能力 |
| :--- | :--- | :--- | :--- |
| **PC / 桌面端** | Steam / Steam Deck / WeGame / Epic / TapTap PC / itch.io | `BuyToPlayPlusDlc` | 低价买断 + 高性价比内容/节气扩展包 DLC（`dlc_spring_fest_pack`），0 广告 |
| **主机端预留** | Switch / PS5 / Xbox Series | `BuyToPlayPlusDlc` | 买断制本体 + DLC 预留，0 广告 |
| **WebGL / 小游戏** | 微信 / 抖音 / 快手 / QQ / B站 / 支付宝 / 厂商快游戏 / Discord / YouTube Playables / Poki / CrazyGames / Telegram | `FreeWithVoluntaryAdAndCosmetics` | 纯自愿激励视频（`blessing_reroll` / `cosmetic_coin_bonus` / `theme_trial_24h`）+ **一次性永久免广告特权卡**（`entitlement_ad_free_forever`，买断后所有自愿视频点直接跳过领奖） |
| **原生移动端** | TapTap / 好游快爆 / B站 / 4399 / App Store / Google Play / 鸿蒙 NEXT | `FreeWithCosmeticsAndAdFree` | 免费体验全部玩法 + 0 数值外观直购 + 永久免广告特权卡 |
| **全平台长期营收** | 全渠道统一 | `ProfileActor` + `FairCommercePanel` | 明码标价纯外观（招财迎春主题、五雷天师金印/醒狮爆竹塔效、招财金框、称号、入场战旗、拱手 MVP 动作、祥云聊天气泡、道家快捷表情包与 64 折组合包）+ 好友纯外观赠礼（`/api/v1/profile/gift`）+ **永不过期「云间游历」通行证** + **任意队友房间主题视觉共享裂变** |

---

## 三、少而精的深度咬合与实机手感升级

1. **城建 ↔ 战斗双向联动**：
   - `CityActor.computeDefenseSynergy()` 将真实电厂、水塔、消防署/医馆、市政地标转化为协同守城词条（雷塔攻速、寒水缓速、抢修回血、开局灵力与耐久上限），建房间时带入 `battle/` 生效；
   - 守城胜利后回调平台服解锁奇观地标图纸（藏书阁/仙舟渡/招财城主府）并推进游历经验与一次性里程碑。
2. **局内策略爽点与 3 分钟好友短局闭环**：
   - **6 位房间邀请码（如 `YJM8EV`）**：一键分享、按码查房与直连入房，同房免费观赏房主共享主题皮肤；
   - **原生元素联动**：寒水减速 + 雷霆阵塔触发「水雷感电」爆伤，寒水减速 + 离火焚阵触发「水火灼烧」；
   - **波次二选一随机道家祝福**：每清 1 波弹出 2 项策略祝福（含 1 次纯自愿/免广告卡直通重随）；
   - **邻城串门贴招财符**：大地图一键赴邻城贴符添喜，双方获银两/荣誉与游历经验。
3. **零包体手感打磨**：
   - `YunjianAudioAndFeedback.cs` 采用纯内存程序化五声音阶合成音效 + 对象池世界飘字 + 轻触觉震动，不增加 1 KB 二进制音频首包体积，100% 兼容 WebGL / 微信小游戏。
