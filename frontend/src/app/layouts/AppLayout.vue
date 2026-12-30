<script setup>
import { ref, onMounted, onUnmounted, computed, nextTick, provide, watch } from 'vue'
import { useElementSize, useMediaQuery } from '@vueuse/core'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import {
  ClipboardList,
  LibraryBig,
  HardDrive,
  PanelLeft,
  PanelLeftOpen,
  MessageCircle,
  MessageCirclePlus,
  Search,
  Server,
  UserRoundCog,
} from '@lucide/vue'

import { healthApi } from '@/apis/system_api'
import { useConfigStore } from '@/modules/settings/model/config'
import { useAgentStore } from '@/modules/agents/model/agent'
import { useChatThreadsStore } from '@/modules/session/model/chatThreads'
import { useChatUIStore } from '@/modules/session/model/chatUI'
import { useKnowledgeBaseStore } from '@/modules/knowledge/model/knowledgeBase'
import { useInfoStore } from '@/modules/settings/model/info'
import { useProjectsStore } from '@/modules/projects/model/projects'
import { useBackgroundJobsStore } from '@/modules/background-jobs/model/jobs'
import { useUserStore } from '@/modules/identity/model/user'
import { storeToRefs } from 'pinia'
import UserInfoComponent from '@/modules/settings/ui/UserInfoComponent.vue'
import BackgroundJobsDrawer from '@/modules/background-jobs/ui/BackgroundJobsDrawer.vue'
import SettingsModal from '@/modules/settings/ui/SettingsModal.vue'
import SessionNavigation from '@/modules/session/ui/SessionNavigation.vue'
import AgentNavIcon from './AgentNavIcon.vue'
import { createSessionRouteCache } from './sessionRouteCache'

const configStore = useConfigStore()
const agentStore = useAgentStore()
const chatThreadsStore = useChatThreadsStore()
const chatUIStore = useChatUIStore()
const knowledgeBaseStore = useKnowledgeBaseStore()
const infoStore = useInfoStore()
const projectsStore = useProjectsStore()
const jobsStore = useBackgroundJobsStore()
const userStore = useUserStore()
const { activeCount: activeCountRef, isDrawerOpen } = storeToRefs(jobsStore)

// Add state for settings modal
const showSettingsModal = ref(false)
const settingsInitialTab = ref('')

const route = useRoute()
const router = useRouter()
const isAgentView = computed(() => ['AgentComp', 'AgentCompWithThreadId'].includes(route.name))
const { sidebarCollapsed: sidebarPreference, lastThreadId, sessionsAutoPin, sessionPeekOpen } =
  storeToRefs(chatUIStore)
const normalNavigationRef = ref(null)
const expandSidebarButton = ref(null)
const collapseSidebarButton = ref(null)
const sessionArea = ref(null)
// 测量包含侧栏预留空间的宽度，固定后不会反向触发收起。
const { width: sessionAreaWidth } = useElementSize(sessionArea, undefined, { box: 'border-box' })
const layoutRef = ref(null)
// body zoom 缩放字号时按根布局的实际 CSS 宽度判断紧凑模式，而不是物理窗口宽度。
const { width: layoutWidth } = useElementSize(layoutRef, undefined, { box: 'border-box' })
const compactMedia = useMediaQuery('(max-width: 767px)')
const compactViewport = computed(() =>
  layoutWidth.value > 0 ? layoutWidth.value < 768 : compactMedia.value
)
const compactSidebarExpanded = ref(false)
const sidebarCollapsed = computed(() =>
  compactViewport.value ? !compactSidebarExpanded.value : sidebarPreference.value
)
const canPinSessions = computed(() => sessionAreaWidth.value >= 780)
const sessionsDocked = computed(
  () => sidebarCollapsed.value && isAgentView.value && canPinSessions.value && sessionsAutoPin.value
)
const sessionsVisible = computed(
  () => !sidebarCollapsed.value || (isAgentView.value && (sessionsDocked.value || sessionPeekOpen.value))
)

watch(compactViewport, () => {
  compactSidebarExpanded.value = false
})
watch(sidebarCollapsed, () => {
  sessionPeekOpen.value = false
  // 主栏尺寸已更新，首帧就按新宽度决定是否固定对话列表。
  if (sessionArea.value) sessionAreaWidth.value = sessionArea.value.getBoundingClientRect().width
}, { flush: 'post' })

// Provide settings modal methods to child components
const openSettingsModal = (tab) => {
  settingsInitialTab.value = tab || (userStore.isSuperAdmin ? 'base' : 'account')
  showSettingsModal.value = true
}

const getRemoteConfig = async () => {
  try {
    await configStore.refreshConfig()
  } catch (error) {
    console.warn('加载系统配置失败:', error)
  }
}

const getRemoteKnowledgeBase = async () => {
  try {
    await knowledgeBaseStore.loadKnowledgeBases()
  } catch (error) {
    console.warn('加载知识库列表失败:', error)
  }
}

const searchShortcutLabel = computed(() => {
  if (typeof navigator === 'undefined') return 'Ctrl K'
  return /Mac|iPhone|iPad/i.test(navigator.platform || navigator.userAgent) ? '⌘K' : 'Ctrl K'
})

const handleGlobalKeydown = (e) => {
  // Ctrl/⌘ + K：任意页面唤起全局搜索，和侧栏搜索入口保持一致。
  if (
    (e.ctrlKey || e.metaKey) &&
    !e.altKey &&
    !e.shiftKey &&
    e.key.toLowerCase() === 'k'
  ) {
    if (!userStore.isLoggedIn) return
    e.preventDefault()
    normalNavigationRef.value?.openSessionSearch?.()
    return
  }
  // Ctrl+Shift+D or Cmd+Shift+D: Toggle Debug Modal for SuperAdmin
  if ((e.ctrlKey || e.metaKey) && e.shiftKey && (e.key === 'D' || e.key === 'd')) {
    if (userStore.isSuperAdmin) {
      e.preventDefault()
      infoStore.showDebugModal = !infoStore.showDebugModal
    }
  }
}

let discoveryRequest = null
const knowledgeEnabled = ref(null)
provide('knowledgeEnabled', knowledgeEnabled)

/** 页面可见时重试未完成的能力发现，共用在途请求。 */
async function discoverDeployment() {
  if (knowledgeEnabled.value !== null || discoveryRequest) return
  const request = healthApi.getDiscovery()
  discoveryRequest = request
  try {
    const data = await request
    if (discoveryRequest !== request) return
    knowledgeEnabled.value = data?.capabilities?.features?.knowledge === true
    if (knowledgeEnabled.value) void getRemoteKnowledgeBase()
  } catch (error) {
    if (discoveryRequest === request) console.warn('加载系统能力失败，将在页面可见时重试:', error)
  } finally {
    if (discoveryRequest === request) discoveryRequest = null
  }
}

function handleDiscoveryVisibility() {
  if (document.visibilityState === 'visible') void discoverDeployment()
}

onMounted(() => {
  window.addEventListener('keydown', handleGlobalKeydown)
  if (typeof document !== 'undefined') document.addEventListener('visibilitychange', handleDiscoveryVisibility)
  void discoverDeployment()
  // 各 Store 自行处理错误，导航不等待无依赖的品牌或配置请求。
  void infoStore.loadInfoConfig()
  void initAgentNavigation()
  void getRemoteConfig()
  // 仅管理员加载后台作业数据
  if (userStore.isAdmin) {
    jobsStore.loadJobs()
  }
  startThreadStatusSync()
})

// 低频刷新侧边栏线程状态，让后台线程完成时也能从 loading 转为 ready/done。
const THREAD_STATUS_SYNC_INTERVAL_MS = 12 * 1000
let threadStatusSyncTimer = null

const startThreadStatusSync = () => {
  if (threadStatusSyncTimer) return
  threadStatusSyncTimer = setInterval(() => {
    if (typeof document !== 'undefined' && document.visibilityState !== 'visible') return
    void discoverDeployment()
    if (sessionsVisible.value) void chatThreadsStore.syncThreadStatuses()
  }, THREAD_STATUS_SYNC_INTERVAL_MS)
}

onUnmounted(() => {
  discoveryRequest = null
  if (typeof document !== 'undefined') document.removeEventListener('visibilitychange', handleDiscoveryVisibility)
  window.removeEventListener('keydown', handleGlobalKeydown)
  if (threadStatusSyncTimer) {
    clearInterval(threadStatusSyncTimer)
    threadStatusSyncTimer = null
  }
})

const sessionRouteCache = createSessionRouteCache(router)
onUnmounted(sessionRouteCache.dispose)

const activeJobCount = computed(() => activeCountRef.value || 0)
const productName = computed(() => infoStore.branding.name || 'XWork')

// 下面是导航菜单部分，添加智能体项
/** 展开时主导航直接新建对话，收起时仍回到最近会话。 */
const primaryNavItem = computed(() => {
  if (!sidebarCollapsed.value) {
    return {
      name: '新对话',
      path: router.resolve({ name: 'AgentComp' }).path,
      activePaths: ['/agent'],
      // 只有停在新建页才算激活，router-link 的包含匹配会把会话路由也算进来。
      exactActive: true,
      linkActiveClass: '',
      icon: MessageCirclePlus,
      activeIcon: MessageCirclePlus
    }
  }
  return {
    name: '对话',
    path: lastThreadId.value
      ? router.resolve({ name: 'AgentCompWithThreadId', params: { thread_id: lastThreadId.value } }).path
      : '/agent',
    activePaths: ['/agent'],
    linkActiveClass: 'active',
    icon: MessageCircle,
    activeIcon: MessageCircle
  }
})

const secondaryNavItems = computed(() => {
  const items = []

  items.push({
    name: '专家智能体',
    path: '/agent-manage',
    icon: AgentNavIcon,
    activeIcon: AgentNavIcon
  })

  items.push({
    name: '个人空间',
    path: '/workspace',
    icon: HardDrive,
    activeIcon: HardDrive
  })

  items.push({
    name: userStore.isAdmin && knowledgeEnabled.value ? '知识库 · 技能' : '技能',
    path:
      userStore.isAdmin && knowledgeEnabled.value
        ? '/extensions?tab=knowledge'
        : '/extensions?tab=skills',
    activePaths: ['/extensions'],
    icon: LibraryBig,
    activeIcon: LibraryBig
  })

  if (userStore.isSuperAdmin) {
    items.push({
      name: '基础设施',
      path: '/infrastructure',
      activePaths: ['/infrastructure'],
      icon: Server,
      activeIcon: Server
    })
  }
  if (userStore.isAdmin) {
    items.push({
      name: '系统管理',
      path: '/system-manage',
      icon: UserRoundCog,
      activeIcon: UserRoundCog
    })
  }


  return items
})

const isNavItemActive = (item) => {
  const activePaths = item.activePaths || [item.path]
  if (item.exactActive) {
    return activePaths.some((path) => route.path === path)
  }
  return activePaths.some((path) => route.path === path || route.path.startsWith(`${path}/`))
}

/** 主导航切换后，把键盘焦点交给新布局里的侧栏按钮。 */
const setSidebarCollapsed = async (collapsed) => {
  const previousToggle = collapsed ? collapseSidebarButton : expandSidebarButton
  const nextToggle = collapsed ? expandSidebarButton : collapseSidebarButton
  const focusedToggle = document.activeElement === previousToggle.value
  if (compactViewport.value) compactSidebarExpanded.value = !collapsed
  else sidebarPreference.value = collapsed
  if (focusedToggle) {
    await nextTick()
    nextToggle.value?.focus()
  }
}

const toggleSidebar = () => {
  setSidebarCollapsed(!sidebarCollapsed.value)
}

const initAgentNavigation = async () => {
  try {
    await Promise.all([loadProjects(), chatThreadsStore.loadThreads(), agentStore.initialize()])
  } catch (error) {
    console.warn('加载对话导航失败:', error)
  }
}

const loadProjects = async () => {
  try {
    await projectsStore.loadProjects()
  } catch (error) {
    console.warn('加载项目导航失败:', error)
  }
}


watch(
  () => [route.path, route.params.thread_id],
  () => {
    if (!isAgentView.value) return
    const threadId = typeof route.params.thread_id === 'string' ? route.params.thread_id : null
    lastThreadId.value = threadId
  },
  { immediate: true }
)

// Provide settings modal methods to child components
provide('settingsModal', {
  openSettingsModal,
  closeSettingsModal: () => { showSettingsModal.value = false }
})
</script>

<template>
  <div
    ref="layoutRef"
    class="app-layout"
    :class="{
      'sidebar-collapsed': sidebarCollapsed,
      'agent-layout': isAgentView,
      'is-compact-viewport': compactViewport
    }"
  >
    <div class="header">
      <div class="sidebar-brand" @click.stop>
        <router-link v-if="!sidebarCollapsed" to="/" class="brand-link">
          <img :src="infoStore.branding.logo" alt="" class="brand-logo" />
          <span class="brand-name">{{ productName }}</span>
        </router-link>
        <button
          v-else
          ref="expandSidebarButton"
          type="button"
          class="brand-link brand-expand-button"
          aria-label="展开侧边栏"
          @click="setSidebarCollapsed(false)"
        >
          <img :src="infoStore.branding.logo" alt="" class="brand-logo brand-logo-image" />
          <PanelLeftOpen class="brand-expand-icon" size="20" />
        </button>
        <div v-if="!sidebarCollapsed" class="sidebar-header-actions" aria-label="侧边栏操作">
          <button
            type="button"
            class="sidebar-header-action"
            :class="{ active: normalNavigationRef?.sessionSearchOpen }"
            :aria-label="`搜索对话与文件 (${searchShortcutLabel})`"
            aria-keyshortcuts="Meta+K Control+K"
            :title="`搜索对话与文件 (${searchShortcutLabel})`"
            @click="normalNavigationRef?.openSessionSearch()"
          >
            <Search size="17" />
          </button>
          <button
            ref="collapseSidebarButton"
            type="button"
            class="sidebar-header-action"
            aria-label="折叠侧边栏"
            @click="toggleSidebar"
          >
            <PanelLeft size="17" />
          </button>
        </div>
      </div>
      <div class="nav">
        <RouterLink
          :to="primaryNavItem.path"
          class="nav-item"
          :class="{ active: isNavItemActive(primaryNavItem) }"
          :aria-label="primaryNavItem.name"
          :active-class="primaryNavItem.linkActiveClass"
          @click.stop
        >
          <a-tooltip placement="right" :open="sidebarCollapsed ? undefined : false">
            <template #title>{{ primaryNavItem.name }}</template>
            <component
              class="icon"
              :is="
                isNavItemActive(primaryNavItem) ? primaryNavItem.activeIcon : primaryNavItem.icon
              "
              size="18"
              aria-hidden="true"
            />
          </a-tooltip>
          <span class="nav-text">{{ primaryNavItem.name }}</span>
        </RouterLink>
        <RouterLink
          v-for="(item, index) in secondaryNavItems"
          :key="index"
          :to="item.path"
          v-show="!item.hidden"
          class="nav-item"
          :class="{ active: isNavItemActive(item) }"
          :aria-label="item.name"
          :active-class="item.action ? '' : 'active'"
          @click.stop
        >
          <a-tooltip placement="right" :open="sidebarCollapsed ? undefined : false">
            <template #title>{{ item.name }}</template>
            <component
              class="icon"
              :is="isNavItemActive(item) ? item.activeIcon : item.icon"
              size="18"
              aria-hidden="true"
            />
          </a-tooltip>
          <span class="nav-text">{{ item.name }}</span>
        </RouterLink>
      </div>
      <div class="fill">
        <SessionNavigation
          ref="normalNavigationRef"
          v-show="!sidebarCollapsed"
          :visible="!sidebarCollapsed"
        />
      </div>
      <div class="foo">
        <!-- 用户信息组件 -->
        <div class="nav-item user-info" @click.stop>
          <UserInfoComponent :show-role="!sidebarCollapsed">
            <template v-if="userStore.isAdmin" #actions>
              <a-tooltip placement="top" title="后台作业">
                <button
                  class="user-job-center"
                  :class="{ active: isDrawerOpen }"
                  type="button"
                  aria-label="后台作业"
                  @click.stop="jobsStore.openDrawer()"
                >
                  <a-badge
                    :count="activeJobCount"
                    :overflow-count="99"
                    class="job-center-badge"
                    size="small"
                  >
                    <ClipboardList class="icon" size="16" />
                  </a-badge>
                </button>
              </a-tooltip>
            </template>
          </UserInfoComponent>
        </div>
      </div>
    </div>
    <main
      id="app-router-view"
      ref="sessionArea"
      :class="{ 'session-area': isAgentView && sidebarCollapsed, 'sessions-docked': sessionsDocked }"
    >
      <SessionNavigation
        v-if="sidebarCollapsed"
        panel
        :active="isAgentView"
        :can-pin="canPinSessions"
        :docked="sessionsDocked"
      />
      <router-view v-slot="{ Component, route }">
        <keep-alive>
          <component
            :is="Component"
            v-if="route.meta.keepAlive !== false"
            :key="sessionRouteCache.key(route)"
            @session-created="sessionRouteCache.adopt"
          />
        </keep-alive>
        <component :is="Component" v-if="route.meta.keepAlive === false" />
      </router-view>
    </main>

    <BackgroundJobsDrawer v-if="userStore.isAdmin" />
    <SettingsModal
      v-model:visible="showSettingsModal"
      :initial-tab="settingsInitialTab"
      @close="() => (showSettingsModal = false)"
    />
  </div>
</template>

<style lang="less" scoped>
// Less 变量定义
@sidebar-width: 230px;
@sidebar-collapsed-width: 52px;
@sidebar-padding-y: 6px;
@sidebar-padding-x: 8px;
@sidebar-border-width: 1px;
@sidebar-item-height: 38px;
@sidebar-item-padding-x: 10px;
@sidebar-icon-size: 16px;
@brand-logo-size: 28px;
@sidebar-collapsed-content-width: @sidebar-collapsed-width - @sidebar-border-width;
@sidebar-collapsed-icon-padding-x: (
  (@sidebar-collapsed-content-width - @sidebar-icon-size - (2 * @sidebar-border-width)) / 2
);
@sidebar-collapsed-brand-padding-x: ((@sidebar-collapsed-content-width - @brand-logo-size) / 2);
@sidebar-collapsed-brand-icon-padding-x: (
  (@sidebar-collapsed-content-width - @sidebar-icon-size) / 2
);
@sidebar-footer-fade-height: 40px;

.app-layout {
  display: flex;
  flex-direction: row;
  width: 100%;
  height: calc(100dvh / var(--ui-scale, 1));
  min-width: min(var(--min-width), 100%);
}

div.header,
#app-router-view {
  height: 100%;
  max-width: 100%;
}

#app-router-view {
  --session-panel-width: 250px;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  grid-template-rows: minmax(0, 1fr);
  flex: 1;
  min-width: 0;
  overflow-y: auto;

  &.session-area {
    position: relative;
  }

  &.sessions-docked {
    padding-inline-start: var(--session-panel-width);
  }
}

.agent-layout > .header {
  // 对话列表在两处之间切换，主栏和正文同一帧交接空间。
  transition: none;
}

.header {
  position: relative;
  display: flex;
  flex-direction: column;
  flex: 0 0 @sidebar-width;
  justify-content: flex-start;
  align-items: stretch;
  gap: 0;
  background:
    linear-gradient(180deg, var(--bg-sider-top) 0%, var(--bg-sider-mid) 52%, var(--bg-sider-bottom) 100%);
  height: 100%;
  width: @sidebar-width;
  border-right: 1px solid var(--border, var(--border-surface));
  box-shadow: none;
  overflow: hidden;
  user-select: none;
  z-index: 5;
  transition:
    width 0.18s ease,
    flex-basis 0.18s ease;

  /* 品牌区下方的柔和氛围光，只负责把侧栏与纯白卡片区分开。 */
  &::before {
    content: '';
    position: absolute;
    inset: 0 0 auto;
    height: 190px;
    background:
      radial-gradient(
        ellipse 92% 82% at 16% 0%,
        rgba(var(--accent-rgb), 0.14),
        transparent 72%
      );
    pointer-events: none;
  }

  > * {
    position: relative;
    z-index: 1;
  }

  .nav {
    display: flex;
    flex: 0 0 auto;
    flex-direction: column;
    justify-content: flex-start;
    align-items: stretch;
    position: relative;
    gap: 3px;
    margin-top: 10px;
    padding: 0 @sidebar-padding-x;
  }

  .sidebar-brand,
  :deep(.session-nav-section:not(.sidebar-sessions)),
  .github,
  .user-info {
    flex-shrink: 0;
  }

  .fill {
    display: flex;
    flex-direction: column;
    flex: 1 1 0;
    min-height: 0;

    :deep(.session-list) {
      // 末行和键盘焦点滚入渐隐区域上方，避免始终被用户栏遮住。
      padding-bottom: @sidebar-footer-fade-height;
      scroll-padding-bottom: @sidebar-footer-fade-height;
    }
  }

  .foo {
    position: relative;
    z-index: 1;
    flex: 0 0 auto;
    margin-top: auto;
    background: transparent;
    padding: 0 @sidebar-padding-x @sidebar-padding-y;

    &::before {
      content: '';
      position: absolute;
      right: 0;
      bottom: 100%;
      left: 0;
      height: @sidebar-footer-fade-height;
      background: linear-gradient(to bottom, transparent, var(--bg-sider) 82%);
      pointer-events: none;
    }
  }

  .sidebar-brand {
    display: flex;
    align-items: center;
    justify-content: space-between;
    height: @sidebar-item-height;
    margin-top: @sidebar-padding-y;
    padding: 0 @sidebar-padding-x;
    gap: 8px;
  }

  .brand-link {
    display: flex;
    flex: 1 1 auto;
    align-items: center;
    min-width: 0;
    height: @sidebar-item-height;
    color: var(--gray-900);
    text-decoration: none;
    border: 0;
    background: transparent;
    padding: 0 4px;
    cursor: pointer;
  }

  .brand-logo {
    flex: 0 0 @brand-logo-size;
    width: @brand-logo-size;
    height: @brand-logo-size;
    border-radius: 9px;
    object-fit: contain;
    box-shadow:
      0 1px 2px rgba(var(--shadow-ink-rgb), 0.16),
      0 6px 14px -4px rgba(var(--accent-rgb), 0.28);
  }

  .brand-name {
    min-width: 0;
    margin-left: 10px;
    overflow: hidden;
    color: var(--gray-1000);
    font-size: 16px;
    font-weight: 750;
    letter-spacing: -0.01em;
    line-height: 20px;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .sidebar-header-actions {
    display: inline-flex;
    flex: 0 0 auto;
    align-items: center;
    gap: 2px;
  }

  .sidebar-header-action {
    display: inline-flex;
    flex: 0 0 30px;
    align-items: center;
    justify-content: center;
    width: 30px;
    height: 30px;
    border: 0;
    border-radius: 8px;
    background: transparent;
    color: var(--gray-600);
    cursor: pointer;
    transition:
      background-color 0.2s ease,
      border-color 0.2s ease,
      color 0.2s ease;

    &:hover,
    &:focus-visible {
      background: var(--bg-sider-hover);
      color: var(--main-color);
      outline: none;
    }
    &.active {
      background: var(--bg-sider-hover);
      color: var(--main-color);
    }
  }

  .nav-item {
    position: relative;
    display: flex;
    align-items: center;
    justify-content: flex-start;
    width: 100%;
    height: @sidebar-item-height;
    padding: 0 @sidebar-item-padding-x;
    border: 1px solid transparent;
    border-radius: 8px;
    background-color: transparent;
    color: var(--gray-700);
    font-size: 13.5px;
    font-weight: 450;
    transition:
      background-color 0.2s ease-in-out,
      border-color 0.2s ease-in-out,
      color 0.2s ease-in-out,
      box-shadow 0.2s ease-in-out;
    margin: 0;
    text-decoration: none;
    cursor: pointer;
    outline: none;

    .icon {
      flex: 0 0 @sidebar-icon-size;
      width: @sidebar-icon-size;
      height: @sidebar-icon-size;
      color: var(--gray-600);
      transition: color 0.2s ease;
    }

    .nav-text {
      min-width: 0;
      max-width: 140px;
      margin-left: 9px;
      overflow: hidden;
      line-height: 20px;
      font-weight: inherit;
      text-overflow: ellipsis;
      white-space: nowrap;
      transition:
        opacity 0.12s ease,
        margin-left 0.18s ease,
        max-width 0.18s ease;
    }

    & > svg:focus {
      outline: none;
    }
    & > svg:focus-visible {
      outline: none;
    }

    &.primary-action {
      min-height: 40px;
      margin: 2px 2px 14px;
      border-color: transparent;
      border-radius: 8px;
      background: var(--gradient-primary);
      color: var(--color-on-primary, #ffffff);
      font-weight: 650;
      box-shadow:
        0 1px 2px rgba(var(--shadow-ink-rgb), 0.16),
        0 10px 20px -10px rgba(var(--accent-rgb), 0.55);

      .icon {
        color: currentColor;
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

      &:active {
        transform: translateY(0);
      }
    }

    &.warning {
      color: var(--color-error-500);
    }

    &:hover {
      border-color: transparent;
      background-color: var(--bg-sider-hover);
      color: var(--gray-1000);

      .icon {
        color: var(--main-color);
      }
    }

    &.active {
      border-color: transparent;
      background: var(--accent-soft, rgba(var(--accent-rgb), 0.1));
      box-shadow: none;
      font-weight: 650;
      color: var(--accent-strong, var(--main-800));

      &::before {
        display: none;
      }

      .icon {
        color: var(--main-700);
      }
    }

    &.api-docs {
      padding: 10px 12px;
    }
    &.docs {
      display: none;
    }
    &.theme-toggle-nav {
      .theme-toggle-icon {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 100%;
        height: 100%;
        cursor: pointer;
        color: var(--gray-1000);
        transition: color 0.2s ease-in-out;

        &:hover {
          color: var(--main-color);
        }
      }
    }
    &.user-info {
      height: 42px;
      padding: 0;
      overflow: hidden;
      border: 1px solid transparent;
      border-radius: 8px;
      background: transparent;
      box-shadow: none;

      &:hover,
      &:focus-within,
      &:has(.is-open) {
        border-color: var(--border-surface);
        border-radius: 8px;
        background: color-mix(in srgb, var(--gray-0) 62%, transparent);
        box-shadow: 0 4px 12px -8px rgba(var(--shadow-ink-rgb), 0.28);
      }

      :deep(.user-info-component) {
        width: 100%;
      }

      :deep(.user-info-dropdown) {
        width: 100%;
        height: 40px;
        padding: 0 4px;
        box-sizing: border-box;
        border-radius: 9px;
        color: var(--gray-800);
        transition:
          background-color 0.2s ease,
          color 0.2s ease;
      }

      :deep(.user-info-dropdown:hover) {
        background: transparent;
        color: var(--gray-900);
      }
      :deep(.user-name) {
        flex: 1 1 auto;
        color: var(--gray-800);
        font-size: 13px;
        font-weight: 500;
      }

      :deep(.user-avatar) {
        box-shadow: none;
      }

      :deep(.avatar-image) {
        border-width: 1px;
      }

      :deep(.user-job-center) {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 28px;
        height: 28px;
        padding: 0;
        border: 1px solid transparent;
        border-radius: 6px;
        background: transparent;
        color: var(--gray-600);
        cursor: pointer;
        transition:
          background-color 0.2s ease,
          color 0.2s ease;

        &:hover,
        &.active {
          border-color: var(--gray-200);
          background: var(--gray-100);
          color: var(--gray-900);
        }

        &:focus-visible {
          outline: 2px solid var(--gray-500);
          outline-offset: 1px;
        }

        .job-center-badge {
          display: flex;
          justify-content: center;
        }

        .icon {
          display: block;
          width: 16px;
          height: 16px;
        }
      }
    }
  }
}

.app-layout.sidebar-collapsed {
  .header {
    overflow: visible;
    flex-basis: @sidebar-collapsed-width;
    width: @sidebar-collapsed-width;
    align-items: stretch;

    .sidebar-brand {
      justify-content: flex-start;
      width: 100%;
      margin-top: @sidebar-padding-y;
      padding: 0;
    }

    .brand-expand-button {
      flex: 0 0 100%;
      justify-content: flex-start;
      width: 100%;
      padding: 0;
      border-radius: 8px;

      .brand-logo-image {
        margin-left: @sidebar-collapsed-brand-padding-x;
      }

      .brand-expand-icon {
        display: none;
        margin-left: @sidebar-collapsed-brand-icon-padding-x;
        width: @sidebar-icon-size;
        height: @sidebar-icon-size;
        color: var(--main-color);
      }

      &:hover,
      &:focus-visible {
        background: var(--bg-sider-hover);
        outline: none;

        .brand-logo-image {
          display: none;
        }

        .brand-expand-icon {
          display: block;
        }
      }
    }

    .nav {
      align-items: center;
      width: 100%;
      padding: 0;

      .nav-item {
        width: @sidebar-item-height;
        padding: 0;
        justify-content: center;
      }
    }

    .foo {
      padding: 0 0 @sidebar-padding-y;

      &::before {
        display: none;
      }
    }

    .nav-item {
      justify-content: flex-start;
      width: 100%;
      padding: 0 @sidebar-collapsed-icon-padding-x;

      &.active {
        background: var(--accent-soft, rgba(var(--accent-rgb), 0.1));
        border-color: transparent;
        box-shadow: none;

        &::before {
          display: none;
        }
      }

      .nav-text {
        max-width: 0;
        margin-left: 0;
        opacity: 0;
        pointer-events: none;
      }

      &.user-info {
        // 收起时用户卡片收窄居中，与图标导航项一致，避免悬停卡片贴满侧栏两边
        width: 40px;
        margin: 0 auto;
        padding: 0;

        :deep(.user-info-dropdown) {
          padding: 0;
        }

        :deep(.user-info-actions) {
          display: none;
        }
      }
    }
  }
}
@media (max-width: 767px) {
  .app-layout {
    min-width: 0;
  }
}
.app-layout.is-compact-viewport {
  min-width: 0;
  #app-router-view {
    --session-panel-width: min(250px, max(180px, calc(100vw / var(--ui-scale, 1) - 76px)));
  }
}
</style>
