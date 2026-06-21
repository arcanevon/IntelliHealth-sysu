import re

from app.core.constants import HEALTH_KEYWORDS

HEALTH_EXPRESSION_TERMS = (
    "睡不着",
    "睡不好",
    "难入睡",
    "早醒",
    "多梦",
    "打鼾",
    "犯困",
    "没精神",
    "乏力",
    "疲惫",
    "恶心",
    "呕吐",
    "腹泻",
    "便秘",
    "咳嗽",
    "鼻塞",
    "流鼻涕",
    "焦虑",
    "紧张",
    "压力大",
    "中暑",
    "防晒",
    "过敏",
    "抽筋",
    "补钙",
    "缺钙",
    "维生素",
    "蛋白质",
    "膳食纤维",
    "叶酸",
    "胆固醇",
)

NON_HEALTH_TOPIC_TERMS = (
    "股票",
    "基金",
    "行情",
    "投资",
    "比特币",
    "彩票",
    "足球",
    "篮球",
    "电影",
    "电视剧",
    "游戏",
    "旅游攻略",
    "天气",
    "编程",
    "代码",
    "python",
    "javascript",
    "数据库",
    "写作文",
    "翻译",
)

HEALTH_EXPRESSION_PATTERNS = (
    re.compile(r"(吃|喝|补|摄入|缺).{0,8}(钙|铁|锌|钾|镁|维生素|蛋白质|叶酸)"),
    re.compile(r"(头|胸|腹|胃|腰|背|腿|膝|皮肤|眼睛|牙|嗓子).{0,6}(痛|疼|酸|麻|痒|胀|不舒服)"),
    re.compile(r"(怎么|如何|怎样).{0,10}(睡|瘦|减重|增肌|锻炼|运动|养胃|护眼|戒烟|戒酒)"),
)


def is_health_question(question: str, *, has_health_context: bool = False) -> bool:
    normalized = re.sub(r"\s+", "", question).lower()
    if not normalized:
        return False
    if any(term in normalized for term in HEALTH_EXPRESSION_TERMS):
        return True
    if any(pattern.search(normalized) for pattern in HEALTH_EXPRESSION_PATTERNS):
        return True
    if any(term in normalized for term in NON_HEALTH_TOPIC_TERMS):
        return False
    if any(term.lower() in normalized for term in HEALTH_KEYWORDS):
        return True
    return has_health_context
