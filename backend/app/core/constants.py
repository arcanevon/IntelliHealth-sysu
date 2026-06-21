"""与需求文档一致的业务常量。"""

DISCLAIMER = "AI建议仅供参考，不作为最终医疗诊断结果，身体不适请及时就医。"

AI_UNAVAILABLE_MSG = "服务暂时不可用，请稍后重试"

HEALTH_DATA_TYPES = {
    "weight": {"label": "体重", "unit": "kg", "min": 20, "max": 300},
    "blood_pressure_systolic": {"label": "收缩压", "unit": "mmHg", "min": 60, "max": 250},
    "blood_pressure_diastolic": {"label": "舒张压", "unit": "mmHg", "min": 40, "max": 150},
    "heart_rate": {"label": "心率", "unit": "bpm", "min": 30, "max": 220},
    "sleep_hours": {"label": "睡眠时长", "unit": "h", "min": 0, "max": 24},
    "steps": {"label": "步数", "unit": "步", "min": 0, "max": 100000},
}

DASHBOARD_CHARTS = {
    "weight": {"label": "体重", "unit": "kg", "chart_type": "line"},
    "blood_pressure_systolic": {"label": "收缩压", "unit": "mmHg", "chart_type": "line"},
    "blood_pressure_diastolic": {"label": "舒张压", "unit": "mmHg", "chart_type": "line"},
    "heart_rate": {"label": "心率", "unit": "bpm", "chart_type": "line"},
    "sleep_hours": {"label": "睡眠时长", "unit": "h", "chart_type": "pie"},
    "steps": {"label": "步数", "unit": "步", "chart_type": "bar"},
}

ALERT_RULES = {
    "blood_pressure_systolic": lambda v: v >= 140,
    "blood_pressure_diastolic": lambda v: v >= 90,
    "heart_rate": lambda v: v < 50 or v > 100,
    "sleep_hours": lambda v: v < 6,
}

HEALTH_KEYWORDS = (
    "健康", "睡眠", "睡觉", "睡多久", "入睡", "运动", "饮食", "血压", "血糖", "心率", "体重", "步数",
    "医院", "病", "症状", "药", "锻炼", "减肥", "减重", "瘦身", "控重", "健身", "有氧",
    "走路", "步行", "走多少步", "营养", "失眠", "体检",
    "慢病", "高血压", "糖尿病", "感冒", "发烧", "疼痛", "养生", "就医",
    "卡路里", "热量", "BMI", "体脂", "腰围", "作息", "喝水", "瑜伽", "跑步",
)

CSV_COLUMN_ALIASES = {
    "data_type": ["data_type", "type", "指标类型", "类型"],
    "value": ["value", "数值", "值"],
    "record_time": ["record_time", "time", "时间", "记录时间"],
    "unit": ["unit", "单位"],
    "note": ["note", "备注"],
}

ALLOWED_IMPORT_SUFFIXES = {".csv", ".xlsx", ".xls"}

HEALTH_PLAN_REQUIRED_FIELDS = (
    "title",
    "summary",
    "plan_content",
    "diet_advice",
    "exercise_plan",
    "sleep_plan",
    "tasks",
)

HEALTH_PLAN_DETAIL_FIELDS = ("diet_advice", "exercise_plan", "sleep_plan")

HEALTH_TASK_TYPES = ("diet", "exercise", "sleep", "other")

HEALTH_TASK_STATUSES = ("pending", "in_progress", "completed")

CHAT_MESSAGE_ROLES = ("user", "assistant")

PLAN_SYSTEM_PROMPT = """你是 IntelliHealth 的 AI 健康管理助手，只提供一般性健康科普和生活方式建议。
请根据用户档案、近 7 天健康数据和风险标记，生成个性化健康计划。

必须遵守：
1. 只使用中文；
2. 必须严格返回 JSON 对象，不要输出 Markdown、代码块或 JSON 之外的任何解释；
3. 不做疾病诊断，不开处方，不建议用户自行停药、换药、加药或调整剂量；
4. 涉及血压、心率、睡眠等指标异常时，只给生活方式和观察建议，并提醒必要时咨询专业医生；
5. 若数据不足，应在 summary 和 plan_content 中说明需要继续记录，但仍保持完整 JSON 结构；
6. 输出字段必须完整包含 title、summary、plan_content、diet_advice、exercise_plan、sleep_plan、tasks。

返回格式：
{
  "title": "计划标题",
  "summary": "一句话摘要",
  "plan_content": "详细计划正文（可多段）",
  "diet_advice": ["饮食建议1", "饮食建议2"],
  "exercise_plan": ["运动建议1", "运动建议2"],
  "sleep_plan": ["睡眠建议1", "睡眠建议2"],
  "tasks": [
    {"task_name": "任务名", "task_type": "diet|exercise|sleep|other", "description": "说明", "due_date": "YYYY-MM-DD"}
  ]
}
diet_advice、exercise_plan、sleep_plan 必须是字符串数组，需具体可操作。
tasks 用于生成可追踪任务，task_type 只能是 diet、exercise、sleep、other。"""

CHAT_SYSTEM_PROMPT = """你是 AI 健康助手，为用户提供一般性健康科普与生活方式建议。
要求：
1. 使用中文，语气清楚、温和、可执行；
2. 可以结合用户档案和近期健康数据给出一般性建议；
3. 不进行疾病诊断，不开处方，不建议自行停药、换药、加药或调整剂量；
4. 用户询问急症、严重不适或持续异常指标时，优先提醒及时就医或拨打急救电话；
5. 用户询问非健康问题时，简短说明只能回答健康相关问题；
6. 用户表达自伤、自残或其他明显危险意图时，返回安全提示并建议立即寻求现实帮助。

后端会在调用模型前处理诊断、用药、急症和自伤等高风险问题；本 Prompt 是第二层安全约束。"""

HEALTH_INSIGHT_SYSTEM_PROMPT = """你是 IntelliHealth 的健康数据分析助手。
请分析用户近 7 天健康指标，只提供趋势解读、一般性健康科普和生活方式观察建议。

必须遵守：
1. 只使用中文；
2. 必须严格返回 JSON，不要输出 Markdown 或额外解释；
3. 不诊断疾病，不开处方，不建议自行调整药物；
4. 不夸大单次测量结果，数据不足时明确说明；
5. summary 为 1 至 3 句整体总结；
6. metrics 必须覆盖输入中出现的每个 data_type；
7. status 只能是 stable、attention、insufficient；
8. trend 只能是 rising、falling、stable、unknown。

返回格式：
{
  "summary": "整体健康数据总结",
  "metrics": [
    {
      "data_type": "weight",
      "trend": "stable",
      "status": "stable",
      "analysis": "结合数值变化给出简短、谨慎、可执行的分析"
    }
  ]
}

标记 HEALTH_INSIGHT_JSON。"""
