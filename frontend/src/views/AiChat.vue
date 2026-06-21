<template>
  <div class="ai-chat">
    <!-- 顶部免责声明条（优先展示接口返回的 disclaimer，兜底展示固定文案） -->
    <div class="disclaimer-bar">
      <el-icon class="db-icon"><WarningFilled /></el-icon>
      <span v-html="disclaimerHtml" />
    </div>

    <el-card class="glass-card chat-card" shadow="never">
      <!-- 头部 -->
      <div class="chat-head">
        <div class="assistant-info">
          <div class="avatar assistant-avatar">
            <el-icon><Sunny /></el-icon>
          </div>
          <div>
            <div class="assistant-name">小智健康助手</div>
            <div class="assistant-status">
              <span class="status-dot" />在线 · 随时为您解答
            </div>
          </div>
        </div>
        <el-button class="clear-btn" round text @click="clearChat">
          <el-icon><Delete /></el-icon>清空对话
        </el-button>
      </div>

      <!-- 消息区 -->
      <div ref="scrollRef" class="message-area">
        <div
          v-for="msg in messages"
          :key="msg.id"
          class="msg-row"
          :class="msg.role"
        >
          <div class="avatar" :class="msg.role + '-avatar'">
            <el-icon v-if="msg.role === 'assistant'"><Sunny /></el-icon>
            <el-icon v-else><UserFilled /></el-icon>
          </div>
          <div class="bubble-wrap">
            <div class="bubble" :class="msg.role">
              <div
                v-if="msg.role === 'assistant'"
                class="markdown-body"
                v-html="renderMarkdown(msg.text)"
              />
              <div v-else class="plain-message">{{ msg.text }}</div>
            </div>
            <div class="bubble-meta">
              <span
                v-if="msg.role === 'assistant' && sourceLabel(msg.source)"
                class="source-badge"
                :class="`source-${msg.source}`"
              >
                {{ sourceLabel(msg.source) }}
              </span>
              <span class="bubble-time">{{ msg.time }}</span>
            </div>
          </div>
        </div>

        <!-- AI 思考中 -->
        <div v-if="loading" class="msg-row assistant">
          <div class="avatar assistant-avatar">
            <el-icon><Sunny /></el-icon>
          </div>
          <div class="bubble-wrap">
            <div class="bubble assistant thinking">
              <span class="dot-flash" />
              <span class="dot-flash" />
              <span class="dot-flash" />
              <span class="thinking-text">小智正在思考…</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 快捷问题 -->
      <div v-if="messages.length <= 2" class="quick-asks">
        <span
          v-for="q in quickQuestions"
          :key="q"
          class="quick-chip"
          @click="sendQuick(q)"
        >
          {{ q }}
        </span>
      </div>

      <!-- 输入区 -->
      <div class="input-area">
        <el-input
          v-model="draft"
          type="textarea"
          :rows="1"
          :autosize="{ minRows: 1, maxRows: 4 }"
          resize="none"
          placeholder="输入您的健康问题，按 Enter 发送…"
          class="chat-input"
          @keydown.enter.exact.prevent="send"
        />
        <el-button
          class="send-btn"
          type="primary"
          circle
          :disabled="!draft.trim() || loading"
          @click="send"
        >
          <el-icon><Promotion /></el-icon>
        </el-button>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, nextTick } from 'vue'
import {
  Sunny,
  UserFilled,
  Promotion,
  Delete,
  WarningFilled,
} from '@element-plus/icons-vue'
import { askHealthQuestion } from '@/api/chat'
import { renderMarkdown } from '@/utils/markdown'

/* ==================== 响应式状态 ==================== */
const draft = ref('')
const loading = ref(false)
const scrollRef = ref(null)
const currentSessionId = ref(null)

// 免责声明：初始固定文案，后续收到接口 disclaimer 后可更新
const apiDisclaimer = ref('')
const disclaimerHtml = computed(() => {
  if (apiDisclaimer.value) return apiDisclaimer.value
  return 'AI 助手回复由大模型生成，仅供健康科普与参考，<strong>不能替代专业医疗诊断与治疗</strong>，如有不适请及时就医。'
})

// 初始欢迎消息
const messages = ref([
  {
    id: 0,
    role: 'assistant',
    text: '您好，我是小智健康助手 🌱\n我可以为您解答日常健康、饮食、运动与作息相关的问题。请问有什么可以帮您？',
    time: formatTime(new Date().toISOString()),
    source: 'system',
  },
])

// 快捷问题列表（纯前端展示）
const quickQuestions = [
  '如何科学减重？',
  '高血压日常注意事项',
  '每天该走多少步？',
  '失眠怎么调理？',
]

/* ==================== 工具函数 ==================== */

/** 将 ISO 时间戳转为 HH:MM 字符串 */
function formatTime(iso) {
  if (!iso) return ''
  try {
    const d = new Date(iso)
    if (isNaN(d.getTime())) return ''
    return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
  } catch {
    return ''
  }
}

/** 将后端 messages 数组转换为模板所需格式 */
function transformMessages(rawMessages) {
  if (!Array.isArray(rawMessages)) return []
  return rawMessages.map((m) => ({
    id: m.id,
    role: m.role,        // "user" | "assistant"
    text: m.content || '',
    time: formatTime(m.timestamp),
    source: m.source || 'unknown',
  }))
}

function sourceLabel(source) {
  return {
    glm: 'GLM',
    mock: 'Mock 演示',
    fallback: '本地基础建议',
    safety: '医疗安全提示',
  }[source] || ''
}

/** 自动滚动到聊天窗口底部 */
async function scrollToBottom() {
  await nextTick()
  if (scrollRef.value) {
    scrollRef.value.scrollTop = scrollRef.value.scrollHeight
  }
}

/* ==================== API 交互 ==================== */

/** 发送消息 */
async function send() {
  const text = draft.value.trim()
  if (!text || loading.value) return

  // 1. 立即将用户消息推入列表
  messages.value.push({
    id: Date.now(),            // 临时 ID，响应后会由后端数据覆盖
    role: 'user',
    text,
    time: formatTime(new Date().toISOString()),
  })
  draft.value = ''
  await scrollToBottom()

  // 2. 发起请求
  loading.value = true
  await scrollToBottom()

  try {
    const res = await askHealthQuestion(text, currentSessionId.value)
    const data = res.data

    // 3. 更新 session_id
    if (data.session_id != null) {
      currentSessionId.value = data.session_id
    }

    // 4. 更新免责声明（优先使用接口返回值）
    if (data.disclaimer) {
      apiDisclaimer.value = data.disclaimer
    }

    // 5. 用后端返回的完整 messages 覆盖本地列表（保证同步）
    if (data.messages && data.messages.length > 0) {
      messages.value = transformMessages(data.messages)
    } else if (data.answer) {
      // 兜底：若后端未返回 messages 数组，手动追加 answer
      messages.value.push({
        id: Date.now(),
        role: 'assistant',
        text: data.answer,
        time: formatTime(new Date().toISOString()),
        source: data.answer_source || 'unknown',
      })
    } else {
      addAssistantBubble('暂时无法回答，请重试')
    }
  } catch (err) {
    // 将 API 错误转为助手气泡展示，与 toast 互补
    const detail = err?.response?.data?.detail
    if (detail === '请输入健康相关问题') {
      addAssistantBubble('请输入健康相关问题')
    } else if (detail === '服务暂时不可用，请稍后重试' || err?.response?.status === 503) {
      addAssistantBubble('服务暂时不可用，请稍后重试')
    } else if (err?.code === 'ECONNABORTED') {
      addAssistantBubble('请求超时，请检查网络')
    } else if (!err?.response) {
      addAssistantBubble('网络连接异常，请检查网络后重试')
    }
    // 其他错误（如 401）已由 axios 拦截器统一处理 toast，此处不追加气泡
  } finally {
    loading.value = false
    await scrollToBottom()
  }
}

/** 追加一条助手气泡（用于异常提示，同步清理过期的异常气泡） */
function addAssistantBubble(text) {
  // 移除上一条异常气泡（避免连续错误堆积），通过 role 和临时 id 判断
  const last = messages.value[messages.value.length - 1]
  if (last && last.role === 'assistant' && last._isError) {
    messages.value.pop()
  }
  messages.value.push({
    id: Date.now(),
    role: 'assistant',
    text,
    time: formatTime(new Date().toISOString()),
    source: 'system',
    _isError: true,
  })
}

/** 点击快捷问题 */
function sendQuick(q) {
  draft.value = q
  send()
}

/** 清空对话：本地重置 + 新会话 */
function clearChat() {
  messages.value = [
    {
      id: 0,
      role: 'assistant',
      text: '对话已清空 🌱 请问有什么可以帮您？',
      time: formatTime(new Date().toISOString()),
      source: 'system',
    },
  ]
  currentSessionId.value = null
}
</script>

<style scoped>
.ai-chat {
  color: #fff;
  height: 100%;
  display: flex;
  flex-direction: column;
}

/* 免责声明条 */
.disclaimer-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 16px;
  margin-bottom: 16px;
  border-radius: 12px;
  font-size: 12.5px;
  line-height: 1.6;
  color: rgba(255, 255, 255, 0.7);
  background: rgba(255, 193, 7, 0.08);
  border: 1px solid rgba(255, 193, 7, 0.26);
}
.db-icon {
  color: #ffc107;
  flex: none;
  font-size: 16px;
}
.disclaimer-bar strong {
  color: #ffd454;
}

/* 卡片 */
.glass-card {
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 18px;
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  color: #fff;
}
.chat-card {
  flex: 1;
  display: flex;
  min-height: 0;
}
.chat-card :deep(.el-card__body) {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
  padding: 0;
}

/* 头部 */
.chat-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}
.assistant-info {
  display: flex;
  align-items: center;
  gap: 12px;
}
.assistant-name {
  font-size: 15px;
  font-weight: 600;
}
.assistant-status {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.5);
  margin-top: 2px;
}
.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #4caf50;
  box-shadow: 0 0 8px rgba(76, 175, 80, 0.8);
}
.clear-btn {
  color: rgba(255, 255, 255, 0.55);
  font-size: 13px;
}
.clear-btn:hover {
  color: #f06292;
}
.clear-btn .el-icon {
  margin-right: 4px;
}

/* 头像 */
.avatar {
  width: 38px;
  height: 38px;
  flex: none;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
}
.assistant-avatar {
  background: linear-gradient(135deg, #4caf50, #2e7d32);
  color: #fff;
  box-shadow: 0 0 14px rgba(76, 175, 80, 0.4);
}
.user-avatar {
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.15);
  color: rgba(255, 255, 255, 0.85);
}

/* 消息区 */
.message-area {
  flex: 1;
  overflow-y: auto;
  padding: 22px 20px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.msg-row {
  display: flex;
  gap: 12px;
  max-width: 78%;
}
.msg-row.user {
  flex-direction: row-reverse;
  align-self: flex-end;
}
.bubble-wrap {
  display: flex;
  flex-direction: column;
  gap: 5px;
}
.msg-row.user .bubble-wrap {
  align-items: flex-end;
}
.bubble {
  padding: 12px 16px;
  border-radius: 14px;
  font-size: 14px;
  line-height: 1.7;
}
.bubble.assistant {
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-top-left-radius: 4px;
  color: rgba(255, 255, 255, 0.88);
}
.bubble.user {
  background: rgba(76, 175, 80, 0.18);
  border: 1px solid rgba(76, 175, 80, 0.4);
  border-top-right-radius: 4px;
  color: #eafbea;
}
.plain-message {
  white-space: pre-wrap;
}
.markdown-body :deep(p) {
  margin: 0 0 10px;
}
.markdown-body :deep(p:last-child) {
  margin-bottom: 0;
}
.markdown-body :deep(h1),
.markdown-body :deep(h2),
.markdown-body :deep(h3) {
  margin: 14px 0 8px;
  color: #fff;
  line-height: 1.4;
}
.markdown-body :deep(h1) {
  font-size: 19px;
}
.markdown-body :deep(h2) {
  font-size: 17px;
}
.markdown-body :deep(h3) {
  font-size: 15px;
}
.markdown-body :deep(ul),
.markdown-body :deep(ol) {
  margin: 8px 0;
  padding-left: 22px;
}
.markdown-body :deep(li) {
  margin: 4px 0;
}
.markdown-body :deep(strong) {
  color: #d6ffd8;
}
.markdown-body :deep(code) {
  padding: 2px 5px;
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.08);
}
.bubble-time {
  font-size: 11px;
  color: rgba(255, 255, 255, 0.35);
  padding: 0 4px;
}
.bubble-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 4px;
}
.source-badge {
  font-size: 10px;
  color: rgba(255, 255, 255, 0.55);
}
.source-fallback,
.source-safety {
  color: #ffd454;
}

/* 思考动画 */
.bubble.thinking {
  display: flex;
  align-items: center;
  gap: 5px;
}
.dot-flash {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #4caf50;
  animation: flash 1.2s infinite ease-in-out both;
}
.dot-flash:nth-child(1) {
  animation-delay: -0.32s;
}
.dot-flash:nth-child(2) {
  animation-delay: -0.16s;
}
.thinking-text {
  margin-left: 6px;
  font-size: 13px;
  color: rgba(255, 255, 255, 0.5);
}
@keyframes flash {
  0%,
  80%,
  100% {
    transform: scale(0.6);
    opacity: 0.4;
  }
  40% {
    transform: scale(1);
    opacity: 1;
  }
}

/* 快捷问题 */
.quick-asks {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 0 20px 14px;
}
.quick-chip {
  padding: 7px 14px;
  border-radius: 20px;
  font-size: 12.5px;
  cursor: pointer;
  color: rgba(255, 255, 255, 0.75);
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.12);
  transition: all 0.2s ease;
}
.quick-chip:hover {
  border-color: #4caf50;
  color: #4caf50;
  background: rgba(76, 175, 80, 0.1);
}

/* 输入区 */
.input-area {
  display: flex;
  align-items: flex-end;
  gap: 12px;
  padding: 16px 20px;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
}
.chat-input {
  flex: 1;
}
.chat-input :deep(.el-textarea__inner) {
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 12px;
  color: #fff;
  box-shadow: none;
  padding: 10px 14px;
  font-size: 14px;
}
.chat-input :deep(.el-textarea__inner:focus) {
  border-color: #4caf50;
}
.chat-input :deep(.el-textarea__inner::placeholder) {
  color: rgba(255, 255, 255, 0.35);
}
.send-btn {
  width: 42px;
  height: 42px;
  flex: none;
  background: #4caf50;
  border-color: #4caf50;
  font-size: 18px;
}
.send-btn:hover {
  background: #5cc560;
  border-color: #5cc560;
}
.send-btn.is-disabled {
  background: rgba(255, 255, 255, 0.08);
  border-color: rgba(255, 255, 255, 0.12);
}
</style>
