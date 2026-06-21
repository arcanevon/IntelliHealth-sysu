import { ref, watch } from 'vue'

/** 字体大小偏好管理（非 Pinia，轻量响应式模块）
 *  - 标准/大字体两档
 *  - 持久化到 localStorage（key: 'font_size_preference'）
 *  - 只影响字体、行距等可读性相关属性，不改变布局尺寸
 */

const FONT_SIZE_KEY = 'font_size_preference'
const VALID_SIZES = ['normal', 'large']

const fontSize = ref(getInitialSize())

// 同步到 DOM（全局 CSS 自定义属性）
export function applyFontSize(size) {
  document.documentElement.setAttribute('data-font-size', size)
}

// 初始读取
function getInitialSize() {
  try {
    const saved = localStorage.getItem(FONT_SIZE_KEY)
    if (VALID_SIZES.includes(saved)) return saved
  } catch {
    /* localStorage 不可用时忽略 */
  }
  return 'normal'
}

// 持久化并应用
watch(fontSize, (val) => {
  try {
    localStorage.setItem(FONT_SIZE_KEY, val)
  } catch {
    /* 忽略 */
  }
  applyFontSize(val)
}, { immediate: true })

export function useFontSize() {
  function toggle() {
    fontSize.value = fontSize.value === 'normal' ? 'large' : 'normal'
  }

  return { fontSize, toggle }
}
