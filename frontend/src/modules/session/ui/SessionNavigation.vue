<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { onClickOutside } from '@vueuse/core'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { storeToRefs } from 'pinia'
import { message } from 'ant-design-vue'
import { MessageCirclePlus, PanelLeft, Search, X } from '@lucide/vue'
import { useChatThreadsStore } from '../model/chatThreads'
import { useSessionRuntimeStore } from '../model/sessionRuntime'
import { useChatUIStore } from '../model/chatUI'
import { useProjectsStore } from '@/modules/projects'
import { useInfoStore } from '@/modules/settings'
import { useUserStore } from '@/modules/identity'
import { searchWorkspaceFiles } from '@/apis/workspace_api'
import { projectApi } from '@/apis/project_api'
import SessionNavSection from './SessionNavSection.vue'
import GlobalSearchModal from './GlobalSearchModal.vue'

const props = defineProps({
  panel: { type: Boolean, default: false },
  active: { type: Boolean, default: true },
  visible: { type: Boolean, default: true },
  canPin: { type: Boolean, default: false },
  docked: { type: Boolean, default: false }
})
const route = useRoute()
const router = useRouter()
const chatThreadsStore = useChatThreadsStore()
const runtime = useSessionRuntimeStore()
const projectsStore = useProjectsStore()
const infoStore = useInfoStore()
const userStore = useUserStore()
const {
  threads,
  hasLoadedThreads,
  threadsLoadError,
  hasMoreThreads,
  isLoadingMoreThreads,
  threadCreationInFlight
} = storeToRefs(chatThreadsStore)
const { projects, isLoading: projectsLoading, error: projectsError } = storeToRefs(projectsStore)
const { sessionsAutoPin, sessionPeekOpen, projectPendingId } = storeToRefs(useChatUIStore())
const sessionPanel = ref(null)
const sessionTrigger = ref(null)
const sessionSearchButton = ref(null)
const sessionSearchOpen = ref(false)
const sessionMenu = '.session-nav-dropdown'
const sessionDialog = '.ant-modal-root:has(.rename-session-modal, .session-project-delete-modal)'
const isAgentView = computed(() => ['AgentComp', 'AgentCompWithThreadId'].includes(route.name))
const activeSessionThreadId = computed(() =>
  isAgentView.value ? route.params.thread_id || null : null
)
const productName = computed(() => infoStore.branding.name || 'XWork')
const visible = computed(() =>
  props.panel ? props.active && (props.docked || sessionPeekOpen.value) : props.visible
)
const panelActionLabel = computed(() => {
  if (!props.canPin) return '关闭对话列表'
  return props.docked ? '收起对话侧栏' : '固定对话侧栏'
})
const searchShortcutLabel = computed(() => {
  if (typeof navigator === 'undefined') return 'Ctrl K'
  return /Mac|iPhone|iPad/i.test(navigator.platform || navigator.userAgent) ? '⌘K' : 'Ctrl K'
})

/** 侧栏与搜索只列顶层且未归档的会话；归档会话仍可经 URL 打开。 */
const visibleThreads = computed(() =>
  hasLoadedThreads.value
    ? threads.value.filter((thread) => !thread.yuxi?.parent_session_id && !thread.yuxi?.archived)
    : []
)
const chatsLoading = computed(() => !hasLoadedThreads.value && !threadsLoadError.value)
let sessionCloseTimer

/** 浮层打开或入口消失时，把焦点移到对话列表。 */
function focusSessionPanel() {
  void nextTick(() => {
    if (visible.value) sessionSearchButton.value?.focus()
  })
}

/** 鼠标经过触发区时打开列表，保留当前焦点。 */
function openSessionPeek() {
  cancelSessionPeekClose()
  sessionPeekOpen.value = true
}

/** 点击触发区或使用键盘时，把焦点交给列表。 */
function openSessionPeekWithFocus() {
  openSessionPeek()
  focusSessionPanel()
}

/** 保留对话列表自己的菜单与弹窗。 */
function hasOpenSessionOverlay() {
  return sessionSearchOpen.value ||
    [...document.querySelectorAll(`${sessionMenu}, ${sessionDialog} .ant-modal-wrap`)]
      .some((element) => element.getClientRects().length)
}

/** 指针进入列表或触发区时，取消收起。 */
function cancelSessionPeekClose() {
  clearTimeout(sessionCloseTimer)
}

/** 指针离开后留出跨过触发区与列表边缘的时间。 */
function scheduleSessionPeekClose() {
  if (!props.panel || !props.active || props.docked || !sessionPeekOpen.value) return
  cancelSessionPeekClose()
  sessionCloseTimer = setTimeout(() => {
    if (sessionTrigger.value?.matches(':hover') ||
        sessionPanel.value?.matches(':hover, :focus-within') ||
        hasOpenSessionOverlay()) return
    closeSessionPeek()
  }, 200)
}

/** 关闭临时展示，显式退出时归还入口焦点。 */
function closeSessionPeek(restoreFocus = false) {
  cancelSessionPeekClose()
  sessionPeekOpen.value = false
  if (restoreFocus)
    void nextTick(() => {
      if (props.active) sessionTrigger.value?.focus()
    })
}

/** 仅在有空间常驻时改偏好，窄窗口的关闭只收起浮层。 */
function toggleSessionPanel() {
  if (props.canPin) sessionsAutoPin.value = !props.docked
  if (!props.canPin || props.docked) closeSessionPeek(true)
}

/** 重选当前项没有路由变化，临时列表仍按已选中处理。 */
function closeFloatingSelection(isCurrent) {
  if (isCurrent && props.panel && !props.docked) closeSessionPeek(true)
}

/** 搜索入口由普通导航和对话面板各自展示。 */
function openSessionSearch() {
  sessionSearchOpen.value = true
}

/** 只有当前对话页的临时面板接管 Escape。 */
function handleKeydown(event) {
  if (
    props.panel &&
    props.active &&
    event.key === 'Escape' &&
    !event.defaultPrevented &&
    !props.docked &&
    sessionPeekOpen.value &&
    !hasOpenSessionOverlay()
  )
    closeSessionPeek(true)
}

onClickOutside(
  sessionPanel,
  () => {
    if (props.panel && props.active && !props.docked) closeSessionPeek()
  },
  { ignore: [sessionTrigger, sessionMenu, sessionDialog, '.global-search-overlay'] }
)
watch(
  () => userStore.userId,
  () => { sessionSearchOpen.value = false },
  { flush: 'sync' }
)
watch(
  () => props.active,
  (active) => {
    if (!active && props.panel) {
      closeSessionPeek()
      sessionSearchOpen.value = false
    }
  }
)
watch(
  () => props.docked,
  (docked, wasDocked) => {
    if (!props.panel || !props.active) return
    if (docked) {
      const triggerFocused = document.activeElement === sessionTrigger.value
      closeSessionPeek()
      if (triggerFocused) focusSessionPanel()
    } else if (wasDocked && !props.canPin) {
      // 缩窗时保留用户正在操作的列表、菜单或搜索。
      if (sessionPanel.value?.matches(':hover, :focus-within') || hasOpenSessionOverlay()) {
        sessionPeekOpen.value = true
      }
    }
  }
)
watch(
  () => route.fullPath,
  () => {
    if (props.panel && props.active && !props.docked && sessionPeekOpen.value) {
      closeSessionPeek(sessionPanel.value?.contains(document.activeElement))
    }
  }
)
watch(
  () => props.visible,
  (shown) => {
    if (!shown) sessionSearchOpen.value = false
  }
)
onMounted(() => {
  if (props.panel) window.addEventListener('keydown', handleKeydown)
})
onUnmounted(() => {
  cancelSessionPeekClose()
  if (props.panel) window.removeEventListener('keydown', handleKeydown)
})
defineExpose({ openSessionSearch, sessionSearchOpen })

/** 已有列表时刷新失败才提示；首次失败仍只用行内错误。 */
const loadProjects = () => {
  const refresh = projectsStore.hasLoaded
  return projectsStore.loadProjects().catch(() => {
    if (refresh) message.error('项目刷新失败')
  })
}
const chatsRefreshing = ref(false)
/** 手动重新读取对话，刷新期间保留已有列表。 */
const retryChats = async () => {
  chatsRefreshing.value = true
  try {
    await chatThreadsStore.loadThreads()
  } catch {
    // 请求错误由对话 store 统一提示。
  } finally {
    chatsRefreshing.value = false
  }
}
const handleSelectChat = (threadId) => {
  if (!threadId || threadCreationInFlight.value) return
  closeFloatingSelection(threadId === activeSessionThreadId.value)
  return router.push({ name: 'AgentCompWithThreadId', params: { thread_id: threadId } })
}

const handleSearchSelectThread = (thread) => {
  if (!thread?.id) return
  handleSelectChat(thread.id)
}

const handleCreateSessionFromSearch = () => {
  if (threadCreationInFlight.value) return
  closeFloatingSelection(route.fullPath === router.resolve({ name: 'AgentComp' }).fullPath)
  return router.push({ name: 'AgentComp' })
}

const handleCreateProjectChat = (projectId) => {
  if (!projectId || projectPendingId.value || threadCreationInFlight.value) return
  return router.push({ name: 'AgentComp', query: { project_id: projectId } })
}

const searchWorkspace = (query) => searchWorkspaceFiles(query)

// 侧边栏搜索到工作区文件后跳转到工作区并打开对应文件
const handleSearchSelectFile = (entry) => {
  if (!entry?.path) return
  router.push({ name: 'WorkspaceComp', query: { open: entry.path } })
}

const handleArchiveChat = async (threadId) => {
  if (!threadId) return
  const initiatingUserId = userStore.userId
  const state = runtime.peekThreadState(threadId)
  try {
    const detail = await chatThreadsStore.archiveThread(threadId)
    if (userStore.userId !== initiatingUserId) return
    if (state) runtime.applyThreadDetail(threadId, detail, state)
    if (route.params.thread_id === threadId) {
      await router.replace({ name: 'AgentComp' })
    }
  } catch (error) {
    console.warn('归档对话失败:', error)
  }
}

const handleRenameChat = async ({ chatId, title }) => {
  const state = runtime.peekThreadState(chatId)
  try {
    const detail = await chatThreadsStore.updateThread(chatId, title)
    if (state) runtime.applyThreadDetail(chatId, detail, state)
  } catch (error) {
    console.warn('重命名对话失败:', error)
  }
}

const handleTogglePinChat = async (threadId) => {
  const thread = threads.value.find((item) => item.id === threadId)
  if (!thread) return
  const state = runtime.peekThreadState(threadId)
  try {
    const detail = await chatThreadsStore.updateThread(threadId, null, !thread.yuxi.is_pinned)
    if (state) runtime.applyThreadDetail(threadId, detail, state)
    await chatThreadsStore.loadThreads()
  } catch (error) {
    console.warn('更新置顶状态失败:', error)
  }
}

const handleRenameProject = async ({ projectId, name }) => {
  if (!projectId || projectPendingId.value) return
  projectPendingId.value = projectId
  const initiatingUserId = userStore.userId
  try {
    const updatedProject = await projectApi.renameProject(projectId, name)
    if (userStore.userId !== initiatingUserId) return
    projectsStore.replaceProject(updatedProject)
    message.success('项目已重命名')
  } catch (error) {
    message.error(error?.message || '重命名项目失败')
  } finally {
    if (userStore.userId === initiatingUserId) projectPendingId.value = null
  }
}

const handleDeleteProject = async (projectId) => {
  if (!projectId || projectPendingId.value) return
  projectPendingId.value = projectId
  const initiatingUserId = userStore.userId
  try {
    const removedThreadIds = await chatThreadsStore.withThreadListUpdate(async () => {
      if (userStore.userId !== initiatingUserId) return []
      await projectApi.deleteProject(projectId)
      if (userStore.userId !== initiatingUserId) return []
      return chatThreadsStore.removeThreadsByProject(projectId)
    })
    if (userStore.userId !== initiatingUserId) return
    projectsStore.removeProject(projectId)
    const routedThreadId = route.params.thread_id
    if (removedThreadIds.includes(routedThreadId) ||
        runtime.peekThreadState(routedThreadId)?.detail?.yuxi.project_id === projectId) {
      await router.replace({ name: 'AgentComp' })
    }
    message.success('项目已删除，其中对话已归档，项目文件夹已保留')
  } catch (error) {
    message.error(error?.message || '删除项目失败')
  } finally {
    if (userStore.userId === initiatingUserId) projectPendingId.value = null
  }
}
</script>
<template>
  <div v-show="!panel || active" class="session-navigation" :class="{ 'session-panel-shell': panel }">
    <button
      v-if="panel && active && !docked"
      ref="sessionTrigger"
      type="button"
      class="session-peek-region"
      aria-label="显示对话列表"
      aria-controls="sidebar-session-panel"
      :aria-expanded="sessionPeekOpen"
      @mousemove="openSessionPeek"
      @mouseleave="scheduleSessionPeekClose"
      @click="openSessionPeekWithFocus"
      @keydown.down.prevent="openSessionPeekWithFocus"
    />
    <Transition name="session-panel">
      <div
        :id="panel ? 'sidebar-session-panel' : 'sidebar-session-navigation'"
        ref="sessionPanel"
        v-show="visible"
        class="session-navigation-content"
        :class="{ 'session-panel-floating': panel && !docked }"
        @mouseenter="cancelSessionPeekClose"
        @mouseleave="scheduleSessionPeekClose"
        @focusout="scheduleSessionPeekClose"
      >
        <div v-if="panel" class="session-panel-header">
          <router-link to="/" class="brand-link">
            <span class="brand-name" :title="productName">{{ productName }}</span>
          </router-link>
          <div class="session-panel-actions">
            <button
              type="button"
              class="lucide-icon-btn"
              :aria-label="panelActionLabel"
              :title="panelActionLabel"
              @click="toggleSessionPanel"
            >
              <PanelLeft v-if="canPin" :size="17" aria-hidden="true" />
              <X v-else :size="17" aria-hidden="true" />
            </button>
          </div>
        </div>
        <div v-if="panel" class="session-panel-search">
          <button
            ref="sessionSearchButton"
            type="button"
            class="session-search-trigger"
            aria-label="搜索对话与文件"
            aria-keyshortcuts="Meta+K Control+K"
            :title="`搜索对话与文件 (${searchShortcutLabel})`"
            @click="openSessionSearch"
          >
            <Search :size="15" aria-hidden="true" />
            <span class="session-search-text">搜索对话与文件</span>
            <kbd class="session-search-shortcut" aria-hidden="true">{{ searchShortcutLabel }}</kbd>
          </button>
        </div>
        <div v-if="panel" class="session-panel-nav">
          <RouterLink
            :to="{ name: 'AgentComp' }"
            class="session-panel-new-chat"
            :class="{ active: route.name === 'AgentComp' }"
            active-class=""
            @click="closeFloatingSelection(route.fullPath === router.resolve({ name: 'AgentComp' }).fullPath)"
          >
            <MessageCirclePlus class="icon" :size="18" aria-hidden="true" />
            <span class="nav-text">新建对话</span>
          </RouterLink>
        </div>
        <SessionNavSection
          :visible="visible"
          class="sidebar-sessions"
          :current-chat-id="activeSessionThreadId"
          :chats-list="visibleThreads"
          :chats-loading="chatsLoading"
          :chats-refreshing="chatsRefreshing"
          :chats-error="threadsLoadError"
          :projects="projects"
          :projects-loading="projectsLoading && !projectsStore.hasLoaded"
          :projects-refreshing="projectsLoading"
          :projects-error="projectsStore.hasLoaded ? '' : projectsError"
          :project-pending-id="projectPendingId"
          :has-more-chats="hasMoreThreads"
          :is-loading-more="isLoadingMoreThreads"
          @select-chat="handleSelectChat"
          @archive-chat="handleArchiveChat"
          @rename-chat="handleRenameChat"
          @toggle-pin="handleTogglePinChat"
          @rename-project="handleRenameProject"
          @delete-project="handleDeleteProject"
          @create-project-chat="handleCreateProjectChat"
          @retry-projects="loadProjects"
          @retry-chats="retryChats"
          @load-more-chats="() => chatThreadsStore.loadMoreThreads()"
        />
      </div>
    </Transition>
    <GlobalSearchModal
      v-model:open="sessionSearchOpen"
      :modes="['session', 'file']"
      default-mode="session"
      :recent-threads="visibleThreads"
      :file-search="searchWorkspace"
      file-placeholder="搜索个人空间文件..."
      file-scope-hint="仅搜索个人空间，不包含知识库文件。"
      @select-thread="handleSearchSelectThread"
      @create-thread="handleCreateSessionFromSearch"
      @select-file="handleSearchSelectFile"
    />
  </div>
</template>

<style lang="less" scoped>
.session-navigation {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
}
.session-navigation-content {
  --session-navigation-bg: var(--bg-sider);
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 0;
}
.sidebar-sessions {
  flex: 1;
  min-height: 0;
}
:deep(.session-list) {
  padding: 0 10px;
}
.session-panel-shell {
  position: absolute;
  inset: 0 auto 0 0;
  width: var(--session-panel-width);
  z-index: 13;
  pointer-events: none;
}
.session-panel-shell .session-navigation-content {
  --session-navigation-bg: var(--bg-sider);
  position: absolute;
  top: 0;
  bottom: 0;
  left: 0;
  width: var(--session-panel-width);
  pointer-events: auto;
  background: linear-gradient(180deg, var(--bg-sider-top) 0%, var(--bg-sider-mid) 52%, var(--bg-sider-bottom) 100%);
  border-right: 1px solid var(--border, var(--border-surface));
  box-shadow: none;
  transition:
    opacity 0.16s ease,
    transform 0.16s ease,
    top 0.2s ease,
    bottom 0.2s ease,
    left 0.2s ease,
    border-radius 0.2s ease;
  &.session-panel-enter-from,
  &.session-panel-leave-to {
    opacity: 0;
    transform: translateX(-6px);
    pointer-events: none;
  }
  &.session-panel-floating {
    --session-navigation-bg: var(--gray-0);
    top: 6px;
    bottom: 6px;
    left: 6px;
    border: 1px solid var(--border-surface);
    border-radius: 14px;
    background: var(--gray-0);
    box-shadow: var(--shadow-popover);
  }
  .sidebar-sessions {
    margin-top: 0;
    padding-bottom: 12px;
  }
}
.session-peek-region {
  position: absolute;
  inset: 0 auto auto 0;
  width: 64px;
  height: 48px;
  padding: 0;
  border: 0;
  border-radius: 6px;
  background: transparent;
  cursor: pointer;
  pointer-events: auto;

  &:focus-visible {
    outline: 2px solid var(--main-color);
    outline-offset: -4px;

    &::after {
      content: '对话';
      color: var(--gray-600);
      font-size: 12px;
    }
  }
}
.session-panel-header {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: space-between;
  height: 38px;
  margin-top: 8px;
  padding: 0 12px;
  gap: 8px;
}
.brand-link {
  display: flex;
  flex: 1;
  min-width: 0;
  align-items: center;
  height: 34px;
  padding: 0 4px;
  text-decoration: none;
}
.brand-name {
  min-width: 0;
  overflow: hidden;
  color: var(--ink-1, var(--gray-1000));
  font-family: var(--font-display);
  font-size: 17px;
  font-weight: 700;
  letter-spacing: 0.015em;
  line-height: 20px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.session-panel-actions {
  display: flex;
  flex-shrink: 0;
  gap: 2px;
  button {
    width: 32px;
    height: 32px;
    border: 0;
    border-radius: 8px;
    background: transparent;
    color: var(--gray-600);
    cursor: pointer;
    &:hover,
    &.active,
    &[aria-expanded='true'] {
      background: var(--bg-sider-hover);
      color: var(--main-700);
    }
    &:focus-visible {
      outline: 2px solid var(--main-color);
      outline-offset: -2px;
    }
  }
}
.session-panel-nav {
  flex-shrink: 0;
  padding: 10px 10px 6px;
}
.session-panel-search {
  flex-shrink: 0;
  padding: 2px 10px 0;
}
.session-search-trigger {
  display: flex;
  align-items: center;
  gap: 7px;
  width: 100%;
  height: 34px;
  padding: 0 8px 0 10px;
  border: 1px solid var(--border, var(--border-surface));
  border-radius: 8px;
  background: var(--surface-glass, rgba(255, 255, 255, 0.68));
  color: var(--ink-3, var(--gray-600));
  cursor: pointer;
  transition:
    background-color 0.18s ease,
    border-color 0.18s ease,
    color 0.18s ease,
    box-shadow 0.18s ease;

  &:hover {
    border-color: var(--border-surface-hover);
    background: var(--gray-0);
    color: var(--ink-2, var(--gray-700));
    box-shadow: 0 4px 12px -8px rgba(var(--shadow-ink-rgb), 0.24);
  }

  &:focus-visible {
    outline: none;
    border-color: var(--accent, var(--main-700));
    box-shadow: 0 0 0 3px var(--color-focus-ring);
  }
}
.session-search-text {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  font-size: 12.5px;
  line-height: 1;
  text-align: left;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.session-search-shortcut {
  flex-shrink: 0;
  padding: 2px 5px;
  border: 1px solid var(--border, var(--border-surface));
  border-radius: 5px;
  background: var(--panel-2, var(--gray-50));
  color: var(--ink-3, var(--gray-500));
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 550;
  line-height: 1.2;
}
.session-panel-new-chat {
  display: flex;
  align-items: center;
  width: 100%;
  height: 40px;
  padding: 0 11px;
  border: 1px solid transparent;
  border-radius: 8px;
  background: var(--gradient-primary);
  box-shadow:
    0 1px 2px rgba(var(--shadow-ink-rgb), 0.16),
    0 10px 20px -10px rgba(var(--accent-rgb), 0.55);
  color: var(--color-on-primary, #ffffff);
  text-decoration: none;
  transition:
    background-color 0.18s ease,
    border-color 0.18s ease,
    color 0.18s ease,
    box-shadow 0.18s ease,
    transform 0.18s ease;
  .icon {
    flex: 0 0 17px;
    width: 17px;
    height: 17px;
    color: currentColor;
  }
  .nav-text {
    margin-left: 9px;
    font-size: 13.5px;
    font-weight: 650;
    line-height: 20px;
  }
  &:hover {
    border-color: transparent;
    background: var(--gradient-primary-hover);
    color: var(--color-on-primary, #ffffff);
    box-shadow:
      0 2px 4px rgba(var(--shadow-ink-rgb), 0.16),
      0 14px 24px -10px rgba(var(--accent-rgb), 0.6);
    transform: translateY(-1px);
  }
  &.active {
    border-color: transparent;
    background: var(--gradient-primary);
    box-shadow:
      0 1px 2px rgba(var(--shadow-ink-rgb), 0.16),
      0 10px 20px -10px rgba(var(--accent-rgb), 0.55);
    color: var(--color-on-primary, #ffffff);
    font-weight: 650;
  }
  &:focus-visible {
    outline: 2px solid var(--main-color);
    outline-offset: 2px;
  }
}
</style>
