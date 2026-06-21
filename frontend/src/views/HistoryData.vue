<template>
  <div class="history-page">
    <el-card class="glass-card" shadow="never">
      <!-- 顶部工具栏 -->
      <div class="toolbar">
        <div class="title-wrap">
          <span class="dot" />
          <h2 class="title">历史记录</h2>
          <span class="subtitle">共 {{ total }} 条健康数据</span>
        </div>

        <div class="actions">
          <el-input
            v-model="keyword"
            placeholder="按指标类型筛选（体重/血压/心率等）"
            clearable
            class="search"
            @input="onSearch"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>

          <el-button class="export-btn" :icon="Download" @click="exportCSV">
            导出报表
          </el-button>
        </div>
      </div>

      <!-- 数据表格 -->
      <el-table
        :data="records"
        class="dark-table"
        stripe
        v-loading="loading"
        :header-cell-style="headerCellStyle"
        :row-style="rowStyle"
        :cell-style="cellStyle"
      >
        <el-table-column
          prop="record_time"
          label="记录时间"
          min-width="160"
          sortable
        />

        <el-table-column label="指标类型" min-width="140">
          <template #default="{ row }">
            <el-tag size="small" effect="dark" type="info">
              {{ metricLabel(row.data_type) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="数值" min-width="100" align="right">
          <template #default="{ row }">
            <span class="num">{{ row.value }}</span>
          </template>
        </el-table-column>

        <el-table-column label="单位" min-width="80">
          <template #default="{ row }">
            <span class="unit">{{ row.unit || metricUnit(row.data_type) }}</span>
          </template>
        </el-table-column>

        <el-table-column
          label="操作"
          width="150"
          fixed="right"
          align="center"
        >
          <template #default="{ row }">
            <el-button
              link
              size="small"
              class="op-btn op-edit"
              :icon="Edit"
              @click="openEdit(row)"
            >
              编辑
            </el-button>
            <el-button
              link
              size="small"
              class="op-btn op-del"
              :icon="Delete"
              @click="handleDelete(row)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>

        <template #empty>
          <div class="empty">暂无数据</div>
        </template>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-wrap">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[5, 10, 20]"
          layout="total, sizes, prev, pager, next, jumper"
          background
          class="dark-pagination"
          @current-change="fetchRecords"
          @size-change="fetchRecords"
        />
      </div>
    </el-card>

    <!-- ========== 编辑弹窗 ========== -->
    <el-dialog
      v-model="editVisible"
      title="编辑健康数据"
      width="420px"
      class="dark-dialog"
      destroy-on-close
      :close-on-click-modal="false"
    >
      <el-form
        ref="editFormRef"
        :model="editForm"
        :rules="editRules"
        label-position="top"
      >
        <el-form-item label="记录时间" prop="record_time">
          <el-date-picker
            v-model="editForm.record_time"
            type="datetime"
            placeholder="选择日期与时间"
            format="YYYY-MM-DD HH:mm:ss"
            value-format="YYYY-MM-DD HH:mm:ss"
            style="width: 100%"
          />
        </el-form-item>

        <el-form-item label="指标类型">
          <el-input
            :model-value="metricLabel(editForm.data_type)"
            style="width: 100%"
            disabled
          />
        </el-form-item>

        <el-form-item label="数值" prop="value">
          <el-input-number
            v-model="editForm.value"
            :min="0"
            :precision="1"
            controls-position="right"
            style="width: 100%"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="editVisible = false">取 消</el-button>
        <el-button type="primary" :loading="saving" @click="confirmEdit">
          确 认
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Download, Edit, Delete } from '@element-plus/icons-vue'
import api from '@/api'

/* ============ 指标映射 ============ */
const METRIC_LABELS = {
  weight: '体重',
  blood_pressure_systolic: '收缩压',
  blood_pressure_diastolic: '舒张压',
  heart_rate: '心率',
  sleep_hours: '睡眠时长',
  steps: '步数',
}

const METRIC_UNITS = {
  weight: 'kg',
  blood_pressure_systolic: 'mmHg',
  blood_pressure_diastolic: 'mmHg',
  heart_rate: 'bpm',
  sleep_hours: 'h',
  steps: '步',
}

function metricLabel(type) {
  return METRIC_LABELS[type] || type
}

function metricUnit(type) {
  return METRIC_UNITS[type] || ''
}

/* ============ 数据状态 ============ */
const records = ref([])
const loading = ref(false)
const total = ref(0)
const keyword = ref('')
const page = ref(1)
const pageSize = ref(5)

let searchTimer = null

/* ============ 获取列表 ============ */
async function fetchRecords() {
  loading.value = true
  try {
    const params = {
      skip: (page.value - 1) * pageSize.value,
      limit: pageSize.value,
    }
    if (keyword.value.trim()) {
      params.data_type = keyword.value.trim()
    }

    const res = await api.get('/health-data', { params })

    // 后端返回 { total, items } (HealthDataListResponse)
    records.value = res.data?.items || []
    total.value = res.data?.total || records.value.length
  } catch {
    records.value = []
  } finally {
    loading.value = false
  }
}

function onSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    page.value = 1
    fetchRecords()
  }, 300)
}

/* ============ CSV 导出 ============ */
async function exportCSV() {
  try {
    const res = await api.get('/health-data/export/csv', {
      responseType: 'blob',
    })
    const blob = new Blob([res.data], { type: 'text/csv;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = 'health_data_export.csv'
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)

    ElMessage.success('健康数据已导出')
  } catch {
    ElMessage.error('导出失败，请重试')
  }
}

/* ============ 删除 ============ */
async function handleDelete(row) {
  try {
    await ElMessageBox.confirm(
      `确定要删除「${row.record_time}」的这条记录吗？此操作不可恢复。`,
      '删除确认',
      {
        type: 'warning',
        confirmButtonText: '确认删除',
        cancelButtonText: '取消',
        customClass: 'dark-message-box',
        confirmButtonClass: 'el-button--danger',
      },
    )
    await api.delete(`/health-data/${row.id}`)
    ElMessage.success('记录已删除')
    fetchRecords()
  } catch {
    /* 用户取消 or API 错误 */
  }
}

/* ============ 编辑 ============ */
const editVisible = ref(false)
const saving = ref(false)
const editFormRef = ref(null)

const editForm = reactive({
  id: null,
  record_time: '',
  data_type: '',
  value: 0,
})

const editRules = {
  record_time: [{ required: true, message: '请选择记录时间', trigger: 'change' }],
  value: [{ required: true, message: '请输入数值', trigger: 'blur' }],
}

function openEdit(row) {
  editForm.id = row.id
  editForm.record_time = row.record_time
  editForm.data_type = row.data_type
  editForm.value = row.value
  editVisible.value = true
}

async function confirmEdit() {
  if (!editFormRef.value) return
  try {
    await editFormRef.value.validate()
    saving.value = true
    // HealthDataUpdate: 不允许修改 data_type，只发送可变字段
    await api.put(`/health-data/${editForm.id}`, {
      record_time: editForm.record_time,
      value: editForm.value,
      note: '前端手动编辑',
    })
    ElMessage.success('更新成功')
    editVisible.value = false
    fetchRecords()
  } catch {
    /* 校验失败 or API 错误 */
  } finally {
    saving.value = false
  }
}

/* ============ 表格样式 ============ */
const headerCellStyle = {
  background: 'rgba(255,255,255,0.04)',
  color: 'rgba(255,255,255,0.7)',
  fontWeight: '600',
  borderBottom: '1px solid rgba(255,255,255,0.08)',
}

const rowStyle = { background: 'transparent' }

const cellStyle = {
  borderBottom: '1px solid rgba(255,255,255,0.04)',
  color: 'rgba(255,255,255,0.85)',
}

/* ============ 初始化 ============ */
onMounted(() => {
  fetchRecords()
})
</script>

<style scoped>
/* ============ 卡片 ============ */
.history-page {
  width: 100%;
}

.glass-card {
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 18px;
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.45);
  color: #fff;
}

.glass-card :deep(.el-card__body) {
  padding: 18px 22px 14px;
}

/* ============ 顶部工具栏 ============ */
.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 18px;
  gap: 16px;
  flex-wrap: wrap;
}

.title-wrap {
  display: flex;
  align-items: center;
  gap: 10px;
}

.title-wrap .dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #4CAF50;
  box-shadow: 0 0 10px rgba(76, 175, 80, 0.7);
}

.title {
  margin: 0;
  font-size: 17px;
  font-weight: 600;
  letter-spacing: 0.3px;
}

.title-wrap .subtitle {
  margin-left: 4px;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.45);
}

.actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

/* 搜索框 */
.search {
  width: 220px;
}

.search :deep(.el-input__wrapper) {
  background-color: rgba(255, 255, 255, 0.06);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.12);
  border-radius: 10px;
}

.search :deep(.el-input__wrapper.is-focus) {
  background-color: rgba(76, 175, 80, 0.08);
  box-shadow: inset 0 0 0 1px #4CAF50;
}

.search :deep(.el-input__inner) {
  color: #fff;
}

.search :deep(.el-input__inner::placeholder) {
  color: rgba(255, 255, 255, 0.4);
}

.search :deep(.el-input__prefix-inner .el-icon) {
  color: rgba(255, 255, 255, 0.5);
}

/* 导出按钮 */
.export-btn {
  height: 34px;
  border-radius: 10px;
  background: rgba(76, 175, 80, 0.14);
  border: 1px solid rgba(76, 175, 80, 0.45);
  color: #4CAF50;
  font-weight: 600;
  letter-spacing: 0.4px;
  transition: all 0.2s ease;
}

.export-btn:hover {
  background: rgba(76, 175, 80, 0.22);
  color: #7ED884;
  border-color: #4CAF50;
}

/* ============ 暗色表格 ============ */
.dark-table {
  --el-table-bg-color: transparent;
  --el-table-tr-bg-color: transparent;
  --el-table-header-bg-color: transparent;
  --el-table-row-hover-bg-color: rgba(76, 175, 80, 0.08);
  --el-table-border-color: transparent;
  --el-table-text-color: rgba(255, 255, 255, 0.85);
  --el-table-header-text-color: rgba(255, 255, 255, 0.7);
  background: transparent;
}

.dark-table :deep(.el-table__inner-wrapper::before),
.dark-table :deep(.el-table__border-left-patch) {
  display: none;
}

.dark-table :deep(.el-table) {
  background: transparent;
}

.dark-table :deep(td.el-table__cell),
.dark-table :deep(th.el-table__cell) {
  background: transparent !important;
  border-bottom-color: rgba(255, 255, 255, 0.05);
}

.dark-table :deep(.el-table__row--striped td.el-table__cell) {
  background: rgba(255, 255, 255, 0.02) !important;
}

.dark-table :deep(.el-table__row:hover > td.el-table__cell) {
  background: rgba(76, 175, 80, 0.08) !important;
}

.dark-table :deep(.el-table__fixed-right),
.dark-table :deep(.el-table__fixed) {
  background: transparent;
}

.dark-table :deep(.el-table__fixed-right::before),
.dark-table :deep(.el-table__fixed::before) {
  display: none;
}

.dark-table :deep(.el-table__cell.is-sortable .caret-wrapper) {
  color: rgba(255, 255, 255, 0.5);
}

.num {
  font-variant-numeric: tabular-nums;
  color: rgba(255, 255, 255, 0.92);
  font-weight: 500;
}

.unit {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.45);
}

/* 操作按钮 */
.op-btn {
  font-size: 13px;
  padding: 0 6px;
}

.op-edit {
  color: #4CAF50;
}

.op-edit:hover {
  color: #7ED884;
}

.op-del {
  color: #F06292;
}

.op-del:hover {
  color: #ff8aa8;
}

.empty {
  padding: 32px 0;
  color: rgba(255, 255, 255, 0.4);
  font-size: 13px;
}

/* ============ 分页 ============ */
.pagination-wrap {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}

.dark-pagination {
  --el-pagination-bg-color: rgba(255, 255, 255, 0.04);
  --el-pagination-text-color: rgba(255, 255, 255, 0.7);
  --el-pagination-button-color: rgba(255, 255, 255, 0.7);
  --el-pagination-button-bg-color: rgba(255, 255, 255, 0.04);
  --el-pagination-button-disabled-color: rgba(255, 255, 255, 0.25);
  --el-pagination-button-disabled-bg-color: rgba(255, 255, 255, 0.02);
  --el-pagination-hover-color: #4CAF50;
  color: rgba(255, 255, 255, 0.7);
}

.dark-pagination :deep(.el-pagination__total),
.dark-pagination :deep(.el-pagination__jump),
.dark-pagination :deep(.el-pagination__sizes .el-select .el-input__wrapper) {
  color: rgba(255, 255, 255, 0.7);
}

.dark-pagination :deep(.el-pager li),
.dark-pagination :deep(.btn-prev),
.dark-pagination :deep(.btn-next) {
  background-color: rgba(255, 255, 255, 0.05) !important;
  color: rgba(255, 255, 255, 0.7) !important;
  border-radius: 8px;
}

.dark-pagination :deep(.el-pager li:hover),
.dark-pagination :deep(.btn-prev:hover),
.dark-pagination :deep(.btn-next:hover) {
  color: #4CAF50 !important;
}

.dark-pagination :deep(.el-pager li.is-active) {
  background-color: #4CAF50 !important;
  color: #fff !important;
}

.dark-pagination :deep(.el-input__wrapper) {
  background-color: rgba(255, 255, 255, 0.06);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.12);
}

.dark-pagination :deep(.el-input__inner) {
  color: #fff;
}

/* ============ 编辑弹窗深色适配 ============ */
.dark-dialog :deep(.el-dialog) {
  background: #1C1C1E;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 16px;
}

.dark-dialog :deep(.el-dialog__header) {
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}

.dark-dialog :deep(.el-dialog__title) {
  color: #fff;
}

.dark-dialog :deep(.el-dialog__body) {
  padding: 20px 22px;
}

.dark-dialog :deep(.el-form-item__label) {
  color: rgba(255, 255, 255, 0.78);
}

.dark-dialog :deep(.el-input__wrapper),
.dark-dialog :deep(.el-input-number .el-input__wrapper) {
  background-color: rgba(255, 255, 255, 0.06);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.12);
  border-radius: 10px;
}

.dark-dialog :deep(.el-input__inner) {
  color: #fff;
}

.dark-dialog :deep(.el-select .el-input__wrapper) {
  background-color: rgba(255, 255, 255, 0.06);
}

@media (max-width: 767px) {
  .glass-card :deep(.el-card__body) {
    padding: 14px 12px;
  }

  .toolbar,
  .actions {
    width: 100%;
    align-items: stretch;
  }

  .actions {
    flex-wrap: wrap;
  }

  .search {
    width: 100%;
  }

  .export-btn {
    width: 100%;
  }

  .pagination-wrap {
    justify-content: flex-start;
    overflow-x: auto;
    padding-bottom: 4px;
  }
}
</style>
