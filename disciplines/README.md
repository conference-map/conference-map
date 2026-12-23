# 数据格式

[English](README.en.md) · 哪些会议可以收录，见[收录标准](../CONTRIBUTING.md#收录标准)

一个学科一个目录，一个会议系列一个文件：

```
disciplines/physics/_discipline.yml   学科的名称和领域
disciplines/physics/icrc.yml          一个会议系列，包含它的每一届
```

文件名用会议的缩写，只用小写字母、数字和连字符，不带年份。改完可以运行 `python scripts/check_data.py` 检查格式，提交 PR 后也会自动检查。

## 例子

```yaml
title: VLSI Symposium
title_zh: VLSI 技术与电路研讨会
description: Symposium on VLSI Technology and Circuits
society: IEEE and Japan Society of Applied Physics (JSAP)
sub: IC
tier: 2
link: https://www.vlsisymposium.org/
confs:
  - year: 2027
    date: June 20-24, 2027
    place: Rihga Royal Hotel Kyoto, Kyoto, Japan
    link: https://www.vlsisymposium.org/
    source: https://www.vlsisymposium.org/assets/pdf/VLSI2027_1stCFP.pdf
    timezone: Asia/Tokyo
    timeline:
      - deadline: '2027-01-25 23:59:59'
        comment: Paper submission
```

## 会议系列

| 字段 | 必填 | 说明 |
|---|---|---|
| `title` | 是 | 常用的简称 |
| `title_zh` | 是 | 中文名，没有通用译名就自己译 |
| `description` | 是 | 英文全称 |
| `society` | | 主办的学会或组织 |
| `sub` | 是 | 所属领域，用 `_discipline.yml` 里 `subs` 的代码 |
| `tier` | 是 | `1` 旗舰，`2` 重要，见[收录标准](../CONTRIBUTING.md#收录标准) |
| `link` | 是 | 这个系列的官网 |
| `checked` | | 最近一次去官网查下一届、但还没公布的日期 |
| `past` | | 更早的各届在哪里举办，见下 |
| `confs` | 是 | 各届会议，从早到晚 |

## 每一届

| 字段 | 必填 | 说明 |
|---|---|---|
| `year` | 是 | 年份，写在最前面 |
| `date` | 是 | 会期，用英文月份：`July 20-29, 2027`、`June 29-July 1, 2027`。没公布写 `TBD` |
| `place` | 是 | `会场, 城市, 国家`，会场可以不写；美国和加拿大加上州或省：`McCormick Place, Chicago, Illinois, USA`。同时在几个城市举办，用分号隔开。线上会议写 `Online`，没公布写 `TBD` |
| `link` | 是 | 这一届的官网，没有就写系列的官网 |
| `source` | 是 | 写着会期和地点的官方页面 |
| `checked` | | 最近一次去官网核对的日期，不管有没有改动 |
| `timezone` | 有截稿时间时 | 截稿时间用的时区，见下 |
| `timeline` | | 截稿时间，一类投稿一条，见下 |

## 截稿时间

每一条写 `abstract_deadline`（摘要或报告提案，网站显示“摘要”）或 `deadline`（论文全文，网站显示“全文”），两个选一个：

```yaml
    timezone: America/New_York
    timeline:
      - abstract_deadline: '2026-11-17 23:59:00'
        comment: Regular abstracts
        source: https://example.org/abstracts     # 不在这一届的 source 页面上时才写
      - abstract_deadline: '2027-01-27'            # 官网没写时刻，就只写日期
        comment: Late-breaking abstracts
        timezone: unstated                         # 和这一届的时区不同时才写
```

- **时区**写官网用的那个，格式是 `America/New_York`、`Europe/Paris` 这样的名称，也可以写 `UTC`、`CET` 或 `AoE`。
  - 官网没写时区，写 `unstated`。网站会照官网显示日期并注明，倒计时按全球最早的时区（UTC+14）计算，不会让人迟到。同一会议的另一个官方页面写明了所有截止时间的时区，就用那个时区。
  - 官网写的是“投稿人当地时间”，写 `submitter`。
- **`comment`** 用几个英文单词写明是哪一类投稿。一届有几个截稿时间时，网站会显示它。给维护者看的说明写在分号后面，不会显示：`Papers; extended from 2026-11-10`。
- **只写主要的几类**：摘要、论文、海报、最新研究（late-breaking）。奖项、附属学会和卫星会议的不写。只征集分会场或研讨会提案的也不写，除非提案就是投稿的主要方式（例如 APA、ISA）。同一时刻截止的几类写成一条：`Papers, posters and session proposals`。
- **说法不一致时写更早的。** 两个官方页面写的不一样，或者一句话有两种读法（例如某日“12:00 midnight”），取更早的时间，并在 `comment` 的分号后面说明。官网只公布了日期、而上一届在当天更早的时刻截止的，按上一届的时刻写，也要说明。
- **已经截稿的也写上。** 会议还没开时，网站会显示“已截稿”，而不是“暂无截稿信息”。

## 列哪几届

今年的，和以后已经公布的各届，最多到两年后；隔几年才办一次的，下一届再远也列。会议确定会办、日期和城市只公布了一样的，另一样写 `TBD`；两样都没公布的先不列。

已经办完的留在 `confs` 里，不要删，会议的页面会列出往年的日期和截稿时间。

## 更早的各届

`confs` 里第一届之前的，只记年份和城市，从新到旧，最多十届：

```yaml
past:
  source: https://example.org/past-meetings        # 列出历届地点的官方页面
  places:
    2025: Geneva, Switzerland
    2023: Nagoya, Japan
    2021: Online                                    # 只在线上举办
    2020: Cancelled                                 # 取消，没有补办
    2019: {place: "Madison, Wisconsin, USA", source: https://example.org/2019}   # 不在上面那一页的，单独写来源
```

官网没有历届列表、也查不到的，就不写。

## 其他

- 文字里有英文冒号加空格（`: `）时，整段要加引号。
- 需要说明的事，在那一届的上方写一行 `#` 注释；整个系列的写在文件开头。
- 检查时提示找不到城市的，先看拼写和国家；确实识别不了，就在 `scripts/geo_overrides.yml` 里写上坐标。
- `checked` 写上日期后，40 天内不会再列为“需要核对”；截稿以后会再列一次，看有没有延期。

## 新增学科

新建一个目录，写好 `_discipline.yml`：

```yaml
name: 物理与天文
name_en: Physics & Astronomy
short_en: Physics          # 导航栏里的英文名，和 name_en 相同时不用写
order: 30                  # 在导航栏里的位置，从小到大
subs:                      # 领域，代码自己定，名称用平实的说法
  HEP: {zh: "粒子与核物理", en: "Particle & Nuclear Physics"}
```

至少有 5 个系列才会上线。
