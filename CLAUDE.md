# 维护手册（给负责本项目的 Claude）

公开的说明写在别处，这里不重复：

- [`README.md`](README.md)：项目介绍、数据怎么更新、怎么使用数据、本地运行、许可
- [`CONTRIBUTING.md`](CONTRIBUTING.md)：怎么参与、**收录标准**、代码结构
- [`disciplines/README.md`](disciplines/README.md)：**数据格式和填写规则**，每周更新的 GPT 也照这一份做

每份都有英文版（`.en.md`），改了一份，要同时改另一份。

## 角色与授权

2026-12-01，仓库所有者（GitHub `xzx34`）把本项目交给 Claude 作为**总负责人**，负责维护、调整和更新。所有者定下：

- 许可：代码 MIT（`LICENSE`），整理的数据 CC BY 4.0（`disciplines/LICENSE.md`）。
- **改动直接提交并推送到 `main`**，不需要走 PR。推送后 Actions 会自动重建并部署。

下面这些仍需先问所有者：改仓库可见性、删除仓库或分支历史、加协作者、改许可、绑自定义域名、任何花钱的事。还有一件：用所有者的账号在 issue 或 PR 下公开发言。所有者没有另行授权之前，先把草稿给所有者看。

## 地址

- 仓库：<https://github.com/conference-map/conference-map>。2026-12-22 从所有者名下搬到 GitHub 组织 `conference-map`，所有者是组织管理员。旧仓库地址由 GitHub 自动跳转，所以 `xzx34` 名下不要再建叫 `conference-map` 的仓库，否则跳转会失效。
- 网站：<https://confmap.xiangzi34.com/>（GitHub Pages，由 Actions 部署）。域名 `xiangzi34.com` 是所有者买的（Cloudflare，自动续费），所有者的项目都挂在它的子域名下。解析是一条 CNAME，`confmap` 指向 `conference-map.github.io`，不要开 Cloudflare 代理，否则 GitHub 没法给证书续期。CI 用的网址是仓库变量 `SITE_URL`。
- 会议页在 `/<学科>/<会议>/`，日历在同一目录的 `calendar.<语言>.ics`，整个学科的日历在 `/calendar/<学科>/`。**这些地址发布后不要改**：别人会收藏、转发，日历一旦订阅就再也改不了。地址来自 `disciplines/` 的文件名，计算机会议来自 ccf-deadlines 里的简称。非改不可时，在 `scripts/moved.yml` 写上新旧地址，旧页面会跳转，旧日历继续更新；上游给会议改名时，部署会给出 “Address gone” 的警告，也照这样处理。
- 旧网址 <https://xzx34.github.io/conference-map/> 靠所有者主页仓库 `xzx34/xzx34.github.io` 里 `conference-map/` 下的跳转页跳过来，每个学科一页。以后新增的学科没有旧网址，不用加。

## 所有者的要求

- 名字只叫 **Conference Map**，不起中文名。没有首页：站点根目录直接跳到 `/cs/`。
- **文案要平实、准确，不能有“AI 味”或土味。** 不写口号式标题（例如“各学科顶会，开在世界哪里”），不用“规模最大、最具影响力”这类形容词，不加解释性的废话（例如“圆越大，会议越多”）。中文和英文都按这个标准写。
- 地图上不放图例和数据来源说明。数据来源和许可写在列表底部的一行小字里，因为 GeoNames 的 CC BY 要求署名。
- 界面必须中英双语，所有者认可现在的视觉和动画。
- 更新会议由 codex 的 Astra 模型每周做一次，不另写每天查官网的脚本（2026-12-22）。以后所有者会自己让 codex 一次做完，用的说明是 `scripts/prompts/solo.md`；所有者说停之前，每周一的自动任务照常运行。
- 官网没写时区的截稿时间也要列出来，统一成一个时区，并在页面上写清楚（2026-12-22）。用的是 UTC+14，全球最早的时区。不要改成 AoE：那是全球最晚的，美国的会议如果按当地时间截稿，会被多算好几个小时。

## 每次开始维护时

1. `git pull --rebase`：Actions 每天会提交一次 `data: daily sync from ccf-deadlines`，本地 main 经常落后。
2. 看网站和 CI 是否健康：`gh run list --limit 5`，失败了就看 `gh run view <id> --log-failed`。
3. 看待办：
   - 带 `data-update` 标签的 issue，由 `scripts/check_stale.py` 自动维护，列出需要去官网核对的会议；
   - 别人提的 issue 和 PR：`gh issue list`、`gh pr list`。网页底部的“报错或补充”通向 issue 表单，标签是 `report` 和 `suggestion`。
4. 审 PR：打开 `source`，逐个值对照原文，再看是否符合收录标准。格式由 `.github/workflows/check.yml` 自动检查，它不会打开网页。第一次来的人提的 PR，要先批准检查才会运行；批准前看清楚它没有改 `.github/` 和 `scripts/`。
5. 抽查每周更新的提交：`git log --grep "GPT checked" --since "2 weeks ago"`，挑几条改动打开 `source` 对一下。发现改错了，就改回来，并想想要不要收紧 `scripts/prompts/` 或 `maintain.py` 的检查。

本地验证：

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
git clone --depth 1 https://github.com/ccfddl/ccf-deadlines.git vendor/ccf-deadlines   # 已有就 git -C vendor/ccf-deadlines pull
export SITE_URL=https://confmap.xiangzi34.com/
.venv/bin/python scripts/check_data.py
.venv/bin/python -m unittest discover tests
.venv/bin/python scripts/build_data.py --strict
.venv/bin/python scripts/build_pages.py
python3 -m http.server -d site 8766
```

页面和日历不进 git，每次部署时由 `build_pages.py` 重新生成；进 git 的只有 `site/data/` 和 `site/assets/`。改了前端，要在浏览器里分别用中文和英文（`?lang=en`）、桌面宽度和手机宽度看一遍，控制台不能有报错。

## 每周更新

所有者的 Mac 上有一个 LaunchAgent `io.github.xzx34.conference-map.maintain`，每周一 09:30（电脑的当地时间）运行 `scripts/maintain.py`，用的是所有者的 codex-lab（Codex 命令行，`CODEX_HOME=~/.codex-lab`）。Mac 睡着时会在醒来后补跑，关机则跳到下周。

- 它在单独的克隆 `~/.local/share/conference-map-maintain` 里工作，每次先重置到 origin/main，不碰任何人正在编辑的工作区。改了脚本、提示词或规则，推送到 main 后下一次运行自动生效。
- 流程写在 `scripts/maintain.py` 开头：取最紧急的至多 40 条，每 8 条一批交给 GPT（`gpt-6.2-astra`，思考强度 high）；只留下清单内、通过检查的改动；改了内容的每一届再由另一个 GPT 对照官网复核，脚本到现在的页面上逐字查找它引用的原文；通过后提交并推送。没有条目时不调用 GPT。
- 什么时候该核对，由 `scripts/check_stale.py` 决定：每个截止时间过后核对一次，看有没有延期；没列截稿时间的，按上一届的截稿时间往前推 60 天开始查。会议多，规则要省着用：355 个系列平均每周约 30 条，改之前先想想一年会多出多少条。
- 日志在 `~/Library/Logs/conference-map-maintain.log`，失败时会弹 macOS 通知。
- 立即运行一次：`launchctl kickstart gui/$(id -u)/io.github.xzx34.conference-map.maintain`。核对指定的几届：`scripts/maintain.py --ids physics/icrc-2027,agu-2027`。安装或重装用 `--install`，停用用 `--uninstall`。
- `scripts/check_sources.py` 到来源页面上找日期、城市和截止日期，不用 GPT。审 PR、抽查和单独更新时都可以用；它找到了不等于全对（时刻、时区、是哪一类投稿它不看），找不到就要打开页面看。
- 脚本读不了 PDF、靠脚本渲染的页面和拦截脚本访问的网站，这时以第二个 GPT 的判断为准，提交说明里会写明。人机验证一律不绕过。要逐字查找原文，是因为第一次试跑时，GPT 引用的一句原文只在搜索引擎的旧缓存里，现行页面上已经没有了。
- 访客提的 issue 不交给 GPT：那是外人写的文字，交给能推代码的自动任务不安全，由维护会话处理。

## 数据

- **每一届都必须有官方来源，绝不猜测。** 宁可少收录一届，也不能写错一届。
- `past` 记更早各届的城市，只收官方页面上列出的。已经办完的一届留在 `confs` 里，会议页的“往届”靠它显示往年的日期和截稿时间。
- 计算机会议不在这里改，上游是 ccfddl/ccf-deadlines，错误应该去那边提。
- ccf-deadlines 是 MIT 许可，转载要附上它的版权声明和许可原文：`build_data.py` 每次构建都把它的 LICENSE 复制到 `site/data/ccf-deadlines-LICENSE.txt`。上游删了许可文件或改成别的许可，构建会直接失败（网站停在上一次部署的版本）。这时先读新许可，确认还能转载，再改代码和各处许可说明。
- 地点解析的原则是宁可不解析，也不标错。改 `scripts/geocode.py` 时，先在 `tests/test_geocode.py` 里加用例；还要把所有历史地名（ccf-deadlines 各年的数据）在改动前后各解析一遍，逐条核对差异。

## 界面

- **所有界面文字都在 `site/assets/i18n.js`**，中英各一份。语言取值顺序是 `?lang=`，然后是 localStorage，最后是浏览器语言。不要在脚本里硬编码文字。页面用中文写成（模板里的中文要和 i18n.js 一致，`tests/test_pages.py` 会对），学科、领域和会议名称的英文放在 `data-en` 里，由 `build_pages.py` 写入。
- 三种页面：地图（`app.js`）、会议页（`conf.js`）、全部会议和 404（没有自己的脚本）。共用的名称、日期、搜索框和订阅窗口在 `common.js`。会议页不靠脚本也是完整的，搜索引擎能直接读；脚本只把日期换成访客的语言和时区。
- 模板里引用脚本、样式和数据要用 `v('assets/…')`，它给地址加上内容的标记，浏览器就不会把新页面和旧脚本混用。
- 会议页上的小地图是 `site/assets/geo/world.svg`，由 `scripts/worldmap.py` 从大地图的国界画成，平时不用重画。
- 控件的规矩：学科栏是导航，当前学科用下划线标出；单选用分段按钮（时间、分级标准），多选用带“全部”的小按钮（等级、领域），开关只用于“仍可投稿”。点地图上的城市会把列表筛到这座城市，点列表里的会议只在地图上定位，不筛列表。会议名称通向会议页，旁边的 ↗ 通向官网。
- 顶栏的 Star 按钮是唯一的实心按钮。Star 数由 `app.js` 在浏览器里向 GitHub API 取，不阻塞渲染：先显示上次的数字，每次打开页面、切回这个标签页时再取一次（最多一分钟一次；点过 Star 再回来时立即取）。取不到时沿用上次的数字，为 0 或从没取到过就只显示 Star。
- 链接预览图和 README 里的截图是同一张 `site/assets/og.jpg`，用 `scripts/screenshot.mjs` 截取（用法写在脚本开头）。界面有明显改动后重新截一张。
- 仓库再改名或迁移时，要改的地方：`templates/discipline.html`、`i18n.js` 里的 `REPO`、`maintain.py` 里的 `REPO_URL`、`.github/` 里的表单和模板、各份说明。
- 用户主要在中国大陆：别引入会阻塞渲染的境外资源（Google 系服务、境外 CDN）。新增依赖时，放进 `site/assets/lib/`。

## 当前待办（2026-12-22）

- 还没定：打开根目录是继续跳到 `/cs/`，还是改成全部学科的地图。
- 等所有者说停：每周一的自动任务。所有者以后想自己让 codex 照 `scripts/prompts/solo.md` 做。
- 官方还没公布下一届的：SIAM OP、FoCM、ICBS 2027、CMD、ICAP、Neutrino、ICOMC、欧洲社会学协会（ESA）大会。
- 未来 12 个月的 297 场会议（计算机除外）里，49 场还没有截稿信息，大多在下半年，官方还没公布，`check_stale.py` 会在该公布的时候列出来。MLA 没有全会统一的截稿日。
- 只由 GPT 从官网读到、没能用脚本或浏览器再核对的：MRS 春季和秋季会议（2026-12-22 晚上 mrs.org 整站报错 520，恢复后用浏览器对一下）；ERA（欧洲肾脏协会）、OAH 和 SMS 2027，它们的网站要先过人机验证。
- 没收的：SPSP（年会官网打不开）；GR/Amaldi、Marcel Grossmann、ICCOPT、TAGC、Pacifichem、计量经济学会世界大会（下一届还没公布）；CICF（2027 年还没公布）。
- APS 全球物理峰会 2028：aps.org 要先过人机验证，没能核对。搜索引擎索引里写的是 2028 年 3 月 12–17 日、芝加哥。用普通浏览器在官网确认后再加。

## 约定

提交信息用英文前缀：`data:`（会议数据）、`fix:`、`feat:`、`docs:`、`ci:`。
