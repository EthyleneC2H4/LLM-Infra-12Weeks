"""手写练习参考。把这里的列表运算与模型代码中的批量张量对应起来。"""


def greedy(category_scores, priority_by_category):
    # 第二步的分布依赖第一步已经生成的类别。
    i = max(range(4), key=lambda k: category_scores[k])
    scores = priority_by_category[i]
    j = max(range(2), key=lambda k: scores[k])
    return "ABCD"[i] + str(j)


def token_mean(batches):
    loss_sum = token_count = 0
    for mean, count in batches:
        loss_sum += mean * count
        token_count += count
    return loss_sum / token_count


def labels(prefix, reply, padding):
    # 不要再把标签移位，Qwen2ForCausalLM 的损失计算会做这一步。
    return [-100] * len(prefix) + reply + [-100] * padding


def leave_one_out(rewards):
    # 先求一次总和，逐个减去自己，就不必为每个候选重新遍历整组。
    total = sum(rewards)
    others = len(rewards) - 1
    return [r - (total - r) / others for r in rewards]
