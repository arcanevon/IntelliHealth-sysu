<template>
  <div class="chat-history">
    <!-- ====== 页面级 Loading ====== -->
    <el-row v-if="loading" :gutter="20" class="history-row">
      <el-col :xs="24" :md="9" :lg="8">
        <el-card class="glass-card list-card" shadow="never" />
      </el-col>
      <el-col :xs="24" :md="15" :lg="16">
        <el-card class="glass-card detail-card" shadow="never" />
      </el-col>
    </el-row>

    <!-- ====== 页面级错误 ====== -->
    <el-row v-else-if="error" :gutter="20" class="history-row">
      <el-col :span="24">
        <el-card class="glass-card error-card" shadow="never">
          <div class="error-state">
            <el-icon :size="46"><WarningFilled /></el-icon>
            <h2 class="error-title">加载失败</h2>
            <p class="error-desc">{{ error }}</p>
            <el-button type="primary" round @click="fetchSessions">
              <el-icon><Refresh /></el-icon>刷新重试
            </el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- ====== 正常状态：左右两栏 ====== -->
    <el-row v-else :gutter="20" class="history-row">
      <!-- 左侧：会话列表 -->
      <el-col :xs="24" :md="9" :lg="8">
        <el-card class="glass-card list-card" shadow="never">
          <template #header>
            <div class="list-head">
              <div class="card-title">
                <span class="dot" />
                会话历史
              </div>
              <el-input
                v-model="keyword"
                placeholder="搜索会话标题或内容…"
                clearable
                class="search-input"
              >
                <template #prefix>
                  <el-icon><Search /></el-icon>
                </template>
              </el-input>
            </div>
          </template>

          <div class="session-scroll">
            <!-- 有过滤结果 -->
            <template v-if="filteredSessions.length">
              <div
                v-for="s in filteredSessions"
                :key="s.id"
                class="session-item"
                :class="{ active: s.id === activeId }"
                @click="selectSession(s)"
              >
                <div class="session-top">
                  <span class="session-title" v-html="highlight(s.title)" />
                  <span class="session-date">{{ s.date }}</span>
                </div>
                <p class="session-preview" v-html="highlight(s.preview)" />
                <div class="session-meta">
                  <el-tag size="small" effect="dark" round class="session-tag">
                    {{ s.tag }}
                  </el-tag>
                  <span class="session-count">{{ s.messageCount }} 条消息</span>
                </div>
              </div>
            </template>

            <!-- 搜索无结果 -->
            <div v-else-if="keyword.trim()" class="empty-search">
              <el-icon :size="34"><Search /></el-icon>
              <p>未找到与「{{ keyword }}」相关的会话</p>
            </div>

            <!-- 无会话 -->
            <div v-else class="empty-search">
              <el-icon :size="34"><ChatDotRound /></el-icon>
              <p>暂无对话历史</p>
            </div>
          </div>
        </el-card>
      </el-col>

      <!-- 右侧：消息详情 -->
      <el-col :xs="24" :md="15" :lg="16">
        <el-card class="glass-card detail-card" shadow="never">
          <!-- 详情加载中 -->
          <div v-if="detailLoading" class="detail-loading">
            <el-icon :size="34" class="loading-spin"><Loading /></el-icon>
            <p>加载中…</p>
          </div>

          <!-- 有选中会话 -->
          <template v-else-if="activeSession">
            <div class="detail-head">
              <div>
                <h2 class="detail-title">{{ activeSession.title }}</h2>
                <span class="detail-sub">
                  {{ activeSession.date }} · 共 {{ activeSession.messages.length }} 条对话
                </span>
              </div>
              <el-tag effect="dark" round class="session-tag">
                {{ activeSession.tag }}
              </el-tag>
            </div>

            <div class="detail-scroll">
              <div
                v-for="m in activeSession.messages"
                :key="m.id"
                class="d-msg-row"
                :class="m.role"
              >
                <div class="d-avatar" :class="m.role + '-avatar'">
                  <el-icon v-if="m.role === 'assistant'"><Sunny /></el-icon>
                  <el-icon v-else><UserFilled /></el-icon>
                </div>
                <div class="d-bubble" :class="m.role">
                  <div
                    v-if="m.role === 'assistant'"
                    class="markdown-body"
                    v-html="renderMarkdown(m.text)"
                  />
                  <div v-else class="plain-message">{{ m.text }}</div>
                  <div class="d-meta">
                    <span
                      v-if="m.role === 'assistant' && sourceLabel(m.source)"
                      class="source-badge"
                      :class="`source-${m.source}`"
                    >
                      {{ sourceLabel(m.source) }}
                    </span>
                    <span class="d-time">{{ m.time }}</span>
                  </div>
                </div>
              </div>
            </div>
          </template>

          <!-- 未选中 -->
          <div v-else class="detail-empty">
            <el-icon :size="44"><ChatDotRound /></el-icon>
            <p>从左侧选择一个会话以查看完整对话记录</p>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import {
  Search,
  Sunny,
  UserFilled,
  ChatDotRound,
  WarningFilled,
  Refresh,
  Loading,
} from '@element-plus/icons-vue'
import { getSessions, getSessionDetail } from '@/api/chat'
import { renderMarkdown } from '@/utils/markdown'

/* ==================== 响应式状态 ==================== */
const loading = ref(true)        // 页面级：会话列表加载中
const error = ref(null)           // 页面级：加载错误信息
const detailLoading = ref(false)   // 组件级：会话详情加载中
const sessions = ref([])          // 原始会话列表（API 返回的 items）
const activeId = ref(null)        // 当前选中会话 ID
const activeSessionDetail = ref(null) // 当前选中会话完整详情（含 messages）
const keyword = ref('')           // 搜索关键词

/* ==================== 工具函数 ==================== */

/** 将 ISO 时间戳转为 MM-DD 字符串 */
function formatDate(iso) {
  if (!iso) return ''
  try {
    const d = new Date(iso)
    if (isNaN(d.getTime())) return ''
    return `${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
  } catch {
    return ''
  }
}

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

/** 从会话标题或内容派生分类标签 */
function deriveTag(title, messages) {
  const text = (title || '') + ' ' + (messages || []).map((m) => m.content || '').join(' ')
  const lower = text.toLowerCase()
  if (lower.includes('睡眠') || lower.includes('失眠') || lower.includes('入睡')) return '睡眠作息'
  if (lower.includes('血压') || lower.includes('血糖') || lower.includes('慢病')) return '慢病管理'
  if (lower.includes('减重') || lower.includes('减肥') || lower.includes('运动') || lower.includes('步')) return '运动健身'
  if (lower.includes('饮食') || lower.includes('吃') || lower.includes('喝') || lower.includes('食物')) return '饮食健康'
  return '健康咨询'
}

/**
 * 从 API 会话列表项转换为列表卡片所需格式
 * 注意：列表接口返回的 messages 可能为空数组或已包含完整消息
 */
function transformSessionListItem(raw) {
  const messages = raw.messages || []
  const preview = messages.length > 0
    ? messages[messages.length - 1].content || ''
    : raw.title || '新对话'
  return {
    id: raw.id,
    title: raw.title || '新对话',
    date: formatDate(raw.updated_at || raw.start_time),
    preview: preview.length > 60 ? preview.slice(0, 60) + '…' : preview,
    tag: deriveTag(raw.title, messages),
    messageCount: messages.length || raw.message_count || 0,
    // 如果列表接口已包含消息，直接缓存以便选中时免去二次请求
    _cachedMessages: messages.length > 0 ? messages : null,
  }
}

/**
 * 将会话详情 API 返回的完整对象转换为详情区所需格式
 */
function transformSessionDetail(raw) {
  const messages = (raw.messages || []).map((m) => ({
    id: m.id,
    role: m.role,         // "user" | "assistant"
    text: m.content || '',
    time: formatTime(m.timestamp),
    source: m.source || 'unknown',
  }))
  return {
    id: raw.id,
    title: raw.title || '新对话',
    date: formatDate(raw.updated_at || raw.start_time),
    tag: deriveTag(raw.title, raw.messages || []),
    messages,
  }
}

function sourceLabel(source) {
  return {
    glm: 'GLM',
    mock: 'Mock 演示',
    fallback: '本地基础建议',
    safety: '医疗安全提示',
  }[source] || ''
}

/* ==================== 计算属性 ==================== */

/** 当前搜索边界：客户端过滤已加载的会话标题、预览和已缓存消息；后端 /search 留作后续全量检索接入。 */
const filteredSessions = computed(() => {
  const k = keyword.value.trim().toLowerCase()
  if (!k) return sessions.value
  return sessions.value.filter((s) => {
    if (s.title.toLowerCase().includes(k)) return true
    if (s.preview.toLowerCase().includes(k)) return true
    // 如有缓存的完整消息，也搜索消息内容
    if (s._cachedMessages) {
      return s._cachedMessages.some((m) => (m.content || '').toLowerCase().includes(k))
    }
    return false
  })
})

/** 当前选中会话详情 */
const activeSession = computed(() => {
  if (!activeId.value || !activeSessionDetail.value) return null
  return activeSessionDetail.value
})

/* ==================== API 交互 ==================== */

/** 获取会话列表 */
async function fetchSessions() {
  loading.value = true
  error.value = null
  try {
    const res = await getSessions()
    // 兼容两种返回格式：{ total, items } 或直接数组
    const list = Array.isArray(res.data) ? res.data : (res.data?.items || [])
    sessions.value = list.map(transformSessionListItem)

    // 默认选中第一条
    if (sessions.value.length > 0) {
      activeId.value = sessions.value[0].id
      // 如果有缓存消息，直接渲染；否则请求详情
      if (sessions.value[0]._cachedMessages) {
        // 用缓存消息构建详情
        activeSessionDetail.value = transformSessionDetail({
          id: sessions.value[0].id,
          title: sessions.value[0].title,
          messages: sessions.value[0]._cachedMessages,
        })
        // 更新列表中的 messageCount
        sessions.value[0].messageCount = sessions.value[0]._cachedMessages.length
      } else {
        await fetchSessionDetail(sessions.value[0].id)
      }
    }
  } catch {
    // axios 拦截器已统一提示
    error.value = '无法加载会话列表，请检查网络后重试'
  } finally {
    loading.value = false
  }
}

/** 获取指定会话详情 */
async function fetchSessionDetail(sessionId) {
  detailLoading.value = true
  try {
    const res = await getSessionDetail(sessionId)
    activeSessionDetail.value = transformSessionDetail(res.data)

    // 同步更新列表中的消息计数
    const item = sessions.value.find((s) => s.id === sessionId)
    if (item && res.data.messages) {
      item.messageCount = res.data.messages.length
      item._cachedMessages = res.data.messages
      // 更新预览
      if (res.data.messages.length > 0) {
        const last = res.data.messages[res.data.messages.length - 1].content || ''
        item.preview = last.length > 60 ? last.slice(0, 60) + '…' : last
      }
    }
  } catch {
    // 详情加载失败不阻断列表使用
    activeSessionDetail.value = null
  } finally {
    detailLoading.value = false
  }
}

/** 选中一个会话 */
async function selectSession(sessionItem) {
  if (sessionItem.id === activeId.value) return
  activeId.value = sessionItem.id

  // 优先使用缓存消息
  if (sessionItem._cachedMessages) {
    activeSessionDetail.value = transformSessionDetail({
      id: sessionItem.id,
      title: sessionItem.title,
      updated_at: undefined,
      start_time: undefined,
      messages: sessionItem._cachedMessages,
    })
    return
  }

  // 无缓存则请求详情
  await fetchSessionDetail(sessionItem.id)
}

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, (char) => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;',
  }[char]))
}

/** 关键词高亮：先转义原文和关键词，再注入 mark，避免 v-html 引入 XSS 风险。 */
function highlight(text) {
  const escapedText = escapeHtml(text)
  const k = keyword.value.trim()
  if (!k) return escapedText
  const escapedKeyword = escapeHtml(k)
  const safe = escapedKeyword.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  return escapedText.replace(
    new RegExp(`(${safe})`, 'gi'),
    '<mark class="hl">$1</mark>',
  )
}

/* ==================== 生命周期 ==================== */
onMounted(() => {
  fetchSessions()
})
</script>

<style scoped>
.chat-history {
  color: #fff;
  height: 100%;
}
.history-row {
  height: 100%;
}

/* ===== 玻璃卡片 ===== */
.glass-card {
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 18px;
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  color: #fff;
  height: 100%;
}
.glass-card :deep(.el-card__header) {
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  padding: 16px 18px;
}
.glass-card :deep(.el-card__body) {
  padding: 0;
  height: calc(100% - 60px);
  display: flex;
  flex-direction: column;
}
.card-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 600;
  color: rgba(255, 255, 255, 0.85);
}
.card-title .dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #4caf50;
  box-shadow: 0 0 10px rgba(76, 175, 80, 0.7);
}

/* ===== 列表头 ===== */
.list-head {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.search-input :deep(.el-input__wrapper) {
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.12);
  box-shadow: none;
  border-radius: 10px;
}
.search-input :deep(.el-input__wrapper.is-focus) {
  border-color: #4caf50;
}
.search-input :deep(.el-input__inner) {
  color: #fff;
}
.search-input :deep(.el-input__inner::placeholder) {
  color: rgba(255, 255, 255, 0.35);
}
.search-input :deep(.el-input__prefix) {
  color: rgba(255, 255, 255, 0.45);
}

/* ===== 会话列表 ===== */
.session-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
}
.session-item {
  padding: 14px;
  border-radius: 12px;
  border: 1px solid rgba(255, 255, 255, 0.06);
  background: rgba(255, 255, 255, 0.03);
  margin-bottom: 10px;
  cursor: pointer;
  transition: all 0.2s ease;
}
.session-item:hover {
  background: rgba(255, 255, 255, 0.06);
  border-color: rgba(76, 175, 80, 0.3);
}
.session-item.active {
  background: rgba(76, 175, 80, 0.12);
  border-color: rgba(76, 175, 80, 0.5);
  box-shadow: inset 3px 0 0 #4caf50;
}
.session-top {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 8px;
}
.session-title {
  font-size: 14px;
  font-weight: 600;
  color: #fff;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.session-date {
  font-size: 11px;
  color: rgba(255, 255, 255, 0.4);
  flex: none;
}
.session-preview {
  margin: 6px 0 10px;
  font-size: 12.5px;
  line-height: 1.6;
  color: rgba(255, 255, 255, 0.55);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.session-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.session-tag {
  background: rgba(76, 175, 80, 0.16);
  border: 1px solid rgba(76, 175, 80, 0.4);
  color: #7ed884;
}
.session-count {
  font-size: 11px;
  color: rgba(255, 255, 255, 0.4);
}

/* ===== 搜索无结果 / 无会话 ===== */
.empty-search {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  padding: 60px 20px;
  color: rgba(255, 255, 255, 0.4);
  font-size: 13px;
  text-align: center;
}

/* ===== 详情卡片 ===== */
.detail-card {
  display: flex;
  flex-direction: column;
}
.detail-card :deep(.el-card__body) {
  display: flex;
  flex-direction: column;
  height: 100%;
}
.detail-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 18px 20px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}
.detail-title {
  margin: 0 0 4px;
  font-size: 17px;
  font-weight: 700;
}
.detail-sub {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.45);
}
.detail-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 22px 20px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

/* ===== 详情加载中 ===== */
.detail-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 14px;
  flex: 1;
  color: rgba(255, 255, 255, 0.4);
  font-size: 13px;
}
.loading-spin {
  animation: spin 1.4s linear infinite;
  color: rgba(255, 255, 255, 0.3);
}
@keyframes spin {
  to { transform: rotate(360deg); }
}

/* ===== 消息行 ===== */
.d-msg-row {
  display: flex;
  gap: 12px;
  max-width: 80%;
}
.d-msg-row.user {
  flex-direction: row-reverse;
  align-self: flex-end;
}
.d-avatar {
  width: 36px;
  height: 36px;
  flex: none;
  border-radius: 11px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 17px;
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
.d-bubble {
  padding: 12px 16px;
  border-radius: 14px;
  font-size: 14px;
  line-height: 1.7;
  position: relative;
}
.d-bubble.assistant {
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-top-left-radius: 4px;
  color: rgba(255, 255, 255, 0.88);
}
.d-bubble.user {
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
.d-time {
  display: block;
  margin-top: 6px;
  font-size: 11px;
  color: rgba(255, 255, 255, 0.35);
}
.d-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 6px;
}
.source-badge {
  font-size: 10px;
  color: rgba(255, 255, 255, 0.55);
}
.source-fallback,
.source-safety {
  color: #ffd454;
}

/* ===== 未选中 ===== */
.detail-empty {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 14px;
  color: rgba(255, 255, 255, 0.4);
  font-size: 14px;
}

/* ===== 错误状态 ===== */
.error-card {
  height: auto;
  min-height: 360px;
}
.error-card :deep(.el-card__body) {
  height: auto;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 60px 24px;
}
.error-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 12px;
}
.error-state .el-icon {
  color: rgba(255, 152, 0, 0.6);
}
.error-title {
  margin: 0;
  font-size: 20px;
  font-weight: 700;
  color: rgba(255, 255, 255, 0.85);
}
.error-desc {
  margin: 0;
  font-size: 14px;
  color: rgba(255, 255, 255, 0.55);
  max-width: 400px;
  line-height: 1.7;
}
.error-state .el-button {
  margin-top: 8px;
  background: #4caf50;
  border-color: #4caf50;
}
.error-state .el-button:hover {
  background: #5cc560;
  border-color: #5cc560;
}
</style>

<style>
/* 高亮命中关键词（非 scoped，因 v-html 注入） */
.chat-history mark.hl {
  background: rgba(76, 175, 80, 0.35);
  color: #d6ffd8;
  border-radius: 3px;
  padding: 0 2px;
}
</style>
