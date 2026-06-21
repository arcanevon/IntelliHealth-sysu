import api from './index'

const AI_REQUEST_TIMEOUT_MS = 130_000

/**
 * 获取健康计划列表
 * GET /api/v1/health-plans
 * @returns {Promise<Array>} 计划列表数组
 */
export function getHealthPlans() {
  return api.get('/health-plans')
}

/**
 * 生成新的健康计划（基于用户已录入的健康数据）
 * POST /api/v1/health-plans/generate
 * @returns {Promise<Object>} 新生成的健康计划对象
 */
export function generateHealthPlan() {
  return api.post('/health-plans/generate', null, { timeout: AI_REQUEST_TIMEOUT_MS })
}

/**
 * 更新任务状态（勾选/取消勾选）
 * PATCH /api/v1/health-plans/tasks/{task_id}
 * @param {number} taskId - 任务 ID
 * @param {string} status - 目标状态: "completed" | "pending"
 * @returns {Promise<Object>}
 */
export function updateTaskStatus(taskId, status) {
  return api.patch(`/health-plans/tasks/${taskId}`, { status })
}
