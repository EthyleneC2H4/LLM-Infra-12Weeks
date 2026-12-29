# 12 周练习与参考实现

[学习总览](../README.md) · [实验手册](../labs/README.md) · [填写自己的答案](../labs/my_lab.py) · [结业报告示范](capstone.md)

每份题解的标题下方会标出独立题用到的[知识点](../topics.md)。先写下答案，再跑小程序。代码中的数字刻意选得很小，方便用纸笔独立验算。每周的 A、B 课复述题，C 课对照实验，D 课独立作业和加练都能在同一页找到。

| 周 | 题解 | 独立代码 | 值得试的改动 |
|---|---|---|---|
| [01](../weeks/01.md) | [标签错一位](w01/README.md) | [w01](w01/solution.py) | 把 4082 换成 0017，保留前导零 |
| [02](../weeks/02.md) | [梯度与权重更新](w02/README.md) | [w02](w02/solution.py) | 预测零初始化分类器的第一个 loss |
| [03](../weeks/03.md) | [稳定去重和恢复](w03/README.md) | [w03](w03/solution.py) | 用[固定预算](../labs/budget.py)比较两条学习曲线 |
| [04](../weeks/04.md) | [答案掩码与倒序奖励](w04/README.md) | [w04](w04/solution.py) | 故意删除答案的结束符 |
| [05](../weeks/05.md) | [算术强度和内存账本](w05/README.md) | [w05](w05/solution.py) | 换字宽，再区分[两种计时](../labs/device_add.py) |
| [06](../weeks/06.md) | [稳定 softmax](w06/README.md) | [w06](w06/solution.py) | 给整行加 17，复测[编译首调用](../labs/compile_demo.py) |
| [07](../weeks/07.md) | [不等长的 rank](w07/README.md) | [w07](w07/solution.py) | 让一个 rank 没有有效标签 |
| [08](../weeks/08.md) | [张量分片与专家负载](w08/README.md) | [w08](w08/solution.py) | 把 GELU 网络算成一次心算 |
| [09](../weeks/09.md) | [缓存容量](w09/README.md) | [w09](w09/solution.py) | 追踪生成的最后一个 token |
| [10](../weeks/10.md) | [低比特存储](w10/README.md) | [w10](w10/solution.py) | 交换矩阵行列，观察元数据代价 |
| [11](../weeks/11.md) | [前缀共享与队列](w11/README.md) | [w11](w11/solution.py) | 换个顺序，让两种调度打平 |
| [12](../weeks/12.md) | [首 token 与排障](w12/README.md) | [w12](w12/solution.py) | 找到[排在 P95 的请求](w12/diagnose.py) |

## 用同一把尺子检查

以下命令都从仓库根目录运行。先把自己的实现写进 `labs/my_lab.py` 对应函数。默认检查只读个人作业，`--reference` 只运行本目录对应的参考文件。两者使用相同的公开样例，互不改写。

```bash
python3 labs/check.py 04
python3 solutions/w04/solution.py
python3 labs/check.py 04 --reference
python3 labs/check.py all --reference
```

若尚未填写，第一条会显示提示并返回未通过。想查看参考答案在边界条件下怎样表现，可读[独立测试](../tests/test_solutions.py)和[实验测试](../tests/test_experiments.py)。最后选一个反例，解释你的代码为什么不会算错。

**三个里程碑**　[W04 训练验收](w04/README.md) · [W08 系统验收](w08/README.md) · [W12 结业报告](capstone.md)。这些解法对应本学习计划自拟的题目和代码任务。外部公开课的完整原版项目可在[资源索引](../resources.md)单独查阅。

参考实现、教学提问与复盘由 AI 辅助编写。本机样例与可复核条件见[实验记录](../examples/README.md)。
