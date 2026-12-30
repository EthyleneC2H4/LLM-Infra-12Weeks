# 随堂图解与代码

[返回课程](../README.md) · [交互版](https://ethylenec2h4.github.io/token-to-cluster/#figures)

先猜结果，再点题目看图。每周择一例替换课内手算，无需增加课时。
笔记本可在 GitHub 直接阅读，也可下载后在 Jupyter 中选择 Python 3 内核，从第一格开始运行。示例只使用标准库。
图解按本课重新绘制，教材链接来自[《动手学深度学习》中文版](https://zh.d2l.ai/)。

| 周 | 随堂图解 | Python 笔记本 | 教材选读 |
|---|---|---|---|
| [01](../weeks/01.md) | [输入和标签如何错开一格](https://ethylenec2h4.github.io/token-to-cluster/#w01-figure) | [01.ipynb](01.ipynb) | [11.2.2.1 自回归目标](https://zh.d2l.ai/chapter_transformers/gpt.html#sec-gpt-objective) |
| [02](../weeks/02.md) | [三次反传，梯度会留下多少](https://ethylenec2h4.github.io/token-to-cluster/#w02-figure) | [02.ipynb](02.ipynb) | [1.5.1.3 重复反向传播](https://zh.d2l.ai/chapter_preliminaries/autograd.html#%E9%87%8D%E5%A4%8D%E5%8F%8D%E5%90%91%E4%BC%A0%E6%92%AD) |
| [03](../weeks/03.md) | [同一权重，两条恢复路径](https://ethylenec2h4.github.io/token-to-cluster/#w03-figure) | [03.ipynb](03.ipynb) | [5.6.3 训练检查点](https://zh.d2l.ai/chapter_builders-guide/saving-loading.html#%E8%AE%AD%E7%BB%83%E6%A3%80%E6%9F%A5%E7%82%B9) |
| [04](../weeks/04.md) | [从哪一列开始给回答打分](https://ethylenec2h4.github.io/token-to-cluster/#w04-figure) | [04.ipynb](04.ipynb) | [15.8.1 将回答视作一条轨迹](https://zh.d2l.ai/chapter_deep-reinforcement-learning/rl-sequences.html#%E5%B0%86%E5%9B%9E%E7%AD%94%E8%A7%86%E4%BD%9C%E4%B8%80%E6%9D%A1%E8%BD%A8%E8%BF%B9) |
| [05](../weeks/05.md) | [45,024 个参数要存几份](https://ethylenec2h4.github.io/token-to-cluster/#w05-figure) | [05.ipynb](05.ipynb) | [13.4.1 训练步的显存构成](https://zh.d2l.ai/chapter_computational-performance/memory-precision.html#sec-mp-anatomy) |
| [06](../weeks/06.md) | [新分数更高，旧分母怎么办](https://ethylenec2h4.github.io/token-to-cluster/#w06-figure) | [06.ipynb](06.ipynb) | [10.5.2.1 分块在线 Softmax](https://zh.d2l.ai/chapter_attention/attention-at-scale.html#%E5%88%86%E5%9D%97%E5%9C%A8%E7%BA%BF-softmax) |
| [07](../weeks/07.md) | [平均两个均值，什么时候会错](https://ethylenec2h4.github.io/token-to-cluster/#w07-figure) | [07.ipynb](07.ipynb) | [13.5.2 手动实现数据并行](https://zh.d2l.ai/chapter_computational-performance/multiple-gpus.html#sec-mg-byhand) |
| [08](../weeks/08.md) | [同样 16 枚词元，谁最忙](https://ethylenec2h4.github.io/token-to-cluster/#w08-figure) | [08.ipynb](08.ipynb) | [11.7.3.1 负载不均与正反馈](https://zh.d2l.ai/chapter_transformers/moe.html#sec-moe-init-load) |
| [09](../weeks/09.md) | [最后一枚输出进缓存了吗](https://ethylenec2h4.github.io/token-to-cluster/#w09-figure) | [09.ipynb](09.ipynb) | [11.3.1.1 带缓存的前向传播](https://zh.d2l.ai/chapter_transformers/kv-cache.html#sec-kv-cache-cached-forward) |
| [10](../weeks/10.md) | [少用几位，0.25 还在吗](https://ethylenec2h4.github.io/token-to-cluster/#w10-figure) | [10.ipynb](10.ipynb) | [5.5.1.1 范围与精度](https://zh.d2l.ai/chapter_builders-guide/numerics.html#%E8%8C%83%E5%9B%B4%E4%B8%8E%E7%B2%BE%E5%BA%A6) |
| [11](../weeks/11.md) | [第三条请求何时能上场](https://ethylenec2h4.github.io/token-to-cluster/#w11-figure) | [11.ipynb](11.ipynb) | [11.3.2.2 批处理解码](https://zh.d2l.ai/chapter_transformers/kv-cache.html#sec-kv-cache-batching) |
| [12](../weeks/12.md) | [首字变慢，后面也变慢了吗](https://ethylenec2h4.github.io/token-to-cluster/#w12-figure) | [12.ipynb](12.ipynb) | [13.1.2 为 GPU 代码计时](https://zh.d2l.ai/chapter_computational-performance/performance-model.html#sec-perf-measuring) |
