# 接口文档

> Base URL: `http://localhost:8000`  
> 鉴权方式: `Authorization: Bearer <token>`  
> 在线文档: http://localhost:8000/docs

---

## 1. 认证接口 (Auth API)

### POST /api/v1/auth/register — 用户注册

**请求示例:**
```json
{
  "email": "user@test.com",
  "username": "testuser",
  "password": "123456",
  "full_name": "测试用户"
}
```

**响应示例 (201):**
```json
{
  "id": 1,
  "email": "user@test.com",
  "username": "testuser",
  "full_name": "测试用户",
  "gender": null,
  "age": null,
  "height_cm": null,
  "medical_notes": null,
  "created_at": "2026-05-26T10:00:00"
}
```

**错误返回 (400):**
```json
{"detail": "邮箱或用户名已存在"}
```

### POST /api/v1/auth/login — 用户登录

**请求示例 (form-data):**
```
username=testuser&password=123456
```

**响应示例 (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

**错误返回 (401):**
```json
{"detail": "用户名或密码错误"}
```

---

## 2. 用户管理接口 (Users API)

### GET /api/v1/users/me — 获取当前用户信息

**请求头:** `Authorization: Bearer <token>`

**响应示例 (200):**
```json
{
  "id": 1,
  "email": "user@test.com",
  "username": "testuser",
  "full_name": "测试用户",
  "gender": "男",
  "age": 28,
  "height_cm": 175.0,
  "medical_notes": "无已知过敏史",
  "created_at": "2026-05-26T10:00:00"
}
```

### PUT /api/v1/users/me — 更新用户资料

**请求示例:**
```json
{
  "full_name": "新名字",
  "gender": "男",
  "age": 28,
  "height_cm": 175.0,
  "medical_notes": "无已知过敏史"
}
```

**响应示例 (200):**
```json
{
  "id": 1,
  "email": "user@test.com",
  "username": "testuser",
  "full_name": "新名字",
  "gender": "男",
  "age": 28,
  "height_cm": 175.0,
  "medical_notes": "无已知过敏史",
  "created_at": "2026-05-26T10:00:00"
}
```

### PUT /api/v1/users/me/password — 修改密码

**请求示例:**
```json
{
  "old_password": "123456",
  "new_password": "654321"
}
```

**响应示例 (200):**
```json
{"message": "密码修改成功"}
```

**错误返回 (400):**
```json
{"detail": "原密码错误"}
```

---

## 3. 健康数据接口 (HealthData API)

### POST /api/v1/health-data — 新增健康数据

**请求示例:**
```json
{
  "data_type": "weight",
  "value": 72.5,
  "unit": "kg",
  "record_time": "2026-05-26T08:00:00",
  "note": "晨起空腹"
}
```

**响应示例 (201):**
```json
{
  "id": 1,
  "user_id": 1,
  "data_type": "weight",
  "value": 72.5,
  "unit": "kg",
  "record_time": "2026-05-26T08:00:00",
  "source": "manual",
  "note": "晨起空腹",
  "created_at": "2026-05-26T10:00:00"
}
```

**校验错误返回 (400):**
```json
{"detail": "不支持的数据类型: xxx"}
```
```json
{"detail": "体重数值应在 20 ~ 300 之间"}
```

### GET /api/v1/health-data — 查询健康数据列表

**查询参数:**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| data_type | string | 否 | 按指标类型筛选 |
| start_time | datetime | 否 | 起始时间 |
| end_time | datetime | 否 | 结束时间 |
| skip | int | 否 | 偏移量，默认0 |
| limit | int | 否 | 每页条数，默认50 |

**响应示例 (200):**
```json
{
  "total": 15,
  "items": [
    {
      "id": 1,
      "user_id": 1,
      "data_type": "weight",
      "value": 72.5,
      "unit": "kg",
      "record_time": "2026-05-26T08:00:00",
      "source": "manual",
      "note": "晨起空腹",
      "created_at": "2026-05-26T10:00:00"
    }
  ]
}
```

### POST /api/v1/health-data/batch — 原子批量录入

请求体最多包含 20 条记录。全部记录和对应自动告警在同一事务中保存；
任意一条校验或写入失败时，整个批次回滚。

```json
{
  "records": [
    {
      "data_type": "weight",
      "value": 65,
      "unit": "kg",
      "record_time": "2026-06-15T13:00:00Z"
    },
    {
      "data_type": "heart_rate",
      "value": 72,
      "unit": "bpm",
      "record_time": "2026-06-15T13:00:00Z"
    }
  ]
}
```

成功返回 `201`：

```json
{
  "total": 2,
  "items": [
    {
      "id": 1,
      "user_id": 1,
      "data_type": "weight",
      "value": 65.0,
      "unit": "kg",
      "record_time": "2026-06-15T13:00:00Z",
      "source": "manual",
      "note": null,
      "created_at": "2026-06-15T13:00:01Z"
    }
  ]
}
```

### GET /api/v1/health-data/{id} — 获取健康数据详情

**响应示例 (200):** 同上单条记录

**错误返回 (404):**
```json
{"detail": "记录不存在"}
```

### PUT /api/v1/health-data/{id} — 编辑健康数据

**请求示例:**
```json
{
  "value": 73.0,
  "note": "更新备注"
}
```

**响应示例 (200):** 返回更新后的完整记录

### DELETE /api/v1/health-data/{id} — 删除健康数据

**响应 (204):** 无内容

**错误返回 (404):**
```json
{"detail": "记录不存在"}
```

### POST /api/v1/health-data/import — 批量导入 CSV/Excel

**请求:** `multipart/form-data`，字段 `file`，支持 `.csv` / `.xlsx` / `.xls`

**响应示例 (200):**
```json
{
  "success_count": 10,
  "failure_count": 1,
  "message": "成功导入10条记录",
  "errors": ["第 3 行: 不支持的数据类型: xxx"]
}
```

**错误返回 (400):**
```json
{"detail": "请上传CSV或Excel格式文件"}
```

### GET /api/v1/health-data/export/csv — 导出健康数据为 CSV

**查询参数:**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| data_type | string | 否 | 按指标类型筛选 |
| start_time | datetime | 否 | 起始时间 |
| end_time | datetime | 否 | 结束时间 |

**响应:** `Content-Type: text/csv`，文件名 `health_data_export.csv`

**CSV格式:**
```csv
id,data_type,value,unit,record_time,source,note,created_at
1,weight,70.5,kg,2026-05-20T08:00:00+00:00,manual,,2026-05-20T08:00:00+00:00
```

---

## 4. 看板接口 (Dashboard API)

### GET /api/v1/dashboard — 获取看板聚合数据

**查询参数:**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| days | int | 否 | 统计近 N 天，默认7，范围1~90 |

**响应示例 (200):**
```json
{
  "charts": [
    {
      "data_type": "weight",
      "label": "体重",
      "unit": "kg",
      "chart_type": "line",
      "series": [
        {"date": "2026-06-01", "value": 72.5},
        {"date": "2026-06-02", "value": 72.3}
      ]
    },
    {
      "data_type": "sleep_hours",
      "label": "睡眠时长",
      "unit": "h",
      "chart_type": "pie",
      "series": [{"date": "2026-06-02", "value": 7.2}]
    },
    {
      "data_type": "steps",
      "label": "步数",
      "unit": "步",
      "chart_type": "bar",
      "series": [
        {"date": "2026-06-01", "value": 8500},
        {"date": "2026-06-02", "value": 6200}
      ]
    }
  ],
  "alerts": ["睡眠时长 近期异常: 5.5h"],
  "latest_summary": {
    "weight": 72.3,
    "blood_pressure_systolic": 120.0,
    "blood_pressure_diastolic": 80.0,
    "heart_rate": 72.0,
    "sleep_hours": 7.2,
    "steps": 6200.0
  }
}
```

### POST /api/v1/dashboard/insights — 生成或复用统一健康洞察

看板按近 7 天数据生成一次总览和各指标分析。服务端使用数据指纹缓存：
数据未变化时复用已有洞察；新增、编辑或删除健康数据后自动生成新快照。

**查询参数:**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| days | int | 否 | 分析天数，默认 7，范围 1~30 |
| force | bool | 否 | 是否忽略缓存强制重新分析，默认 false |

**响应示例 (200):**
```json
{
  "id": 3,
  "period_days": 7,
  "summary": "近 7 天指标整体平稳，建议保持规律作息并持续记录。",
  "metrics": [
    {
      "data_type": "steps",
      "label": "步数",
      "latest_value": 8800,
      "unit": "步",
      "trend": "rising",
      "status": "stable",
      "analysis": "近期步数呈上升趋势，建议保持当前活动节奏。"
    }
  ],
  "generation_source": "glm",
  "model_name": "GLM-4.7-Flash",
  "degraded_reason": null,
  "data_cutoff_at": "2026-06-16T08:00:00Z",
  "created_at": "2026-06-16T08:05:00Z"
}
```

`generation_source` 为 `glm`、`mock` 或 `fallback`。规则阈值的关注状态不会被模型降级。
当前数据匹配的洞察会自动注入后续健康计划和 AI 问答上下文。

---

## 5. 健康计划接口 (HealthPlan API)

### POST /api/v1/health-plans/generate — 生成个性化健康计划

**响应示例 (201):**
```json
{
  "id": 1,
  "user_id": 1,
  "title": "个性化健康计划",
  "summary": "基于您近一周数据，体重呈下降趋势，建议保持当前运动量...",
  "plan_content": "详细计划正文...",
  "diet_advice": [
    "保持三餐规律，优先选择低盐、高纤维食物"
  ],
  "exercise_plan": [
    "每周完成 3 次 30 分钟轻中强度运动"
  ],
  "sleep_plan": [
    "固定入睡时间，睡前减少电子屏幕使用"
  ],
  "generation_source": "glm",
  "model_name": "GLM-4.7-Flash",
  "degraded_reason": null,
  "created_at": "2026-05-26T10:00:00",
  "tasks": [
    {
      "id": 1,
      "plan_id": 1,
      "task_name": "每日步行8000步",
      "task_type": "exercise",
      "description": "保持日常活动量",
      "status": "pending",
      "due_date": "2026-06-01",
      "completed_at": null
    }
  ]
}
```

**错误返回 (400):**
```json
{"detail": "请先录入健康数据"}
```

Provider 不可用时仍返回 `201`，但 `generation_source` 为 `fallback`，
`degraded_reason` 为 `rate_limited`、`timeout`、`auth_failed`、
`config_missing`、`network_error`、`provider_rejected`、`provider_unavailable`
、`invalid_response` 或 `reasoning_exhausted`。

### GET /api/v1/health-plans — 查询计划列表

**查询参数:**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| skip | int | 否 | 偏移量，默认0 |
| limit | int | 否 | 每页条数，默认20 |

**响应示例 (200):**
```json
{
  "total": 3,
  "items": [...]
}
```

### GET /api/v1/health-plans/{id} — 查询计划详情

**响应示例 (200):** 同 generate 响应格式

**错误返回 (404):**
```json
{"detail": "健康计划不存在"}
```

### PATCH /api/v1/health-plans/tasks/{id} — 更新任务状态

**请求示例:**
```json
{"status": "completed"}
```

**响应示例 (200):**
```json
{
  "id": 1,
  "task_name": "每日步行8000步",
  "task_type": "exercise",
  "status": "completed",
  "due_date": "2026-06-01",
  "completed_at": "2026-05-26T15:00:00"
}
```

**错误返回 (404):**
```json
{"detail": "任务不存在"}
```

---

## 6. 智能问答接口 (Chat API)

### POST /api/v1/chat/ask — 健康问答

**请求示例:**
```json
{
  "question": "我最近睡眠不好，有什么改善建议？",
  "session_id": null
}
```

**响应示例 (200):**
```json
{
  "session_id": 1,
  "answer": "根据您的睡眠数据，近一周平均睡眠6.5小时，建议：1. 固定作息时间...",
  "answer_source": "glm",
  "disclaimer": "AI建议仅供参考，不作为最终医疗诊断结果，身体不适请及时就医。",
  "messages": [
    {"id": 1, "session_id": 1, "role": "user", "source": "user", "content": "我最近睡眠不好，有什么改善建议？", "timestamp": "2026-05-26T10:00:00Z"},
    {"id": 2, "session_id": 1, "role": "assistant", "source": "glm", "content": "根据您的睡眠数据...", "timestamp": "2026-05-26T10:00:01Z"}
  ]
}
```

**错误返回 (400):**
```json
{"detail": "请输入健康相关问题"}
```

Provider 不可用时返回本地基础建议，`answer_source=fallback`。
高风险医疗安全固定回复使用 `answer_source=safety`。
健康相关性判断在后端 `ChatService` 中执行；已存在会话上下文或与当前数据匹配的统一健康洞察时，允许更自然的追问。明确非健康问题返回 `400`。

### GET /api/v1/chat/sessions — 查询会话列表

**查询参数:**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| skip | int | 否 | 偏移量，默认0 |
| limit | int | 否 | 每页条数，默认20 |

**响应示例 (200):**
```json
{
  "total": 2,
  "items": [
    {
      "id": 1,
      "user_id": 1,
      "health_data_id": 12,
      "title": "健康咨询",
      "status": "active",
      "start_time": "2026-05-26T10:00:00",
      "updated_at": "2026-05-26T10:00:01",
      "messages": []
    }
  ]
}
```

### GET /api/v1/chat/sessions/{id} — 查询会话详情

**响应示例 (200):** 包含完整消息列表的会话对象

**错误返回 (404):**
```json
{"detail": "对话会话不存在"}
```

### GET /api/v1/chat/sessions/{id}/search — 关键词搜索消息

**路径参数:**

| 参数 | 类型 | 说明 |
|------|------|------|
| session_id | int | 会话ID |

**查询参数:**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| keyword | string | 是 | 搜索关键词（最少1字符） |

**响应示例 (200):**
```json
[
  {
    "id": 1,
    "session_id": 1,
    "role": "user",
    "source": "user",
    "content": "我睡眠不好，有什么改善建议？",
    "timestamp": "2026-05-26T10:00:00"
  }
]
```

### DELETE /api/v1/chat/sessions/{id} — 删除会话

**响应 (204):** 无内容

**错误返回 (404):**
```json
{"detail": "对话会话不存在"}
```

### DELETE /api/v1/chat/messages/{id} — 删除消息

**响应 (204):** 无内容

---

## 7. 报警接口 (Alert API)

### GET /api/v1/alerts — 查询报警列表

**查询参数:**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| is_read | bool | 否 | 按已读状态筛选 |
| alert_level | string | 否 | 按报警级别筛选 (warning/critical) |
| skip | int | 否 | 偏移量，默认0 |
| limit | int | 否 | 每页条数，默认50 |

**响应示例 (200):**
```json
{
  "total": 3,
  "items": [
    {
      "id": 1,
      "user_id": 1,
      "health_data_id": 12,
      "alert_type": "high_blood_pressure",
      "alert_level": "warning",
      "message": "收缩压 145 mmHg 偏高，建议关注",
      "data_type": "blood_pressure_systolic",
      "data_value": 145.0,
      "is_read": false,
      "created_at": "2026-05-26T08:05:00"
    }
  ]
}
```

### GET /api/v1/alerts/stats — 报警统计

**响应示例 (200):**
```json
{
  "total": 5,
  "unread": 2,
  "warning_count": 3,
  "critical_count": 2
}
```

### PUT /api/v1/alerts/{id}/read — 标记已读

**响应示例 (200):**
```json
{
  "id": 1,
  "user_id": 1,
  "health_data_id": 12,
  "alert_type": "high_blood_pressure",
  "alert_level": "warning",
  "message": "收缩压 145 mmHg 偏高，建议关注",
  "data_type": "blood_pressure_systolic",
  "data_value": 145.0,
  "is_read": true,
  "created_at": "2026-05-26T08:05:00"
}
```

**错误返回 (404):**
```json
{"detail": "报警记录不存在"}
```

### PUT /api/v1/alerts/read-all — 全部标记已读

**响应示例 (200):**
```json
{"marked_count": 2}
```

---

## 8. 系统接口

### GET /health — 健康检查

**响应示例 (200):**
```json
{"status": "ok"}
```

生产环境默认关闭 `/docs`、`/redoc` 和 `/openapi.json`。

---

## 9. AI Provider 配置（第 2 阶段）

| 环境变量 | 说明 |
|----------|------|
| LLM_PROVIDER | `mock`（默认，演示兜底）或 `zhipu`（智谱 GLM） |
| ZHIPU_API_KEY | 智谱 API Key，`zhipu` 模式必填 |
| ZHIPU_MODEL | 默认 `GLM-4.7-Flash` |
| LLM_THINKING_ENABLED | 默认 `false`，避免推理 token 耗尽后正文为空 |
| LLM_TIMEOUT_SECONDS | 单次请求超时，默认 30 秒 |
| LLM_MAX_RETRIES | 临时错误最大重试次数，默认 1 |
| LLM_RATE_LIMIT_COOLDOWN_SECONDS | 429 冷却时间，默认 60 秒 |

Mock 与真实 Provider 的接口响应字段结构一致。前端不直接调用智谱 API。

---

## 通用错误码

| 状态码 | 说明 | 典型场景 |
|--------|------|----------|
| 200 | 成功 | GET 查询成功 |
| 201 | 创建成功 | POST 创建资源成功 |
| 204 | 无内容 | DELETE 成功 |
| 400 | 请求错误 | 参数校验失败、数据类型不支持、数值超范围 |
| 401 | 未认证 | Token 缺失、过期、无效 |
| 404 | 未找到 | 资源不存在 |
| 503 | 服务不可用 | 仅保留给无法安全降级的服务异常；健康计划和问答通常返回 fallback |

## 服务端校验规则

| 指标 | data_type | 范围 | 单位 | 报警触发条件 |
|------|-----------|------|------|-------------|
| 体重 | weight | 20~300 | kg | — |
| 收缩压 | blood_pressure_systolic | 60~250 | mmHg | >= 140 |
| 舒张压 | blood_pressure_diastolic | 40~150 | mmHg | >= 90 |
| 心率 | heart_rate | 30~220 | bpm | < 50 或 > 100 |
| 睡眠时长 | sleep_hours | 0~24 | h | < 6 |
| 步数 | steps | 0~100000 | 步 | — |
