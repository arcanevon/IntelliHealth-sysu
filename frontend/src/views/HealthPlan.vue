<template>
  <div class="health-plan">
    <!-- 医疗免责声明（顶部显眼位置） -->
    <el-alert
      class="disclaimer"
      type="warning"
      :closable="false"
      show-icon
    >
      <template #title>
        <span class="disclaimer-title">医疗免责声明</span>
      </template>
      <div class="disclaimer-text">
        本健康计划由 AI 模型基于您录入的数据自动生成，仅供日常健康管理参考，
        <strong>不构成任何医疗诊断、治疗方案或专业医嘱</strong>。如有不适或疑似疾病，
        请及时咨询执业医师并遵医嘱。请勿将本内容作为停药、换药或延误就医的依据。
      </div>
    </el-alert>

    <!-- ====== 加载状态 ====== -->
    <el-card v-if="loading" class="glass-card empty-card" shadow="never">
      <div class="empty-state">
        <div class="empty-icon" style="color: rgba(255,255,255,0.3)">
          <el-icon :size="46"><Loading /></el-icon>
        </div>
        <h2 class="empty-title" style="color: rgba(255,255,255,0.4)">加载中…</h2>
        <p class="empty-desc">正在获取您的健康计划数据</p>
      </div>
    </el-card>

    <!-- ====== 有数据状态 ====== -->
    <template v-else-if="hasData">
      <!-- 顶部计划概览 -->
      <el-card class="glass-card plan-hero" shadow="never">
        <div class="hero-head">
          <div class="hero-left">
            <el-tag
              class="hero-tag"
              :class="`source-${plan.generation_source}`"
              effect="dark"
              round
            >
              {{ plan.source_label }}
            </el-tag>
            <h1 class="hero-title">{{ plan.title }}</h1>
            <p class="hero-summary">{{ plan.summary }}</p>
            <el-alert
              v-if="plan.generation_source === 'fallback'"
              class="degraded-alert"
              type="warning"
              :closable="false"
              show-icon
              title="GLM 当前不可用，本计划为基础规则方案，内容已明确标识并保存。"
            />
          </div>
          <div class="hero-right">
            <div v-if="plan.generated_at" class="hero-meta">
              <span class="meta-label">生成时间</span>
              <span class="meta-value">{{ plan.generated_at }}</span>
            </div>
            <div v-if="plan.cycle" class="hero-meta">
              <span class="meta-label">计划周期</span>
              <span class="meta-value">{{ plan.cycle }}</span>
            </div>
            <el-button class="refresh-btn" round :loading="generating" @click="regenerate">
              <el-icon><Refresh /></el-icon>
              <span>{{ generating ? '生成中…' : '重新生成' }}</span>
            </el-button>
          </div>
        </div>
      </el-card>

      <el-row :gutter="20" class="content-row">
        <!-- 左侧：正文 + 三项子计划 -->
        <el-col :xs="24" :lg="16">
          <!-- 计划正文 -->
          <el-card class="glass-card" shadow="never">
            <template #header>
              <div class="card-title">
                <span class="dot" />
                计划正文
              </div>
            </template>
            <p
              v-for="(para, idx) in plan.plan_content"
              :key="idx"
              class="plan-paragraph"
            >
              {{ para }}
            </p>
          </el-card>

          <!-- 三项子计划 -->
          <el-row :gutter="20" class="sub-plan-row">
            <el-col :xs="24" :md="8">
              <el-card class="glass-card sub-card" shadow="never">
                <div class="sub-head">
                  <span class="sub-emoji">🥗</span>
                  <span class="sub-name">饮食建议</span>
                </div>
                <ul class="sub-list">
                  <li v-for="(item, i) in plan.diet_advice" :key="i">
                    <span class="li-dot" />{{ item }}
                  </li>
                </ul>
              </el-card>
            </el-col>

            <el-col :xs="24" :md="8">
              <el-card class="glass-card sub-card" shadow="never">
                <div class="sub-head">
                  <span class="sub-emoji">🏃</span>
                  <span class="sub-name">运动计划</span>
                </div>
                <ul class="sub-list">
                  <li v-for="(item, i) in plan.exercise_plan" :key="i">
                    <span class="li-dot" />{{ item }}
                  </li>
                </ul>
              </el-card>
            </el-col>

            <el-col :xs="24" :md="8">
              <el-card class="glass-card sub-card" shadow="never">
                <div class="sub-head">
                  <span class="sub-emoji">😴</span>
                  <span class="sub-name">睡眠计划</span>
                </div>
                <ul class="sub-list">
                  <li v-for="(item, i) in plan.sleep_plan" :key="i">
                    <span class="li-dot" />{{ item }}
                  </li>
                </ul>
              </el-card>
            </el-col>
          </el-row>
        </el-col>

        <!-- 右侧：任务列表 -->
        <el-col :xs="24" :lg="8">
          <el-card class="glass-card task-card" shadow="never">
            <template #header>
              <div class="card-title between">
                <span>
                  <span class="dot" />
                  今日任务清单
                </span>
                <span class="task-progress">
                  {{ completedCount }}/{{ tasks.length }} 已完成
                </span>
              </div>
            </template>

            <el-progress
              :percentage="progressPercent"
              :stroke-width="8"
              color="#4CAF50"
              class="task-bar"
            />

            <ul class="task-list">
              <li
                v-for="task in tasks"
                :key="task.id"
                class="task-item"
                :class="{ done: task.done }"
                @click="toggleTask(task)"
              >
                <span class="task-check" :class="{ checked: task.done }">
                  <el-icon v-if="task.done"><Check /></el-icon>
                </span>
                <div class="task-body">
                  <span class="task-name">{{ task.name }}</span>
                  <span class="task-time">{{ task.time }}</span>
                </div>
                <el-tag
                  size="small"
                  effect="dark"
                  :type="task.done ? 'success' : 'info'"
                  round
                >
                  {{ task.done ? '已完成' : '进行中' }}
                </el-tag>
              </li>
            </ul>
          </el-card>
        </el-col>
      </el-row>
    </template>

    <!-- ====== 空状态 ====== -->
    <el-card v-else class="glass-card empty-card" shadow="never">
      <div class="empty-state">
        <div class="empty-icon">
          <el-icon :size="46"><DocumentDelete /></el-icon>
        </div>
        <h2 class="empty-title">暂无健康计划</h2>
        <p class="empty-desc">
          您还没有生成任何健康计划。先去「数据录入」记录您的体重、血压、
          步数等健康指标，AI 将为您量身定制专属方案 🌱
        </p>
        <div class="empty-actions">
          <el-button type="primary" round class="empty-primary" :loading="generating" @click="regenerate">
            <el-icon><MagicStick /></el-icon>
            <span>{{ generating ? '正在生成…' : '立即生成计划' }}</span>
          </el-button>
          <el-button round class="empty-ghost" @click="goToEntry">前往数据录入</el-button>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import {
  Refresh,
  Check,
  DocumentDelete,
  MagicStick,
  Loading,
} from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { getHealthPlans, generateHealthPlan, updateTaskStatus } from '@/api/healthPlan'
import { formatChinaDateTime } from '@/utils/dateTime'

/* ==================== 响应式状态 ==================== */
const router = useRouter()
const loading = ref(true)       // 页面初始化加载
const generating = ref(false)   // 生成计划按钮 loading
const hasData = ref(false)
const plan = ref(null)
const tasks = ref([])

/* ==================== 计算属性 ==================== */
const completedCount = computed(() => tasks.value.filter((t) => t.done).length)
const progressPercent = computed(() =>
  tasks.value.length ? Math.round((completedCount.value / tasks.value.length) * 100) : 0,
)

/* ==================== 数据转换工具 ==================== */

/**
 * 将后端 plan_content 字符串拆分为段落数组（兼容字符串/数组两种返回格式）
 */
function normalizePlanContent(raw) {
  if (Array.isArray(raw)) return raw
  if (typeof raw === 'string') return raw.split('\n').filter((line) => line.trim())
  return []
}

/**
 * 将后端 tasks 数组转换为模板所需格式
 */
function transformTasks(rawTasks) {
  if (!Array.isArray(rawTasks)) return []
  return rawTasks.map((t) => ({
    id: t.id,
    name: t.task_name,
    type: t.task_type, // diet | exercise | sleep | other
    time: t.due_date || '',
    done: t.status === 'completed',
    _status: t.status, // 保留原始状态用于回滚
  }))
}

/**
 * 将后端返回的 plan 对象归一化为模板可直接渲染的结构
 */
function applyPlan(raw) {
  if (!raw) return

  plan.value = {
    id: raw.id,
    title: raw.title || '健康计划',
    summary: raw.summary || '',
    generated_at: formatChinaDateTime(raw.generated_at || raw.created_at),
    cycle: raw.cycle || '',
    plan_content: normalizePlanContent(raw.plan_content),
    diet_advice: raw.diet_advice || [],
    exercise_plan: raw.exercise_plan || [],
    sleep_plan: raw.sleep_plan || [],
    generation_source: raw.generation_source || 'unknown',
    source_label: {
      glm: 'AI 个性化方案',
      mock: 'Mock 演示方案',
      fallback: '基础规则方案',
    }[raw.generation_source] || '历史健康方案',
    degraded_reason: raw.degraded_reason || '',
    // 保留原始 tasks 引用，供 toggleTask 回写 status
    _rawTasks: raw.tasks || [],
  }

  tasks.value = transformTasks(raw.tasks)
}

/* ==================== API 交互 ==================== */

/** 页面初始化：获取已有计划列表 */
async function fetchPlan() {
  loading.value = true
  try {
    const res = await getHealthPlans()
    // 后端返回数组，取最新一条（第一条）
    const list = Array.isArray(res.data) ? res.data : (res.data?.items || [])
    if (Array.isArray(list) && list.length > 0) {
      applyPlan(list[0])
      hasData.value = true
    } else {
      plan.value = null
      tasks.value = []
      hasData.value = false
    }
  } catch {
    // 错误提示已由 axios 拦截器统一处理
    plan.value = null
    tasks.value = []
    hasData.value = false
  } finally {
    loading.value = false
  }
}

/** 勾选/取消勾选任务 → PATCH /health-plans/tasks/{task_id} */
async function toggleTask(task) {
  // 确定目标状态
  const currentDone = task.done   // 当前 UI 状态
  const targetStatus = currentDone ? 'pending' : 'completed'

  try {
    await updateTaskStatus(task.id, targetStatus)

    // 请求成功 → 更新 UI
    task.done = !currentDone
    task._status = targetStatus

    // 同步更新 plan._rawTasks 中的原始 status（保持数据一致性）
    if (plan.value?._rawTasks) {
      const srcTask = plan.value._rawTasks.find((t) => t.id === task.id)
      if (srcTask) srcTask.status = targetStatus
    }
  } catch {
    // 失败时不做回滚（axios 拦截器已提示错误），保持原有 UI 状态
  }
}

/** 重新生成 / 首次生成 */
async function regenerate() {
  generating.value = true
  try {
    const res = await generateHealthPlan()
    const data = res.data
    if (data) {
      applyPlan(data)
      hasData.value = true
      ElMessage.success('健康计划已生成')
    } else {
      ElMessage.warning('生成的健康计划为空，请确认已录入健康数据')
    }
  } catch {
    // axios 拦截器已统一提示 FastAPI 错误（如 400 “无健康数据”）
    // 此处不做二次提示，避免重复弹框
  } finally {
    generating.value = false
  }
}

function goToEntry() {
  router.push('/app/entry')
}

/* ==================== 生命周期 ==================== */
onMounted(() => {
  fetchPlan()
})
</script>

<style scoped>
.health-plan {
  color: #fff;
  padding-bottom: 8px;
}

/* ===== 免责声明 ===== */
.disclaimer {
  margin-bottom: 20px;
  border-radius: 14px;
  background: rgba(255, 193, 7, 0.08);
  border: 1px solid rgba(255, 193, 7, 0.28);
}
.disclaimer :deep(.el-alert__icon) {
  color: #ffc107;
}
.disclaimer-title {
  font-size: 14px;
  font-weight: 700;
  color: #ffd454;
}
.disclaimer-text {
  margin-top: 4px;
  font-size: 13px;
  line-height: 1.7;
  color: rgba(255, 255, 255, 0.7);
}
.disclaimer-text strong {
  color: #ffd454;
}

/* ===== 通用玻璃卡片 ===== */
.glass-card {
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 18px;
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  color: #fff;
  overflow: hidden;
  margin-bottom: 20px;
}
.glass-card :deep(.el-card__header) {
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  padding: 14px 18px;
}
.glass-card :deep(.el-card__body) {
  padding: 18px;
}
.card-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 600;
  color: rgba(255, 255, 255, 0.85);
  letter-spacing: 0.3px;
}
.card-title.between {
  justify-content: space-between;
}
.card-title .dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #4caf50;
  box-shadow: 0 0 10px rgba(76, 175, 80, 0.7);
  display: inline-block;
  margin-right: 6px;
}
.task-progress {
  font-size: 12px;
  color: #4caf50;
  font-weight: 600;
}

/* ===== Hero ===== */
.plan-hero :deep(.el-card__body) {
  padding: 24px;
}
.hero-head {
  display: flex;
  justify-content: space-between;
  gap: 24px;
  flex-wrap: wrap;
}
.hero-tag {
  background: rgba(76, 175, 80, 0.16);
  border: 1px solid rgba(76, 175, 80, 0.4);
  color: #7ed884;
  font-weight: 600;
}
.hero-tag.source-fallback {
  background: rgba(255, 193, 7, 0.14);
  border-color: rgba(255, 193, 7, 0.42);
  color: #ffd454;
}
.degraded-alert {
  margin-top: 14px;
  max-width: 660px;
  background: rgba(255, 193, 7, 0.08);
  border: 1px solid rgba(255, 193, 7, 0.24);
}
.hero-title {
  margin: 14px 0 8px;
  font-size: 26px;
  font-weight: 700;
  letter-spacing: 0.4px;
}
.hero-summary {
  margin: 0;
  max-width: 640px;
  font-size: 14px;
  line-height: 1.8;
  color: rgba(255, 255, 255, 0.62);
}
.hero-right {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 10px;
  min-width: 180px;
}
.hero-meta {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 2px;
}
.meta-label {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.45);
}
.meta-value {
  font-size: 14px;
  font-weight: 600;
  color: #fff;
}
.refresh-btn {
  margin-top: 6px;
  background: rgba(76, 175, 80, 0.14);
  border: 1px solid rgba(76, 175, 80, 0.4);
  color: #7ed884;
}
.refresh-btn:hover {
  background: rgba(76, 175, 80, 0.24);
  color: #fff;
}
.refresh-btn .el-icon {
  margin-right: 4px;
}

/* ===== 正文 ===== */
.plan-paragraph {
  margin: 0 0 14px;
  font-size: 14px;
  line-height: 1.85;
  color: rgba(255, 255, 255, 0.78);
}
.plan-paragraph:last-child {
  margin-bottom: 0;
}

/* ===== 子计划 ===== */
.sub-plan-row {
  margin-bottom: 0;
}
.sub-card :deep(.el-card__body) {
  padding: 18px;
}
.sub-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 14px;
  padding-bottom: 12px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}
.sub-emoji {
  font-size: 20px;
}
.sub-name {
  font-size: 15px;
  font-weight: 600;
}
.sub-list {
  list-style: none;
  margin: 0;
  padding: 0;
}
.sub-list li {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  font-size: 13px;
  line-height: 1.7;
  color: rgba(255, 255, 255, 0.72);
  margin-bottom: 10px;
}
.sub-list li:last-child {
  margin-bottom: 0;
}
.li-dot {
  margin-top: 7px;
  width: 5px;
  height: 5px;
  flex: none;
  border-radius: 50%;
  background: #4caf50;
}

/* ===== 任务列表 ===== */
.task-bar {
  margin-bottom: 16px;
}
.task-bar :deep(.el-progress__text) {
  color: rgba(255, 255, 255, 0.7) !important;
  font-size: 12px !important;
}
.task-list {
  list-style: none;
  margin: 0;
  padding: 0;
}
.task-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.06);
  margin-bottom: 10px;
  cursor: pointer;
  transition: all 0.2s ease;
}
.task-item:last-child {
  margin-bottom: 0;
}
.task-item:hover {
  background: rgba(255, 255, 255, 0.06);
  border-color: rgba(76, 175, 80, 0.3);
}
.task-item.done {
  opacity: 0.62;
}
.task-check {
  width: 22px;
  height: 22px;
  flex: none;
  border-radius: 50%;
  border: 2px solid rgba(255, 255, 255, 0.25);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 13px;
  transition: all 0.2s ease;
}
.task-check.checked {
  background: #4caf50;
  border-color: #4caf50;
  box-shadow: 0 0 10px rgba(76, 175, 80, 0.6);
}
.task-body {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}
.task-name {
  font-size: 13px;
  color: rgba(255, 255, 255, 0.85);
}
.task-item.done .task-name {
  text-decoration: line-through;
  color: rgba(255, 255, 255, 0.5);
}
.task-time {
  font-size: 11px;
  color: rgba(255, 255, 255, 0.4);
}

/* ===== 空状态 ===== */
.empty-card :deep(.el-card__body) {
  padding: 60px 24px;
}
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
}
.empty-icon {
  width: 96px;
  height: 96px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(76, 175, 80, 0.1);
  border: 1px solid rgba(76, 175, 80, 0.25);
  color: #4caf50;
  margin-bottom: 22px;
}
.empty-title {
  margin: 0 0 10px;
  font-size: 20px;
  font-weight: 700;
}
.empty-desc {
  margin: 0 0 26px;
  max-width: 420px;
  font-size: 14px;
  line-height: 1.8;
  color: rgba(255, 255, 255, 0.55);
}
.empty-actions {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  justify-content: center;
}
.empty-primary {
  background: #4caf50;
  border-color: #4caf50;
}
.empty-primary:hover {
  background: #5cc560;
  border-color: #5cc560;
}
.empty-primary .el-icon {
  margin-right: 4px;
}
.empty-ghost {
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.16);
  color: rgba(255, 255, 255, 0.8);
}
.empty-ghost:hover {
  border-color: #4caf50;
  color: #4caf50;
}
</style>
