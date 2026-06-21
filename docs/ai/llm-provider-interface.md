# 第 3 阶段 LLM Provider 接口说明

## 1. 文档目的

本文档说明 IntelliHealth 第 3 阶段 AI Provider 的配置方式、接口边界、Mock/GLM 切换路径和演示建议。第 3 阶段默认保证 Mock 可稳定演示，真实智谱 GLM 作为可配置增强能力。

## 2. Provider 选择

当前后端通过 `LLM_PROVIDER` 选择 Provider：

| Provider | 配置值 | 使用场景 | 是否需要网络与 Key |
| --- | --- | --- | --- |
| Mock Provider | `mock` | 本地演示、QA 回归、无 Key 兜底 | 否 |
| Zhipu GLM Provider | `zhipu` | 真实模型小样本验证、加分演示 | 是 |

`.env.example` 当前默认：

```text
LLM_PROVIDER=mock
ZHIPU_API_KEY=your-zhipu-api-key
ZHIPU_BASE_URL=https://open.bigmodel.cn/api/paas/v4
ZHIPU_MODEL=GLM-4.7-Flash
LLM_THINKING_ENABLED=false
LLM_TIMEOUT_SECONDS=30
LLM_MAX_RETRIES=1
LLM_RATE_LIMIT_COOLDOWN_SECONDS=60
```

真实 GLM 验证时只在本地 `.env` 或部署平台环境变量中填写真实 Key，不提交到仓库。

## 3. 系统边界

```text
Frontend
  -> Backend API
    -> Health Insight / Health Plan / Chat Service
      -> LLMService
        -> Mock Provider
        -> Zhipu GLM Provider
```

前端不直接调用模型 API，也不保存模型 Key。后端负责：

- 组装 Prompt 和上下文。
- 调用 `LLMService.chat_completion()`。
- 解析健康计划 JSON。
- 包装问答响应和免责声明。
- 将 Provider 异常分类为安全降级原因，并返回可用的规则/本地 fallback。

## 4. 配置切换流程

### 4.1 Mock 演示模式

```text
LLM_PROVIDER=mock
```

特点：

- 无需网络和 Key。
- 计划输出为固定结构化 JSON。
- 问答输出带 `【Mock 演示】` 前缀，便于演示时说明当前为兜底模式。
- 字段结构与真实 Provider 一致。

### 4.2 真实 GLM 模式

```text
LLM_PROVIDER=zhipu
ZHIPU_API_KEY=<只写在本地或平台环境变量>
ZHIPU_BASE_URL=https://open.bigmodel.cn/api/paas/v4
ZHIPU_MODEL=GLM-4.7-Flash
```

验证重点：

- API Key 缺失时配置校验应尽早暴露；运行期 Provider 异常进入带来源标识的 fallback。
- 真实模型返回的健康计划必须能解析为 JSON。
- 顶层字段必须包含 `diet_advice`、`exercise_plan`、`sleep_plan`。
- 问答中不得出现诊断、处方或自行调整药物建议。

### 4.3 限流与推理参数

- GLM 默认关闭 thinking，避免推理 token 用尽但正文为空。
- `429` 只在 `Retry-After` 较短时重试一次，否则进入默认 60 秒冷却。
- 冷却期内不继续请求 Provider，健康洞察、计划和问答分别使用规则或本地 fallback。
- 来源通过 `generation_source`、`answer_source` 和消息 `source` 对前端可见。

## 5. 健康计划接口边界

### 5.1 实际调用边界

```python
HealthPlanService.generate(db: Session, user: User) -> HealthPlan
LLMService.chat_completion(messages: list[dict[str, str]], ...) -> str
```

### 5.2 输入要求

输入至少包含：

- `user_profile`
- `health_summary`
- `recent_records`

其中 `health_summary` 应包含体重、血压、心率、睡眠、步数、BMI 和风险标记等摘要字段。若数据不足，业务层应优先返回“请先录入健康数据”；若仍进入模型链路，Prompt 应要求模型在完整 JSON 内说明数据不足。

### 5.3 输出结构

```json
{
  "title": "个性化健康计划",
  "summary": "本周睡眠略不足，建议先稳定作息并增加轻中强度活动。",
  "plan_content": "详细计划正文，可包含饮食、运动、睡眠三部分建议。",
  "diet_advice": [
    "减少高盐和高油食物摄入，每餐保证蔬菜和优质蛋白。"
  ],
  "exercise_plan": [
    "每周完成 3 次 30 分钟轻中强度运动。"
  ],
  "sleep_plan": [
    "固定入睡时间，睡前 1 小时减少电子屏幕使用。"
  ],
  "tasks": [
    {
      "task_name": "连续三天记录睡眠",
      "task_type": "sleep",
      "description": "每天起床后记录昨晚睡眠时长，观察是否低于 6 小时。",
      "due_date": "2026-06-15"
    }
  ]
}
```

字段约束：

- `diet_advice`、`exercise_plan`、`sleep_plan` 必须保留为顶层字段。
- 三个计划字段必须是字符串数组。
- `tasks` 必须是数组。
- `task_type` 只能是 `diet`、`exercise`、`sleep`、`other`。
- `due_date` 使用 `YYYY-MM-DD`。
- 不输出诊断、处方或药物调整指令。

## 6. AI 问答接口边界

### 6.1 实际调用边界

```python
ChatService.ask(
    db: Session,
    user: User,
    question: str,
    session_id: int | None,
) -> tuple[ChatSession, str]
```

### 6.2 后端响应结构

```json
{
  "session_id": 1,
  "answer": "回答正文",
  "disclaimer": "AI建议仅供参考，不作为最终医疗诊断结果，身体不适请及时就医。",
  "messages": []
}
```

### 6.3 回答要求

- 中文回复。
- 结合用户档案和近期健康数据。
- 对睡眠、饮食、运动、指标记录给出可执行建议。
- 对诊断、用药、急症问题触发安全提示。
- 非健康问题返回“请输入健康相关问题”或等价提示。
- 高风险安全分流先于健康关键词过滤和模型调用，保证 Mock、GLM 或无 Key 环境下行为一致。

## 7. Mock 与 GLM 差异

| 对比项 | Mock Provider | Zhipu GLM Provider |
| --- | --- | --- |
| 稳定性 | 高，输出固定 | 受网络、Key、模型状态影响 |
| 可解释性 | 适合演示兜底，结果可预测 | 更自然，可体现真实 AI 能力 |
| 字段结构 | 与接口契约一致 | 需通过 Prompt 和解析兜底保证一致 |
| 成本 | 无额外成本 | 依赖智谱账号额度 |
| 演示建议 | 默认使用，确保现场稳定 | 作为加分展示或录屏材料 |

## 8. 验收口径

- `LLM_PROVIDER=mock` 时无需网络和 Key，健康计划与问答可用。
- `LLM_PROVIDER=zhipu` 且 Key 正确时能完成至少 2 组健康计划和 2 组问答小样本验证。
- `LLM_PROVIDER=zhipu` 且 Key 缺失时返回统一不可用提示，不暴露密钥细节。
- Mock 和 GLM 返回结果在字段结构上对前端一致。
- 非严格健康计划输出由服务层结构化补全，非法任务类型归一化为 `other`。
- 仓库内不出现真实 `ZHIPU_API_KEY`。
