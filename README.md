<p align="center">
  <a href="https://confmap.xiangzi34.com/"><img src="docs/hero.zh.svg" width="100%" alt="Conference Map：学术会议的举办城市、会期与截稿时间"></a>
</p>

<p align="center">
  <a href="https://confmap.xiangzi34.com/"><b>打开网站</b></a> &nbsp;·&nbsp;
  <a href="https://github.com/conference-map/conference-map/releases">版本说明</a> &nbsp;·&nbsp;
  <a href="CONTRIBUTING.md">参与维护</a> &nbsp;·&nbsp;
  <a href="README.en.md">English</a>
</p>

Conference Map 把学术会议画在一张世界地图上：在哪座城市开，哪几天开，什么时候截稿。收录计算机、医学、物理、人文社科等十个学科的 700 多个会议系列，界面有中文和英文。

地图是一张星图。会议城市是星，金色的级别最高；海面上是此刻的星空，每颗恒星都画在它正在天顶的那个地点；下面的月份刻度上，每场会议是一条线。

<p align="center">
  <a href="https://confmap.xiangzi34.com/cs/"><img src="docs/map.zh.jpg" width="100%" alt="计算机学科的地图，右边是按截稿时间排列的会议"></a>
</p>

可以按级别、领域、地区和时间筛选，按截稿时间或会期排序，也可以只看还能投稿的。截稿时间都换算成你所在的时区，两周内有会议截稿的城市外面有一个圈。

## 每个会议一页

打开一个会议，它历届的举办城市会在地图上连成一条线。旁边是下一届的会期、地点和各类截稿时间，再往下是往届，都附官方来源。每个会议有自己的网址，例如[人类基因组大会](https://confmap.xiangzi34.com/life/hgm/)。

<p align="center">
  <a href="https://confmap.xiangzi34.com/life/hgm/"><img src="docs/conference.zh.jpg" width="100%" alt="人类基因组大会的页面，2014 年到 2027 年的举办城市连成一条线"></a>
</p>

## 搜索和日历

在任何一页都能搜到所有学科的会议，也可以搜城市、国家和年份。会议可以订阅到 Google 日历、苹果日历或 Outlook：订阅一个会议，或者一个学科里某个级别、某个领域的会议，日期有变动时日历会自动更新。

<p align="center">
  <img src="docs/search.zh.jpg" width="33.33%" align="top" alt="在手机上搜索“日本”"><img
  src="docs/calendar.zh.jpg" width="33.33%" align="top" alt="订阅物理与天文的日历"><img
  src="docs/page.zh.jpg" width="33.33%" align="top" alt="国际宇航大会在手机上的页面">
</p>

## 十个学科

<p align="center">
  <a href="https://confmap.xiangzi34.com/cs/"><img src="docs/skies/cs.zh.svg" width="167" align="top" alt="计算机科学"></a><a
  href="https://confmap.xiangzi34.com/medicine/"><img src="docs/skies/medicine.zh.svg" width="167" align="top" alt="医学"></a><a
  href="https://confmap.xiangzi34.com/life/"><img src="docs/skies/life.zh.svg" width="167" align="top" alt="生命科学"></a><a
  href="https://confmap.xiangzi34.com/physics/"><img src="docs/skies/physics.zh.svg" width="167" align="top" alt="物理与天文"></a><a
  href="https://confmap.xiangzi34.com/chemistry/"><img src="docs/skies/chemistry.zh.svg" width="167" align="top" alt="化学与材料"></a><a
  href="https://confmap.xiangzi34.com/math/"><img src="docs/skies/math.zh.svg" width="167" align="top" alt="数学与统计"></a><a
  href="https://confmap.xiangzi34.com/earth/"><img src="docs/skies/earth.zh.svg" width="167" align="top" alt="地球与环境"></a><a
  href="https://confmap.xiangzi34.com/engineering/"><img src="docs/skies/engineering.zh.svg" width="167" align="top" alt="工程技术"></a><a
  href="https://confmap.xiangzi34.com/econ/"><img src="docs/skies/econ.zh.svg" width="167" align="top" alt="经济管理"></a><a
  href="https://confmap.xiangzi34.com/social/"><img src="docs/skies/social.zh.svg" width="167" align="top" alt="人文社科"></a>
</p>

数字是收录的会议系列，星是未来 12 个月的举办城市（计算机只画 CCF-A）。点一张图，就打开那个学科的地图。

- **计算机**的数据来自 [ccf-deadlines](https://github.com/ccfddl/ccf-deadlines)，每天同步，可以按 CCF、CORE、清华 TH-CPL 分级筛选。
- **其他九个学科**由本项目整理自会议官网，收各领域的主要会议，分“旗舰”和“重要”两级，见[收录标准](CONTRIBUTING.md#收录标准)。

<p align="center">
  <img src="docs/year.zh.svg" width="100%" alt="2027 年十个学科的会议，每场一条线">
</p>

上面是 2027 年已经公布日期的会议，每场一条线，画在开幕那天。金线是旗舰会议（计算机是 CCF-A），白线是重要会议。

## 数据从哪里来

<p align="center">
  <img src="docs/data.zh.svg" width="100%" alt="会议官网经过 Codex 核对和脚本复查，ccf-deadlines 每天同步，加上读者的报错和 PR，汇成这个仓库的数据，再生成网站、日历和 JSON">
</p>

- **到官网核对**：AI 助手（Codex）定期打开会议官网，查刚截稿的有没有延期，日期或地点没定的定了没有，下一届和截稿时间公布了没有。改动之后，脚本再到来源页面上查找日期、城市和截止日期，找不到的重新打开页面核对。
- **附上来源**：每一届都记着它来自哪个官方页面，在会议页上可以点开。官网还没公布的就空着，不按往年推算。
- **时区写清楚**：官网没写时区的，日期照官网显示并注明，倒计时按全球最早的时区（UTC+14）计算，不会比官网晚。

投稿前请以会议官网为准。发现错误或缺了会议，请[填表告诉我们](https://github.com/conference-map/conference-map/issues/new/choose)，或者直接提 PR，做法见[参与维护](CONTRIBUTING.md)。

## 使用数据

每个学科有一个 JSON 文件，和网站同时更新，可以直接读取。例如列出物理会议还没到的截稿时间：

```python
import json, urllib.request
from datetime import datetime, timezone

now = datetime.now(timezone.utc).isoformat()
data = json.load(urllib.request.urlopen("https://confmap.xiangzi34.com/data/physics.json"))
for c in data["confs"]:
    for d in c["dl"]:
        if d["at"] and d["at"] > now:
            print(d["raw"], c["title"], c["year"], c["place"], sep=" | ")
```

`physics` 可以换成 `cs`、`medicine`、`life`、`chemistry`、`math`、`earth`、`engineering`、`econ` 或 `social`。文件里是今年和以后各届，往届的资料在 [`disciplines/`](disciplines) 和 ccf-deadlines 里。使用时请注明出处，见下面的“许可”。

<details>
<summary><b>字段说明</b></summary>

会议在 `confs` 里，一届一条：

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

</details>

<details>
<summary><b>日历的地址</b></summary>

日历是 iCalendar 文件，可以订阅，也可以由程序读取，`zh` 换成 `en` 就是英文：

```
https://confmap.xiangzi34.com/physics/icrc/calendar.zh.ics      一个会议
https://confmap.xiangzi34.com/calendar/physics/all.zh.ics       一个学科
https://confmap.xiangzi34.com/calendar/physics/flagship.zh.ics  一个学科的旗舰会议
https://confmap.xiangzi34.com/calendar/cs/ccf-a.ai.zh.ics       CCF-A 里的人工智能会议
```

</details>

## 本地运行

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
git clone --depth 1 https://github.com/ccfddl/ccf-deadlines.git vendor/ccf-deadlines
export SITE_URL=https://confmap.xiangzi34.com/   # 自己部署时换成你的网址
.venv/bin/python scripts/build_data.py           # 生成 site/data/*.json
.venv/bin/python scripts/build_pages.py          # 生成页面和日历
python3 -m http.server -d site 8000              # 打开 http://localhost:8000
```

想部署一份自己的：fork 本仓库，在 Settings → Pages 里把 Source 设为 GitHub Actions，再手动运行一次“Sync data & deploy”。用自定义域名的话，在仓库变量 `SITE_URL` 里写上网址。代码的结构见[参与维护](CONTRIBUTING.md#改代码)。

## 许可

代码采用 [MIT](LICENSE) 许可，`disciplines/` 里整理的会议数据采用 [CC BY 4.0](disciplines/LICENSE.md) 许可，各自的范围见 [`NOTICE`](NOTICE)。

<details>
<summary><b>用到的第三方内容</b></summary>

- 计算机会议数据（`site/data/cs.json`）由 [ccfddl/ccf-deadlines](https://github.com/ccfddl/ccf-deadlines) 的数据转换而来，沿用其 MIT 许可，原文见 [`site/data/ccf-deadlines-LICENSE.txt`](site/data/ccf-deadlines-LICENSE.txt)。
- 城市坐标来自 [GeoNames](https://www.geonames.org/)（CC BY 4.0），经由 geonamescache 使用。
- 国界来自 [Natural Earth](https://www.naturalearthdata.com/)（公有领域），经由 world-atlas（ISC）使用。
- 地图渲染使用 [MapLibre GL JS](https://maplibre.org/)（BSD-3-Clause）。
- 海面上的星空取自 [d3-celestial](https://github.com/ofrohn/d3-celestial)（BSD-3-Clause）：恒星出自依巴谷星表的扩充版 XHIP，银河轮廓出自 Jose R. Vieira 的 Milky Way Outline Catalog。
- 字体为 EB Garamond、Noto Serif SC（思源宋体）和 Hanken Grotesk（都是 SIL OFL 1.1），裁成网站用到的字，许可见 [`site/assets/fonts/OFL.txt`](site/assets/fonts/OFL.txt)。

</details>
