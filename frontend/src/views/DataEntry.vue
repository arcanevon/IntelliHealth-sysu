<template>
  <div class="entry-page">
    <el-card class="glass-card entry-card" shadow="never">
      <template #header>
        <div class="card-title">
          <span class="dot" />
          数据录入
          <span class="subtitle">记录今天的身体状态</span>
        </div>
      </template>

      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-position="top"
        class="entry-form"
      >
        <el-form-item label="记录时间" prop="recordTime" required>
          <el-date-picker
            v-model="form.recordTime"
            type="datetime"
            placeholder="选择日期与时间"
            format="YYYY-MM-DD HH:mm"
            value-format="YYYY-MM-DD HH:mm:ss"
            style="width: 100%"
          />
        </el-form-item>

        <el-form-item label="体重 (kg)" prop="weight" required>
          <el-input-number
            v-model="form.weight"
            :min="20"
            :max="300"
            :step="0.1"
            :precision="1"
            controls-position="right"
            style="width: 100%"
          />
        </el-form-item>

        <el-form-item label="血压 (mmHg)" required>
          <div class="bp-row">
            <el-form-item prop="systolic" class="bp-item">
              <el-input-number
                v-model="form.systolic"
                :min="60"
                :max="260"
                :step="1"
                controls-position="right"
                placeholder="收缩压"
                style="width: 100%"
              />
              <span class="bp-tag">收缩压</span>
            </el-form-item>

            <span class="bp-sep">/</span>

            <el-form-item prop="diastolic" class="bp-item">
              <el-input-number
                v-model="form.diastolic"
                :min="40"
                :max="180"
                :step="1"
                controls-position="right"
                placeholder="舒张压"
                style="width: 100%"
              />
              <span class="bp-tag">舒张压</span>
            </el-form-item>
          </div>
        </el-form-item>

        <el-form-item label="心率 (bpm)" prop="heartRate" required>
          <el-input-number
            v-model="form.heartRate"
            :min="30"
            :max="220"
            :step="1"
            controls-position="right"
            style="width: 100%"
          />
        </el-form-item>

        <el-form-item label="睡眠时长 (h)" prop="sleepHours" required>
          <el-input-number
            v-model="form.sleepHours"
            :min="0"
            :max="24"
            :step="0.5"
            :precision="1"
            controls-position="right"
            style="width: 100%"
          />
        </el-form-item>

        <el-form-item label="每日步数" prop="steps" required>
          <el-input-number
            v-model="form.steps"
            :min="0"
            :max="100000"
            :step="100"
            controls-position="right"
            style="width: 100%"
          />
        </el-form-item>

        <el-form-item class="actions">
          <el-button
            type="primary"
            size="large"
            class="save-btn"
            :loading="saving"
            @click="handleSave"
          >
            保 存 记 录
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'

const formRef = ref(null)
const saving = ref(false)

function defaultForm() {
  return {
    recordTime: new Date(),
    weight: 65.0,
    systolic: 120,
    diastolic: 80,
    heartRate: 72,
    sleepHours: 7.5,
    steps: 8000,
  }
}

const form = reactive(defaultForm())

const rules = {
  recordTime: [{ required: true, message: '请选择记录时间', trigger: 'change' }],
  weight:     [{ required: true, message: '请输入体重', trigger: 'blur', type: 'number' }],
  systolic:   [{ required: true, message: '请输入收缩压', trigger: 'blur', type: 'number' }],
  diastolic:  [{ required: true, message: '请输入舒张压', trigger: 'blur', type: 'number' }],
  heartRate:  [{ required: true, message: '请输入心率', trigger: 'blur', type: 'number' }],
  sleepHours: [{ required: true, message: '请输入睡眠时长', trigger: 'blur', type: 'number' }],
  steps:      [{ required: true, message: '请输入每日步数', trigger: 'blur', type: 'number' }],
}

/* 表单字段 → 后端 HealthDataCreate schema 映射 */
const METRIC_MAP = [
  { key: 'weight',     data_type: 'weight',                     unit: 'kg' },
  { key: 'systolic',   data_type: 'blood_pressure_systolic',    unit: 'mmHg' },
  { key: 'diastolic',  data_type: 'blood_pressure_diastolic',   unit: 'mmHg' },
  { key: 'heartRate',  data_type: 'heart_rate',                 unit: 'bpm' },
  { key: 'sleepHours', data_type: 'sleep_hours',                unit: 'h' },
  { key: 'steps',      data_type: 'steps',                      unit: '步' },
]

async function handleSave() {
  if (!formRef.value) return
  try {
    await formRef.value.validate()
    saving.value = true

    const recordTime = typeof form.recordTime === 'string'
      ? form.recordTime
      : form.recordTime.toISOString()

    const records = METRIC_MAP.map(({ key, data_type, unit }) => ({
        data_type,
        value: form[key],
        unit,
        record_time: recordTime,
        note: '前端手动录入',
    }))
    await api.post('/health-data/batch', { records })

    ElMessage.success('健康数据记录成功！')
    formRef.value.resetFields()
    Object.assign(form, defaultForm())
  } catch {
    // 错误由 axios 拦截器统一提示；批量接口保证不会只保存部分指标。
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.entry-page {
  display: flex;
  justify-content: center;
  padding: 12px 0 24px;
}

/* ============ 玻璃态卡片 ============ */
.glass-card.entry-card {
  width: 100%;
  max-width: 600px;
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 18px;
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  color: #fff;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.45);
  overflow: hidden;
}

.glass-card :deep(.el-card__header) {
  padding: 18px 22px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}

.glass-card :deep(.el-card__body) {
  padding: 22px 26px 8px;
}

.card-title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 16px;
  font-weight: 600;
  letter-spacing: 0.3px;
  color: rgba(255, 255, 255, 0.9);
}

.card-title .dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #4CAF50;
  box-shadow: 0 0 10px rgba(76, 175, 80, 0.7);
}

.card-title .subtitle {
  margin-left: 6px;
  font-size: 12px;
  font-weight: 400;
  color: rgba(255, 255, 255, 0.45);
}

/* ============ 表单深色适配 ============ */
.entry-form :deep(.el-form-item__label) {
  color: rgba(255, 255, 255, 0.78);
  font-size: 13px;
  letter-spacing: 0.3px;
  padding-bottom: 6px;
}

.entry-form :deep(.el-form-item) {
  margin-bottom: 18px;
}

/* 输入框 */
.entry-form :deep(.el-input__wrapper),
.entry-form :deep(.el-input-number .el-input__wrapper) {
  background-color: rgba(255, 255, 255, 0.06);
  border-radius: 10px;
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.12);
  transition: box-shadow 0.2s ease, background-color 0.2s ease;
}

.entry-form :deep(.el-input__wrapper:hover),
.entry-form :deep(.el-input-number .el-input__wrapper:hover) {
  background-color: rgba(255, 255, 255, 0.09);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.22);
}

.entry-form :deep(.el-input__wrapper.is-focus),
.entry-form :deep(.el-input-number.is-focus .el-input__wrapper) {
  background-color: rgba(76, 175, 80, 0.08);
  box-shadow: inset 0 0 0 1px #4CAF50;
}

.entry-form :deep(.el-input__inner) {
  color: #fff;
  caret-color: #4CAF50;
}

.entry-form :deep(.el-input__inner::placeholder) {
  color: rgba(255, 255, 255, 0.4);
}

.entry-form :deep(.el-input__prefix-inner .el-icon),
.entry-form :deep(.el-input__suffix-inner .el-icon) {
  color: rgba(255, 255, 255, 0.55);
}

/* el-input-number 上下按钮 */
.entry-form :deep(.el-input-number__increase),
.entry-form :deep(.el-input-number__decrease) {
  background-color: rgba(255, 255, 255, 0.05);
  color: rgba(255, 255, 255, 0.7);
  border-color: rgba(255, 255, 255, 0.12);
}

.entry-form :deep(.el-input-number__increase:hover),
.entry-form :deep(.el-input-number__decrease:hover) {
  color: #4CAF50;
}

/* ============ 血压一行两个 ============ */
.bp-row {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
}

.bp-item {
  flex: 1;
  margin-bottom: 0 !important;
  position: relative;
}

.bp-item :deep(.el-form-item__content) {
  flex-direction: column;
  align-items: stretch;
}

.bp-tag {
  margin-top: 4px;
  font-size: 11px;
  color: rgba(255, 255, 255, 0.4);
  letter-spacing: 0.3px;
}

.bp-sep {
  font-size: 20px;
  color: rgba(255, 255, 255, 0.3);
  margin-top: -16px;
  user-select: none;
}

/* ============ 保存按钮 ============ */
.actions {
  margin-top: 6px;
}

.actions :deep(.el-form-item__content) {
  justify-content: center;
}

.save-btn {
  width: 100%;
  height: 44px;
  font-size: 15px;
  font-weight: 700;
  letter-spacing: 4px;
  border-radius: 12px;
  --el-button-bg-color: #4CAF50;
  --el-button-border-color: #4CAF50;
  --el-button-hover-bg-color: #5cc560;
  --el-button-hover-border-color: #5cc560;
  --el-button-active-bg-color: #3f9943;
  --el-button-active-border-color: #3f9943;
  box-shadow: 0 10px 24px rgba(76, 175, 80, 0.35);
}
</style>
