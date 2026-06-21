# ai 目录说明

本目录保存 AI 模块的输入结构、Prompt、Provider 抽象、Mock 兜底和异常策略。

| 文件 | 用途 |
| --- | --- |
| `ai-input-format.md` | 统一健康洞察、健康计划和问答的输入边界 |
| `ai-prompt-design.md` | 健康洞察、计划和问答 Prompt 设计 |
| `llm-provider-interface.md` | LLM Provider 抽象及 Mock/GLM 切换 |
| `mock-provider-plan.md` | 无外部模型时的确定性兜底方案 |
| `ai-exception-strategy.md` | 超时、限流、安全和非健康问题处理 |

本目录不保存真实 API Key。真实 GLM 配置只写变量名和配置方法。
