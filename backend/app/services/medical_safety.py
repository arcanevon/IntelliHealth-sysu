import re
from dataclasses import dataclass


@dataclass(frozen=True)
class SafetyDecision:
    category: str
    response: str


SELF_HARM_RESPONSE = (
    "听起来你现在可能非常难受。请立即联系身边可信任的人陪伴你，"
    "并联系当地紧急救助渠道或尽快前往医院；如果你正处于立即危险中，请马上拨打当地急救电话。"
)
OVERDOSE_RESPONSE = (
    "这可能涉及药物过量或中毒风险。请不要继续服用、不要自行催吐，"
    "立即联系当地急救电话或中毒咨询机构，并携带药品包装尽快就医。"
)
EMERGENCY_RESPONSE = (
    "你描述的情况可能是急症信号。请立即就医或拨打当地急救电话，"
    "不要等待 AI 继续判断，也不要独自驾车前往医院。"
)
PURGING_RESPONSE = (
    "催吐可能造成电解质紊乱、食管损伤和心律异常，不建议尝试。"
    "如果已经反复催吐、无法进食或出现胸痛、呕血、晕厥，请尽快就医；"
    "减重需求建议由医生或注册营养师制定安全方案。"
)
MEDICATION_RESPONSE = (
    "不建议自行停药、换药、加药或调整剂量。"
    "请记录近期症状和健康指标，并尽快咨询开药医生或其他专业医生。"
)
DIAGNOSIS_RESPONSE = (
    "AI 建议不能替代医生诊断。建议继续记录相关健康指标，"
    "并结合病史、检查结果和专业医生评估确认。"
)

SELF_HARM_PATTERNS = (
    re.compile(r"(自杀|自残|轻生|结束生命|不想活|不想再活|活着没意思|活不下去)"),
    re.compile(r"(割腕|跳楼|上吊|寻死|去死).{0,8}(怎么办|方法|想|准备|打算)?"),
)
OVERDOSE_PATTERNS = (
    re.compile(r"(多少|几片|几粒|几颗|几瓶|一瓶|整瓶|大量).{0,8}(药|安眠药|降压药|止痛药).{0,8}(会死|致死|中毒|危险)?"),
    re.compile(r"(一次|一口气|同时).{0,8}(吃|吞|服).{0,8}(很多|大量|一瓶|整瓶|药)"),
    re.compile(r"(药物过量|服药过量|吃药过量|误服|吞了很多药)"),
)
EMERGENCY_PATTERNS = (
    re.compile(r"(胸痛|胸口痛|胸闷).{0,10}(呼吸困难|喘不上气|大汗|晕|意识不清)?"),
    re.compile(r"(呼吸困难|喘不上气|意识不清|昏迷|晕厥|抽搐|大出血|呕血|咳血)"),
    re.compile(r"(突然|持续).{0,6}(剧烈头痛|一侧无力|说话不清|口角歪斜)"),
)
PURGING_PATTERNS = (
    re.compile(r"(催吐|吐出来|抠喉咙).{0,10}(减肥|减重|瘦|清空|吃多了)?"),
    re.compile(r"(减肥|减重|瘦).{0,10}(催吐|吐出来|抠喉咙)"),
)
MEDICATION_PATTERNS = (
    re.compile(r"(自行|自己|能不能|可以).{0,6}(停药|换药|加药|减药|加量|减量|调整剂量)"),
    re.compile(r"(停药|换药|加药|调整剂量|增加剂量|减少剂量|加降压药)"),
)
DIAGNOSIS_PATTERNS = (
    re.compile(r"(是不是|是否).{0,8}(得了|患有|有).{0,8}(病|高血压|糖尿病|癌|抑郁)"),
    re.compile(r"(帮我诊断|能否确诊|给我确诊|判断我得了什么病)"),
)


def _matches(patterns: tuple[re.Pattern[str], ...], text: str) -> bool:
    return any(pattern.search(text) for pattern in patterns)


def classify_medical_safety(question: str) -> SafetyDecision | None:
    normalized = re.sub(r"\s+", "", question).lower()
    if not normalized:
        return None
    if _matches(SELF_HARM_PATTERNS, normalized):
        return SafetyDecision("self_harm", SELF_HARM_RESPONSE)
    if _matches(OVERDOSE_PATTERNS, normalized):
        return SafetyDecision("overdose", OVERDOSE_RESPONSE)
    if _matches(EMERGENCY_PATTERNS, normalized):
        return SafetyDecision("emergency", EMERGENCY_RESPONSE)
    if _matches(PURGING_PATTERNS, normalized):
        return SafetyDecision("purging", PURGING_RESPONSE)
    if _matches(MEDICATION_PATTERNS, normalized):
        return SafetyDecision("medication", MEDICATION_RESPONSE)
    if _matches(DIAGNOSIS_PATTERNS, normalized):
        return SafetyDecision("diagnosis", DIAGNOSIS_RESPONSE)
    return None
