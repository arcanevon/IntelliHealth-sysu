# 软件设计文档 — 数据库与接口设计部分

> 项目名称：AI个性化私人健康管理系统  
> 负责人：后端开发工程师 / 数据库管理员  
> 版本：v1.1-RC
> 更新日期：2026-06-16

---

## 一、数据库设计

### 1.1 技术选型

| 项目 | 选型 | 说明 |
|------|------|------|
| 数据库引擎 | SQLite（当前本地与演示基线）；生产可切换外部关系型数据库 | 当前仓库默认路径固定为 `backend/health_manager.db` |
| ORM 框架 | SQLAlchemy 2.x | 声明式映射，类型安全 |
| 连接管理 | SQLAlchemy Session + 连接池 | 开发用 StaticPool，生产用 pool_pre_ping |

### 1.2 ER 关系图

![IntelliHealth 数据库 ER 关系图](../design/uml/er_diagram.png)

> 可编辑源文件：`docs/design/uml/er_diagram.drawio`（draw.io 打开后可按个人风格调整后重新导出 PNG）

**关系摘要：**

| 主表 | 从表 | 关系 |
| --- | --- | --- |
| users | health_data | 1:N |
| users | health_insights | 1:N |
| users | health_plans | 1:N |
| health_plans | health_tasks | 1:N |
| users | chat_sessions | 1:N |
| chat_sessions | chat_messages | 1:N |
| users | alert_records | 1:N |
| health_data | alert_records | 1:0..1（自动告警） |

### 1.3 表结构详细设计

#### 1.3.1 users — 用户信息表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PK, AUTO_INCREMENT | 用户唯一标识 |
| email | VARCHAR(255) | NOT NULL, UNIQUE, INDEX | 登录邮箱 |
| username | VARCHAR(64) | NOT NULL, UNIQUE, INDEX | 用户名 |
| hashed_password | VARCHAR(255) | NOT NULL | bcrypt加密后的密码 |
| full_name | VARCHAR(64) | NULLABLE | 真实姓名 |
| gender | VARCHAR(16) | NULLABLE | 性别 |
| age | INTEGER | NULLABLE | 年龄 |
| height_cm | FLOAT | NULLABLE | 身高（厘米） |
| medical_notes | TEXT | NULLABLE | 医疗备注/过敏史 |
| created_at | DATETIME(timezone) | DEFAULT NOW() | 创建时间 |
| updated_at | DATETIME(timezone) | DEFAULT NOW(), ON UPDATE | 更新时间 |

#### 1.3.2 health_data — 健康数据记录表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PK, AUTO_INCREMENT | 记录唯一标识 |
| user_id | INTEGER | FK→users.id, INDEX, CASCADE | 所属用户 |
| data_type | VARCHAR(64) | NOT NULL, INDEX | 数据类型（见枚举） |
| value | FLOAT | NOT NULL | 数值 |
| unit | VARCHAR(32) | NOT NULL | 单位 |
| record_time | DATETIME(timezone) | NOT NULL, INDEX | 记录时间 |
| source | VARCHAR(32) | DEFAULT 'manual' | 来源（manual/csv_import） |
| note | VARCHAR(255) | NULLABLE | 备注 |
| created_at | DATETIME(timezone) | DEFAULT NOW() | 入库时间 |

**data_type 枚举值与范围约束：**

| data_type | 中文标签 | 单位 | 最小值 | 最大值 |
|-----------|----------|------|--------|--------|
| weight | 体重 | kg | 20 | 300 |
| blood_pressure_systolic | 收缩压 | mmHg | 60 | 250 |
| blood_pressure_diastolic | 舒张压 | mmHg | 40 | 150 |
| heart_rate | 心率 | bpm | 30 | 220 |
| sleep_hours | 睡眠时长 | h | 0 | 24 |
| steps | 步数 | 步 | 0 | 100000 |

#### 1.3.3 health_insights — 统一健康洞察快照表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PK, AUTO_INCREMENT | 洞察唯一标识 |
| user_id | INTEGER | FK→users.id, INDEX, CASCADE | 所属用户 |
| period_days | INTEGER | DEFAULT 7 | 分析周期 |
| data_fingerprint | VARCHAR(64) | NOT NULL, INDEX | 当前数据内容指纹，用于缓存失效 |
| summary | TEXT | NOT NULL | 看板总体 AI 总结 |
| metrics_json | TEXT | NOT NULL | 各指标趋势、状态和分析 JSON |
| generation_source | VARCHAR(16) | DEFAULT 'unknown' | glm/mock/fallback；旧数据兼容值 unknown |
| model_name | VARCHAR(64) | NULLABLE | 模型名称 |
| degraded_reason | VARCHAR(32) | NULLABLE | 降级原因 |
| data_cutoff_at | DATETIME(timezone) | NOT NULL | 洞察覆盖的数据截止时间 |
| created_at | DATETIME(timezone) | DEFAULT NOW() | 生成时间 |

同一份当前洞察会被健康看板、健康计划和 AI 问答复用，避免三处重复分析和结论冲突。

#### 1.3.4 health_plans — 健康计划表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PK, AUTO_INCREMENT | 计划唯一标识 |
| user_id | INTEGER | FK→users.id, CASCADE | 所属用户 |
| title | VARCHAR(128) | DEFAULT '个性化健康计划' | 计划标题 |
| plan_content | TEXT | NOT NULL | 计划详细内容（AI生成） |
| diet_advice | TEXT | NULLABLE | 饮食详细建议，JSON 字符串数组 |
| exercise_plan | TEXT | NULLABLE | 运动详细计划，JSON 字符串数组 |
| sleep_plan | TEXT | NULLABLE | 睡眠详细建议，JSON 字符串数组 |
| summary | VARCHAR(512) | NULLABLE | 一句话摘要 |
| generation_source | VARCHAR(16) | DEFAULT 'unknown' | 生成来源（glm/mock/fallback；旧数据兼容 unknown） |
| model_name | VARCHAR(64) | NULLABLE | 实际模型名称 |
| degraded_reason | VARCHAR(32) | NULLABLE | 降级原因，不保存敏感异常正文 |
| created_at | DATETIME(timezone) | DEFAULT NOW() | 创建时间 |

#### 1.3.5 health_tasks — 健康任务表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PK, AUTO_INCREMENT | 任务唯一标识 |
| plan_id | INTEGER | FK→health_plans.id, CASCADE | 所属计划 |
| task_name | VARCHAR(128) | NOT NULL | 任务名称 |
| task_type | VARCHAR(32) | NOT NULL | 类型（diet/exercise/sleep/other） |
| description | VARCHAR(512) | NULLABLE | 任务说明 |
| status | VARCHAR(32) | DEFAULT 'pending' | 状态（pending/completed） |
| due_date | DATE | NULLABLE | 截止日期 |
| completed_at | DATETIME(timezone) | NULLABLE | 完成时间 |

#### 1.3.6 chat_sessions — 聊天会话表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PK, AUTO_INCREMENT | 会话唯一标识 |
| user_id | INTEGER | FK→users.id, CASCADE | 所属用户 |
| title | VARCHAR(128) | DEFAULT '健康咨询' | 会话标题 |
| status | VARCHAR(32) | DEFAULT 'active' | 状态（active/closed） |
| start_time | DATETIME(timezone) | DEFAULT NOW() | 开始时间 |
| updated_at | DATETIME(timezone) | DEFAULT NOW(), ON UPDATE | 更新时间 |

#### 1.3.7 chat_messages — 聊天消息表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PK, AUTO_INCREMENT | 消息唯一标识 |
| session_id | INTEGER | FK→chat_sessions.id, CASCADE | 所属会话 |
| role | VARCHAR(16) | NOT NULL | 角色（user/assistant） |
| source | VARCHAR(16) | DEFAULT 'unknown' | user/glm/mock/fallback/safety；旧数据兼容 unknown |
| content | TEXT | NOT NULL | 消息内容 |
| timestamp | DATETIME(timezone) | DEFAULT NOW() | 发送时间 |

#### 1.3.8 alert_records — 报警记录表

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PK, AUTO_INCREMENT | 报警唯一标识 |
| user_id | INTEGER | FK→users.id, INDEX, CASCADE | 所属用户 |
| health_data_id | INTEGER | FK→health_data.id, UNIQUE, NULLABLE, CASCADE | 自动告警对应的数据记录；手工告警可为空 |
| alert_type | VARCHAR(64) | NOT NULL, INDEX | 报警类型（对应data_type） |
| alert_level | VARCHAR(16) | DEFAULT 'warning' | 级别（warning/critical） |
| message | TEXT | NOT NULL | 报警消息 |
| data_type | VARCHAR(64) | NULLABLE | 关联的健康数据类型 |
| data_value | FLOAT | NULLABLE | 触发报警时的数值 |
| is_read | BOOLEAN | DEFAULT FALSE, INDEX | 是否已读 |
| created_at | DATETIME(timezone) | DEFAULT NOW() | 创建时间 |

**报警触发规则：**

| 数据类型 | 报警条件 | 级别 |
|----------|----------|------|
| blood_pressure_systolic | ≥ 140 mmHg | warning |
| blood_pressure_systolic | ≥ 180 mmHg | critical |
| blood_pressure_diastolic | ≥ 90 mmHg | warning |
| blood_pressure_diastolic | ≥ 110 mmHg | critical |
| heart_rate | < 50 或 > 100 bpm | warning |
| sleep_hours | < 6 h | warning |

### 1.4 数据完整性与一致性保障

| 机制 | 实现方式 | 说明 |
|------|----------|------|
| 实体完整性 | 主键约束（id, AUTO_INCREMENT） | 每行唯一标识 |
| 参照完整性 | 外键约束 + ON DELETE CASCADE | 用户删除时级联删除关联数据 |
| 域完整性 | Pydantic 数据验证 + 常量范围约束 | 健康数据值域校验 |
| 唯一性约束 | email UNIQUE, username UNIQUE | 防止重复注册 |
| 索引优化 | user_id, data_type, record_time, is_read | 加速查询 |
| 事务一致性 | 健康数据与自动告警同事务写入 | 新增、批量、更新失败时整体回滚；删除数据级联删除告警 |

---

## 二、接口设计

### 2.1 总体规范

| 项目 | 规范 |
|------|------|
| 基础路径 | `/api/v1` |
| 认证方式 | OAuth2 Password Bearer Token（JWT） |
| 请求头 | `Authorization: Bearer <access_token>` |
| 数据格式 | JSON（application/json） |
| 字符编码 | UTF-8 |
| 跨域策略 | `CORS_ORIGINS` 显式白名单；本地默认 localhost，生产禁止 `*` |
| 版本管理 | URL 路径版本（/api/v1） |
| 文档地址 | 开发环境 Swagger UI: `/docs`、ReDoc: `/redoc`；生产默认关闭 |

### 2.2 认证机制

#### JWT 令牌流程

```
1. 用户注册 → POST /api/v1/auth/register → 返回用户信息
2. 用户登录 → POST /api/v1/auth/login → 返回 access_token
3. 后续请求 → Header: Authorization: Bearer <token>
4. 服务端验证 → decode_access_token() → 获取 user_id
5. 令牌过期 → 返回 401 Unauthorized
```

| 参数 | 值 |
|------|-----|
| 算法 | HS256 |
| 密钥 | SECRET_KEY（环境变量配置） |
| 有效期 | 10080 分钟（7天） |
| 密码加密 | bcrypt |

### 2.3 接口详细设计

---

#### 2.3.1 认证模块 — /api/v1/auth

**POST /api/v1/auth/register** — 用户注册

| 项目 | 说明 |
|------|------|
| 功能 | 注册新用户 |
| 认证 | 无需 |
| 请求体 | `UserRegister` |
| 成功响应 | 201 Created → `UserOut` |
| 错误响应 | 400 Bad Request（邮箱或用户名已存在） |

请求体 UserRegister：
```json
{
  "email": "user@example.com",
  "username": "zhangsan",
  "password": "123456",
  "full_name": "张三"
}
```

响应 UserOut：
```json
{
  "id": 1,
  "email": "user@example.com",
  "username": "zhangsan",
  "full_name": "张三",
  "gender": null,
  "age": null,
  "height_cm": null,
  "medical_notes": null,
  "created_at": "2026-05-24T10:00:00Z"
}
```

**POST /api/v1/auth/login** — 用户登录

| 项目 | 说明 |
|------|------|
| 功能 | 登录获取JWT令牌 |
| 认证 | 无需 |
| 请求体 | OAuth2PasswordRequestForm（username + password） |
| 成功响应 | 200 OK → `Token` |
| 错误响应 | 401 Unauthorized（用户名或密码错误） |

响应 Token：
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

---

#### 2.3.2 用户管理模块 — /api/v1/users

**GET /api/v1/users/me** — 获取当前用户信息

| 项目 | 说明 |
|------|------|
| 功能 | 获取当前登录用户的个人信息 |
| 认证 | Bearer Token |
| 成功响应 | 200 OK → `UserOut` |

**PUT /api/v1/users/me** — 更新用户信息

| 项目 | 说明 |
|------|------|
| 功能 | 更新当前用户的个人资料 |
| 认证 | Bearer Token |
| 请求体 | `UserProfileUpdate` |
| 成功响应 | 200 OK → `UserOut` |

请求体 UserProfileUpdate：
```json
{
  "full_name": "张三",
  "gender": "男",
  "age": 25,
  "height_cm": 175.0,
  "medical_notes": "青霉素过敏"
}
```

---

#### 2.3.3 健康数据模块 — /api/v1/health-data

**POST /api/v1/health-data** — 上传健康数据

| 项目 | 说明 |
|------|------|
| 功能 | 手动录入一条健康数据，自动触发异常报警检测 |
| 认证 | Bearer Token |
| 请求体 | `HealthDataCreate` |
| 成功响应 | 201 Created → `HealthDataOut` |
| 错误响应 | 400 Bad Request（数据类型不支持/数值超范围） |

请求体 HealthDataCreate：
```json
{
  "data_type": "blood_pressure_systolic",
  "value": 145.0,
  "unit": "mmHg",
  "record_time": "2026-05-24T08:00:00Z",
  "note": "晨起测量"
}
```

**POST /api/v1/health-data/batch** — 原子批量录入

| 项目 | 说明 |
|------|------|
| 功能 | 一次保存 1~20 条健康数据及对应自动告警 |
| 认证 | Bearer Token |
| 请求体 | `HealthDataBatchCreate.records` |
| 成功响应 | 201 Created → `HealthDataBatchOut` |
| 一致性 | 任意记录校验或写入失败时整个批次回滚 |

**GET /api/v1/health-data** — 查询历史健康数据

| 项目 | 说明 |
|------|------|
| 功能 | 分页查询当前用户的健康数据记录 |
| 认证 | Bearer Token |
| 查询参数 | data_type, start_time, end_time, skip, limit |
| 成功响应 | 200 OK → `HealthDataListResponse` |

**GET /api/v1/health-data/{record_id}** — 获取单条记录

| 项目 | 说明 |
|------|------|
| 功能 | 获取指定健康数据记录详情 |
| 认证 | Bearer Token |
| 成功响应 | 200 OK → `HealthDataOut` |
| 错误响应 | 404 Not Found |

**PUT /api/v1/health-data/{record_id}** — 编辑健康数据

| 项目 | 说明 |
|------|------|
| 功能 | 修改指定健康数据记录 |
| 认证 | Bearer Token |
| 请求体 | `HealthDataUpdate` |
| 成功响应 | 200 OK → `HealthDataOut` |

**DELETE /api/v1/health-data/{record_id}** — 删除健康数据

| 项目 | 说明 |
|------|------|
| 功能 | 删除指定健康数据记录 |
| 认证 | Bearer Token |
| 成功响应 | 204 No Content |

**POST /api/v1/health-data/import** — 批量导入

| 项目 | 说明 |
|------|------|
| 功能 | 从CSV/Excel文件批量导入健康数据 |
| 认证 | Bearer Token |
| 请求体 | multipart/form-data（file字段） |
| 支持格式 | .csv, .xlsx, .xls |
| 成功响应 | 200 OK → `ImportResult` |

---

#### 2.3.4 健康看板模块 — /api/v1/dashboard

**GET /api/v1/dashboard** — 获取看板数据

| 项目 | 说明 |
|------|------|
| 功能 | 获取健康数据统计图表和异常提示 |
| 认证 | Bearer Token |
| 查询参数 | days（统计天数，默认7，范围1-90） |
| 成功响应 | 200 OK → `DashboardOut` |

响应 DashboardOut：
```json
{
  "charts": [
    {
      "data_type": "weight",
      "label": "体重",
      "unit": "kg",
      "chart_type": "line",
      "series": [{"date": "2026-05-24", "value": 70.5}]
    }
  ],
  "alerts": ["收缩压 近期异常: 145mmHg"],
  "latest_summary": {"weight": 70.5, "heart_rate": 72.0}
}
```

**POST /api/v1/dashboard/insights** — 生成或复用统一健康洞察

| 项目 | 说明 |
|------|------|
| 功能 | 生成总体总结和各指标 AI 分析，并按数据指纹缓存 |
| 认证 | Bearer Token |
| 查询参数 | days（默认7，范围1-30）、force（默认false） |
| 成功响应 | 200 OK → `HealthInsightOut` |
| 联动 | 当前洞察自动进入健康计划和 AI 问答上下文 |
| 降级 | GLM 不可用时返回基础规则分析并标识 fallback |

---

#### 2.3.5 智能健康计划模块 — /api/v1/health-plans

**POST /api/v1/health-plans/generate** — 生成个性化健康计划

| 项目 | 说明 |
|------|------|
| 功能 | 基于用户近期健康数据，调用AI生成个性化健康计划 |
| 认证 | Bearer Token |
| 成功响应 | 201 Created → `HealthPlanOut` |
| AI模型 | 智谱 GLM-4.7-Flash |
| 联动 | 注入当前数据指纹匹配的统一健康洞察；无匹配快照时仍可按原始数据生成 |
| 来源标识 | `generation_source`、`model_name`、`degraded_reason` |
| 降级 | Provider 不可用时保存完整基础计划并标识 `fallback` |

**GET /api/v1/health-plans** — 查看历史健康计划

| 项目 | 说明 |
|------|------|
| 功能 | 分页查询历史健康计划 |
| 认证 | Bearer Token |
| 查询参数 | skip, limit |
| 成功响应 | 200 OK → `HealthPlanListResponse` |

**GET /api/v1/health-plans/{plan_id}** — 获取计划详情

| 项目 | 说明 |
|------|------|
| 功能 | 获取指定健康计划详情（含任务列表） |
| 认证 | Bearer Token |
| 成功响应 | 200 OK → `HealthPlanOut` |

**PATCH /api/v1/health-plans/tasks/{task_id}** — 更新任务状态

| 项目 | 说明 |
|------|------|
| 功能 | 标记健康任务为完成/待完成 |
| 认证 | Bearer Token |
| 请求体 | `TaskStatusUpdate` |
| 成功响应 | 200 OK → `HealthTaskOut` |

---

#### 2.3.6 智能问答模块 — /api/v1/chat

**POST /api/v1/chat/ask** — 提问健康问题

| 项目 | 说明 |
|------|------|
| 功能 | 向AI健康助手提问，返回个性化回答 |
| 认证 | Bearer Token |
| 请求体 | `ChatAskRequest` |
| 成功响应 | 200 OK → `ChatAskResponse` |
| AI模型 | 智谱 GLM-4.7-Flash |
| 联动 | 注入当前统一健康洞察和用户资料，保持与看板、计划结论一致 |
| 来源标识 | 响应 `answer_source`，消息保存 `source` |
| 安全 | 医疗高风险分流先于健康相关性判断和 Provider 调用 |

请求体 ChatAskRequest：
```json
{
  "question": "最近血压偏高怎么办？",
  "session_id": null
}
```

**GET /api/v1/chat/sessions** — 查看对话历史

| 项目 | 说明 |
|------|------|
| 功能 | 分页查询对话会话列表 |
| 认证 | Bearer Token |
| 查询参数 | keyword, skip, limit |
| 成功响应 | 200 OK → `ChatSessionListResponse` |

**GET /api/v1/chat/sessions/{session_id}** — 获取会话详情

| 项目 | 说明 |
|------|------|
| 功能 | 获取指定会话的所有消息 |
| 认证 | Bearer Token |
| 成功响应 | 200 OK → `ChatSessionOut` |

**DELETE /api/v1/chat/sessions/{session_id}** — 删除对话会话

| 项目 | 说明 |
|------|------|
| 功能 | 删除指定对话会话及其所有消息 |
| 认证 | Bearer Token |
| 成功响应 | 204 No Content |

**DELETE /api/v1/chat/messages/{message_id}** — 删除单条消息

| 项目 | 说明 |
|------|------|
| 功能 | 删除指定聊天消息 |
| 认证 | Bearer Token |
| 成功响应 | 204 No Content |

---

#### 2.3.7 报警管理模块 — /api/v1/alerts

**GET /api/v1/alerts** — 查询报警列表

| 项目 | 说明 |
|------|------|
| 功能 | 分页查询当前用户的报警记录 |
| 认证 | Bearer Token |
| 查询参数 | is_read（是否已读）, alert_level（级别）, skip, limit |
| 成功响应 | 200 OK → `AlertListResponse` |

响应 AlertListResponse：
```json
{
  "total": 5,
  "items": [
    {
      "id": 1,
      "user_id": 1,
      "health_data_id": 12,
      "alert_type": "blood_pressure_systolic",
      "alert_level": "warning",
      "message": "收缩压异常: 当前值 145mmHg，请关注健康状况",
      "data_type": "blood_pressure_systolic",
      "data_value": 145.0,
      "is_read": false,
      "created_at": "2026-05-24T08:00:00Z"
    }
  ]
}
```

**GET /api/v1/alerts/stats** — 报警统计

| 项目 | 说明 |
|------|------|
| 功能 | 获取报警统计数据（总数、未读数、各级别数量） |
| 认证 | Bearer Token |
| 成功响应 | 200 OK → `AlertStatsOut` |

响应 AlertStatsOut：
```json
{
  "total": 10,
  "unread": 3,
  "warning_count": 7,
  "critical_count": 3
}
```

**PUT /api/v1/alerts/{alert_id}/read** — 标记报警为已读

| 项目 | 说明 |
|------|------|
| 功能 | 将指定报警标记为已读 |
| 认证 | Bearer Token |
| 成功响应 | 200 OK → `AlertOut` |
| 错误响应 | 404 Not Found |

**PUT /api/v1/alerts/read-all** — 全部标记为已读

| 项目 | 说明 |
|------|------|
| 功能 | 将当前用户所有未读报警标记为已读 |
| 认证 | Bearer Token |
| 成功响应 | 200 OK → `{"marked_count": 3}` |

### 2.4 自动报警机制

健康数据上传时自动触发报警检测，流程如下：

```
用户上传健康数据
       ↓
HealthDataService.create() / create_batch() / update()
       ↓
AlertService.sync_health_data_alert()
       ↓
  ┌─ 数据正常 → 无操作
  └─ 数据异常 → 创建或更新关联 AlertRecord
       ├─ warning 级别：提示关注
       └─ critical 级别：建议就医
```

健康记录与自动告警使用同一数据库事务。更新为正常值会移除对应告警，
删除健康记录会同步删除告警；批量录入任意一条失败时整体回滚。

### 2.5 错误码定义

| HTTP 状态码 | 含义 | 触发场景 |
|-------------|------|----------|
| 200 | 成功 | GET/PUT/PATCH 成功 |
| 201 | 创建成功 | POST 创建资源成功 |
| 204 | 无内容 | DELETE 成功 |
| 400 | 请求错误 | 参数校验失败、数据类型不支持、数值超范围 |
| 401 | 未认证 | Token 缺失、过期、无效 |
| 404 | 未找到 | 资源不存在 |
| 500 | 服务器错误 | 内部异常 |
| 503 | 服务不可用 | 仅无法安全降级的外部服务故障；AI 主链路优先返回 fallback |

### 2.6 安全设计

| 安全措施 | 实现方式 | 说明 |
|----------|----------|------|
| 密码存储 | bcrypt 哈希 | 单向加密，不可逆 |
| 身份认证 | JWT (HS256) | 无状态令牌，支持分布式 |
| 授权控制 | OAuth2 Bearer Token | 每个受保护接口验证 Token |
| 数据隔离 | user_id 过滤 | 用户只能访问自己的数据 |
| 跨域安全 | CORS 白名单 | 限制允许的前端来源 |
| 输入验证 | Pydantic Schema | 防止 SQL 注入、XSS |
| 数据加密传输 | 部署平台 TLS + 生产 HSTS 响应头 | 应由公网平台终止 HTTPS，后端生产模式发送 HSTS |
| 生产配置校验 | 启动时检查 `SECRET_KEY`、CORS 和 GLM Key | 拒绝默认短密钥、通配 CORS 及缺失的必需 Key |
| API 文档暴露 | 生产默认关闭 OpenAPI/Swagger/ReDoc | 减少公网攻击面 |
| Host 与安全响应头 | `TrustedHostMiddleware`、nosniff、DENY frame、Referrer Policy | 生产额外发送 CSP 与 HSTS |

---

## 三、架构设计

### 3.1 分层架构

```
┌─────────────────────────────────────────┐
│              API 层 (api/v1/)            │  路由定义、参数校验、响应格式化
├─────────────────────────────────────────┤
│           服务层 (services/)             │  业务逻辑、AI调用、报警检测
├─────────────────────────────────────────┤
│          数据模型层 (models/)            │  ORM映射、表结构定义
├─────────────────────────────────────────┤
│           核心层 (core/)                 │  配置、安全、常量
├─────────────────────────────────────────┤
│          数据模式层 (schemas/)           │  请求/响应数据验证
└─────────────────────────────────────────┘
```

### 3.2 模块依赖关系

```
main.py
  ├── api/v1/router.py ─── 汇总所有路由
  │     ├── auth.py ─────── 认证接口
  │     ├── users.py ────── 用户管理
  │     ├── health_data.py ─ 健康数据
  │     ├── dashboard.py ─── 健康看板
  │     ├── health_plans.py ─ 健康计划
  │     ├── chat.py ──────── 智能问答
  │     └── alerts.py ────── 报警管理
  ├── core/
  │     ├── config.py ────── 环境配置
  │     ├── security.py ──── JWT + bcrypt
  │     └── constants.py ─── 业务常量
  ├── models/ ────────────── 数据库表定义
  ├── schemas/ ───────────── 数据验证模式
  └── services/ ──────────── 业务逻辑
        ├── health_data_service.py → alert_service.py
        ├── health_plan_service.py → health_insight_service.py → llm_service.py
        ├── chat_service.py → health_insight_service.py → llm_service.py
        ├── dashboard_service.py
        ├── health_insight_service.py
        └── alert_service.py
```

### 3.3 高内聚低耦合设计原则

| 原则 | 实现方式 |
|------|----------|
| 单一职责 | 每个Service类只负责一个业务领域 |
| 依赖注入 | 通过 FastAPI Depends 注入 DB 会话和当前用户 |
| 接口隔离 | Schema 按功能拆分（Create/Update/Out） |
| 最少知识 | Service 之间仅通过必要方法交互 |
| 开放封闭 | 通过常量配置扩展数据类型，无需修改核心代码 |
