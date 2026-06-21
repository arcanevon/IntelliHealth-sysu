import api from './index'

const AI_REQUEST_TIMEOUT_MS = 130_000

/**
 * 向 AI 健康助手提问
 * POST /api/v1/chat/ask
 * @param {string} question - 用户问题文本
 * @param {number|null} sessionId - 会话 ID，首次提问传 null
 * @returns {Promise<Object>} { session_id, answer, disclaimer, messages }
 */
export function askHealthQuestion(question, sessionId = null) {
  return api.post(
    '/chat/ask',
    {
      question,
      session_id: sessionId,
    },
    { timeout: AI_REQUEST_TIMEOUT_MS },
  )
}

/**
 * 获取会话列表
 * GET /api/v1/chat/sessions
 * @param {number} skip - 偏移量，默认 0
 * @param {number} limit - 每页条数，默认 20
 * @returns {Promise<Object>} { total, items: [...] }
 */
export function getSessions(skip = 0, limit = 20) {
  return api.get('/chat/sessions', { params: { skip, limit } })
}

/**
 * 获取会话详情（含完整消息列表）
 * GET /api/v1/chat/sessions/{id}
 * @param {number} sessionId - 会话 ID
 * @returns {Promise<Object>} 完整会话对象，含 messages[]
 */
export function getSessionDetail(sessionId) {
  return api.get(`/chat/sessions/${sessionId}`)
}

/**
 * 在指定会话中搜索消息
 * GET /api/v1/chat/sessions/{id}/search?keyword=...
 * @param {number} sessionId - 会话 ID
 * @param {string} keyword - 搜索关键词
 * @returns {Promise<Array>} 匹配的消息列表
 */
export function searchSessionMessages(sessionId, keyword) {
  return api.get(`/chat/sessions/${sessionId}/search`, {
    params: { keyword },
  })
}

/**
 * 删除整个会话
 * DELETE /api/v1/chat/sessions/{id}
 * @param {number} sessionId - 会话 ID
 * @returns {Promise}
 */
export function deleteSession(sessionId) {
  return api.delete(`/chat/sessions/${sessionId}`)
}

/**
 * 删除单条消息
 * DELETE /api/v1/chat/messages/{id}
 * @param {number} messageId - 消息 ID
 * @returns {Promise}
 */
export function deleteMessage(messageId) {
  return api.delete(`/chat/messages/${messageId}`)
}
