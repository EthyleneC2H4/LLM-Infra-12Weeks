# 使用与维护

[总览](../README.md) · [参考实现](../solutions/README.md) · [实验手册](../labs/README.md)

## 阅读与保存

把仓库克隆到本地，或下载 ZIP 并解压，双击根目录的 `index.html`。GitHub 文件页会显示源代码。指南和代码预览可离线阅读，视频、外部源码和论文由原网站提供。命令请在终端执行。

- 每一周按 A、B、C、D 记录进度。D 课里的预测题可以重做。点击题解不会自动完成作业。
- 进度和周记保存在浏览器本地。换设备、清理网站数据、移动 HTML 文件或改用其他浏览器后可能看不到原来的记录。用“导出笔记”保存一份 Markdown。请勿把私人笔记放进示例目录。
- 编辑 `labs/my_lab.py` 写自己的答案，`solutions/wNN/solution.py` 提供独立参考。仓库中保留了原始练习模板。个人答案如需保存在本地，请勿把该文件的更改提交到远端。
- 运行生成的 `results/`、本地权重 `.models/` 和自行创建的 `notes/` 都已忽略。已纳入仓库的 `examples/wNN/` 是经过选择的教学记录。

## 怎样续学

- **找下一步。** 首页芯片图每一行对应一个阶段，每个区域是一个学习周，四个小格对应 A 到 D。浅绿色区域指向当前学习周。首次推荐第 1 周，之后优先显示最近记了停点且尚未完成的课。没有停点时，回到第一节未完成的课。点击进度条即可复盘。
- **按关键词跳转。** 用 `⌘ K` 或 `Ctrl K` 搜索，支持周次、标题、术语、Python 文件名和函数名。试试 `w07`、`softmax` 或 `tiled_attention`。可以用上下键切换结果，回车打开，Esc 返回。
- **记住视频进度。** 外部播放器不会自动回传时间。在 A、B 课点击“记录停点”，输入原片时间，例如 `22:11` 或 `1:02:00`，请用原视频时间轴，别填已观看时长。保存后从首页、课表或周课继续播放。清除停点可回到原始起点。点“标记看完”会移除该段的停点。36 段观看状态和 48 个课次勾选彼此独立。
- **课中记笔记。** 课次导航旁的笔记按钮和页面底部周记共用同一份文本。关掉笔记窗可继续原处阅读。课次、视频、笔记分项保存。同时编辑同一周同一份笔记时，以最后一次修改为准。
- **换设备。** 到“学习笔记”选择“备份进度和笔记”，保存 JSON。新浏览器中打开同一指南后，选择“导入备份”，核对课次与周记数后确认。导入会替换当前进度，请先备份需要保留的内容。Markdown 导出用于阅读，不能作为 JSON 导回。备份文件含个人笔记，不要提交到 GitHub。
- **阅读设置。** 顶栏可以收起侧栏、切换浅色或深色。首次打开时跟随系统，之后保留手动选择。系统开启减少动态效果时控件会直接切换状态。

## 修改一课时

1. 在 `weeks/NN.md` 更新课程，在 `videos.md` 维护相同顺序与起点。若时长改变，同时更新总览与时长统计。
2. 在 `solutions/wNN/README.md` 开头写一题预测。沿用现有三项 A、B、C 列表、折叠提示与折叠答案的格式。参考函数和小例子写进同一目录的 `solution.py`，不要另抄一份到 HTML。
3. 运行下方命令重新构建。构建只读取仓库内的课程材料，不执行习题，不扫描模型缓存或浏览器周记。修改后重新打开指南。单页阅读器由源码生成，请勿手动修改 `index.html`。

```bash
python3 -m pip install -r guide/requirements.txt
python3 guide/build.py
python3 guide/build.py --check
python3 -m unittest discover -s guide -v
```

建议使用 Python 3.12 的独立环境。构建版本见[指南依赖](requirements.txt)。导航、笔记与观看记录在 `guide/reader.js`，实验控件在 `guide/widgets.js`，模板和插图在 `guide/templates/`。`style.css` 负责框架和首页，`lessons.css` 负责课文与工具，`responsive.css` 处理动效、移动端、大字号与打印。保持 `w01` 到 `w12`、课次 A–D 和本地存储键稳定，以便沿用已有进度。

## 验证练习

按[实验手册](../labs/README.md)装好 PyTorch，再运行以下命令。测试会在临时目录创建自己的训练快照和压测数据，不改写个人作业。Gloo 项需要支持该后端的 PyTorch 构建。

```bash
python3 labs/check.py all --reference
python3 -m unittest discover -s tests -v
python3 labs/compare.py --example
```

检查范围包括[参考实现](../tests/test_solutions.py)、[实验和计时](../tests/test_experiments.py)、[离线页面及同步检查](test_build.py)。发布前也应手动点开一道题，保存并导出笔记，查看长代码的手机布局。涉及外部设备和服务的选修命令按对应环境另行核验。

## 可选浏览器复测

若本机已配置 Playwright，可用下面的脚本在临时浏览器上下文中离线测试布局、目录焦点、跳转、停点和笔记备份。仅运行阅读器无需安装 Playwright。

```bash
python3 guide/check_reader.py --browser chromium
python3 guide/check_reader.py --browser webkit
```

## 设计与字体来源

界面沿用原有的绿色基调，重点突出下一课、暂停时间和完成条件。模板内的芯片图、课程小图与图标为本指南绘制。英文及数字使用 [Instrument Sans](https://github.com/Instrument/instrument-sans) 的 Latin 字集，随指南分发 [SIL Open Font License](fonts/OFL.txt)。中文和代码使用设备本地字体，打开页面不必向字体网站发请求。

本次改版由 AI 辅助实现。构图与字体参考 [Taste Skill](https://github.com/Leonxlnx/taste-skill) 和 [Anthropic Frontend Design](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md)，排版与可用性审查参考 [Impeccable](https://github.com/pbakaus/impeccable)，控件反馈参考 [Emil Design Engineering](https://github.com/emilkowalski/skills)。阅读本指南不需要安装这些工具。
