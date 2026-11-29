# 《云间城记》联机功能新增作图交接单

> 输出目录：`D:\work\image\designs\yunjian-multiplayer-v1\`
> 本正文仅说明需要制作的功能图项、用途、画布尺寸、文件名与透明/留白要求，不包含任何引擎或代码内容。

---

## 一、城主头像与头像框（输出至 `D:\work\image\designs\yunjian-multiplayer-v1\avatars\`）

### 1. 城主默认头像（10 张）
- **用途**：联机城池列表、城池在线成员栏、聊天消息头像、城主名片。
- **格式与尺寸**：`384×384` 透明底 PNG-32，主体居中，四边保留不少于 24px 透明留白（用于圆形或圆角裁切），画面内无文字。
- **文件名与内容**：
  1. `avatar_01.png` — 城主默认形象 1（年轻执政）
  2. `avatar_02.png` — 城主默认形象 2（女性执政）
  3. `avatar_03.png` — 城主默认形象 3（长者谋士）
  4. `avatar_04.png` — 城主默认形象 4（工造总管）
  5. `avatar_05.png` — 城主默认形象 5（商贸掌柜）
  6. `avatar_06.png` — 城主默认形象 6（水利督造）
  7. `avatar_07.png` — 城主默认形象 7（巡城守卫）
  8. `avatar_08.png` — 城主默认形象 8（游历使者）
  9. `avatar_09.png` — 城主默认形象 9（农林管事）
  10. `avatar_10.png` — 城主默认形象 10（宗门执事）

### 2. 城主头像框（3 张）
- **用途**：套叠在头像外围区分身份与状态。
- **格式与尺寸**：`384×384` 透明底 PNG-32，中心头像区域完全镂空透明（Alpha=0），无文字。
- **文件名**：
  1. `avatar_frame_normal.png`（普通城主头像框）
  2. `avatar_frame_owner.png`（当前城池创建者/主城主头像框）
  3. `avatar_frame_guild_leader.png`（联盟/宗门首领头像框）

---

## 二、联机功能图标（输出至 `D:\work\image\designs\yunjian-multiplayer-v1\icons\`）

- **用途**：主界面与城池 HUD 入口按钮图标，小尺寸（64–96px 显示）仍清晰可辨。
- **格式与尺寸**：`384×384` 透明底 PNG-32，最外圈像素 Alpha=0，图标主体居中，画面内无文字。
- **文件名（10 枚）**：
  1. `server_select.png` — 服务器/区服切换入口
  2. `friends.png` — 好友列表入口
  3. `chat.png` — 联机聊天入口
  4. `guild.png` — 联盟/宗门入口
  5. `trade.png` — 跨城集市/交易入口
  6. `rank.png` — 城池排行榜入口
  7. `world_map.png` — 区域联机大地图入口
  8. `mail.png` — 系统与玩家邮件入口
  9. `visit_city.png` — 访问他人城池入口
  10. `online_status.png` — 在线联机状态标识

---

## 三、区域联机大地图与城池地标（输出至 `D:\work\image\designs\yunjian-multiplayer-v1\worldmap\`）

### 1. 区域联机大地图底图（1 张）
- **用途**：全屏展示同一大区内所有玩家城池的分布位置与跨城航线，城池标记和名称由界面动态叠放。
- **格式与尺寸**：`1920×1080` PNG，画面内**严禁包含任何文字、数字或固定城池名称**，中部与四周留出可放置 12–20 个城池标记的开阔区域。
- **文件名**：`world_map_bg.png`

### 2. 大地图城池微缩地标（4 张）与归属旗帜（3 张）
- **城池地标**：`256×256` 透明底 PNG-32，底部中心对齐落点，无文字：
  1. `city_pin_village.png` — 1 级初建村落
  2. `city_pin_town.png` — 2 级兴旺城镇
  3. `city_pin_city.png` — 3 级大型城池
  4. `city_pin_capital.png` — 4 级核心主城
- **归属旗帜**：`64×64` 透明底 PNG-32，无文字：
  1. `flag_self.png` — 己方城池标记
  2. `flag_ally.png` — 盟友/好友城池标记
  3. `flag_neutral.png` — 其他玩家城池标记

---

## 本机研发导入备忘（非作图正文，不发给 Codex）

- 收到成图并落入美术仓后，在 `scripts/sync_art_to_client.py` 中补充 `assets/multiplayer/` 同步段，执行同步并由编辑器导入配置即可接入登录选区、聊天头像、好友/联盟入口与大地图界面。
