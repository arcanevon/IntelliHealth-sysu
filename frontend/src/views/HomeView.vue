<template>
  <div class="login-container">
    <!-- 左侧：大字排版区 -->
    <section class="poster">
      <h1 class="poster-title">
        <span class="line white">GO FOR</span>
        <span class="line green">BETTER</span>
        <span class="line green">HABITS</span>
        <span class="line white">WITH</span>
        <span class="line white brand">IntelliHealth</span>
      </h1>

      <p class="poster-sub">
        Track · Improve · Celebrate&nbsp;—&nbsp;your daily wellness companion.
      </p>
    </section>

    <!-- 右侧：登录卡 + 插画 -->
    <section class="right-panel">
      <el-card class="login-card" shadow="never">
        <div class="card-header">
          <h2>欢迎回来</h2>
          <p>登录以继续您的健康之旅</p>
        </div>

        <el-form :model="loginForm" label-position="top">
          <el-form-item>
            <el-input
              v-model="loginForm.username"
              placeholder="用户名"
              :prefix-icon="User"
              size="large"
            />
          </el-form-item>

          <el-form-item>
            <el-input
              v-model="loginForm.password"
              type="password"
              placeholder="密码"
              :prefix-icon="Lock"
              size="large"
              show-password
            />
          </el-form-item>

          <el-form-item>
            <div class="login-btn-wrapper">
              <el-button
                type="primary"
                size="large"
                round
                class="login-btn"
                :loading="loggingIn"
                @click="handleLogin"
              >
                {{ loggingIn ? '登录中…' : '登 录' }}
              </el-button>
            </div>
          </el-form-item>
        </el-form>
      </el-card>

      <!-- 笑脸 + 对话气泡插画 -->
      <div class="mascot">
        <svg
          class="mascot-svg"
          viewBox="0 0 320 220"
          xmlns="http://www.w3.org/2000/svg"
          aria-hidden="true"
        >
          <!-- 对话气泡 -->
          <g class="bubble">
            <path
              d="M30,30
                 Q30,12 50,12
                 H210
                 Q230,12 230,32
                 V92
                 Q230,112 210,112
                 H120
                 L100,134
                 L108,112
                 H50
                 Q30,112 30,92
                 Z"
              fill="#F5F5DC"
              stroke="#000"
              stroke-width="2.5"
              stroke-linejoin="round"
            />
            <text
              x="44"
              y="57"
              font-family="'Caveat', cursive"
              font-size="26"
              font-weight="700"
              fill="#111"
              letter-spacing="0.5"
            >
              IT'S MORE FUN
            </text>
            <text
              x="56"
              y="90"
              font-family="'Caveat', cursive"
              font-size="26"
              font-weight="700"
              fill="#111"
              letter-spacing="0.5"
            >
              TOGETHER!
            </text>
          </g>

          <!-- 胶囊笑脸 -->
          <g class="smiley">
            <!-- 阴影 -->
            <ellipse cx="245" cy="200" rx="55" ry="6" fill="rgba(0,0,0,0.35)" />
            <!-- 胶囊身体 -->
            <rect
              x="180"
              y="80"
              width="130"
              height="115"
              rx="58"
              ry="58"
              fill="#4CAF50"
              stroke="#0d0d0d"
              stroke-width="3"
            />
            <!-- 高光 -->
            <ellipse
              cx="215"
              cy="115"
              rx="14"
              ry="9"
              fill="rgba(255,255,255,0.35)"
            />
            <!-- 左眼（弯弯的弧线） -->
            <path
              d="M212,135 Q222,122 232,135"
              stroke="#0d0d0d"
              stroke-width="4.5"
              stroke-linecap="round"
              fill="none"
            />
            <!-- 右眼 -->
            <path
              d="M258,135 Q268,122 278,135"
              stroke="#0d0d0d"
              stroke-width="4.5"
              stroke-linecap="round"
              fill="none"
            />
            <!-- U 型微笑 -->
            <path
              d="M222,158 Q245,182 268,158"
              stroke="#0d0d0d"
              stroke-width="4.5"
              stroke-linecap="round"
              fill="none"
            />
            <!-- 腮红 -->
            <circle cx="207" cy="160" r="5" fill="rgba(255,120,120,0.55)" />
            <circle cx="283" cy="160" r="5" fill="rgba(255,120,120,0.55)" />
          </g>
        </svg>
      </div>
    </section>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock } from '@element-plus/icons-vue'
import api from '@/api'

const router = useRouter()
const loggingIn = ref(false)

const loginForm = reactive({
  username: '',
  password: '',
})

async function handleLogin() {
  if (!loginForm.username || !loginForm.password) {
    ElMessage.warning('请输入用户名和密码')
    return
  }

  loggingIn.value = true
  try {
    // OAuth2 表单格式：application/x-www-form-urlencoded
    const formData = new URLSearchParams()
    formData.append('username', loginForm.username)
    formData.append('password', loginForm.password)

    const res = await api.post('/auth/login', formData, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    })

    const token = res.data?.access_token
    if (token) {
      localStorage.setItem('access_token', token)
      ElMessage.success('登录成功')
      router.push('/app/dashboard')
    } else {
      ElMessage.error('登录失败：服务器未返回令牌')
    }
  } catch {
    // 错误已由响应拦截器统一处理
  } finally {
    loggingIn.value = false
  }
}
</script>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=Caveat:wght@500;700&display=swap');

/* ============== 容器 ============== */
.login-container {
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-evenly;
  width: 100vw;
  height: 100vh;
  margin: 0;
  padding: 0 4vw;
  box-sizing: border-box;
  overflow: hidden;
  background: #1C1C1E;
  background-image:
    radial-gradient(circle at 12% 18%, rgba(76, 175, 80, 0.10) 0%, transparent 45%),
    radial-gradient(circle at 88% 82%, rgba(76, 175, 80, 0.08) 0%, transparent 50%);
  color: #fff;
  font-family: 'Inter', 'Helvetica Neue', Arial, sans-serif;
}

/* ============== 左侧大字排版 ============== */
.poster {
  flex: 0 1 45%;
  max-width: 45%;
  min-width: 0;
}

.poster-title {
  display: flex;
  flex-direction: column;
  margin: 0;
  font-family: 'Archivo Black', 'Helvetica Neue', Arial, sans-serif;
  font-weight: 900;
  font-size: clamp(64px, 9vw, 132px);
  line-height: 0.92;
  letter-spacing: -0.02em;
  text-transform: uppercase;
}

.poster-title .line {
  display: block;
}

.poster-title .white {
  color: #FFFFFF;
}

.poster-title .green {
  color: #4CAF50;
}

/* IntelliHealth 行：稍小、波浪下划线 */
.poster-title .brand {
  font-size: clamp(40px, 5.6vw, 84px);
  margin-top: 0.25em;
  text-transform: none;
  letter-spacing: -0.01em;
  text-decoration: underline wavy #4CAF50;
  text-underline-offset: 14px;
  text-decoration-thickness: 3px;
}

.poster-sub {
  margin-top: 32px;
  max-width: 460px;
  color: rgba(255, 255, 255, 0.55);
  font-size: 15px;
  line-height: 1.6;
  letter-spacing: 0.02em;
}

/* ============== 右侧面板 ============== */
.right-panel {
  flex: 0 1 45%;
  max-width: 45%;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 24px;
}

/* ============== 玻璃态登录卡 ============== */
.login-card {
  width: 380px;
  border-radius: 22px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  background: rgba(255, 255, 255, 0.05);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  padding: 14px 10px 6px;
  box-shadow:
    0 20px 50px rgba(0, 0, 0, 0.45),
    inset 0 1px 0 rgba(255, 255, 255, 0.08);
}

.login-card :deep(.el-card__body) {
  padding: 18px 22px 6px;
}

.card-header {
  text-align: center;
  margin-bottom: 22px;
}

.card-header h2 {
  margin: 0;
  font-size: 24px;
  font-weight: 700;
  color: #fff;
  letter-spacing: 0.5px;
}

.card-header p {
  margin: 8px 0 0;
  color: rgba(255, 255, 255, 0.5);
  font-size: 13px;
}

/* 输入框深色适配 */
.login-card :deep(.el-form-item) {
  margin-bottom: 20px;
}

.login-card :deep(.el-input__wrapper) {
  background-color: rgba(255, 255, 255, 0.06);
  border-radius: 12px;
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.12);
  transition: box-shadow 0.2s ease, background-color 0.2s ease;
}

.login-card :deep(.el-input__wrapper:hover) {
  background-color: rgba(255, 255, 255, 0.09);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.22);
}

.login-card :deep(.el-input__wrapper.is-focus) {
  background-color: rgba(76, 175, 80, 0.08);
  box-shadow: inset 0 0 0 1px #4CAF50;
}

.login-card :deep(.el-input__inner) {
  color: #fff;
  caret-color: #4CAF50;
}

.login-card :deep(.el-input__inner::placeholder) {
  color: rgba(255, 255, 255, 0.4);
}

.login-card :deep(.el-input__prefix-inner .el-icon),
.login-card :deep(.el-input__suffix-inner .el-icon) {
  color: rgba(255, 255, 255, 0.55);
}

/* 登录按钮 */
.login-btn-wrapper {
  width: 100%;
  display: flex;
  justify-content: center;
  margin-top: 4px;
}

.login-btn {
  width: 180px;
  font-size: 14px;
  font-weight: 700;
  letter-spacing: 2px;
  --el-button-bg-color: #4CAF50;
  --el-button-border-color: #4CAF50;
  --el-button-hover-bg-color: #5cc560;
  --el-button-hover-border-color: #5cc560;
  --el-button-active-bg-color: #3f9943;
  --el-button-active-border-color: #3f9943;
  box-shadow: 0 8px 20px rgba(76, 175, 80, 0.35);
}

/* ============== 插画 ============== */
.mascot {
  width: 100%;
  display: flex;
  justify-content: flex-end;
  padding-right: 4px;
  margin-top: 4px;
}

.mascot-svg {
  width: 320px;
  height: auto;
  filter: drop-shadow(0 14px 22px rgba(0, 0, 0, 0.45));
  animation: float 4.5s ease-in-out infinite;
}

@keyframes float {
  0%, 100% { transform: translateY(0); }
  50%      { transform: translateY(-8px); }
}

/* ============== 响应式 ============== */
@media (max-width: 767px) {
  .login-container {
    flex-direction: column;
    justify-content: flex-start;
    min-height: 100vh;
    height: auto;
    padding: 36px 20px;
    gap: 28px;
    overflow-y: auto;
  }

  .poster {
    flex: 0 0 auto;
    text-align: center;
    width: 100%;
    max-width: none;
  }

  .poster-title {
    align-items: center;
    font-size: clamp(42px, 14vw, 68px);
  }

  .poster-title .brand {
    font-size: clamp(34px, 11vw, 54px);
  }

  .poster-sub {
    margin-top: 24px;
    margin-left: auto;
    margin-right: auto;
  }

  .right-panel {
    flex: 0 0 auto;
    width: 100%;
    max-width: none;
    align-items: center;
  }

  .login-card {
    width: min(380px, 100%);
  }

  .mascot {
    display: none;
  }
}

@media (min-width: 768px) and (max-height: 700px) {
  .right-panel {
    gap: 0;
  }

  .mascot {
    display: none;
  }
}
</style>
