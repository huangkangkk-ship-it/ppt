# PPT Web — 离线泡泡对战原型

这是一个离线单机 HTML5 Canvas 泡泡对战原型，不连接 PopTag 服务端，不需要账号或网络。

## 运行

将整个 `web` 目录保持在同一文件夹内，直接用现代浏览器打开 `index.html`。推荐 Chrome / Edge。游戏需要同时加载本地的 `sprite-v2.js`、`original-sprites.js`、`original-characters.js`、`original-map-tiles.js`、`original-map-layout.js`、`original-map-catalog.js`、`original-map-theme-assets.js`、`original-map-runtime.js`、`original-items.js` 和 `item-rules.js`，不要只复制 index.html。

## 安装到安卓 / 离线运行

- 将 `web` 目录部署到 HTTPS 静态网站（例如 GitHub Pages），首次联网打开一次游戏。
- 浏览器会缓存游戏 HTML、原版角色、地图图层、746 张原版地图模板目录、地图实际引用的原版主题图块、拾取道具素材和解码器；之后可从浏览器菜单添加到主屏幕，以独立窗口启动。
- `sw.js` 只缓存本游戏同源文件，不请求游戏服务器；首次安装仍需要联网完成缓存。
- 直接用 `file://` 打开时，浏览器通常不允许注册 Service Worker，仍可像以前一样直接运行本地文件。

## 操作

- 电脑：WASD 或方向键移动，空格放泡泡，Esc 暂停。
- 手机：屏幕左侧方向键移动，右侧“放泡泡”按钮。
- 蓝队：玩家和蓝色 AI 队友；红队：敌方 AI。

## 当前玩法

- 原版地图目录中尺寸不超过 64×64 的地图可按原始宽高解析；49×37 的 Square01 已保留在原始目录，但原始数据只有 1 个出生点且 maxPlayer=1，因此不会进入当前四人对战地图选择器；Village00 为默认地图
- 泡泡倒计时、十字形爆炸、障碍阻挡、连锁引爆
- 火力、速度、额外泡泡道具
- 基础 AI 移动、追击和危险区域回避
- 蓝红队伍与胜负判定
- 键盘及触屏控制

## 原版素材接入情况

现在已不只是圆形占位角色：四名玩家分别使用 C00-C03 原版角色模型，包含四方向行走、眨眼、死亡、受击和胜利动作的选定动画数据。

- `original-sprites.js`：选定 C00 原始 `LayerStatic` / `LayerAdjust` 二进制文件的无损 Base64 封装，并包含从原始 `fx/ObjectTable/ObjectTable.bin` 解析出的动作帧序列。
- `original-characters.js`：C01、C02、C03 的原始 Sprite v2 图层和 ObjectTable 动作帧/时序；四名玩家分别使用 C00-C03。
- `original-map-tiles.js`：Tile00 的 Grass00/Grass01、Road00/Road01/Road02、BoxGray/BoxRed/BoxOrange、Tree00、HouseBlue/Red/Yellow、Fountain00、Windmill、Herb00 原始图层；箱子破坏、喷泉、风车和草丛动作时序来自原始 ObjectTable。
- `original-map-layout.js`：原版 `fx/Map/Village00.bin` 的 15×13 格子、4 个出生点及源文件 Base64/SHA-256；地面和障碍物 ID 已按原始 ObjectTable/TileInfoList 对应到素材。
- `original-items.js`：原版 `fx/Item/Fire.bin`、`Roller.bin`、`Bomb.bin`，分别用于火力、速度和额外泡泡道具；原始二进制及清单 SHA-256 均保留。
- `item-rules.js`：按原版 ItemAttr 143 项权重、Village00 的道具覆盖表和 MSVC LCG，在开局预计算每个箱子内的隐藏道具。
- `sprite-v2.js`：浏览器端 Sprite v2 解码器，处理 BGR24 RLE、RGB565 RLE、C1 分离 Alpha、帧裁剪、hotX/hotY 对齐、双层合成及 HLS 调色支持；当前游戏使用 identity 调色，不改变原始像素。
- `ASSET-RESEARCH.md`：资源格式、索引统计、解析验证和未完成事项。

原始素材的图像内容没有被重新绘制或风格化；Base64 封装保留了所选二进制资源的原始字节。当前游戏渲染使用 identity 调色，不对原版像素做队伍染色。

## 当前限制

这仍是第一版玩法原型，不是完整原版泡泡堂复刻。当前内置 C00-C03 四套原版角色的选定动作、Tile00 原版地面/道路/房屋/树木/箱子/喷泉/风车/草丛图层、Fire/Roller/Bomb 原版道具图标，以及 Bubble00 原版泡泡与爆炸动画。新增全量地图目录解析：已从原版资源子模块读取并解码 746 张 `.bin` 地图模板，保留每格原始 ObjectTable 名称、ID、TileInfo 地形类型、出生点与原文件 SHA-256，并在网页启动前加载目录；另按地图实际引用对象批量提取各主题原始 Sprite v2 图块文件，保留原始字节和 SHA-256。网页现在会从 746 张地图模板中筛选具有至少四个出生点、支持至少四名玩家/两队且尺寸不超过 64×64 的地图；选择地图时会按原始宽高调整画布，并调用对应地图的原始对象动作与主题 Sprite v2 图层。地图主题素材构建器已通过原始 ObjectTable 的动作资源引用，提取出 1,756 个原始 Sprite v2 资源文件（原始字节合计约 49.36 MB）；当前 1,763 个地图对象均已建立动作表关联，缺失资源引用为 0。所有已提取文件保留原始字节和 SHA-256，没有重绘、调色或修改。多地图尺寸适配已通过 GitHub Actions 构建与部署检查，但尚未逐张进行浏览器画面和原版客户端对照验收。`original-map-runtime.js` 已建立按地图解析 ObjectTable 动作并按需解码对应 Sprite v2 图层、按原始 delayTicks 取动画帧的通用运行时接口；目前已接入 Village00 的地面和障碍物绘制，优先使用对应原始 ObjectTable 对象动作帧。地图目录与主题素材已完成批量提取；多地图选择、尺寸适配、原始出生点及对象动画渲染已接入第一版，但各地图特殊规则和逐张画面对照仍需继续完善。其他加权道具类型（如鞋、拳击、载具和金币）的图像与效果、音效、菜单、联网对战和完整 AI 战术仍未移植。

## 自动验证

GitHub Actions 会：
- 检查三组原始资源及 ObjectTable 索引；
- 验证原始 Sprite v2 帧表、图集边界和 RLE 像素流；
- 用 Node 实际解码 C00-C03 原始角色、Tile00 地图、Village00 地图源文件及三种拾取道具图层，并检查上游 SHA-256、原始帧索引、未染色像素及确定性道具池；
- 检查 HTML / JavaScript 语法并打包离线游戏。

在 Android 手机或投影仪浏览器上仍需实际启动验证帧率、触控和显示比例。


### 原版泡泡与爆炸素材

- `fx/Bomb/Bubble00.bin` 已按原始字节 Base64 封装，SHA-256 与上游资源仓库一致。
- 通过 `fx/ObjectTable/ObjectTable.bin` 解析 `Bomb/Bubble` 的 `00 Lock` 与 `02 ExpKill` 动作，逐帧使用原始 frameIndex / delayTicks；`0xFFFFFFFF` 末帧延时按静止帧处理。
- 游戏放置泡泡和爆炸时优先绘制原版 Sprite v2 图像；只有解码失败时才回退到程序绘制图形。
- 泡泡素材作为独立 effects 资源解码，避免角色队伍调色管线重复解码。

### Original character animation update

The game now plays the original C00 idle blink action while characters stand still. Moving interrupts the blink and resumes the matching original walk direction. The source sprite bytes and timing records are preserved; the CI workflow validates the blink frame references.

### Original character set

The resource-aware build now extracts C01, C02, and C03 directly from the original `fx` ObjectTable and Sprite v2 layer files. Together with C00, the four in-game players use distinct original character models and the original Blink, Die, Faint, Hurrah, and four directional Walk actions. The committed `original-characters.js` file contains lossless base64 copies of the original layer bytes and the original frame/timing records. To rebuild it from the read-only resource submodule, run `python3 tools/build_original_character_bundles.py --resource resource --output web/original-characters.js --characters C01 C02 C03`. CI checks the committed bundle's JavaScript syntax and decodes every included original character sprite.

### Original Tile00 map assets

The arena uses original Tile00 `Grass00/Grass01`, `Road00/Road01/Road02`, `BoxGray/BoxRed/BoxOrange`, `Tree00`, `HouseRed/HouseBlue/HouseYellow`, `Fountain00`, `Windmill`, and `Herb00` Sprite v2 files. These are losslessly embedded in `original-map-tiles.js`; the original BoxGray, BoxRed, and BoxOrange Broken actions and fountain/windmill/herb animation records come from ObjectTable. The arena layout now comes from the original `fx/Map/Village00.bin`: 15 columns by 13 rows, four original spawn points, 93 solid cells, 70 breakable boxes, and 32 open cells. The map source bytes and SHA-256 are embedded in `original-map-layout.js`; ground and block object IDs are resolved through the original ObjectTable and TileInfoList. The original Village00 item-drop table and all 143 ItemAttr definitions are preserved; the original 32,768-entry weighted pool and MSVC LCG precomputation now determine box contents. The current game displays the original Bomb, Fire, and Roller drops; other weighted item effects are not implemented yet. Other original maps are not yet wired into the game.

## 从原始资源重新生成素材包

以下命令在仓库根目录运行，要求原始资源子模块已检出；脚本只读取源文件，不修改它们：

```bash
python3 tools/build_original_character_bundles.py --resource resource --output web/original-characters.js --characters C01 C02 C03
python3 tools/build_original_map_tiles.py --resource resource --output web/original-map-tiles.js
python3 tools/build_original_map_layout.py --resource resource --map-name Village00 --output web/original-map-layout.js
python3 tools/build_original_map_catalog.py --resource resource --output web/original-map-catalog.js
python3 tools/build_original_map_theme_assets.py --resource resource --output web/original-map-theme-assets.js
python3 tools/build_original_item_sprites.py --resource resource --output web/original-items.js
```


## 经典大厅与单机房间

- 网页启动后先显示昵称登录入口，再进入本地游戏大厅。
- 可创建房间、选择原版地图、设置总人数（2–4 人）和电脑玩家数量（1–3 人）。电脑玩家自动占据房间空位。
- 开始游戏后，玩家使用 C00，电脑对手使用 C01/C02/C03 原版角色，并沿用当前 AI 移动、放置泡泡、追击和躲避危险逻辑。
- 游戏完全单机：不需要账号、不需要联网、不连接服务器；房间列表只保存在当前页面会话内。
- 对局中可返回当前房间，再次开始可重开该房间。


### 原版登录、大厅与房间界面素材

- 登录、游戏大厅、创建房间和准备房间的背景采用原始 `CAStage.bin` JPEG，面板、按钮、输入框底图、房间格子和提示面板采用原始 Sprite v2 文件，均来自 `krrr/BnbEmuResource/fx`。
- `tools/build_original_ui_assets.py` 按资源清单校验 SHA-256 后，将原始 JPEG 与 Sprite v2 文件字节无损打包到部署时生成的 `web/original-ui-assets.js`；不重绘、不改色、不裁切、不重新编码源文件。
- 浏览器通过现有 Sprite v2 解码器显示原始图像；房间座位使用 C00/C01/C02/C03 原版角色动画。动态昵称、房间名和表单文字仍由网页文本绘制。
