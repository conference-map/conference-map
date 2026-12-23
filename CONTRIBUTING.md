# 参与维护

[English](CONTRIBUTING.en.md)

日期写错了、截稿延期了、缺了重要的会议，都欢迎告诉我们。

- **不熟悉 GitHub**：[填一张表](https://github.com/conference-map/conference-map/issues/new/choose)，附上官方页面的链接就行。
- **愿意自己改**：直接改数据文件，提一个 PR，步骤见下面。

计算机会议的数据来自 [ccf-deadlines](https://github.com/ccfddl/ccf-deadlines)，请到那边提 issue 或 PR，他们更新后这里会自动同步。

## 改数据

一个会议系列一个文件，放在它所属的学科下面，例如 [`disciplines/physics/icrc.yml`](disciplines/physics/icrc.yml)。

1. 在 GitHub 上打开这个文件，点右上角的铅笔图标直接修改，不用在电脑上装任何东西。
2. 每个日期、地点和截稿时间都要写在官方页面上，并把那个页面的网址填进 `source`。查不到的写 `TBD`，不要猜，也不要按往年推算：大家会照着这里的信息投稿、订机票。
3. 提交 PR。格式会自动检查，哪一行有问题会直接标出来。第一次给这个仓库提 PR 的，检查要等维护者批准后才开始。
4. 维护者对照官方页面看过之后合并，网站几分钟后更新。

新增一届，在 `confs` 的末尾加一段；新增一个系列，新建一个文件。所有字段和例子见[数据格式](disciplines/README.md)。

`site/data/` 里的数据由脚本生成，PR 里不用包含。

## 收录标准

计算机会议以 ccf-deadlines 收录的为准，这里不重复收录（例如 ICRA、ICASSP、ISMB、HICSS）。其他学科的会议要同时符合下面四条：

1. **公开征稿。** 谁都可以投论文、摘要或报告提案。只有受邀才能参加的不收。
2. **由学术组织主办。** 学会、学术联合会，或者长期固定的学术委员会。商业公司办的“会议系列”和掠夺性会议不收。
3. **定期举办，有自己的官网。** 日期和地点能在官方页面上查到。
4. **是所在学科或领域的主要会议。** 单个学校或地区的会议、大会附带的研讨会和卫星会议不收。

收录的会议分两级：

| 级别 | 标准 | 例子 |
|---|---|---|
| 旗舰（`tier: 1`） | 整个学科或其中一个主要领域里最重要的会议，多数是主要学会的年会或全球大会。每个领域最多三个 | ICM（数学）、AGU（地球科学）、ISSCC（集成电路） |
| 重要（`tier: 2`） | 一个专门方向的主要会议，或者一个大区的主要会议 | Lattice（格点场论）、AOGS（亚洲和大洋洲的地球科学） |

分级由维护者判断，不是官方排名，也不代表论文水平。觉得分错了，请提 issue 说明理由。

每个系列列出今年和以后已经公布的各届，最多到两年后；隔几年才办一次的，下一届再远也列。一个学科至少有 5 个系列才会上线。

## 改代码

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/check_data.py         # 检查 disciplines/ 的格式
.venv/bin/python -m unittest discover tests    # 测试脚本
```

PR 上也会自动运行这些检查。怎样在本地打开网站，见 [README](README.md#本地运行)。界面文字都在 `site/assets/i18n.js`，中文和英文要一起改。

| 位置 | 内容 |
|---|---|
| `disciplines/` | 整理的会议数据，一个学科一个目录，一个系列一个文件 |
| `scripts/build_data.py` | 生成 `site/data/*.json` |
| `scripts/build_pages.py`、`templates/` | 生成各学科、各会议的页面，搜索用的索引和日历 |
| `scripts/conferences.py`、`curated.py` | 读取 `disciplines/` 和 ccf-deadlines，整理成同一种结构 |
| `scripts/geocode.py`、`times.py`、`calendars.py`、`worldmap.py` | 把地名变成坐标；解析日期和时区；写日历；会议页上的小地图 |
| `scripts/fonts.py`、`sky.mjs` | 生成网站的字体和星空，只有要改它们时才用 |
| `scripts/pictures.py`、`plates.mjs` | 画说明里的图 |
| `site/assets/` | `app.js` 地图页，`sky.js` 地图本身，`conf.js` 一个会议，`common.js` 共用的部分，`i18n.js` 界面文字，`style.css` 样式 |
| `scripts/moved.yml` | 改过地址的会议，旧地址会跳到新地址 |
| `scripts/check_data.py` | 检查数据格式 |
| `scripts/check_stale.py` | 找出需要去官网核对的会议，写进带 `data-update` 标签的 issue |
| `scripts/prompts/solo.md` | 给 AI 助手的说明：怎样从头到尾更新一次数据 |
| `scripts/geo_overrides.yml` | 自动识别不了的地点，在这里写坐标 |
| `site/` | 部署的网站，其中 `assets/` 是手写的，`data/` 由脚本生成；页面和日历只在部署时生成，不放进仓库 |
| `tests/` | 测试 |
| `docs/` | 说明里用的图 |
| `.github/workflows/` | `check.yml` 检查 PR；`deploy.yml` 每天同步数据并部署 |

提交的数据按 [CC BY 4.0](disciplines/LICENSE.md) 许可发布，代码按 [MIT](LICENSE) 许可发布。
