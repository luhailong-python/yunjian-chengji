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
