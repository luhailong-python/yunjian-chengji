# 《云间城记》阶段九设计方案：真·城建即战场 × 可持续良心拉收货架 × 千城演阵坊

> **日期**：2026-12-08  
> **参考上位基线**：`docs/design/fair-monetization-and-retention.md`、上游 `xuanming`（《五行奇谈》）`fair-monetization-expansion-v2.md` / `spirit-shop-v2-festival-and-bundles.md` / `tactical-puzzle-workshop-v1.md` / `project-vision.md`  
> **覆盖仓**：主控仓 `yunjian-chengji`、`server/`（`yunjian-server`，零改上游核心文件）、`battle/`（`yunjian-battle`）、`client/`（`yunjian-client` Unity 7）

---

## 一、需求分析（只解决真实短板，绝不硬扩展）

1. **打穿核心差异化王牌（为什么玩我们不玩同类）**：
   - 现有 `BuildDefenseRoadPath` 仅将道路按 `(x, y)` 排序抽点，城建→守城联动停留在 5 条隐形百分比 Buff，玩家直观感受不到「我亲手修的城就是战场」。
   - 本期升级为**真实 4-邻接连通道路寻路** + **城池实体阵眼建筑上战场**（电厂→邻近雷塔灵电共鸣、水厂→邻近水塔水脉共鸣、地标→邻近火塔聚灵共鸣）+ **城建「烟火旺街」邻接彩蛋**，让建城布局与 3 分钟守城形成肉眼可见的战术闭环（PvP 演武继续强制对称公平归一化）。
2. **打破良心商业化营收天花板（不肝、不氪、不像上班）**：
   - 现有单本游历（¥18）+ 浅层外观货架封顶不足 ¥88，且游历 6 阶免费轨送穿了主推春节主题，缺少沙盘主舞台外观与健康的社交复购出口。
   - 借鉴 `xuanming` V2 并贴合城建特点，落地：**5 期永不绝版游历书架制**、**Steam 式按缺口 8.5 折补齐包**、**城池沙盘/车马/天气/脚底阵纹/联机光标 0 数值外观**、**城池地契/蓝图整理扩容**、**「全城同乐」社交烟花/灵灯/仙茶席耗材（周封顶防蹲点）**、**好友赠礼升级（支持送游历本/免广告卡 + 防重复送 + 退款收回闸）**、**无版号小游戏纯净开关 + 2 项按需自愿激励视频点** 与 **Steam 创始城主支持者 DLC**。
3. **零买量口碑裂变漏斗（「千城演阵坊」UGC 城防考题）**：
   - 借鉴 `xuanming`《万象残局坊》：城主一键将自己的真实路网与阵眼固化为 6 位码城防考题，**必须作者亲自守过自证可解**后由战服 HMAC 签名自动转正发布；全服挑战者零数值差破关时，天然观赏题主城内的春节城貌、奇观地标、舞狮花车与护城阵纹。

---

## 二、设计分析（全链路扁平 JSON 契约，100% 兼容 Unity `JsonUtility`）

### 2.1 真·城建即战场 + 烟火旺街
- **`server/go/city_node/internal/sim/defense_topology.go`**：
  - `ExtractDefenseRoadPath`：4 邻接道路图最大连通分量 + 双趟 BFS 找最长主干（优先终点靠近城主府/市政地标，拐点保真、最多 24 点）；
  - `ExtractDefenseLandmarks`：提取最多 8 座实体阵眼（`power` 电厂 / `water` 水厂 / `civic` 城主府及市政地标）坐标，随 `CityDefenseSynergy` 下发；
  - `ComputeProsperousStreetCount`：住宅曼哈顿距离 ≤ 2 内同时邻近商业与公园记为 1 户「烟火旺街」，每户额外 +6 税银，首次达成登报喜报。
- **`battle/` 实体阵眼共鸣与考题模式**：
  - `CreateDefenseRoomRequest` / `BattleStateSnapshot` 追加 `landmarks`、`formationVfxId`、`puzzleId`、`puzzleTitle`、`isPuzzleVerify`；
  - `DefenseTower` 追加 `resonanceKind`（距电厂 ≤ 2.5 格雷塔伤害 +20%；距水厂 ≤ 2.5 格寒水塔减速 +35% 且冰圈 +0.4；距地标 ≤ 2.5 格离火塔射程 +0.6 且伤害 +15%；PvP 模式自动忽略城建阵眼确保绝对公平）；
  - `mode == "puzzle_challenge"` 采用固定公平面板（3 波标准怪潮、固定初始灵力 140、0 城建数值差），通关经 HMAC 签名回调平台服自动验题转正并刷新最少灵力纪录。

### 2.2 良心拉收 V2（`server/go/city_node/internal/domain/commerce_v2.go`）
- **硬红线不变量**：全目录 `CombatBonus == 0 && ZeroPayToWin == true`，玩家档案 `TotalCombatBonus == 0`；无任何每日打卡/签到/定时在线/插屏广告。
- **5 本永不绝版游历书架**：
  - 复用 5 季主题（`book_spring_fortune` / `book_thunder_trial` / `book_frost_river` / `book_crimson_forge` / `book_wuxing_harmony`），每本 ¥18 永久解锁高级纯外观轨；
  - 同一时刻只往 `activeJourneyBookId` 加经验，满 650 XP 自动顺延下一本未满书目；`POST /api/v1/profile/journey/select` 0 消耗随时切换；
  - 完全兼容旧 `pass_evergreen_journey` 与不带 `bookId` 的 `ClaimJourneyTierRequest`（默认映射到第 1 本书）。
- **Steam 式按缺口 8.5 折补齐包**：
  - `GET /api/v1/profile/commerce` 下发 `seriesBundles`；`POST /api/v1/profile/series/buy` 强制校验 `expectedMissingIds` 与 `expectedPriceCny` 报价防呆，差 1 件亦享 8.5 折（整数向上取整防 0 元漏洞）。
- **全城同乐社交氛围耗材**：
  - `POST /api/v1/world/celebrate`（燃放灵灯/烟花/仙茶席，单城同屏上限 5 场、自动登《云间日报》头版并广播 `city_celebration`）+ `POST /api/v1/world/celebrate/claim`（每场每账号幂等限领 1 次，周封顶 300 纪念币，UTC+8 周一 05:00 重置且抗时钟回拨）。
- **整理扩容 & 赠礼防黑卡 & 合规 IAA**：
  - 地契扩容校验 `CreateCity`（免费 2 座，持地契最多 6 座）；
  - 好友赠礼支持单品/游历书/永久免广告卡，拦截已拥有防重复送，提供 `RevokeGift` 退款精准清除受赠项并重置特权；
  - 激励视频在既有 3 周滚存池（14/周、封顶 42）上新增 `city_quick_repair`（灾后一键快修）与 `endless_clutch_shield`（单人无尽每局限 1 次续命护盾，不计榜）；服务端 `GET /api/v1/profile/commerce` 返回 `commercePolicy` 便于无版号小游戏端按开关屏蔽真钱与赠礼入口。

### 2.3 千城演阵坊（`PuzzleWorkshopActor`）
- `GET /api/v1/workshop/puzzles`（支持 `?code=` 查 6 位码，返回全部已发布考题 + 本人草稿）；
- `POST /api/v1/workshop/puzzles`（从自己当前城池实时提取真路网、阵眼与外观，生成 `draft` 考题）；
- `POST /api/v1/workshop/puzzles/like`（非作者且已通关，每人每题幂等限赞 1 次）；
- HMAC 回调 `/api/v1/internal/defense-settle` 在 `mode == "puzzle_challenge" && victory` 时自动验题转正 `draft -> published`、累加通关人数与刷新最少灵力纪录保持者。

---

## 三、漏洞分析与强制防线

| 风险 | 强制防线（单元测试必覆盖） |
|---|---|
| 书架多期并发刷经验 | `GrantJourneyXP` / `RecordBattleProgress` 仅向唯一 `activeJourneyBookId` 注入经验，满级仅顺延溢出至下一本 |
| 系列补齐包并发多扣钱 | 必须携带排序去重的 `expectedMissingIds` 与 `expectedPriceCny`，服务端现算不符直接拒回 |
| 全城同乐挂机蹲点刷币 | 每场每角色幂等限领 1 次 + 账号周上限 300 纪念币（抗时钟回拨）+ 单城并发上限 5 场 |
| 赠礼重复送 / 黑卡退款洗白 | 受赠方已拥有即拒绝不扣币；记录 `giftId`，触发 `RevokeGift` 精准移除受赠外观/特权 |
| 演阵坊发无解死局 | 新建考题强制 `draft` 不可被他人搜到，仅经 `battle/` 权威 HMAC 胜利回执才转正为 `published` |
| PvP 演武被城建阵眼或广告破坏公平 | `battle/` 对 `pvp_duel` 强制清空 `landmarks` 与城建词条，严禁激励视频介入 PvP |

---

## 四、执行步骤

1. 升级 `server/go/city_node`（真路网拓扑与旺街 + 商业化 V2 + 全城同乐 + 千城演阵坊 + 单测）。
2. 升级 `battle/`（实体阵眼共鸣 + 考题自证模式与 HMAC 回传 + 单测）。
3. 升级 `client/`（真实路网/阵眼/阵纹渲染 + 书架/补齐包/全城同乐/千城演阵坊 UI 接线 + Unity 7 编译校验）。
4. 运行 `go test` 多轮回归 + 真双服跨子模块 E2E + 更新 `docs/PROGRESS.md` + 全仓 Commit & Push。
