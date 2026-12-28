"""四类工单 × 两档紧急度。按问题和措辞切分，绝不把答案拼进提示。"""

import hashlib
import re
from dataclasses import dataclass

RULE = (
    "工单分流。A账号，B物流，C退款，D发票。0普通，1紧急。只输出分类字母和紧急度数字，不加解释。"
)
# 每列是同一类业务的不同说法。前四行训练，中间两行开发，最后两行在定稿后验收。
ISSUES = [
    ("手机换了，如何重新登录", "快递一直没动静", "订单取消了怎么退钱", "我需要电子发票"),
    ("我的密码忘了", "能帮忙查一下包裹吗", "原路退回要多久", "报销凭证抬头写错了"),
    ("收不到登录验证码", "配送员电话是多少", "钱还没有退回来", "怎样补开发票"),
    (
        "想修改绑定的邮箱",
        "请改一下收货地址",
        "退货后在哪里查退款进度",
        "公司税号填错了能重开吗",
    ),
    ("账号锁住进不去", "包裹现在到哪儿了", "退的钱几天能到账", "哪里下载增值税发票"),
    (
        "能解绑旧手机号吗",
        "显示已签收却没收到快递",
        "取消后还没收到返款",
        "报销用的票能换抬头吗",
    ),
    (
        "一直提示登录失败",
        "可以联系派件员吗",
        "退货签收了还没返还货款",
        "开给公司的票缺少纳税人识别号",
    ),
    (
        "忘记登录口令如何找回",
        "货在中转站停了两天",
        "下单后多扣的钱能退吗",
        "请把电子票据发到邮箱",
    ),
]
# 同一问题配两种紧急度，避免模型仅从业务类别猜优先级。
URGENCY = [
    ("不着急", "请马上处理"),
    ("有空再回", "十分钟内必须解决"),
    ("明天回复也行", "现在就要用"),
    ("只是咨询一下", "非常紧急"),
    ("慢慢来就好", "急需，麻烦立刻看一下"),
    ("这周内答复即可", "再晚就来不及了"),
    ("不赶时间", "今天截止，等着用"),
    ("下周处理就好", "请优先处理，火急"),
]
SPLITS = {"train": range(4), "dev": range(4, 6), "test": range(6, 8)}


@dataclass(frozen=True)
class Ticket:
    text: str
    code: str

    @property
    def plain(self):
        """不带分流标签的连续文本，供语言建模练习使用。"""
        return "用户咨询：" + self.text + "\n"


def tickets(split):
    if split not in SPLITS:
        raise ValueError("split 只能是 train、dev 或 test")
    return [
        Ticket(f"{issue}，{tone}。", category + str(level))
        for i in SPLITS[split]
        for category, issue in zip("ABCD", ISSUES[i], strict=True)
        for level, tone in enumerate(URGENCY[i])
    ]


def fingerprint(split):
    """比较实验时同时核对提示规则、题目顺序和正确答案。"""
    rows = [f"{r.text}\t{r.code}" for r in tickets(split)]
    return hashlib.sha256("\n".join([RULE, *rows]).encode()).hexdigest()


def valid(code):
    return re.fullmatch("[A-D][01]", code) is not None


def reward(guess, target):
    """格式错误得零分。类别和紧急度分别占一半。"""
    if not valid(target):
        raise ValueError("正确答案应为 A0 到 D1 中的一个编码")
    if not valid(guess):
        return 0.0
    return 0.5 * (guess[0] == target[0]) + 0.5 * (guess[1] == target[1])


def advantages(scores):
    """RLOO。每个回答都只和同一提示下其余回答的平均奖励比较。"""
    if len(scores) < 2:
        raise ValueError("每个问题至少采样两次")
    total = sum(scores)
    return [score - (total - score) / (len(scores) - 1) for score in scores]


def summarize(rows):
    if not rows:
        raise ValueError("没有可评测的样本")
    return {
        "n": len(rows),
        "format_ok": sum(valid(r["free"]) for r in rows),
        "free_exact": sum(r["free"] == r["target"] for r in rows),
        "route_exact": sum(r["route"] == r["target"] for r in rows),
        "category_ok": sum(r["route"][0] == r["target"][0] for r in rows),
        "priority_ok": sum(r["route"][1] == r["target"][1] for r in rows),
        "reward": sum(reward(r["route"], r["target"]) for r in rows) / len(rows),
    }
