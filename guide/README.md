# 从词元到集群 · 使用与维护

[总览](../README.md) · [参考实现](../solutions/README.md) · [实验手册](../labs/README.md)

## 阅读与保存

打开[从词元到集群 · Token to Cluster](https://ethylenec2h4.github.io/token-to-cluster/)，或克隆[仓库](https://github.com/EthyleneC2H4/token-to-cluster)后双击根目录的 `index.html`。指南和代码预览可离线阅读，视频、外部源码和论文由原网站提供。命令请在终端执行。

**安装位置由你决定。** 仓库里的材料使用相对链接。直接打开本地文件时，指南从当前 `index.html` 的位置计算路径。移动或改名后重新打开即可，无需改配置或重建。若在网页里阅读，复制到的是相对于仓库根目录的路径，编辑器入口和“复制含路径命令”只在文件模式提供。

- 每一周按 A、B、C、D 记录进度。D 课里的预测题可以重做。点击题解不会自动完成作业。
- 进度和周记保存在浏览器本地。换设备、清理网站数据、移动 HTML 文件或改用其他浏览器后可能看不到原来的记录。用“导出笔记”保存一份 Markdown。请勿把私人笔记放进示例目录。
- 改名后可以继续导入旧版 JSON 备份。新版导出的 `从词元到集群-学习备份.json` 用于恢复学习记录，`从词元到集群-周记.md` 供阅读。若在新位置打开时看不到原有记录，请从原浏览器的“学习笔记”导出 JSON，再在新页面导入。
- 编辑 `labs/my_lab.py` 写自己的答案，`solutions/wNN/solution.py` 提供独立参考。仓库中保留了原始练习模板。个人答案如需保存在本地，请勿把该文件的更改提交到远端。
- 运行生成的 `results/`、本地权重 `.models/` 和自行创建的 `notes/` 都已忽略。已纳入仓库的 `examples/wNN/` 是经过选择的教学记录。

## 昇腾训推实战

首页或侧栏进入[实战目录](../Ascend.md)。想按目标学，选择一个方向，按数字顺序继续。想跟主线学，展开“12 周分别练什么”，在每周 C 课结尾打开对应场景。W05 等周号用于回查主课。七项任务共用同一组勾选，切换方向不会重复计算，也不会改动主课、Qwen 或 DeepInfer 的进度。

- 点一组数或按左右方向键，读对应解释。链接末尾保留所选组号。[服务压测](../index.html#ascend-measure-2)可以改变首枚门槛，[KV 复用](../index.html#ascend-reuse-3)可以改变读回带宽，[多卡训练](../index.html#ascend-train)可以重排八卡分组。滑杆只用于临时演算。
- 运行 [EvalScope 练习](../Ascend.md#measure)后，选取本次生成的 `comparison.json`。页面校验样本数和服务端均值，读入记录不会上传或加入备份。原始报告留在本机，刷新恢复随附样例。
- 写下判断后可展开核对。作答随主课笔记一起导出，JSON 备份可恢复方向与勾选。实战目录还能单独导出 Markdown，保留随附数值、个人回答和待填复现模板。
- 修改[讲义](../Ascend.md)、[任务配置](ascend_page.py)或[复算脚本](../labs/ascend.py)后，核对本地源码行号。执行 `python3 labs/ascend.py all` 并比对 [cases.json](../examples/ascend/cases.json)。互动页读取固定的课程数据，不读取 `results/`。发布前运行[单元测试](test_ascend.py)与[浏览器测试](check_ascend.py)。

## 从图到代码

在首页选“本周图解与代码”，或从[随堂图解目录](../notebooks/README.md)直接挑一个问题。每周选读，不增加课时。宽屏右侧的“本页目录”能跳到单段视频、实验读数和笔记，窄屏时点顶部带下箭头的章节名。

以[第 9 周](../index.html#w09-figure)为例，先数提示里的词元，再切到“第 5 次”。浅色格表示已经写入 KV，突出的一格表示刚被选中的输出。可以用左右方向键切换条件。链接末尾会记住组号，复制地址给别人时选用线上版链接。

- 点“查看 Python 与输出”，核对输入、输出和图注。图中数字由随附 Python 函数预先计算，页面无需联网或执行任意代码。想改输入，可复制代码到 Python 3 中运行，或下载 Jupyter 笔记本逐格执行。
- 点“对照 tiny.py”，观察生成循环何时把词元送回模型。点“配套视频”回到对应片段，或去 C 课做对照。外部教材直接定位到与图解相关的小节。
- “作答与核对”会把追问回答存进学习笔记。展开参考答案或切换条件都不会勾选课次。

## 用知识标签复习

- **按图选卡**　[图解预览](../index.html#topics-figures)只展示提示图，可以和搜索、领域筛选、待复习一起使用。关闭预览会保留当前筛选。

- **学一课**　标题下的彩色标签表示这节课的领域，旁边的词对应具体知识点。点一个词，根据图中线索试答。展开“看图核对要点”，图里会出现计算结果、关键连线或需要注意的位置。重新打开时会恢复为题目。
- **看细节**　点“放大图解”看清小字，小屏可左右滑动或用方向键平移。按 Esc 先恢复大小，再按一次关闭卡片。图中使用了随附记录时，可从答案下方打开对应行。试试 [P95](../index.html#topics-p95) 的请求 31 和 51。
- **找相邻的课**　从知识卡跳到相关视频、实验、题解或专题手写题。比如点 [LoRA](../topics.md#lora) 可以把第 4 周的低秩参数计算和 Qwen 第 3 周的适配器训练放在一起看。视频课表还可同时按周、知识点和观看状态筛选。
- **留到下次**　点“加入待复习”，下次从[知识标签](../topics.md)或学习笔记打开清单。想起来后再手动移出。复习标记不改变任何课次或观看状态。Markdown 导出会附上问题，JSON 备份会保留清单，早期备份没有该字段时清单为空。
- **直接读 Markdown**　沿课程中的标签跳到索引表，点击知识点名称可查看完整 SVG。最后一列保留课程、资料和样例入口。

## 从视频直接做到实验

- **安排这一周。** 首页和周页面共享当前周的 6、7、8 小时选择，不改变其他周。6 小时完成 A 到 D。7 小时增加一次变式练习，8 小时再加一项进阶追问。加练不占 48 课的勾选名额。改回 6 小时会保留作答和入口，手动展开即可继续。
- **回想再开课。** 第 1 周 B 课和以后每周 A 课开始时，先在 3 分钟内试答旧知识。初次答不出可在折叠区直接回看对应章节。暂停和复述时间已算进课时。
- **跟着第一周试一次。** 打开[前 45 分钟](../index.html#w01-A)，从原片 07:52 看到 22:11 后暂停。点[动手填标签与形状](../index.html#w01-labels)。答题草稿会在当前浏览器保存。核对正确后点“继续做实验”，回到第三步。用两句话复述完，点“写好了”，下次可以从 34:53 续看。
- **做片段练习。** 每段视频下方和[视频课表](../videos.md)的“看完做一道”通向同一道题。先作答，再展开“写完再核对本题”。点“查看完整解析”后，可以用“回到这道题继续写”返回。
- **跑一次实验。** 点“复制含路径命令”，在装好依赖的终端里粘贴执行。macOS 和 Linux 使用 Bash 或 zsh，Windows 使用 PowerShell。已经在[学习包根目录](../index.html#labs-root)时，右侧“复制”可以只取代码。首次使用请看[运行说明](../index.html#labs-start)。
- **核对结果。** 在[第二周实验](../index.html#w02-C)先写预测，再展开“并排核对实验结果”。默认显示随附样例。点“读入我的结果”，从 `results/` 一次选中 `w02-base.json` 和 `w02-freeze.json`。顺序不限，页面会按参数匹配。第 11 周需要同时选择三份报告。只在当前页面显示读取的数字，刷新后恢复样例。要保留结论，请点“记录观察”。正文里的 `train.exact` 等链接始终指向随附样例的具体行。
- **写本周代码。** 在 D 课点“打开作业”，可以用 VS Code 或 Cursor 打开对应函数，也可以复制路径。初始行号对应空白模板。前面几题写完后如有偏移，点“更新函数行号”，选择自己的 `labs/my_lab.py`。页面只在当前标签页保留行号，不上传或执行文件。点“查看本题测试”可核对具体输入与预期输出。

## 前沿系统精读

从[交互版总图](../index.html#frontier)按编号进入，或在 GitHub 读[图文讲义](../Frontier.md)。对照“读图”里的原图标记，展开“读论文”核对实验条件。试答“先猜”时，答错可以重试，答对会切到对应算例。也可以直接选择条件。

**核对一次运行。** 在[专家通信](../index.html#frontier-moe)选择“末块传 9 ms”，点“核对第 3 组”看 `idle_ms`，再点“定位关键行”。“复制示例”包含函数和本次调用，粘到空白 Python 文件即可运行。也可以复制终端命令。去掉 `--case 3` 看三组。选中的条件保留在链接末尾，刷新可直接回到这一组。

**复盘。** 点“写下判断”把回答记入对应周次，再用“核对思路”检查遗漏。预测题用于当场练习，答题不会改变进度。只有勾选“能解释收益和适用条件”才会标记已读，主课进度独立保存。

**维护讲义。** 正文在 `Frontier.md`，总图里带 `data-lesson` 的矩形决定跳转区域。源码来自 [frontier.py](../labs/frontier.py)。修改输入后运行 `python3 labs/frontier.py all`，核对并更新[随附输出](../examples/frontier/cases.json)及讲义行号。重新构建时，[绘图脚本](frontier_figures.py)会从同一批记录生成 GitHub 配图和离线交互图。论文中的硬件数据单独核对 PDF 页码和表格行。

## Qwen 小模型实战

打开 [Qwen 专题](../Qwen.md)，在第一条工单选择类别和紧急度，无需下载即可查看计分规则。按四周顺序学习。视频停点、每周完成和笔记随进度备份，独立于 48 个主课勾选。闭卷结论分别记在主线 W01、W03、W04、W12 对应的笔记区。

[对照页](../Qwen.md#board)默认使用仓库里的 CPU 实测样例，能切换五个阶段、SFT 训练步数和 RL 采样温度。按“读入我的 report.json”，从 `results/qwen/first/` 等实验目录读入报告。可逐份添加，只有实验名和阶段都相同时才会替换。这里只接受本课同一开发集，拒绝测试集、题目变动和不一致的汇总。页面不上传报告，也不会将结果写入浏览器进度。恢复随附实测或刷新即可清除。

手写题用 `python3 labs/qwen_work.py init` 创建 `results/qwen/my_tasks.py`，各周共用同一份作答。编辑器按钮会从当前学习包的位置计算路径。手写题不会更改训练代码，个人作答也不打包到阅读器中。

维护时在 [Qwen.md](../Qwen.md) 编辑讲义、时间区间和源码入口。[生成器](qwen_page.py)核对暂停点和参考计数。重跑后仅挑选合成任务的开发集报告，别把本地权重、适配器、测试集结果或私人样本加入示例。

## DeepInfer 怎么学

从侧栏打开 [DeepInfer 专题](../DeepInfer.md)，第一次点“从本机上手”。看过六步图后进入第一节。每段按播放器时间暂停，点函数名读指定行，再点“做这段练习”。先预测再打开命令下方的核对区，切换参数对照输出。点“查看完整输出”可定位到那条命令。键盘左右键可切换步骤和对照组。每段练习末尾可从暂停点续看，看到结束时间再点“标记看完”。回到专题目录后，可接着完成停下的片段、未答对的题和闭卷练习。

[第 9 周的 YoCo 练习](../DeepInfer.md#watch6224)可以拖动查询位置，对比滑窗和保留区。普通克隆自带[八格输出](../examples/deepinfer/yoco.json)。另有[核对脚本](../labs/deepinfer_yoco.py)，带上 `--official` 时才会导入已克隆的官方示例。

每周只有 6–7 小时时，点 C 课“框架选读”直达配套片段。选择 8 小时时，第 8–12 周优先进入本周整节专题。主课 48 个勾选、专题 5 个完成标记、9 个观看记录和 9 道预测分开保存。预测可重答，闭卷回答和专题验收可写进笔记。备份包含进度和答案，旧备份未包含的字段会初始化为空。

专题正文、起止时间和暂停点来自 [DeepInfer.md](../DeepInfer.md)。[预测反馈与字段](deepinfer_practice.py)使用视频起点定位。修改实验时按正文顺序运行每个练习，把整行命令及其 JSON 输出存入[随附样例](../examples/deepinfer/walkthrough.json)，再运行 `python3 -m unittest discover -s tests -p test_deepinfer.py` 核对全部输出。构建页面本身只读取材料。

切换本地编辑器时，阅读器只会改写课程固定版本的源码链接。旧版对照仍指向 GitHub。升级时同步核对官方提交、参数与行号，运行 `python3 labs/deepinfer_trace.py` 复核调用点，再更新[静态调用样例](../examples/deepinfer/trace.json)。上游目录 `upstream/DeepInfer/` 不随学习包提交，阅读和五节练习无需克隆它。

## 怎样续学

- **找下一步。** 第一周可点学习时间旁的书签，记住要继续的步骤。书签和原片停点都设置过时，首页优先使用较新的位置。看完本课视频后，首页带你回到复述题。完成课尾勾选，就能直接进入下一课。第 4、8、12 周的验收在 D 课内完成。点击侧栏进度条即可复盘。
- **按关键词跳转。** 用 `⌘ K` 或 `Ctrl K` 搜索，支持周次、标题、术语、Python 文件名和函数名。试试 `w07`、`softmax` 或 `tiled_attention`。可以用上下键切换结果，回车打开，Esc 返回。
- **记住视频进度。** 外部播放器不会自动回传时间。在 A、B 课点击“记录停点”，输入原片时间，例如 `22:11` 或 `1:02:00`，请用原视频时间轴，别填已观看时长。保存后从首页、课表或周课继续播放。清除停点可回到原始起点。点“标记看完”会移除该段的停点。36 段观看状态和 48 个课次勾选彼此独立。
- **区分回答与周记。** 每道练习、复述、预测和观察单独保存，在周末的笔记区或[学习笔记](../index.html#notebook)中展开可重新编辑。“记一笔”和页面底部的周记共用同一份自由文本。旧版周记原样保留。请避免在两个标签页同时编辑同一条回答。
- **换设备。** 到“学习笔记”选择“备份进度和笔记”，保存 JSON。新浏览器中打开同一指南后，选择“导入备份”，核对课次与周记数后确认。导入会替换当前进度，请先备份需要保留的内容。Markdown 导出用于阅读，不能作为 JSON 导回。备份文件含个人笔记，不要提交到 GitHub。
- **阅读设置。** 顶栏可以收起侧栏、切换浅色或深色。首次打开时跟随系统，之后保留手动选择。系统开启减少动态效果时控件会直接切换状态。

## 修改一课时

[图解生成器](concept_art/__init__.py)按知识点锚点组织 10 个领域。编辑对应模块中的图形与提示，再运行 `python3 guide/build.py`。同一份绘图代码生成交互版的题目和答案，也生成 `guide/figures/concepts/` 下带标题的完整版。`topics.md` 最后一列指向 `examples/` 的数据链接使用 `#L行号`，供离线预览直接定位。更新样例时同步核对行号和[图解测试](test_concept_art.py)。

[知识标签索引](../topics.md)统一维护领域、名称、检索词、回想题与出处。每个领域或知识点使用稳定的小写字母数字锚点。课次标题后用一行加粗的领域链接和 2–3 个知识点链接。主课视频的 1–2 个标签写在 `videos.md` 标题单元格的 `<br>` 后，专题视频则写在各自片段行末。保持标签位于行尾。[生成器](knowledge.py)按视频起点匹配，自动生成回到课程的链接。改动后运行下方构建和检查命令。

随堂图解的数值来自 [mini_examples.py](mini_examples.py) 里的独立标准库函数。提示、输入组、教材锚点和复习问题在 [workbook.py](workbook.py)。[绘图模板](templates/mini-plot.html)读取函数输出。重新构建会生成 `notebooks/` 下的笔记本和目录，并把同一份笔记本打包进 HTML，下载后请在自己的副本上作答。改完后运行[笔记本测试](test_workbook.py)检查内容、计算和双向链接。

1. 在 `weeks/NN.md` 更新课程和各课时长，在 `videos.md` 维护相同顺序与起点。视频题干与对照组配置见 [activities.py](activities.py)，课内链接及字段定位见 [lesson_links.py](lesson_links.py)。若时长改变，同时更新总览与时长统计。构建时检查每周四课合计 360 分钟，A 和 B 各为暂停和复述留出至少 12 分钟。
2. 在 `solutions/wNN/README.md` 开头写一题预测。沿用现有三项 A、B、C 列表、折叠提示与折叠答案的格式。参考函数和小例子写进同一目录的 `solution.py`，不要另抄一份到 HTML。
3. 运行下方命令重新构建。构建只读取仓库内的课程材料，不执行习题，不扫描模型缓存或浏览器周记。修改后重新打开指南。单页阅读器由源码生成，请勿手动修改 `index.html`。

```bash
python3 -m pip install -r guide/requirements.txt
python3 guide/build.py
python3 guide/build.py --check
python3 -m unittest discover -s guide -v
```

建议使用 Python 3.12 的独立环境。构建版本见[指南依赖](requirements.txt)。导航、路径、笔记与观看记录在 `guide/reader.js`，实验控件在 `guide/widgets.js`。`guide/observations.py` 定义每周比较的字段和手算示例，`guide/readout.js` 读取报告。模板和插图在 `guide/templates/`。`style.css` 负责框架和首页，`lessons.css`、`activities.css` 和 `path.css` 处理课文和练习，`responsive.css` 处理动效、移动端、大字号与打印。保持 `w01` 到 `w12`、课次 A–D 和本地存储键稳定，以便沿用已有进度。

## 验证练习

按[实验手册](../labs/README.md)装好 PyTorch，再运行以下命令。测试会在临时目录创建自己的训练快照和压测数据，不改写个人作业。Gloo 项需要支持该后端的 PyTorch 构建。

```bash
python3 labs/check.py all --reference
python3 -m unittest discover -s tests -v
python3 labs/compare.py --example
```

检查范围包括[参考实现](../tests/test_solutions.py)、[实验和计时](../tests/test_experiments.py)、[离线页面及同步检查](test_build.py)。发布前也应手动点开一道题，保存并导出笔记，查看长代码的手机布局。涉及外部设备和服务的选修命令按对应环境另行核验。

## 可选浏览器复测

若本机已配置 Playwright，可用下面的脚本在临时浏览器上下文中离线测试布局、目录焦点、停点、备份恢复和完整 48 课路径。测试还覆盖含特殊字符的目录、模拟的 Windows 文件地址和静态网站子目录。测试使用临时学习记录，不打开外部课程网站。仅运行阅读器无需安装 Playwright。

```bash
python3 guide/check_reader.py --browser chromium
python3 guide/check_reader.py --browser webkit
```

## 设计与字体来源

Token to Cluster 的标志用两块折面组成 C，中间留出 T，右侧的一枚亮色菱形代表词元。侧栏、移动版首页和浏览器标签页共用[原始 SVG](templates/brand.svg)。[查看配色](figures/brand/preview.png) · [浅色背景用透明 PNG](figures/brand/token-to-cluster.png) · [深色背景用透明 PNG](figures/brand/token-to-cluster-on-dark.png)

蓝色导航栏、页内目录和图文算例的组织参考了[《动手学深度学习》中文版](https://zh.d2l.ai/)及其[Transformer 块](https://zh.d2l.ai/chapter_transformers/transformer-block.html)一节。教材原文和原图请在各课链接中查看。芯片、课程图标以及随堂图解均按本指南的模型和练习绘制。英文及数字使用 [Instrument Sans](https://github.com/Instrument/instrument-sans) 的 Latin 字集，随指南分发 [SIL Open Font License](fonts/OFL.txt)。中文和代码使用设备本地字体，打开页面不必向字体网站发请求。

本次改版由 AI 辅助实现。构图与字体参考 [Taste Skill](https://github.com/Leonxlnx/taste-skill) 和 [Anthropic Frontend Design](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md)，排版与可用性审查参考 [Impeccable](https://github.com/pbakaus/impeccable)，控件反馈参考 [Emil Design Engineering](https://github.com/emilkowalski/skills)。阅读本指南不需要安装这些工具。
