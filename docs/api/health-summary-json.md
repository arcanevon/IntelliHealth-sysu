# Health Summary JSON 设计

## 1. 文档目的

Health Summary 用于把用户近 7 天健康记录汇总为 AI 可理解的上下文，减少模型输入长度，并避免 Prompt 中直接塞入过多原始记录。

> 当前实现说明（2026-06-16）：本 JSON 仍是摘要设计契约；运行时还会生成带数据指纹的 `HealthInsight` 快照，包含总体总结和逐指标分析。健康计划与问答优先复用与当前数据匹配的洞察，同时保留近期原始记录作为上下文。

## 2. 输入来源

原始记录来自后端健康数据表，结构如下：

```json
{
  "data_type": "steps",
  "value": 8500,
  "unit": "步",
  "record_time": "2026-05-31T22:00:00",
  "source": "manual",
  "note": "当日总计"
}
```

## 3. JSON 结构

```json
{
  "period_days": 7,
  "record_count": 28,
  "latest_weight_kg": 72.5,
  "avg_weight_kg": 72.4,
  "avg_sleep_hours": 6.3,
  "avg_steps": 5800,
  "avg_heart_rate": 76,
  "avg_systolic_bp": 128,
  "avg_diastolic_bp": 82,
  "bmi": 23.7,
  "risk_flags": ["sleep_insufficient"],
  "missing_types": []
}
```

## 4. 字段说明

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `period_days` | integer | 汇总周期，默认 7 天 |
| `record_count` | integer | 参与汇总的记录数 |
| `latest_weight_kg` | number/null | 最近一次体重 |
| `avg_weight_kg` | number/null | 平均体重 |
| `avg_sleep_hours` | number/null | 平均睡眠时长 |
| `avg_steps` | number/null | 平均步数 |
| `avg_heart_rate` | number/null | 平均心率 |
| `avg_systolic_bp` | number/null | 平均收缩压 |
| `avg_diastolic_bp` | number/null | 平均舒张压 |
| `bmi` | number/null | BMI，身高或体重不足时为 null |
| `risk_flags` | string[] | 风险提示标记 |
| `missing_types` | string[] | 近 7 天缺失的指标类型 |

## 5. 风险标记

| 标记 | 触发条件 |
| --- | --- |
| `sleep_insufficient` | `avg_sleep_hours < 6` |
| `activity_low` | `avg_steps < 5000` |
| `blood_pressure_high` | `avg_systolic_bp >= 140` 或 `avg_diastolic_bp >= 90` |
| `heart_rate_abnormal` | `avg_heart_rate < 50` 或 `avg_heart_rate > 100` |

## 6. 缺失值策略

- 某类指标缺失时，对应平均值为 `null`。
- 缺失指标写入 `missing_types`。
- 不用默认值替代用户未记录的数据。
- AI 生成建议时需要说明数据不足带来的不确定性。

## 7. 用途

- 健康计划 Prompt。
- AI 问答上下文。
- 健康看板统一健康洞察的规则输入与结果校验参考。
- Mock Provider 样例。
- QA 正常、异常和数据不足场景测试。
