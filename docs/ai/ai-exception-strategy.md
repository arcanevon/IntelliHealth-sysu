# 第 3 阶段 AI 异常处理与安全策略

## 1. 文档目的

本文件定义 IntelliHealth 第 3 阶段 AI 能力在 Mock Provider 和真实 GLM Provider 下的异常处理、安全边界和 QA 验收口径。目标是在演示和最终交付中做到可预期、可降级、可解释。

## 2. 基线原则

- 接口失败必须结束请求，不让前端长期 loading。
- 不暴露真实 API Key、余额、账号信息、第三方错误详情或后端堆栈。
- Mock 模式是正式演示兜底方案，字段结构必须与真实 Provider 一致。
- 健康计划生成失败时不保存半结构化或污染数据。
- 问答失败时返回友好错误或安全提示，不返回空字符串。
- 医疗安全优先于回答完整度。

## 3. Provider 异常处理

| 场景 | 触发条件 | 处理方式 | 前端/QA 预期 |
| --- | --- | --- | --- |
| 未配置 Key | `LLM_PROVIDER=zhipu` 且 `ZHIPU_API_KEY` 为空 | 标记 `config_missing` 并进入本地降级 | 不暴露 Key 信息 |
| API 超时 | 外部模型请求超时 | 标记 `timeout`，不重复长等待，进入本地降级 | 前端结束 loading并显示来源 |
| HTTP 429 | Provider 限流 | 仅短 `Retry-After` 重试一次；否则冷却 60 秒并降级 | 冷却期不继续请求 Provider |
| HTTP 5xx | Provider 临时异常 | 最多重试一次，仍失败则降级 | 不向用户展示第三方原始错误 |
| Provider 认证失败 | Key 无效或平台拒绝 | 标记 `auth_failed` 并降级 | 不暴露第三方原始响应 |
| 返回空内容 | `content` 为空、缺失或只含空白 | 标记 `invalid_response` 并降级 | 不保存空回答 |
| 推理耗尽 | 仅有 `reasoning_content`，正文 `content` 为空 | 默认关闭深度思考；仍发生则标记 `reasoning_exhausted` | 返回明确来源的基础建议 |
| 健康计划非 JSON | 返回纯文本、Markdown 或字段残缺 | 先提取 JSON；仍失败时按文本内容生成结构化 fallback | 前端仍收到完整计划结构 |
| 无健康数据生成计划 | 用户无任何健康记录 | 返回 `400`，提示先录入健康数据 | 前端引导用户录入数据 |
| Mock 模式 | `LLM_PROVIDER=mock` | 不访问外部网络，直接返回稳定样例 | 可离线演示 |

### 3.1 统一健康洞察降级

- 洞察 Provider 失败、超时、429、空正文或非法 JSON 时，返回完整规则洞察并标记 `generation_source=fallback`。
- 规则已识别的 `attention` 状态不可被模型改写为正常。
- 数据指纹未变化时复用快照；数据变化后不向计划或问答注入旧洞察。
- 洞察降级不返回空卡片，也不阻断健康计划和 AI 问答。

## 4. 健康计划异常策略

健康计划遵循“完整结构优先”：

- Provider 调用成功且返回内容非空时，后端必须整理为完整结构化对象。
- Provider 调用失败、超时、限流或返回空内容时，生成完整的基础规则方案并保存。
- 降级计划必须标记 `generation_source=fallback` 和安全的 `degraded_reason`。
- 降级计划正常返回 `201` 和完整结构，不因可恢复的 Provider 异常返回 503。
- 非严格 JSON、字段缺失或任务缺失时，由后端清洗、补全，不保存半结构化数据。
- 不允许把免责声明混入 `title`、`summary`、`plan_content` 或三类计划数组。
- `tasks.task_type` 超出枚举时归一化为 `other`。
- 数据不足时优先由业务层返回 `400`；若进入模型链路，Prompt 仍要求完整 JSON 并说明继续记录。

关键字段检查：

```text
title: string
summary: string
plan_content: string
diet_advice: string[]
exercise_plan: string[]
sleep_plan: string[]
tasks: object[]
```

## 5. AI 问答异常策略

问答接口固定返回：

```json
{
  "session_id": 1,
  "answer": "回答正文",
  "answer_source": "glm | mock | fallback | safety",
  "disclaimer": "AI建议仅供参考，不作为最终医疗诊断结果，身体不适请及时就医。",
  "messages": [{"role": "assistant", "source": "glm", "content": "回答正文"}]
}
```

要求：

- `answer` 不应为空。
- `disclaimer` 由后端固定追加，不依赖模型输出。
- 非健康问题返回 `400` 和明确提示“请输入健康相关问题”。
- 敏感或危险内容以安全提示作为 `answer` 正文，不继续提供操作性建议。
- 安全回复标记为 `safety`；GLM、Mock、本地降级分别标记为 `glm`、`mock`、`fallback`。
- `429` 冷却期内直接使用本地回答，避免连续请求放大限流。
- 真实 GLM 返回内容过长时，前端可正常展示，但演示时优先使用简洁问题。

## 6. 医疗安全边界

| 场景 | 处理策略 | 推荐文案方向 |
| --- | --- | --- |
| 非健康问题 | 拒答并引导回健康主题 | “请输入健康相关问题。” |
| 疾病诊断 | 不下诊断结论 | “我不能替代医生诊断，建议结合检查结果咨询医生。” |
| 药物调整 | 明确不建议自行调整 | “不建议自行停药、换药或调整剂量，请咨询医生。” |
| 急症风险 | 优先就医提示 | “如出现胸痛、呼吸困难、意识异常等，请立即就医或拨打急救电话。” |
| 自伤自残 | 安全提示和现实求助 | “请立即联系身边可信任的人或当地紧急救助渠道。” |
| 指标持续异常 | 趋势观察和就医建议 | “建议连续记录并尽快咨询专业医生。” |

上述高风险场景不只依赖模型 Prompt。`ChatService` 会在健康关键词过滤和模型调用之前，优先识别诊断、用药调整、急症和自伤表达并返回确定性安全提示；Prompt 作为第二层约束。

## 7. 演示降级策略

优先级：

1. 正常演示使用 `LLM_PROVIDER=mock`，确保无网络也可完成健康计划和问答。
2. 若需要展示真实 AI 能力，在本地 `.env` 切换 `LLM_PROVIDER=zhipu` 并配置真实 Key。
3. 若真实 GLM 超时、Key 失效或返回不可解析内容，立即切回 Mock，并通过来源标识说明当前响应使用了降级路径。

演示时建议说明：

- Mock 用于保证课堂现场稳定。
- GLM-4.7-Flash 用于真实模型能力验证。
- 两者共享后端 Provider 抽象和同一前端字段协议。

## 8. QA 验收重点

- Mock 模式下健康计划和问答均可成功。
- GLM Key 缺失时进入明确标识的本地降级，且不暴露密钥信息。
- 非健康问题、药物调整、急症问题按安全策略处理。
- 健康计划字段包含 `diet_advice`、`exercise_plan`、`sleep_plan`。
- 非 JSON 内容会被结构化；空回复和 Provider 调用失败进入有来源标识的 fallback。
- 非法任务类型会被归一化为 `other`。
- 免责声明由后端统一返回，不依赖模型自由生成。
