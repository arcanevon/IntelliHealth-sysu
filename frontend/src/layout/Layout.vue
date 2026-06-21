<template>
  <el-container class="app-layout">
    <!-- 侧边栏 -->
    <el-aside class="app-aside">
      <div class="brand">
        <span class="brand-dot" />
        <span class="brand-name">IntelliHealth</span>
      </div>

      <el-menu
        :default-active="activeMenu"
        class="side-menu"
        background-color="transparent"
        text-color="rgba(255,255,255,0.72)"
        active-text-color="#4CAF50"
        router
        @select="handleMenuSelect"
      >
        <el-menu-item
          v-for="item in menuItems"
          :key="item.path"
          :index="item.path"
        >
          <el-icon><component :is="item.icon" /></el-icon>
          <span>{{ item.title }}</span>
        </el-menu-item>
      </el-menu>

      <div class="aside-footer">
        <el-button
          link
          class="logout-btn"
          @click="handleLogout"
        >
          <el-icon><SwitchButton /></el-icon>
          <span>退出登录</span>
        </el-button>
      </div>
    </el-aside>

    <!-- 主内容 -->
    <el-container class="app-main-wrap">
      <el-header class="app-header">
        <div class="header-left">
          <el-button
            class="mobile-menu-btn"
            text
            aria-label="打开导航菜单"
            @click="mobileNavOpen = true"
          >
            <el-icon><Menu /></el-icon>
          </el-button>
          <div class="header-title">{{ currentTitle }}</div>
        </div>
        <div class="header-right">
          <el-tooltip
            :content="fontSize === 'large' ? '切换为标准字体' : '切换为大字体'"
            placement="bottom"
          >
            <el-button
              class="font-toggle"
              :class="{ active: fontSize === 'large' }"
              text
              :aria-pressed="fontSize === 'large'"
              @click="toggleFontSize"
            >
              {{ fontSize === 'large' ? 'Aa 标准' : 'Aa 大字' }}
            </el-button>
          </el-tooltip>
          <el-button
            class="profile-btn"
            text
            aria-label="编辑个人资料"
            @click="openProfileDialog"
          >
            <el-icon><User /></el-icon>
            <span>个人资料</span>
          </el-button>
          <span class="today">{{ today }}</span>
        </div>
      </el-header>

      <el-main class="app-main">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </el-main>
    </el-container>

    <el-drawer
      v-model="mobileNavOpen"
      class="mobile-nav-drawer"
      direction="ltr"
      size="78%"
      :with-header="false"
    >
      <div class="mobile-brand">
        <span class="brand-dot" />
        <span class="brand-name">IntelliHealth</span>
      </div>
      <el-menu
        :default-active="activeMenu"
        class="mobile-menu"
        background-color="transparent"
        text-color="rgba(255,255,255,0.72)"
        active-text-color="#4CAF50"
        router
        @select="handleMenuSelect"
      >
        <el-menu-item
          v-for="item in menuItems"
          :key="item.path"
          :index="item.path"
        >
          <el-icon><component :is="item.icon" /></el-icon>
          <span>{{ item.title }}</span>
        </el-menu-item>
      </el-menu>
      <el-button link class="mobile-logout" @click="handleLogout">
        <el-icon><SwitchButton /></el-icon>
        <span>退出登录</span>
      </el-button>
    </el-drawer>

    <el-dialog
      v-model="profileDialogOpen"
      class="profile-dialog"
      title="个人资料"
      width="min(520px, 92vw)"
      :close-on-click-modal="false"
    >
      <el-alert
        class="profile-hint"
        type="info"
        :closable="false"
        show-icon
        title="年龄、性别等资料会用于下一次 AI 问答和健康计划生成。"
      />
      <el-form
        v-loading="profileLoading"
        :model="profileForm"
        label-position="top"
      >
        <el-form-item label="姓名">
          <el-input
            v-model="profileForm.full_name"
            maxlength="64"
            placeholder="请输入姓名或称呼"
          />
        </el-form-item>
        <el-row :gutter="16">
          <el-col :xs="24" :sm="12">
            <el-form-item label="性别">
              <el-select
                v-model="profileForm.gender"
                clearable
                placeholder="请选择"
                style="width: 100%"
              >
                <el-option label="男" value="男" />
                <el-option label="女" value="女" />
                <el-option label="其他" value="其他" />
                <el-option label="不透露" value="不透露" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :xs="24" :sm="12">
            <el-form-item label="年龄">
              <el-input-number
                v-model="profileForm.age"
                :min="1"
                :max="120"
                controls-position="right"
                placeholder="请输入年龄"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="身高（cm）">
          <el-input-number
            v-model="profileForm.height_cm"
            :min="50"
            :max="250"
            :precision="1"
            controls-position="right"
            placeholder="请输入身高"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="病史备注">
          <el-input
            v-model="profileForm.medical_notes"
            type="textarea"
            :rows="3"
            maxlength="500"
            show-word-limit
            placeholder="可填写慢性病、过敏史等；没有可留空"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="profileDialogOpen = false">取消</el-button>
        <el-button
          type="primary"
          :loading="profileSaving"
          :disabled="profileLoading"
          @click="saveProfile"
        >
          保存资料
        </el-button>
      </template>
    </el-dialog>
  </el-container>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  DataLine,
  EditPen,
  Histogram,
  Upload,
  SwitchButton,
  Calendar,
  ChatDotRound,
  ChatLineSquare,
  Menu,
  User,
} from '@element-plus/icons-vue'
import { useFontSize } from '@/stores/fontSize'
import { getCurrentUser, updateCurrentUser } from '@/api/user'

defineOptions({
  name: 'AppLayout',
})

const route = useRoute()
const router = useRouter()
const { fontSize, toggle: toggleFontSize } = useFontSize()
const mobileNavOpen = ref(false)
const profileDialogOpen = ref(false)
const profileLoading = ref(false)
const profileSaving = ref(false)
const profileForm = reactive({
  full_name: '',
  gender: null,
  age: null,
  height_cm: null,
  medical_notes: '',
})

const menuItems = [
  { path: '/app/dashboard', title: '健康看板', icon: DataLine },
  { path: '/app/entry',     title: '数据录入', icon: EditPen },
  { path: '/app/history',   title: '历史数据', icon: Histogram },
  { path: '/app/import',    title: 'CSV 导入', icon: Upload },
  { path: '/app/plan',         title: '健康计划', icon: Calendar },
  { path: '/app/chat',         title: 'AI 问答',  icon: ChatDotRound },
  { path: '/app/chat-history', title: '对话历史', icon: ChatLineSquare },
]

const activeMenu = computed(() => route.path)
const currentTitle = computed(
  () => menuItems.find(m => m.path === route.path)?.title || '健康看板'
)

const today = new Date().toLocaleDateString('zh-CN', {
  year: 'numeric',
  month: 'long',
  day: 'numeric',
  weekday: 'long',
})

function handleLogout() {
  mobileNavOpen.value = false
  localStorage.removeItem('access_token')
  router.push('/')
}

function handleMenuSelect() {
  mobileNavOpen.value = false
}

function applyProfile(user) {
  profileForm.full_name = user?.full_name || ''
  profileForm.gender = user?.gender || null
  profileForm.age = user?.age ?? null
  profileForm.height_cm = user?.height_cm ?? null
  profileForm.medical_notes = user?.medical_notes || ''
}

async function openProfileDialog() {
  profileDialogOpen.value = true
  profileLoading.value = true
  try {
    const res = await getCurrentUser()
    applyProfile(res.data)
  } catch {
    profileDialogOpen.value = false
  } finally {
    profileLoading.value = false
  }
}

async function saveProfile() {
  profileSaving.value = true
  try {
    const payload = {
      full_name: profileForm.full_name.trim() || null,
      gender: profileForm.gender || null,
      age: profileForm.age,
      height_cm: profileForm.height_cm,
      medical_notes: profileForm.medical_notes.trim() || null,
    }
    const res = await updateCurrentUser(payload)
    applyProfile(res.data)
    profileDialogOpen.value = false
    ElMessage.success('个人资料已更新；请重新生成健康计划以应用新资料')
  } finally {
    profileSaving.value = false
  }
}
</script>

<style scoped>
.app-layout {
  width: 100vw;
  height: 100vh;
  overflow: hidden;
  background: #1C1C1E;
  background-image:
    radial-gradient(circle at 10% 0%, rgba(76, 175, 80, 0.10) 0%, transparent 40%),
    radial-gradient(circle at 90% 100%, rgba(76, 175, 80, 0.06) 0%, transparent 45%);
  color: #fff;
  font-family: 'Inter', 'Helvetica Neue', Arial, sans-serif;
}

/* ============ 侧边栏 ============ */
.app-aside {
  display: flex;
  width: 220px;
  flex: 0 0 220px;
  flex-direction: column;
  padding: 22px 14px 18px;
  background: rgba(255, 255, 255, 0.04);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border-right: 1px solid rgba(255, 255, 255, 0.06);
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 4px 10px 22px;
}

.brand-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: #4CAF50;
  box-shadow: 0 0 14px rgba(76, 175, 80, 0.7);
}

.brand-name {
  font-size: 18px;
  font-weight: 700;
  letter-spacing: 0.3px;
}

.side-menu {
  flex: 1;
  border-right: none;
}

.side-menu :deep(.el-menu-item) {
  height: 46px;
  line-height: 46px;
  border-radius: 10px;
  margin-bottom: 6px;
  padding-left: 14px !important;
  transition: background-color 0.2s ease, color 0.2s ease;
}

.side-menu :deep(.el-menu-item:hover) {
  background-color: rgba(255, 255, 255, 0.06) !important;
  color: #fff !important;
}

.side-menu :deep(.el-menu-item.is-active) {
  background-color: rgba(76, 175, 80, 0.14) !important;
  color: #4CAF50 !important;
  box-shadow: inset 3px 0 0 #4CAF50;
}

.side-menu :deep(.el-menu-item .el-icon) {
  color: inherit;
}

.aside-footer {
  padding-top: 12px;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
}

.logout-btn {
  color: rgba(255, 255, 255, 0.55);
  font-size: 13px;
}

.logout-btn:hover {
  color: #4CAF50;
}

.logout-btn .el-icon {
  margin-right: 6px;
}

/* ============ 顶栏 ============ */
.app-main-wrap {
  height: 100vh;
  min-width: 0;
  overflow: hidden;
}

.app-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 64px;
  padding: 0 28px;
  background: rgba(255, 255, 255, 0.03);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.mobile-menu-btn {
  display: none;
  color: rgba(255, 255, 255, 0.75);
  font-size: 20px;
}

.header-title {
  font-size: 18px;
  font-weight: 600;
  letter-spacing: 0.4px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.font-toggle {
  color: rgba(255, 255, 255, 0.5);
  font-size: 12px;
  padding: 4px 8px;
  border-radius: 6px;
  transition: color 0.2s ease, background-color 0.2s ease;
}

.font-toggle:hover {
  color: #4CAF50;
  background: rgba(76, 175, 80, 0.1);
}

.font-toggle.active {
  color: #7ed884;
  background: rgba(76, 175, 80, 0.14);
  box-shadow: inset 0 0 0 1px rgba(76, 175, 80, 0.38);
}

.profile-btn {
  color: rgba(255, 255, 255, 0.58);
  font-size: 13px;
}

.profile-btn:hover {
  color: #4CAF50;
  background: rgba(76, 175, 80, 0.1);
}

.profile-btn .el-icon {
  margin-right: 4px;
}

.header-right .today {
  font-size: 13px;
  color: rgba(255, 255, 255, 0.5);
}

/* ============ 主区 ============ */
.app-main {
  padding: 24px 28px 32px;
  overflow-y: auto;
}

/* 切换动画 */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

:global(.mobile-nav-drawer) {
  background: #202321;
}

:global(.mobile-nav-drawer .el-drawer__body) {
  display: flex;
  flex-direction: column;
  padding: 20px 14px;
}

:global(.profile-dialog) {
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 18px;
  background: #252826;
}

:global(.profile-dialog .el-dialog__title),
:global(.profile-dialog .el-form-item__label) {
  color: rgba(255, 255, 255, 0.88);
}

:global(.profile-dialog .el-input__wrapper),
:global(.profile-dialog .el-textarea__inner) {
  background: rgba(255, 255, 255, 0.06);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.12);
}

:global(.profile-dialog .el-input__inner),
:global(.profile-dialog .el-textarea__inner) {
  color: #fff;
}

:global(.profile-dialog .profile-hint) {
  margin-bottom: 18px;
  background: rgba(76, 175, 80, 0.08);
  border-color: rgba(76, 175, 80, 0.2);
}

.mobile-brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 4px 10px 22px;
}

.mobile-menu {
  flex: 1;
  border-right: none;
}

.mobile-menu :deep(.el-menu-item) {
  border-radius: 10px;
  margin-bottom: 6px;
}

.mobile-logout {
  justify-content: flex-start;
  color: rgba(255, 255, 255, 0.6);
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  padding-top: 18px;
}

@media (min-width: 768px) and (max-width: 1024px) {
  .app-aside {
    width: 84px;
    flex-basis: 84px;
    padding-inline: 10px;
  }

  .brand {
    justify-content: center;
    padding-inline: 0;
  }

  .brand-name,
  .side-menu :deep(.el-menu-item span),
  .logout-btn span {
    display: none;
  }

  .side-menu :deep(.el-menu-item) {
    justify-content: center;
    padding: 0 !important;
  }

  .logout-btn {
    width: 100%;
    justify-content: center;
  }

  .logout-btn .el-icon {
    margin-right: 0;
  }
}

@media (max-width: 767px) {
  .app-aside {
    display: none;
  }

  .app-header {
    height: 56px;
    padding: 0 12px;
  }

  .mobile-menu-btn {
    display: inline-flex;
  }

  .header-title {
    font-size: 16px;
  }

  .header-right {
    gap: 4px;
  }

  .header-right .today {
    display: none;
  }

  .font-toggle {
    font-size: 11px;
    padding-inline: 4px;
  }

  .profile-btn {
    padding-inline: 6px;
  }

  .profile-btn span {
    display: none;
  }

  .profile-btn .el-icon {
    margin-right: 0;
  }

  .app-main {
    width: 100%;
    padding: 14px 12px 24px;
  }
}
</style>
