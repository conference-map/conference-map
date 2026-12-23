# Conference Map

[![Sync data & deploy](https://github.com/conference-map/conference-map/actions/workflows/deploy.yml/badge.svg)](https://github.com/conference-map/conference-map/actions/workflows/deploy.yml)

网站：<https://confmap.xiangzi34.com/> · [版本说明](https://github.com/conference-map/conference-map/releases) · [English](README.en.md)

学术会议的举办城市、会期和投稿截止时间，标在一张世界地图上。界面有中文和英文两种。地图画成一张星图：会议城市是星，海面上是此刻的星空，每颗恒星都画在它正在天顶的那个地点。

[![Conference Map 的计算机学科页面](site/assets/og.jpg)](https://confmap.xiangzi34.com/)

- **每个会议一页**：下一届的会期、地点和截稿时间，往届在哪里举办、什么时候截稿，都附官方来源，例如 [ICRC](https://confmap.xiangzi34.com/physics/icrc/)。
- **订阅日历**：可以订阅一个会议，也可以订阅一个学科里某个级别、某个领域的会议，日期有变动时日历会自动更新。
- **搜索**：在任何一页都能搜到所有学科的会议，也可以搜城市、国家和年份。

[![人类基因组大会（HGM）的页面，历届的举办城市在地图上连成一条线](docs/conference.zh.jpg)](https://confmap.xiangzi34.com/life/hgm/)

## 收录范围

- **计算机**：数据来自 [ccfddl/ccf-deadlines](https://github.com/ccfddl/ccf-deadlines)，每天同步，可按 CCF、CORE、清华 TH-CPL 分级筛选。
- **医学、生命科学、物理与天文、化学与材料、数学与统计、地球与环境、工程技术、经济管理、人文社科**：各领域的主要会议，由本项目整理自会议官网，分“旗舰”和“重要”两级，见[收录标准](CONTRIBUTING.md#收录标准)。

截稿时间统一换算成你所在的时区。官网没写时区的，日期照官网显示并注明，倒计时按全球最早的时区（UTC+14）计算，不会比官网晚。投稿前请以会议官网为准。

## 数据怎么更新

- 计算机会议每天从 ccf-deadlines 自动同步。
- 其他学科由 AI 助手（Codex）定期到会议官网核对：刚截稿的（看有没有延期）、日期或地点没定的、缺下一届的，以及该公布截稿时间却还没列的。改动之后，脚本再到来源页面上查找日期、城市和截止日期，找不到的重新打开页面核对。
- 发现错误或缺了会议，请[填表告诉我们](https://github.com/conference-map/conference-map/issues/new/choose)，或者直接提 PR，做法见[参与维护](CONTRIBUTING.md)。

## 使用数据

每个学科有一个 JSON 文件，和网站同时更新，可以直接读取：

```
https://confmap.xiangzi34.com/data/<学科>.json
```

`<学科>` 是 `cs`、`medicine`、`life`、`physics`、`chemistry`、`math`、`earth`、`engineering`、`econ` 或 `social`。会议在 `confs` 里，一届一条：

| 字段 | 内容 |
|---|---|
| `id` | 编号，例如 `icrc-2027` |
| `series` | 会议系列，也是它在网站上的地址：`/physics/icrc/` |
| `title`、`full`、`title_zh` | 简称、全称、中文名（计算机会议没有中文名） |
| `sub`、`rank` | 领域代码，名称在文件开头的 `subs` 里；级别，本项目整理的学科是 `tier`（`1` 旗舰，`2` 重要），计算机是 `ccf`、`core` 和 `thcpl` |
| `start`、`end` | 会期，`YYYY-MM-DD`，没公布时为 `null` |
| `locs` | 举办城市：城市名 `city`、国家代码 `cc`、坐标 `lat` 和 `lon` |
| `dl` | 截止时间：`k` 是类型（`abstract` 摘要，`paper` 全文；计算机会议还有 `rebuttal` 和 `decision`），`note` 是哪一类投稿或其他说明，`round` 是第几批，`at` 是 UTC 时间，`raw` 是官网写的时间，`src` 是写着这条截止时间的页面（和会期在同一页时没有） |
| `tz` | `raw` 用的时区；`dl` 里某一条自己写了 `tz` 的，以它为准。`unstated` 表示官网没写，这时 `at` 按 UTC+14 计算，`until` 是这一天在全球都过完的时间；`submitter` 表示按投稿人当地时间 |
| `link`、`src` | 官网、核实日期和地点的页面（`src` 仅限本项目整理的学科） |

文件里是今年和以后各届。往届的资料在 [`disciplines/`](disciplines) 和 ccf-deadlines 里。使用时请注明出处，见下面的“许可”。

日历是 iCalendar 文件，可以订阅，也可以由程序读取，`zh` 换成 `en` 就是英文：

```
https://confmap.xiangzi34.com/physics/icrc/calendar.zh.ics      一个会议
https://confmap.xiangzi34.com/calendar/physics/all.zh.ics       一个学科
https://confmap.xiangzi34.com/calendar/physics/flagship.zh.ics  一个学科的旗舰会议
https://confmap.xiangzi34.com/calendar/cs/ccf-a.ai.zh.ics       CCF-A 里的人工智能会议
```

## 本地运行

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
git clone --depth 1 https://github.com/ccfddl/ccf-deadlines.git vendor/ccf-deadlines
export SITE_URL=https://confmap.xiangzi34.com/   # 自己部署时换成你的网址
.venv/bin/python scripts/build_data.py           # 生成 site/data/*.json
.venv/bin/python scripts/build_pages.py          # 生成页面和日历
python3 -m http.server -d site 8000              # 打开 http://localhost:8000
```

想部署一份自己的：fork 本仓库，在 Settings → Pages 里把 Source 设为 GitHub Actions，再手动运行一次“Sync data & deploy”。用自定义域名的话，在仓库变量 `SITE_URL` 里写上网址。

## 许可

代码采用 [MIT](LICENSE) 许可，`disciplines/` 里整理的会议数据采用 [CC BY 4.0](disciplines/LICENSE.md) 许可，各自的范围见 [`NOTICE`](NOTICE)。

用到的第三方内容：

- 计算机会议数据（`site/data/cs.json`）由 [ccfddl/ccf-deadlines](https://github.com/ccfddl/ccf-deadlines) 的数据转换而来，沿用其 MIT 许可，原文见 [`site/data/ccf-deadlines-LICENSE.txt`](site/data/ccf-deadlines-LICENSE.txt)。
- 城市坐标来自 [GeoNames](https://www.geonames.org/)（CC BY 4.0），经由 geonamescache 使用。
- 国界来自 [Natural Earth](https://www.naturalearthdata.com/)（公有领域），经由 world-atlas（ISC）使用。
- 地图渲染使用 [MapLibre GL JS](https://maplibre.org/)（BSD-3-Clause）。
- 海面上的星空取自 [d3-celestial](https://github.com/ofrohn/d3-celestial)（BSD-3-Clause）：恒星出自依巴谷星表的扩充版 XHIP，银河轮廓出自 Jose R. Vieira 的 Milky Way Outline Catalog。
- 字体为 EB Garamond、Noto Serif SC（思源宋体）和 Hanken Grotesk（都是 SIL OFL 1.1），裁成网站用到的字，许可见 [`site/assets/fonts/OFL.txt`](site/assets/fonts/OFL.txt)。
