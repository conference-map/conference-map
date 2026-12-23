# Conference Map 维护手册

公开的说明写在别处，这里不重复：

- [`README.md`](README.md)：项目介绍、数据怎么更新、怎么使用数据、本地运行、许可
- [`CONTRIBUTING.md`](CONTRIBUTING.md)：怎么参与、**收录标准**、代码结构
- [`disciplines/README.md`](disciplines/README.md)：**数据格式和填写规则**

每份都有英文版（`.en.md`），改了一份，要同时改另一份。

## 角色与授权

仓库所有者（GitHub `xzx34`）于 2026-12-23 将项目维护和会议数据更新交给 Codex 负责。

- 许可：代码 MIT（`LICENSE`），整理的数据 CC BY 4.0（`disciplines/LICENSE.md`），各自的范围写在 `NOTICE`。`LICENSE` 里只放 MIT 原文，加上别的话 GitHub 就认不出是 MIT（2026-12-22 按所有者的同意挪出来的）。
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
- 地图上不放图例和数据来源说明。数据来源和许可写在列表底部的一行小字里，因为 GeoNames 的 CC BY 要求署名。字体和星表的许可放在各自的文件旁边。
- 界面必须中英双语。画风不能像 AI 做的，参考《星之梦》，操作要流畅（2026-12-22，见下面的“界面”）。所有者看过改版后的界面，已经定稿：可以修问题，不要再换画风，想大改先问。
- GitHub Actions 每天同步计算机会议。其余学科由 Codex 每周按待办清单核对官网，见下文“更新会议数据”。
- 官网没写时区的截稿时间也要列出来，统一成一个时区，并在页面上写清楚（2026-12-22）。用的是 UTC+14，全球最早的时区。不要改成 AoE：那是全球最晚的，美国的会议如果按当地时间截稿，会被多算好几个小时。

## 每次开始维护时

自动周更做完前两步就转到“更新会议数据”。日常维护再看 issue 和 PR。

1. 用 `git status --short --branch` 检查工作区。确认在干净的 `main` 上且没有待推送的本地提交，再运行 `git pull --rebase origin main`。Actions 同步数据后，本地分支可能落后。
2. 看网站和 CI 是否健康：`gh run list --limit 5`，失败了就看 `gh run view <id> --log-failed`。
3. 查看待办。
   - 带 `data-update` 标签的 issue，由 `scripts/check_stale.py` 自动维护，列出需要去官网核对的会议；
   - 别人提的 issue 和 PR：`gh issue list`、`gh pr list`。网页底部的“报错或补充”通向 issue 表单，标签是 `report` 和 `suggestion`。
4. 审 PR：打开 `source`，逐个值对照原文，再看是否符合收录标准。格式由 `.github/workflows/check.yml` 自动检查，它不会打开网页。第一次来的人提的 PR，要先批准检查才会运行；批准前看清楚它没有改 `.github/` 和 `scripts/`。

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

页面和日历不进 git，每次部署时由 `build_pages.py` 重新生成；进 git 的只有 `site/data/` 和 `site/assets/`。改了前端，照“界面”一节最后几条检查。

## 更新会议数据

所有者的 Mac 上已设置 Codex 本地任务“Conference Map 每周会议更新”，每周一当地时间 09:30 运行。调整时间时修改已有任务，避免重复运行。旧的 LaunchAgent 和 `scripts/maintain.py` 已停用。

周更和手动更新都按 [`scripts/prompts/solo.md`](scripts/prompts/solo.md) 执行。保留这个路径。没有待核对的会议时不提交。有改动时先复核来源、运行检查和测试，推送后确认部署成功，抽查受影响的页面和日历。

- 周更在主工作区 `/Users/zixiang/Projects/conference-map` 里运行。工作区有未提交的改动时，保留现场并报告。改大的功能要另开 worktree。
- 什么时候该核对，由 `scripts/check_stale.py` 决定：每个截止时间过后核对一次，看有没有延期；没列截稿时间的，按上一届的截稿时间往前推 60 天开始查。会议多，规则要省着用：355 个系列平均每周约 30 条，改之前先想想一年会多出多少条。
- `scripts/check_sources.py` 到来源页面上找日期、城市和截止日期，不用 GPT。审 PR 时也可以用；它找到了不等于全对（时刻、时区、是哪一类投稿它不看），找不到就要打开页面看。
- 人机验证一律不绕过。
- 访客提的 issue 不交给自动任务：那是外人写的文字，交给能推代码的 AI 不安全，由维护会话处理。

## 数据

- **每一届都必须有官方来源，绝不猜测。** 宁可少收录一届，也不能写错一届。
- `past` 记更早各届的城市，只收官方页面上列出的。已经办完的一届留在 `confs` 里，会议页的“往届”靠它显示往年的日期和截稿时间。
- 计算机会议不在这里改，上游是 ccfddl/ccf-deadlines，错误应该去那边提。
- ccf-deadlines 是 MIT 许可，转载要附上它的版权声明和许可原文：`build_data.py` 每次构建都把它的 LICENSE 复制到 `site/data/ccf-deadlines-LICENSE.txt`。上游删了许可文件或改成别的许可，构建会直接失败（网站停在上一次部署的版本）。这时先读新许可，确认还能转载，再改代码和各处许可说明。
- 地点解析的原则是宁可不解析，也不标错。改 `scripts/geocode.py` 时，先在 `tests/test_geocode.py` 里加用例；还要把所有历史地名（ccf-deadlines 各年的数据）在改动前后各解析一遍，逐条核对差异。

## 界面

2026-12-22 所有者认为原来的界面“过于 AI”，要求参考《星之梦》（planetarian）做一轮美术重构，操作也要更流畅。

**设计**

- 整个网站是一张星图：海面是此刻的星空（恒星按依巴谷星表，画在它正在天顶的地点，每次打开都不一样），陆地是夜空里的剪影，会议城市是星，一个会议的历届城市连成“星座”，月份刻度上每场会议是一条线，像恒星的光谱。右下角是天象馆的投影机，点它可以切换平面和球面。
- 从《星之梦》借的只是元素：投影机、星空和天球经纬网、两端带小方点的细线、宋体标题、群青底色。没有用游戏或动画的任何图片，也不要用。
- 不要做回原来的样子：胶囊按钮、圆角卡片、阴影、毛玻璃、渐变色条、霓虹色，还有四角星（✦），它现在是“AI 功能”的通用图标。
- 颜色的分工写在 `style.css` 开头：金色只表示最高等级和选中；珊瑚色只表示快截稿，列表里是一周内，地图上城市外面的圈是两周内；青色只用在当前学科和键盘焦点上。等级的颜色在 `scripts/conferences.py`，从亮到暗，在地图、列表和刻度上是同一套。`style.css`、`sky.js` 和 `scripts/worldmap.py` 里的底色要一起改。
- 名称、标题和数字用衬线体（EB Garamond 配思源宋体），其余用无衬线体。中文字体只含用到的字（`scripts/fonts.py`），界面里加了新字要重新生成，`tests/test_fonts.py` 会提醒。
- 控件都是文字：选中的下面有一条线（单选和“全部 + 多选”都一样），“仍可投稿”是一个小方框。Star 按钮是唯一的实心按钮。

**结构**

- **所有界面文字都在 `site/assets/i18n.js`**，中英各一份。语言取值顺序是 `?lang=`，然后是 localStorage，最后是浏览器语言。不要在脚本里硬编码文字。页面用中文写成（模板里的中文要和 i18n.js 一致，`tests/test_pages.py` 会对），学科、领域和会议名称的英文放在 `data-en` 里，由 `build_pages.py` 写入。
- 地图页是 `app.js`（学科、筛选、列表、月份刻度）加 `sky.js`（地图本身）。会议页是 `conf.js`，共用的名称、日期、搜索框和订阅窗口在 `common.js`。
- **在地图页里换学科、打开会议都不重新加载页面**：`app.js` 的 `go()` 取来数据或会议页的 `<main>`，放进右栏，再改地址。每个地址单独打开也是完整的页面，搜索引擎读的就是它。所以会议页的样式按自己的宽度排（`@container`），不能按窗口宽度。
- 点城市的星，列表只剩这座城市；指向列表的一行，地图上画出这个会议去过的城市；点一行，右栏换成这个会议。旁边的 ↗ 通向官网。
- 模板里引用脚本、样式和数据要用 `v('assets/…')`，它给地址加上内容的标记，浏览器就不会把新页面和旧脚本混用。
- 地图用的轮廓 `site/assets/geo/world.json` 和会议页的小地图 `world.svg` 由 `scripts/worldmap.py` 从 `scripts/countries-50m.json` 生成，星空 `sky.json` 由 `scripts/sky.mjs` 生成，平时不用重做。

**流畅**

- 页面静止时不能有脚本在跑：会动的星和线画在地图上面的画布里，变完就停；临近截稿的圈用 CSS 动画。原来的光圈每秒让整张地图重画 25 次，占掉主线程约四成时间。
- 不用 `backdrop-filter`。列表先放 40 行，其余等空闲时再放。尊重系统的“减弱动态效果”。
- 改了界面，除了 Chrome，还要用 `scripts/safari.swift` 看 Safari 的样子：它曾经把裁过的字体全画成最细的一档。分别看中文和英文、桌面和手机宽度，控制台不能有报错。

**其他**

- Star 数由 `common.js` 在浏览器里向 GitHub API 取，不阻塞渲染：先显示上次的数字，每次打开页面、切回这个标签页时再取一次（最多一分钟一次；点过 Star 再回来时立即取）。取不到时沿用上次的数字，为 0 或从没取到过就只显示 Star。
- 链接预览图 `site/assets/og.jpg` 用 `scripts/plates.mjs` 截取，见下面的“README 的图”。
- 仓库再改名或迁移时，要改的地方：`templates/base.html`、`i18n.js` 里的 `REPO`、`scripts/build_pages.py` 里的 `REPO`、`.github/` 里的表单和模板、各份说明。
- 用户主要在中国大陆：别引入境外资源（Google 系服务、境外 CDN），字体也放在自己的 `site/assets/fonts/` 里。新增依赖时，放进 `site/assets/lib/`。

## README 的图

2026-12-22 所有者嫌原来的 README 太简单、不好看，要求重做。现在它是星图册的一页：图都用网站的配色、字体和真实数据画，不用徽章、表情符号和现成模板。中英文各一套，放在 `docs/`：

- `scripts/pictures.py` 画矢量图：头图 `hero`（天球仪上，三个会议的历届城市依次连成线，动画只放一遍，停下后不占处理器）、`skies/` 每个学科一张小地图、`year` 一年的会议、`data` 数据的来历。字都转成了轮廓，因为 GitHub 显示图片时不加载字体。要先运行 `build_pages.py`，另需 `pip install "fonttools[woff]" uharfbuzz`。
- `scripts/plates.mjs` 拍真实界面，加上地图册的图廓：`map`、`conference` 和三张手机图；中文那次同时更新 `og.jpg`。命令写在脚本开头。
- 什么时候重做：界面有明显改动、增加了学科，或者小地图上的数字和城市差得多了。`year` 画的是 2027 年，到 2027 年底换成下一年，README 里的那句话一起改。
- 正文宽 838 像素。并排的图之间不能留空白，所以换行写在标签里面；学科小图宽 167，五张正好一行，手机上一行两张。
- 改完把 README 交给 GitHub 渲染一遍，深色、浅色和手机宽度都看一下。`tests/test_documents.py` 会检查图和链接是否存在，两种语言的图是否一样。

## 版本

- 每一版的说明写在 [GitHub Releases](https://github.com/conference-map/conference-map/releases)。`v2.0.0`（2026-12-22）是现在这一版；`v1.0.0` 是改版前的最后一次提交，只打了标签。
- 网站总是 `main` 的最新内容，打标签不会触发部署。只改数据不发版本；网站功能有明显增加时升次版本号（v2.1.0），别人原来的用法不能用了才升主版本号（v3.0.0）。
- 说明用中文和英文各写一遍：先写访客看得到的变化，再写不兼容的改动。JSON 的字段和地址、`disciplines/` 的格式、网址，这三样变了必须写明。
- 先推送，等部署成功，再打标签和发布：`gh release create vX.Y.Z --verify-tag --title "…" --notes-file …`。

## 当前待办（2026-12-22）

- 还没定：打开根目录是继续跳到 `/cs/`，还是改成全部学科的地图。
- 官方还没公布下一届的：SIAM OP、FoCM、ICBS 2027、CMD、ICAP、Neutrino、ICOMC、欧洲社会学协会（ESA）大会。
- 未来 12 个月的 297 场会议（计算机除外）里，49 场还没有截稿信息，大多在下半年，官方还没公布，`check_stale.py` 会在该公布的时候列出来。MLA 没有全会统一的截稿日。
- 只由 GPT 从官网读到、没能用脚本或浏览器再核对的：MRS 春季和秋季会议（2026-12-22 晚上 mrs.org 整站报错 520，恢复后用浏览器对一下）；ERA（欧洲肾脏协会）、OAH 和 SMS 2027，它们的网站要先过人机验证。
- 没收的：SPSP（年会官网打不开）；GR/Amaldi、Marcel Grossmann、ICCOPT、TAGC、Pacifichem、计量经济学会世界大会（下一届还没公布）；CICF（2027 年还没公布）。
- APS 全球物理峰会 2028：aps.org 要先过人机验证，没能核对。搜索引擎索引里写的是 2028 年 3 月 12–17 日、芝加哥。用普通浏览器在官网确认后再加。

## 约定

提交信息用英文前缀：`data:`（会议数据）、`fix:`、`feat:`、`docs:`、`ci:`。

提交说明和 PR 说明里都不写 AI 的署名（`Co-Authored-By: Claude …`、`Generated with …`）：GitHub 会按它把 Claude 列进贡献者，所有者不要（2026-12-22）。那天为此改写过一次 `main` 的历史，只去掉了署名行，内容没有变。
