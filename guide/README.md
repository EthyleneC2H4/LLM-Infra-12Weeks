# 使用与维护

[总览](../README.md) · [参考实现](../solutions/README.md) · [实验手册](../labs/README.md)

## 阅读与保存

把仓库克隆到本地，或下载 ZIP 并解压，双击根目录的 `index.html`。GitHub 文件页会显示源代码。指南和代码预览可离线阅读，视频、外部源码和论文由原网站提供。命令请在终端执行。

- 每一周按 A、B、C、D 记录进度。D 课里的预测题可以重做。点击题解不会自动完成作业。
- 进度和周记保存在浏览器本地。换设备、清理网站数据、移动 HTML 文件或改用其他浏览器后可能看不到原来的记录。用“导出笔记”保存一份 Markdown。请勿把私人笔记放进示例目录。
- 编辑 `labs/my_lab.py` 写自己的答案，`solutions/wNN/solution.py` 提供独立参考。仓库中保留了原始练习模板。个人答案如需保存在本地，请勿把该文件的更改提交到远端。
- 运行生成的 `results/`、本地权重 `.models/` 和自行创建的 `notes/` 都已忽略。已纳入仓库的 `examples/wNN/` 是经过选择的教学记录。

## 修改一课时

1. 在 `weeks/NN.md` 更新课程，在 `videos.md` 维护相同顺序与起点。若时长改变，同时更新总览与时长统计。
2. 在 `solutions/wNN/README.md` 开头写一题预测。沿用现有三项 A、B、C 列表、折叠提示与折叠答案的格式。参考函数和小例子写进同一目录的 `solution.py`，不要另抄一份到 HTML。
3. 运行下方命令重新构建。构建只读取仓库内的课程材料，不执行习题，不扫描模型缓存或浏览器周记。修改后重新打开指南。

```bash
python3 -m pip install -r guide/requirements.txt
python3 guide/build.py
python3 guide/build.py --check
python3 -m unittest discover -s guide -v
```

建议使用 Python 3.12 的独立环境。构建版本见[指南依赖](requirements.txt)。网页的导航、笔记与交互控件在 `guide/reader.js`，布局在 `guide/templates/`，样式在 `guide/style.css`。保持 `w01` 到 `w12`、课次 A–D 和本地存储键稳定，以便沿用已有进度。

## 验证练习

按[实验手册](../labs/README.md)装好 PyTorch，再运行以下命令。测试会在临时目录创建自己的训练快照和压测数据，不改写个人作业。Gloo 项需要支持该后端的 PyTorch 构建。

```bash
python3 labs/check.py all --reference
python3 -m unittest discover -s tests -v
python3 labs/compare.py --example
```

检查范围包括[参考实现](../tests/test_solutions.py)、[实验和计时](../tests/test_experiments.py)、[离线页面及同步检查](test_build.py)。发布前也应手动点开一道题，保存并导出笔记，查看长代码的手机布局。涉及外部设备和服务的选修命令按对应环境另行核验。
