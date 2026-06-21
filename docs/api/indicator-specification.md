# 健康指标说明与数据校验规则

## 1. 文档目的

本文档统一健康指标的数据格式、单位和校验范围。

校验规则以当前后端 `HEALTH_DATA_TYPES` 为基线。AI 风险等级可以在此基础上另行判断，但不能和入库合法范围混用。

## 2. 指标定义

| data_type | 指标 | 单位 | 说明 |
| --- | --- | --- | --- |
| `weight` | 体重 | kg | 用户体重 |
| `blood_pressure_systolic` | 收缩压 | mmHg | 血压高压 |
| `blood_pressure_diastolic` | 舒张压 | mmHg | 血压低压 |
| `heart_rate` | 心率 | bpm | 每分钟心跳次数 |
| `sleep_hours` | 睡眠时长 | h | 当日或最近一次睡眠时长 |
| `steps` | 步数 | 步 | 当日总步数 |

## 3. 入库合法范围

| data_type | 合法范围 | 单位 |
| --- | --- | --- |
| `weight` | 20 ≤ value ≤ 300 | kg |
| `blood_pressure_systolic` | 60 ≤ value ≤ 250 | mmHg |
| `blood_pressure_diastolic` | 40 ≤ value ≤ 150 | mmHg |
| `heart_rate` | 30 ≤ value ≤ 220 | bpm |
| `sleep_hours` | 0 ≤ value ≤ 24 | h |
| `steps` | 0 ≤ value ≤ 100000 | 步 |

## 4. AI 风险等级建议

风险等级只用于提示和个性化建议，不作为医学诊断标准。

| 指标 | 风险提示规则 |
| --- | --- |
| 血压 | 收缩压 ≥ 140 或舒张压 ≥ 90，标记 `blood_pressure_high` |
| 心率 | 心率 < 50 或 > 100，标记 `heart_rate_abnormal` |
| 睡眠 | 睡眠时长 < 6，标记 `sleep_insufficient` |
| 步数 | 步数 < 5000，标记 `activity_low` |

## 5. 错误数据示例

```json
{
  "data_type": "heart_rate",
  "value": -10,
  "unit": "bpm",
  "record_time": "2026-05-31T08:00:00"
}
```

建议错误提示：

```json
{
  "success": false,
  "message": "心率不能为负数"
}
```

## 6. 协作要求

- 前端表单校验、CSV 导入校验、后端接口校验和 AI 测试样例必须使用同一套合法范围。
- AI 文档中出现的派生字段如 `avg_weight_kg` 只能由后端或 AI 数据层聚合产生，不作为原始入库字段。
- QA 编写边界测试时，以本文件第 3 节为准。
