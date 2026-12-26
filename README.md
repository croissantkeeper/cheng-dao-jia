# 撑到家

坐北京地铁带吃的回家，在哪一站买，才能撑到家？夏天怕雪糕化，冬天怕红薯凉。

**打开就能用：<https://croissantkeeper.github.io/cheng-dao-jia/>**

![撑到家的页面截图](docs/screenshot.png)

<sub>示例画面，天气是模拟的。</sub>

选上车和到家的两个站，页面会告诉你：上车前买就行，还是到家那站再买，以及沿路每一站买的结果。

- **七种吃的：** 烤红薯、糖炒栗子、热奶茶、煎饼果子、单支雪糕、一桶冰淇淋、冰奶茶
- **实时天气：** 打开页面时获取北京的逐时预报
- **按时刻表算路线：** 27 条线、423 个站，告诉你赶得上哪趟车。不是列车实时位置
- **找站方便：** 自动定位、打字（汉字、拼音、首字母）或按线路选。位置不会上传

到家温度和融化程度是估算，多数参数还没有实测。[算法、来源和局限](docs/method.md)

## 本地运行

纯静态网页，不用安装：

    python3 -m http.server 8000

然后打开 <http://localhost:8000>。

核对路线（和另一种算法比较 13,504 段行程）：

    for i in 0 1 2 3; do python3 tests/route_check.py $i 4 & done; wait
    node tests/route.test.mjs

| 文件 | 作用 |
|---|---|
| `index.html` | 页面和食物降温、融化的计算 |
| `core.js`、`subway.json` | 路线查询和时刻表 |
| `melt.js` | 冰淇淋融化公式 |
| `src/scene.js` → `scene.js` | 立体场景的源文件和打包后的文件 |
| `src/build_subway.py` | 从原始数据生成 `subway.json` |

## 数据和许可

- 地铁时刻表：[Beijing-Subway-Tools](https://github.com/Mick235711/Beijing-Subway-Tools)，MIT（`LICENSE-timetables.txt`）
- 站点位置：[Overture Maps](https://overturemaps.org/)，© OpenStreetMap 贡献者，ODbL
- 天气：[Open-Meteo](https://open-meteo.com/)，CC BY 4.0；历史气温来自 NOAA GHCNh
- 立体场景：[three.js](https://threejs.org/)，MIT（`LICENSE-three.txt`）
