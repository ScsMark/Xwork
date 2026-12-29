<template>
  <div class="home-container">
    <div v-if="isLoading" class="loading-container" role="status">
      <a-spin size="large" />
      <p>正在连接服务…</p>
    </div>
    <div v-else-if="error" class="error-container">
      <a-result status="error" :title="error.title" :sub-title="error.message">
        <template #extra>
          <a-button type="primary" @click="loadData">重试</a-button>
        </template>
      </a-result>
    </div>
    <template v-else>
      <KnowledgeFlow :engaged="inputFocused || Boolean(prompt.trim())" />
      <header class="site-header page-width">
        <div class="brand">
          <img :src="infoStore.branding.logo" alt="" width="32" height="32" />
          <span>{{ infoStore.branding.name }}</span>
        </div>
        <nav class="header-actions" aria-label="首页导航">
          <button
            type="button"
            class="theme-toggle lucide-icon-btn"
            :aria-label="`切换主题，当前${themeStore.themeLabel}`"
            :title="`主题：${themeStore.themeLabel}`"
            @click="themeStore.toggleTheme()"
          >
            <Sun v-if="themeStore.themeMode === 'light'" :size="17" aria-hidden="true" />
            <Moon v-else-if="themeStore.themeMode === 'dark'" :size="17" aria-hidden="true" />
            <Monitor v-else :size="17" aria-hidden="true" />
          </button>
          <button
            type="button"
            class="header-chat"
            :disabled="openingChat"
            :aria-busy="openingChat"
            @click="openChat"
          >
            {{ openingChat ? '打开中' : '去对话' }}
          </button>
        </nav>
      </header>
      <main class="home-main page-width" aria-labelledby="home-title">
        <div class="home-entry">
          <h1 id="home-title" class="hero-title">
            <span
              v-for="(line, index) in titleLines"
              :key="index"
              :class="{ 'title-accent': index === 1 }"
              ><span>{{ line }}</span></span
            >
          </h1>
          <form class="entry-shell entry-composer" @submit.prevent="goToChat">
            <textarea
              id="home-prompt"
              ref="promptRef"
              v-model="prompt"
              aria-label="问题或任务"
              rows="2"
              placeholder="想问点什么？"
              @focus="inputFocused = true"
              @blur="inputFocused = false"
              @keydown="handlePromptKeydown"
            ></textarea>
            <div class="entry-toolbar">
              <HomeAgentPreview :paused="inputFocused || Boolean(prompt.trim())" />
              <div class="entry-actions">
                <span class="entry-model">
                  DeepSeek V4.1 Flash<ChevronDown :size="15" aria-hidden="true" />
                </span>
                <button type="submit" class="primary-button lucide-icon-btn" aria-label="发送">
                  <ArrowUp :size="20" aria-hidden="true" />
                </button>
              </div>
            </div>
          </form>
          <div class="quick-prompts" aria-label="快捷任务">
            <span class="quick-label">快速开始</span>
            <button
              v-for="item in quickPrompts"
              :key="item.label"
              type="button"
              class="quick-prompt"
              @click="applyQuickPrompt(item)"
            >
              <component :is="item.icon" :size="14" aria-hidden="true" />
              <span>{{ item.label }}</span>
            </button>
          </div>
        </div>
      </main>
      <footer class="site-footer page-width">
        <p>{{ infoStore.footer?.copyright || 'All rights reserved' }}</p>
      </footer>
    </template>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  ArrowUp,
  ChevronDown,
  FileText,
  ListChecks,
  Monitor,
  Moon,
  Search,
  Sun,
  WandSparkles
} from '@lucide/vue'
import { useInfoStore } from '@/modules/settings/model/info'
import { healthApi } from '@/apis/system_api'
import KnowledgeFlow from '@/modules/home/ui/KnowledgeFlow.vue'
import HomeAgentPreview from '@/modules/home/ui/HomeAgentPreview.vue'
import { entryDraftHandoff } from '@/modules/session/model/thread_draft'
import { useThemeStore } from '@/shared/model/theme'

const router = useRouter()
const themeStore = useThemeStore()
const infoStore = useInfoStore()
const isLoading = ref(true)
const error = ref(null)
const prompt = ref('')
const promptRef = ref(null)
const openingChat = ref(false)
const inputFocused = ref(false)
const quickPrompts = [
  {
    label: '梳理本周进展',
    prompt: '帮我梳理本周的工作进展，提炼关键成果和待跟进事项。',
    icon: ListChecks
  },
  {
    label: '总结长文档',
    prompt: '帮我总结这份文档的核心结论和关键数据，输出结构化要点。',
    icon: FileText
  },
  {
    label: '查知识库资料',
    prompt: '帮我从知识库中查找相关制度与资料，并标注依据。',
    icon: Search
  },
  {
    label: '拆解项目计划',
    prompt: '帮我把这个目标拆解成可执行的项目计划和里程碑。',
    icon: WandSparkles
  }
]
/** 将示例任务填入输入框，并保持焦点便于直接修改。 */
function applyQuickPrompt(item) {
  prompt.value = item.prompt
  inputFocused.value = true
  nextTick(() => {
    const input = promptRef.value
    if (!input) return
    input.focus()
    input.setSelectionRange(input.value.length, input.value.length)
  })
}
const titleLines = computed(() => {
  const title = infoStore.branding.title || ''
  const split = title.indexOf('，')
  return split < 0 ? [title] : [title.slice(0, split + 1), title.slice(split + 1)]
})
/** 读取服务与品牌状态，失败时保留重试入口。 */
async function loadData() {
  isLoading.value = true
  error.value = null
  try {
    const response = await healthApi.checkHealth()
    if (response.status !== 'ok') throw new Error('服务不可用')
    await infoStore.loadInfoConfig()
  } catch {
    error.value = { title: '服务连接失败', message: '后端服务无法响应，请检查服务是否正常运行' }
  } finally {
    isLoading.value = false
  }
}

/** 顶部入口在路由加载期间显示反馈，输入框继续拥有草稿。 */
async function openChat() {
  openingChat.value = true
  try {
    await router.push('/agent')
  } finally {
    openingChat.value = false
  }
}

/** 文本作为新会话草稿交接，身份校验与登录返回由路由守卫处理。 */
async function goToChat() {
  const text = prompt.value.trim()
  if (text) entryDraftHandoff.save(text)
  const failure = await router.push('/agent')
  if (!failure) prompt.value = ''
}

/** 中文候选词确认和 Shift+Enter 保留输入行为。 */
function handlePromptKeydown(event) {
  if (event.key !== 'Enter' || event.shiftKey || event.isComposing || event.keyCode === 229) return
  event.preventDefault()
  void goToChat()
}
onMounted(loadData)
</script>

<style lang="less" scoped>
.home-container {
  position: relative;
  isolation: isolate;
  min-height: calc(100dvh / var(--ui-scale, 1));
  display: flex;
  flex-direction: column;
  overflow: clip;
  color: var(--gray-900);
  background:
    radial-gradient(
      ellipse 78% 48% at 50% 34%,
      color-mix(in srgb, var(--main-500) 7%, transparent),
      transparent 68%
    ),
    var(--bg-page);
}
.page-width {
  width: min(1440px, 100%);
  margin-inline: auto;
  padding-inline: 80px;
}
a {
  color: inherit;
  text-decoration: none;
}
button {
  font: inherit;
  cursor: pointer;
}
a:focus-visible,
button:focus-visible {
  outline: 2px solid var(--main-500);
  outline-offset: 4px;
}
.loading-container,
.error-container {
  min-height: calc(100dvh / var(--ui-scale, 1));
  display: grid;
  place-content: center;
  padding: 32px;
}
.loading-container {
  justify-items: center;
  gap: 20px;
  color: var(--gray-600);
}
.site-header {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: 104px;
  gap: 28px;
}
.brand {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  font-size: 20px;
  font-weight: 700;
  line-height: 1;
  letter-spacing: 0.01em;
  color: var(--gray-900);
  min-width: 0;
  overflow-wrap: anywhere;
}
.brand img {
  object-fit: contain;
  flex-shrink: 0;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(4, 106, 130, 0.12);
}
.brand > span {
  font-weight: inherit;
}
.header-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-shrink: 0;
}
.header-chat {
  height: 36px;
  padding: 0 16px;
  border: 1px solid transparent;
  border-radius: 10px;
  font-size: 13px;
  font-weight: 600;
}
.theme-toggle {
  width: 36px;
  height: 36px;
  border: 1px solid var(--border-surface);
  border-radius: 50%;
  color: var(--gray-600);
  background: color-mix(in srgb, var(--gray-0) 72%, transparent);
  transition:
    background-color 0.18s ease,
    border-color 0.18s ease,
    color 0.18s ease;
}
.theme-toggle:hover {
  background: var(--gray-0);
  border-color: var(--border-surface-hover);
  color: var(--main-700);
}
.home-main {
  position: relative;
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding-block: 48px 120px;
}
.home-entry {
  position: relative;
  width: 760px;
  max-width: 100%;
}
.hero-title {
  margin: 0 0 38px;
  text-align: center;
  font-size: 30px;
  line-height: 1.5;
  font-weight: 500;
  color: var(--gray-600);
  overflow-wrap: anywhere;
}
.hero-title > span {
  display: block;
  font-weight: inherit;
}
.hero-title > span > span {
  font-weight: inherit;
}
.hero-title .title-accent {
  margin-top: 4px;
  font-size: 48px;
  font-weight: 700;
  letter-spacing: -0.01em;
  color: var(--gray-1000);
}
.title-accent > span {
  position: relative;
  display: inline-block;
  font-weight: inherit;
  color: transparent;
  background: var(--gradient-title);
  -webkit-background-clip: text;
  background-clip: text;
  -webkit-text-fill-color: transparent;
}
.title-accent > span::after {
  content: '';
  position: absolute;
  bottom: -9px;
  left: 15%;
  right: 15%;
  height: 1px;
  border: 0;
  background: linear-gradient(
    90deg,
    transparent,
    color-mix(in srgb, var(--main-500) 55%, transparent),
    transparent
  );
  transform: rotate(-2deg);
}
.entry-shell {
  overflow: hidden;
  padding: 22px 22px 16px;
  border: 1px solid color-mix(in srgb, var(--main-500) 18%, var(--border-surface));
  border-radius: 28px;
  background: linear-gradient(
    180deg,
    var(--gray-0) 0%,
    color-mix(in srgb, var(--main-500) 3%, var(--gray-0)) 100%
  );
  box-shadow:
    0 0 0 1px var(--gray-0),
    var(--shadow-composer);
  transition:
    border-color 180ms ease,
    box-shadow 180ms ease;
}
.entry-shell:focus-within {
  border-color: color-mix(in srgb, var(--main-500) 48%, var(--border-surface));
  box-shadow:
    0 0 0 1px var(--gray-0),
    0 0 0 4px var(--color-focus-ring),
    var(--shadow-composer);
}
#home-prompt {
  display: block;
  width: 100%;
  height: 80px;
  padding: 2px 2px 18px;
  border: 0;
  outline: none;
  resize: none;
  background: transparent;
  color: var(--gray-900);
  font: inherit;
  font-size: 17px;
  line-height: 26px;
  scrollbar-width: thin;
}
#home-prompt::placeholder {
  color: var(--gray-600);
}
.entry-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
}
.entry-actions {
  display: flex;
  align-items: center;
  gap: 18px;
  flex-shrink: 0;
}
.entry-model {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 32px;
  padding: 0 10px;
  border: 1px solid var(--border-surface);
  border-radius: 999px;
  background: color-mix(in srgb, var(--gray-0) 78%, var(--gray-50));
  font-size: 13px;
  color: var(--gray-600);
}
.primary-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  padding: 0;
  border: 1px solid transparent;
  border-radius: 50%;
  transition:
    transform 180ms ease,
    box-shadow 180ms ease,
    filter 180ms ease;
}
button.header-chat,
button.primary-button {
  background: var(--gradient-primary);
  border-color: transparent;
  color: #ffffff;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.22),
    0 6px 16px rgba(4, 106, 130, 0.22);
}
button.header-chat:hover,
button.primary-button:hover {
  background: var(--gradient-primary-hover);
  border-color: transparent;
  color: #ffffff;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.28),
    0 8px 20px rgba(4, 106, 130, 0.3);
  transform: translateY(-1px);
}
button.header-chat:active,
button.primary-button:active {
  background: var(--gradient-primary-hover);
  color: #ffffff;
  transform: translateY(0);
}
.quick-prompts {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin-top: 16px;
}
.quick-label {
  margin-right: 2px;
  color: var(--gray-500);
  font-size: 12px;
}
.quick-prompt {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 32px;
  padding: 0 12px;
  border: 1px solid var(--border-surface);
  border-radius: 999px;
  background: color-mix(in srgb, var(--gray-0) 86%, transparent);
  color: var(--gray-700);
  font-size: 12px;
  line-height: 1;
  box-shadow: 0 1px 2px rgba(16, 24, 40, 0.03);
  transition:
    background-color 180ms ease,
    border-color 180ms ease,
    color 180ms ease,
    box-shadow 180ms ease,
    transform 180ms ease;

  svg {
    color: var(--main-600);
  }

  &:hover {
    border-color: color-mix(in srgb, var(--main-500) 32%, var(--border-surface));
    background: var(--gray-0);
    color: var(--main-700);
    box-shadow: 0 4px 12px rgba(4, 106, 130, 0.1);
    transform: translateY(-1px);
  }
}
.site-footer {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 72px;
  color: var(--gray-500);
  font-size: 12px;
}
.site-footer p {
  margin: 0;
  overflow-wrap: anywhere;
}
@media (max-width: 1200px) {
  .page-width {
    padding-inline: 56px;
  }
}
@media (max-width: 900px) {
  .page-width {
    padding-inline: 40px;
  }
  .site-header {
    min-height: 88px;
  }
  .header-actions {
    gap: 10px;
  }
  .hero-title {
    font-size: 26px;
  }
  .hero-title .title-accent {
    font-size: 40px;
  }
  .entry-shell {
    padding: 18px 16px 14px;
    border-radius: 24px;
  }
  .quick-label {
    display: none;
  }
  .quick-prompt {
    height: 30px;
    padding: 0 10px;
  }
  .home-main {
    padding-block: 44px 72px;
  }
  .site-footer {
    min-height: 70px;
  }
}
@media (max-width: 560px) {
  .entry-toolbar {
    gap: 12px;
  }
  .entry-model {
    display: none;
  }
}
@media (max-height: 760px) {
  .site-header {
    min-height: 84px;
  }
  .home-main {
    padding-block: 36px 52px;
  }
  .hero-title {
    margin-bottom: 30px;
  }
  .site-footer {
    min-height: 64px;
  }
}
</style>
