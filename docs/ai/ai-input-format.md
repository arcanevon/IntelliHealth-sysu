# AI 输入字段清单

## 1. 文档目的

本文档定义 IntelliHealth 当前统一健康洞察、AI 健康计划和 AI 问答使用的数据输入结构。

本文件以当前后端实现为基线，避免前端、后端和 AI 工程师各自定义字段。

## 2. 数据来源

AI 输入数据来自两类数据：

- 用户基础信息：来自当前登录用户档案。
- 近 7 天健康数据：来自后端 `health_data` 记录。

后端原始健康数据采用通用记录结构：

```json
{
  "data_type": "weight",
  "value": 72.5,
  "unit": "kg",
  "record_time": "2026-05-31T08:00:00",
  "source": "manual",
  "note": "晨起空腹"
}
```

AI 不直接要求前端提交宽表字段。宽表字段只作为后端聚合后的派生字段使用。

## 3. 用户基础信息

| 字段名 | 类型 | 是否必需 | 说明 |
| --- | --- | --- | --- |
| `user_id` | integer | 是 | 用户唯一标识 |
| `username` | string | 是 | 用户名 |
| `full_name` | string/null | 否 | 真实姓名或昵称 |
| `gender` | string/null | 否 | 性别 |
| `age` | integer/null | 否 | 年龄 |
| `height_cm` | float/null | 否 | 身高，单位 cm |
| `medical_notes` | string/null | 否 | 病史、过敏史、长期关注事项 |

示例：

```json
{
  "user_id": 1001,
  "username": "demo_user",
  "full_name": "演示用户",
  "gender": "male",
  "age": 26,
  "height_cm": 175,
  "medical_notes": "无"
}
```

## 4. 原始健康记录字段

| 后端字段 | 类型 | 说明 |
| --- | --- | --- |
| `data_type` | string | 指标类型 |
| `value` | number | 指标数值 |
| `unit` | string | 单位 |
| `record_time` | string | ISO 时间 |
| `source` | string | `manual` 或 `csv_import` |
| `note` | string/null | 备注 |

支持的 `data_type`：

| data_type | 指标 | 单位 |
| --- | --- | --- |
| `weight` | 体重 | kg |
| `blood_pressure_systolic` | 收缩压 | mmHg |
| `blood_pressure_diastolic` | 舒张压 | mmHg |
| `heart_rate` | 心率 | bpm |
| `sleep_hours` | 睡眠时长 | h |
| `steps` | 步数 | 步 |

## 5. AI 聚合字段映射

后端或 AI 数据层可将近 7 天原始记录聚合为下列字段。

| 后端原始数据 | AI 聚合字段 | 说明 |
| --- | --- | --- |
| `data_type=weight` | `latest_weight_kg`、`avg_weight_kg` | 最近体重、平均体重 |
| `data_type=blood_pressure_systolic` | `avg_systolic_bp` | 平均收缩压 |
| `data_type=blood_pressure_diastolic` | `avg_diastolic_bp` | 平均舒张压 |
| `data_type=heart_rate` | `avg_heart_rate` | 平均心率 |
| `data_type=sleep_hours` | `avg_sleep_hours` | 平均睡眠时长 |
| `data_type=steps` | `avg_steps` | 平均步数 |
| `height_cm + weight` | `bmi` | 身高和体重足够时计算 |

缺失数据处理：

- 某类指标无记录时，对应聚合字段为 `null`。
- 不允许凭空补齐用户未记录的数据。
- 健康计划生成时如果数据不足，应返回明确提示，引导用户先补充健康数据。

## 6. AI 输入 JSON 基线

```json
{
  "user_profile": {
    "user_id": 1001,
    "username": "demo_user",
    "full_name": "演示用户",
    "gender": "male",
    "age": 26,
    "height_cm": 175,
    "medical_notes": "无"
  },
  "health_summary": {
    "period_days": 7,
    "latest_weight_kg": 72.5,
    "avg_weight_kg": 72.4,
    "avg_systolic_bp": 128,
    "avg_diastolic_bp": 82,
    "avg_heart_rate": 76,
    "avg_sleep_hours": 6.3,
    "avg_steps": 5800,
    "bmi": 23.7,
    "risk_flags": ["sleep_insufficient"]
  },
  "recent_records": [
    {
      "data_type": "sleep_hours",
      "value": 5.8,
      "unit": "h",
      "record_time": "2026-05-31T07:30:00",
      "source": "manual",
      "note": null
    }
  ]
}
```

## 7. 使用场景

- 健康计划生成。
- AI 健康问答上下文。
- Mock Provider 联调。
- QA 构造 AI 正常、异常和数据不足测试样例。

## 8. 统一健康洞察上下文

看板先基于近 7 天记录生成 `HealthInsight` 快照。快照由健康数据内容指纹标识，只有与当前数据指纹匹配的快照才会进入健康计划和 AI 问答上下文。

```json
{
  "period_days": 7,
  "summary": "近 7 天已记录指标整体较平稳。",
  "metrics": [
    {
      "data_type": "sleep_hours",
      "label": "睡眠时长",
      "latest_value": 7.2,
      "unit": "h",
      "trend": "stable",
      "status": "stable",
      "analysis": "睡眠记录整体平稳，建议保持规律作息。"
    }
  ],
  "generation_source": "glm",
  "data_cutoff_at": "2026-06-16T08:00:00Z"
}
```

约束：

- `trend` 仅允许 `rising`、`falling`、`stable`、`unknown`。
- `status` 仅允许 `stable`、`attention`、`insufficient`。
- 后端规则判定为 `attention` 的指标不得被模型降级为正常。
- 数据新增、修改或删除后，旧指纹快照不会再注入计划和问答。
- 无当前快照时，健康计划和问答仍使用用户资料及原始健康数据，不伪造洞察。
