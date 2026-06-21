<template>
  <div class="dashboard">
    <!-- 欢迎语 -->
    <header class="welcome">
      <div>
        <h1 class="welcome-title">
          Today's Anchor，<span class="accent">欢迎回来</span>
        </h1>
        <p class="welcome-sub">
          坚持记录，是改变的开始。今天也是元气满满的一天 🌱
        </p>
      </div>
    </header>

    <el-card
      v-if="loading || insightLoading || insight"
      class="glass-card insight-summary-card"
      shadow="never"
    >
      <div class="insight-summary-head">
        <div>
          <div class="insight-kicker">
            <span class="ai-dot" />
            近 7 天 AI 健康总结
          </div>
          <el-skeleton v-if="insightLoading && !insight" :rows="2" animated />
          <p v-else class="insight-summary">
            {{ insight?.summary || '正在结合近期数据生成统一健康洞察…' }}
          </p>
        </div>
        <div class="insight-actions">
          <el-tag
            v-if="insight"
            class="source-tag"
            :type="insight.generation_source === 'fallback' ? 'warning' : 'success'"
            effect="plain"
            round
          >
            {{ insightSourceLabel }}
          </el-tag>
          <el-button
            round
            :loading="insightLoading"
            :disabled="!charts?.length"
            @click="fetchInsight(true)"
          >
            <el-icon><Refresh /></el-icon>
            重新分析
          </el-button>
        </div>
      </div>
      <div class="insight-note">
        AI 分析仅用于健康趋势参考，不构成诊断或医疗建议。
      </div>
    </el-card>

    <!-- 空状态 -->
    <div v-if="!loading && (!charts || charts.length === 0)" class="empty-state">
      <div class="empty-icon">📊</div>
      <div class="empty-title">暂无看板数据</div>
      <div class="empty-desc">录入健康数据后，这里将展示您的趋势图表</div>
    </div>

    <!-- 图表区域：根据 charts 字段动态渲染 -->
    <template v-else>
      <el-row :gutter="20" class="chart-row" v-for="(row, rowIdx) in chartRows" :key="rowIdx">
        <el-col
          v-for="chart in row"
          :key="chart._key"
          :xs="24"
          :lg="row.length > 1 ? 12 : 24"
        >
          <el-card class="glass-card" shadow="never">
            <template #header>
              <div class="card-title">
                <span class="dot" />
                {{ chart.label }}
                <span class="chart-unit">({{ chart.unit }})</span>
              </div>
            </template>
            <div :ref="(el) => setChartRef(chart._key, el)" class="chart" :class="{ 'chart-tall': row.length === 1 }" />
            <div class="metric-insight" :class="`status-${metricInsight(chart.data_type)?.status || 'loading'}`">
              <div class="metric-insight-head">
                <span class="metric-insight-title">
                  <span class="ai-dot small" />
                  AI 数据分析
                </span>
                <div v-if="metricInsight(chart.data_type)" class="metric-tags">
                  <el-tag size="small" effect="plain" round>
                    {{ trendLabel(metricInsight(chart.data_type).trend) }}
                  </el-tag>
                  <el-tag
                    size="small"
                    effect="plain"
                    round
                    :type="metricInsight(chart.data_type).status === 'attention' ? 'warning' : 'success'"
                  >
                    {{ statusLabel(metricInsight(chart.data_type).status) }}
                  </el-tag>
                </div>
              </div>
              <el-skeleton
                v-if="insightLoading && !metricInsight(chart.data_type)"
                :rows="1"
                animated
              />
              <p v-else>
                {{
                  metricInsight(chart.data_type)?.analysis
                    || '暂无该指标分析，请继续记录数据后重新分析。'
                }}
              </p>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import * as echarts from 'echarts'
import { Refresh } from '@element-plus/icons-vue'
import { generateDashboardInsight, getDashboard } from '@/api/dashboard'

defineOptions({ name: 'DashboardView' })

/* ============ 数据 ============ */
const charts = ref(null)
const loading = ref(true)
const insight = ref(null)
const insightLoading = ref(false)

const insightByType = computed(() => {
  const entries = (insight.value?.metrics || []).map((item) => [item.data_type, item])
  return Object.fromEntries(entries)
})

const insightSourceLabel = computed(() => ({
  glm: 'GLM AI 分析',
  mock: 'Mock AI 分析',
  fallback: '基础规则分析',
}[insight.value?.generation_source] || '健康分析'))

function metricInsight(dataType) {
  return insightByType.value[dataType]
}

function trendLabel(trend) {
  return {
    rising: '上升趋势',
    falling: '下降趋势',
    stable: '趋势平稳',
    unknown: '数据不足',
  }[trend] || '趋势未知'
}

function statusLabel(status) {
  return {
    stable: '保持观察',
    attention: '建议关注',
    insufficient: '继续记录',
  }[status] || '待分析'
}

/* ============ 图表实例管理 ============ */
const chartInstances = {}
let resizeObserver = null

function setChartRef(key, el) {
  if (!el) return
  if (!chartInstances[key]) {
    chartInstances[key] = echarts.init(el, null, { renderer: 'canvas' })
  }
  resizeObserver?.observe(el)
}

/* ============ 布局：图表两两一行 ============ */
const chartRows = computed(() => {
  if (!charts.value || charts.value.length === 0) return []
  const rows = []
  for (let i = 0; i < charts.value.length; i += 2) {
    rows.push(charts.value.slice(i, i + 2))
  }
  return rows
})

/* ============ 图表渲染 ============ */
const palette = {
  green: '#4CAF50',
  text: 'rgba(255, 255, 255, 0.78)',
  textDim: 'rgba(255, 255, 255, 0.45)',
  grid: 'rgba(255, 255, 255, 0.08)',
}

function baseGrid() {
  return { left: 40, right: 24, top: 36, bottom: 36, containLabel: true }
}

function baseAxisStyle() {
  return {
    axisLine: { lineStyle: { color: palette.grid } },
    axisTick: { show: false },
    axisLabel: { color: palette.textDim, fontSize: 12 },
    splitLine: { lineStyle: { color: palette.grid, type: 'dashed' } },
  }
}

function baseTooltip() {
  return {
    trigger: 'axis',
    backgroundColor: 'rgba(28,28,30,0.92)',
    borderColor: 'rgba(255,255,255,0.08)',
    textStyle: { color: '#fff', fontSize: 12 },
    axisPointer: { lineStyle: { color: 'rgba(76,175,80,0.5)' } },
  }
}

/**
 * 渲染单个图表 – 适配后端 DashboardChart schema:
 *   { data_type, label, unit, chart_type, series: [{date, value}] }
 */
function renderChart(chartConfig) {
  const instance = chartInstances[chartConfig._key]
  if (!instance) return
  instance.resize()

  const isBar = chartConfig.chart_type === 'bar'
  const points = chartConfig.series || []

  const xLabels = points.map((p) => p.date)
  const yValues = points.map((p) => p.value)

  const seriesOption = {
    name: chartConfig.label,
    type: isBar ? 'bar' : 'line',
    smooth: !isBar,
    symbol: 'circle',
    symbolSize: 7,
    data: yValues,
    lineStyle: isBar ? undefined : { width: 3, color: palette.green },
    itemStyle: isBar
      ? {
          borderRadius: [8, 8, 0, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: '#5CC560' },
            { offset: 1, color: 'rgba(76,175,80,0.25)' },
          ]),
        }
      : {
          color: palette.green,
          borderColor: '#1C1C1E',
          borderWidth: 2,
        },
    areaStyle: isBar
      ? undefined
      : {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(76,175,80,0.45)' },
            { offset: 1, color: 'rgba(76,175,80,0.02)' },
          ]),
        },
    barWidth: isBar ? '46%' : undefined,
    emphasis: isBar
      ? {
          itemStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: '#7ED884' },
              { offset: 1, color: 'rgba(76,175,80,0.4)' },
            ]),
          },
        }
      : undefined,
  }

  instance.setOption(
    {
      tooltip: baseTooltip(),
      grid: baseGrid(),
      xAxis: {
        type: 'category',
        data: xLabels,
        ...baseAxisStyle(),
      },
      yAxis: {
        type: 'value',
        scale: true,
        name: chartConfig.unit || '',
        nameTextStyle: { color: palette.textDim, fontSize: 11 },
        ...baseAxisStyle(),
      },
      series: [seriesOption],
    },
    true,
  )
}

function renderAllCharts() {
  if (!charts.value) return
  charts.value.forEach((c) => renderChart(c))
}

async function waitForLayout() {
  await nextTick()
  await new Promise((resolve) => requestAnimationFrame(resolve))
  await new Promise((resolve) => requestAnimationFrame(resolve))
}

/* ============ 响应式 ============ */
function handleResize() {
  Object.values(chartInstances).forEach((inst) => inst.resize?.())
}

/* ============ 加载 ============ */
async function fetchDashboard() {
  loading.value = true
  try {
    const res = await getDashboard(7)
    const data = res.data

    // 图表数据：给每个图表分配唯一 key
    const rawCharts = data?.charts || []
    charts.value = rawCharts.map((c, i) => ({ ...c, _key: `chart_${i}` }))

    await waitForLayout()
    renderAllCharts()
    if (charts.value.length > 0) {
      await fetchInsight(false)
    }
  } catch {
    charts.value = []
  } finally {
    loading.value = false
  }
}

async function fetchInsight(force = false) {
  if (!charts.value?.length || insightLoading.value) return
  insightLoading.value = true
  try {
    const res = await generateDashboardInsight(7, force)
    insight.value = res.data
  } catch {
    if (!insight.value) {
      insight.value = null
    }
  } finally {
    insightLoading.value = false
  }
}

/* ============ 生命周期 ============ */
onMounted(() => {
  resizeObserver = new ResizeObserver(handleResize)
  fetchDashboard()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  resizeObserver?.disconnect()
  Object.values(chartInstances).forEach((inst) => inst.dispose?.())
})
</script>

<style scoped>
.dashboard {
  color: #fff;
}

/* ===== 欢迎区 ===== */
.welcome {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  margin-bottom: 22px;
  flex-wrap: wrap;
}

.welcome-title {
  margin: 0;
  font-size: 26px;
  font-weight: 700;
  letter-spacing: 0.4px;
}

.welcome-title .accent {
  color: #4CAF50;
}

.welcome-sub {
  margin: 8px 0 0;
  color: rgba(255, 255, 255, 0.55);
  font-size: 14px;
}

.quick-stats {
  display: flex;
  gap: 14px;
}

.stat {
  min-width: 110px;
  padding: 14px 18px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.08);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.stat-label {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.5);
  letter-spacing: 0.4px;
}

.stat-value {
  font-size: 24px;
  font-weight: 700;
  color: #fff;
}

.stat-value.accent {
  color: #4CAF50;
}

.stat-value small {
  font-size: 13px;
  font-weight: 500;
  color: rgba(255, 255, 255, 0.45);
  margin-left: 3px;
}

.insight-summary-card {
  margin-bottom: 20px;
  border-color: rgba(76, 175, 80, 0.24);
  background:
    linear-gradient(135deg, rgba(76, 175, 80, 0.12), rgba(255, 255, 255, 0.035));
}

.insight-summary-card :deep(.el-card__body) {
  padding: 20px 22px;
}

.insight-summary-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20px;
}

.insight-kicker,
.metric-insight-title {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #8ce493;
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 0.4px;
}

.ai-dot {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: #4caf50;
  box-shadow: 0 0 12px rgba(76, 175, 80, 0.9);
}

.ai-dot.small {
  width: 7px;
  height: 7px;
}

.insight-summary {
  max-width: 880px;
  margin: 10px 0 0;
  color: rgba(255, 255, 255, 0.86);
  font-size: 16px;
  line-height: 1.8;
}

.insight-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: none;
}

.source-tag {
  background: rgba(76, 175, 80, 0.08);
}

.insight-note {
  margin-top: 12px;
  color: rgba(255, 255, 255, 0.4);
  font-size: 12px;
}

/* ===== 空状态 ===== */
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 80px 20px;
  text-align: center;
}

.empty-icon {
  font-size: 56px;
  margin-bottom: 16px;
  filter: grayscale(0.3);
}

.empty-title {
  font-size: 18px;
  font-weight: 600;
  color: rgba(255, 255, 255, 0.55);
  margin-bottom: 8px;
}

.empty-desc {
  font-size: 13px;
  color: rgba(255, 255, 255, 0.35);
}

/* ===== 卡片 ===== */
.chart-row {
  margin-bottom: 20px;
}

.glass-card {
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 18px;
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  color: #fff;
  overflow: hidden;
}

.glass-card :deep(.el-card__header) {
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  padding: 14px 18px;
}

.glass-card :deep(.el-card__body) {
  padding: 14px 14px 18px;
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

.card-title .dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #4CAF50;
  box-shadow: 0 0 10px rgba(76, 175, 80, 0.7);
}

.chart-unit {
  font-size: 12px;
  font-weight: 400;
  color: rgba(255, 255, 255, 0.4);
}

.chart {
  width: 100%;
  height: 280px;
}

.chart.chart-tall {
  height: 320px;
}

.metric-insight {
  margin: 4px 8px 0;
  padding: 14px 16px;
  border: 1px solid rgba(76, 175, 80, 0.16);
  border-radius: 12px;
  background: rgba(76, 175, 80, 0.06);
}

.metric-insight.status-attention {
  border-color: rgba(255, 193, 7, 0.28);
  background: rgba(255, 193, 7, 0.07);
}

.metric-insight.status-attention .metric-insight-title {
  color: #ffd454;
}

.metric-insight-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.metric-tags {
  display: flex;
  gap: 6px;
}

.metric-insight p {
  margin: 9px 0 0;
  color: rgba(255, 255, 255, 0.7);
  font-size: 13px;
  line-height: 1.75;
}

@media (max-width: 767px) {
  .insight-summary-head,
  .metric-insight-head {
    align-items: stretch;
    flex-direction: column;
  }

  .insight-actions {
    justify-content: space-between;
  }
}
</style>
