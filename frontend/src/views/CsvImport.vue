<template>
  <div class="csv-page">
    <el-card class="glass-card" shadow="never">
      <template #header>
        <div class="card-title">
          <span class="dot" />
          CSV 批量导入
          <span class="subtitle">一次性导入多日健康记录</span>
        </div>
      </template>

      <!-- 上传区域 -->
      <el-upload
        ref="uploadRef"
        class="dark-upload"
        drag
        :auto-upload="false"
        :limit="1"
        accept=".csv"
        :on-change="handleChange"
        :on-remove="handleRemove"
        :on-exceed="handleExceed"
        :file-list="fileList"
      >
        <el-icon class="upload-icon"><UploadFilled /></el-icon>
        <div class="upload-text">
          将 CSV 文件拖到此处，或<em>点击上传</em>
        </div>
        <template #tip>
          <div class="upload-tip">
            请按格式上传 CSV 文件（仅支持 .csv 格式，单文件不超过 5MB）
          </div>
        </template>
      </el-upload>

      <!-- 操作按钮 -->
      <div class="actions">
        <el-button
          plain
          class="reset-btn"
          :disabled="importing"
          @click="resetAll"
        >
          清 空
        </el-button>
        <el-button
          class="import-btn"
          :loading="importing"
          :disabled="!fileList.length || importing"
          @click="startImport"
        >
          {{ importing ? '正在导入…' : '开始导入' }}
        </el-button>
      </div>

      <!-- 导入进度 -->
      <div v-if="importing" class="progress-wrap">
        <el-progress
          :percentage="progress"
          :stroke-width="10"
          :color="progressColor"
          :show-text="false"
        />
        <div class="progress-label">
          正在解析「{{ fileList[0]?.name }}」… {{ progress }}%
        </div>
      </div>

      <!-- 结果反馈 -->
      <div v-if="result" class="result-wrap">
        <div class="result-head">
          <el-icon class="result-icon success"><CircleCheckFilled /></el-icon>
          <div class="result-title">导入完成！</div>
          <div class="result-summary">
            成功录入
            <span class="num green">{{ result.success_count }}</span>
            条，失败
            <span class="num red">{{ result.failure_count }}</span>
            条
          </div>
        </div>

        <div v-if="parsedErrors.length" class="error-list">
          <div class="error-list-title">失败原因</div>
          <ul>
            <li
              v-for="(err, idx) in parsedErrors"
              :key="idx"
              class="error-item"
            >
              <el-icon class="err-icon"><WarningFilled /></el-icon>
              <span class="err-row" v-if="err.row">第 {{ err.row }} 行</span>
              <span class="err-msg">{{ err.message }}</span>
            </li>
          </ul>
        </div>

        <el-button
          link
          class="result-again"
          @click="resetAll"
        >
          <el-icon><RefreshRight /></el-icon>
          再导入一份
        </el-button>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import {
  UploadFilled,
  CircleCheckFilled,
  WarningFilled,
  RefreshRight,
} from '@element-plus/icons-vue'
import api from '@/api'

const uploadRef = ref(null)
const fileList = ref([])
const importing = ref(false)
const progress = ref(0)
const result = ref(null)

const progressColor = [{ color: '#4CAF50', percentage: 100 }]

/**
 * 解析后端返回的错误字符串数组为前端可渲染的对象格式。
 * 后端格式: ["第 3 行: 不支持的数据类型: xxx", ...]
 */
const parsedErrors = computed(() => {
  if (!result.value?.errors) return []
  return result.value.errors.map((raw) => {
    const str = String(raw)
    // 尝试提取行号: "第 N 行: 具体原因"
    const match = str.match(/^第\s*(\d+)\s*行[：:]\s*(.+)$/)
    if (match) {
      return { row: parseInt(match[1], 10), message: match[2] }
    }
    // 无法解析时直接作为消息展示
    return { row: null, message: str }
  })
})

/* ============ 文件选择 ============ */
function handleChange(file) {
  fileList.value = [file]
  result.value = null

  if (!/\.csv$/i.test(file.name)) {
    ElMessage.warning('仅支持 .csv 格式文件')
    fileList.value = []
    uploadRef.value?.clearFiles()
    return
  }
  if (file.size && file.size > 5 * 1024 * 1024) {
    ElMessage.warning('文件超过 5MB 限制')
    fileList.value = []
    uploadRef.value?.clearFiles()
  }
}

function handleRemove() {
  fileList.value = []
  result.value = null
}

function handleExceed(files) {
  uploadRef.value?.clearFiles()
  const f = files[0]
  uploadRef.value?.handleStart(f)
}

/* ============ 真实上传 ============ */
async function startImport() {
  if (!fileList.value.length) return

  importing.value = true
  progress.value = 10
  result.value = null

  try {
    const file = fileList.value[0].raw
    const formData = new FormData()
    formData.append('file', file)

    progress.value = 40
    const res = await api.post('/health-data/import', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    progress.value = 100

    const data = res.data
    result.value = {
      success_count: data?.success_count ?? 0,
      failure_count: data?.failure_count ?? 0,
      errors: data?.errors || [],
    }

    const failed = result.value.failure_count
    if (failed > 0) {
      ElMessage.warning(`导入完成：成功 ${result.value.success_count} 条，失败 ${failed} 条`)
    } else {
      ElMessage.success(`成功导入 ${result.value.success_count} 条记录！`)
    }
  } catch {
    // 错误由拦截器处理
    progress.value = 0
  } finally {
    importing.value = false
  }
}

/* ============ 其它 ============ */
function resetAll() {
  uploadRef.value?.clearFiles()
  fileList.value = []
  result.value = null
  progress.value = 0
}

</script>

<style scoped>
/* ============ 容器 ============ */
.csv-page {
  display: flex;
  justify-content: center;
  padding: 12px 0 24px;
}

.glass-card {
  width: 100%;
  max-width: 600px;
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 18px;
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.45);
  color: #fff;
  overflow: hidden;
}

.glass-card :deep(.el-card__header) {
  padding: 18px 22px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}

.glass-card :deep(.el-card__body) {
  padding: 24px 26px 18px;
}

.card-title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 16px;
  font-weight: 600;
  letter-spacing: 0.3px;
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

/* ============ 暗色上传 ============ */
.dark-upload :deep(.el-upload-dragger) {
  background: rgba(255, 255, 255, 0.03);
  border: 1.5px dashed rgba(255, 255, 255, 0.18);
  border-radius: 14px;
  padding: 38px 20px;
  transition: all 0.25s ease;
}

.dark-upload :deep(.el-upload-dragger:hover),
.dark-upload :deep(.el-upload-dragger.is-dragover) {
  border-color: #4CAF50;
  background: rgba(76, 175, 80, 0.08);
  box-shadow: 0 0 0 4px rgba(76, 175, 80, 0.12);
}

.upload-icon {
  font-size: 56px;
  color: #4CAF50;
  filter: drop-shadow(0 4px 14px rgba(76, 175, 80, 0.4));
}

.upload-text {
  margin-top: 12px;
  color: rgba(255, 255, 255, 0.75);
  font-size: 14px;
}

.upload-text em {
  color: #4CAF50;
  font-style: normal;
  font-weight: 600;
}

.upload-tip {
  margin-top: 10px;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.45);
  display: flex;
  align-items: center;
  gap: 4px;
  flex-wrap: wrap;
}

.tpl-link {
  color: #4CAF50;
  display: inline-flex;
  align-items: center;
  gap: 3px;
  cursor: pointer;
}

.tpl-link:hover {
  color: #7ED884;
}

/* 已选文件列表深色 */
.dark-upload :deep(.el-upload-list__item) {
  background: rgba(255, 255, 255, 0.04);
  border-radius: 8px;
  margin-top: 8px;
  color: rgba(255, 255, 255, 0.8);
  transition: background-color 0.2s ease;
}

.dark-upload :deep(.el-upload-list__item:hover) {
  background: rgba(255, 255, 255, 0.07);
}

.dark-upload :deep(.el-upload-list__item .el-icon) {
  color: rgba(255, 255, 255, 0.6);
}

/* ============ 操作区 ============ */
.actions {
  display: flex;
  justify-content: center;
  gap: 12px;
  margin-top: 22px;
}

.reset-btn {
  height: 40px;
  min-width: 110px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.14);
  color: rgba(255, 255, 255, 0.7);
}

.reset-btn:hover {
  background: rgba(255, 255, 255, 0.08);
  color: #fff;
  border-color: rgba(255, 255, 255, 0.28);
}

.import-btn {
  height: 40px;
  min-width: 160px;
  border-radius: 10px;
  font-weight: 700;
  letter-spacing: 3px;
  background: #4CAF50;
  border-color: #4CAF50;
  color: #fff;
  box-shadow: 0 10px 24px rgba(76, 175, 80, 0.35);
}

.import-btn:hover {
  background: #5cc560;
  border-color: #5cc560;
}

.import-btn.is-disabled,
.import-btn.is-disabled:hover {
  background: rgba(76, 175, 80, 0.25);
  border-color: rgba(76, 175, 80, 0.3);
  color: rgba(255, 255, 255, 0.55);
  box-shadow: none;
}

/* ============ 进度 ============ */
.progress-wrap {
  margin-top: 22px;
  padding: 16px 18px;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.06);
  border-radius: 12px;
}

.progress-wrap :deep(.el-progress-bar__outer) {
  background-color: rgba(255, 255, 255, 0.08) !important;
}

.progress-label {
  margin-top: 8px;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.6);
  letter-spacing: 0.2px;
}

/* ============ 结果反馈 ============ */
.result-wrap {
  margin-top: 24px;
  padding: 20px;
  background: rgba(76, 175, 80, 0.06);
  border: 1px solid rgba(76, 175, 80, 0.25);
  border-radius: 14px;
}

.result-head {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.result-icon {
  font-size: 26px;
}

.result-icon.success {
  color: #4CAF50;
  filter: drop-shadow(0 2px 8px rgba(76, 175, 80, 0.5));
}

.result-title {
  font-size: 16px;
  font-weight: 700;
  color: #fff;
}

.result-summary {
  margin-left: auto;
  font-size: 13px;
  color: rgba(255, 255, 255, 0.65);
}

.result-summary .num {
  font-size: 15px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  margin: 0 2px;
}

.result-summary .num.green { color: #4CAF50; }
.result-summary .num.red   { color: #F06292; }

.error-list {
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px dashed rgba(255, 255, 255, 0.1);
}

.error-list-title {
  font-size: 12px;
  letter-spacing: 0.4px;
  color: rgba(255, 255, 255, 0.5);
  margin-bottom: 8px;
}

.error-list ul {
  list-style: none;
  padding: 0;
  margin: 0;
}

.error-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  border-radius: 8px;
  background: rgba(240, 98, 146, 0.08);
  border: 1px solid rgba(240, 98, 146, 0.18);
  font-size: 13px;
  color: rgba(255, 255, 255, 0.85);
  margin-top: 6px;
}

.err-icon {
  color: #F06292;
  font-size: 16px;
  flex-shrink: 0;
}

.err-row {
  color: #F06292;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.err-msg {
  color: rgba(255, 255, 255, 0.78);
}

.result-again {
  margin-top: 14px;
  color: #4CAF50;
  font-size: 13px;
}

.result-again:hover {
  color: #7ED884;
}

.result-again .el-icon {
  margin-right: 4px;
}
</style>
