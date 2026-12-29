<template>
  <a-modal
    v-model:open="visible"
    :title="null"
    width="90%"
    :style="{ maxWidth: '980px', minWidth: '320px', top: 'calc(5 * var(--vh))' }"
    :footer="null"
    :closable="false"
    @cancel="handleClose"
    class="settings-modal"
    :destroyOnClose="true"
    :bodyStyle="{ padding: 0 }"
  >
    <div class="settings-container">
      <button class="settings-close-btn lucide-icon-btn" @click="handleClose" aria-label="关闭设置">
        <X :size="16" />
      </button>

      <!-- 侧边栏 (Desktop) -->
      <div class="settings-sider">
        <div class="settings-sider-nav">
          <button
            type="button"
            class="sider-item"
            :class="{ activesec: activeTab === 'account' }"
            :aria-pressed="activeTab === 'account'"
            @click="activeTab = 'account'"
            v-if="userStore.isLoggedIn"
          >
            <CircleUser class="icon" :size="18" />
            <span>账户设置</span>
          </button>
          <button
            v-if="userStore.isLoggedIn"
            type="button"
            class="sider-item"
            :class="{ activesec: activeTab === 'apiKeys' }"
            :aria-pressed="activeTab === 'apiKeys'"
            @click="activeTab = 'apiKeys'"
          >
            <KeyRound class="icon" :size="18" />
            <span>API Key</span>
          </button>
          <button
            type="button"
            class="sider-item"
            :class="{ activesec: activeTab === 'base' }"
            :aria-pressed="activeTab === 'base'"
            @click="activeTab = 'base'"
            v-if="userStore.isSuperAdmin"
          >
            <Settings class="icon" :size="18" />
            <span>基本设置</span>
          </button>
          <button
            type="button"
            class="sider-item"
            :class="{ activesec: activeTab === 'security' }"
            :aria-pressed="activeTab === 'security'"
            @click="activeTab = 'security'"
            v-if="userStore.isSuperAdmin"
          >
            <ShieldCheck class="icon" :size="18" />
            <span>安全设置</span>
          </button>
          <button
            type="button"
            class="sider-item"
            :class="{ activesec: activeTab === 'ocr' }"
            :aria-pressed="activeTab === 'ocr'"
            @click="activeTab = 'ocr'"
            v-if="userStore.isSuperAdmin"
          >
            <ScanText class="icon" :size="18" />
            <span>OCR 配置</span>
          </button>
          <button
            type="button"
            v-if="userStore.isSuperAdmin"
            class="sider-item"
            :class="{ activesec: activeTab === 'webSearch' }"
            :aria-pressed="activeTab === 'webSearch'"
            @click="activeTab = 'webSearch'"
          >
            <Globe class="icon" :size="18" />
            <span>网络搜索</span>
          </button>
          <button
            type="button"
            class="sider-item"
            :class="{ activesec: activeTab === 'appearance' }"
            :aria-pressed="activeTab === 'appearance'"
            @click="activeTab = 'appearance'"
          >
            <Palette class="icon" :size="18" />
            <span>外观设置</span>
          </button>
        </div>
      </div>

      <!-- 顶部导航 (Mobile) -->
      <div class="settings-mobile-nav">
        <button
          type="button"
          class="nav-item"
          :class="{ active: activeTab === 'account' }"
          :aria-pressed="activeTab === 'account'"
          @click="activeTab = 'account'"
          v-if="userStore.isLoggedIn"
        >
          账户设置
        </button>
          <button
            v-if="userStore.isLoggedIn"
            type="button"
            class="nav-item"
            :class="{ active: activeTab === 'apiKeys' }"
            :aria-pressed="activeTab === 'apiKeys'"
            @click="activeTab = 'apiKeys'"
          >
            API Key
          </button>
        <button
          type="button"
          class="nav-item"
          :class="{ active: activeTab === 'base' }"
          :aria-pressed="activeTab === 'base'"
          @click="activeTab = 'base'"
          v-if="userStore.isSuperAdmin"
        >
          基本设置
        </button>
        <button
          type="button"
          class="nav-item"
          :class="{ active: activeTab === 'security' }"
          :aria-pressed="activeTab === 'security'"
          @click="activeTab = 'security'"
          v-if="userStore.isSuperAdmin"
        >
          安全设置
        </button>
        <button
          type="button"
          class="nav-item"
          :class="{ active: activeTab === 'ocr' }"
          :aria-pressed="activeTab === 'ocr'"
          @click="activeTab = 'ocr'"
          v-if="userStore.isSuperAdmin"
        >
          OCR 配置
        </button>
        <button
          type="button"
          v-if="userStore.isSuperAdmin"
          class="nav-item"
          :class="{ active: activeTab === 'webSearch' }"
          :aria-pressed="activeTab === 'webSearch'"
          @click="activeTab = 'webSearch'"
        >网络搜索</button>
        <button
          type="button"
          class="nav-item"
          :class="{ active: activeTab === 'appearance' }"
          :aria-pressed="activeTab === 'appearance'"
          @click="activeTab = 'appearance'"
        >
          外观设置
        </button>
      </div>

      <!-- 内容区域 -->
      <div class="settings-content-wrapper">
        <div class="settings-content">
          <div
            v-show="activeTab === 'account'"
            v-if="userStore.isLoggedIn && loadedTabs.has('account')"
          >
            <AccountSettingsComponent />
          </div>

          <div v-show="activeTab === 'apiKeys'" v-if="userStore.isLoggedIn && loadedTabs.has('apiKeys')">
            <ApiKeyManagementComponent />
          </div>

          <div v-show="activeTab === 'base'" v-if="userStore.isSuperAdmin && loadedTabs.has('base')">
            <BasicSettingsSection />
          </div>

          <div v-show="activeTab === 'ocr'" v-if="userStore.isSuperAdmin && loadedTabs.has('ocr')">
            <OCRSettingsSection />
          </div>
          <div v-show="activeTab === 'security'" v-if="userStore.isSuperAdmin && loadedTabs.has('security')">
            <SecuritySettingsSection />
          </div>
          <div v-show="activeTab === 'webSearch'" v-if="userStore.isSuperAdmin && loadedTabs.has('webSearch')">
            <WebSearchSettingsSection />
          </div>
          <div v-show="activeTab === 'appearance'" v-if="loadedTabs.has('appearance')">
            <AppearanceSettingsSection />
          </div>
        </div>
      </div>
    </div>
  </a-modal>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useUserStore } from '@/modules/identity'
import {
  CircleUser,
  Globe,
  KeyRound,
  Palette,
  Settings,
  ShieldCheck,
  ScanText,
  X
} from '@lucide/vue'
import { createAsyncPanel } from '@/shared/lib/asyncPanel'

const AccountSettingsComponent = createAsyncPanel(
  () => import('@/modules/settings/ui/AccountSettingsComponent.vue')
)
const ApiKeyManagementComponent = createAsyncPanel(
  () => import('@/modules/settings/ui/ApiKeyManagementComponent.vue')
)
const BasicSettingsSection = createAsyncPanel(() => import('@/modules/settings/ui/BasicSettingsSection.vue'))
const SecuritySettingsSection = createAsyncPanel(() => import('@/modules/settings/ui/SecuritySettingsSection.vue'))
const OCRSettingsSection = createAsyncPanel(() => import('@/modules/settings/ui/OCRSettingsSection.vue'))
const WebSearchSettingsSection = createAsyncPanel(() => import('@/modules/settings/ui/WebSearchSettingsSection.vue'))
const AppearanceSettingsSection = createAsyncPanel(
  () => import('@/modules/settings/ui/AppearanceSettingsSection.vue')
)

const props = defineProps({
  visible: {
    type: Boolean,
    default: false
  },
  initialTab: {
    type: String,
    default: ''
  }
})

const emit = defineEmits(['update:visible', 'close'])

const userStore = useUserStore()
const activeTab = ref('account')
const loadedTabs = ref(new Set())

const visible = computed({
  get: () => props.visible,
  set: (value) => emit('update:visible', value)
})

const availableTabs = computed(() => {
  const tabs = []
  if (userStore.isLoggedIn) tabs.push('account', 'apiKeys')
  if (userStore.isSuperAdmin) tabs.push('base', 'security', 'ocr', 'webSearch')
  tabs.push('appearance')
  return tabs
})

const setActiveTab = (preferredTab) => {
  if (preferredTab && availableTabs.value.includes(preferredTab)) {
    activeTab.value = preferredTab
    return
  }
  if (userStore.isSuperAdmin) activeTab.value = 'base'
  else if (availableTabs.value.includes('account')) activeTab.value = 'account'
  else activeTab.value = 'appearance'
}

const handleClose = () => {
  emit('close')
}

watch(
  () => [props.visible, props.initialTab],
  ([newVal]) => {
    if (newVal) {
      setActiveTab(props.initialTab)
    }
  },
  { immediate: true }
)

// 已访问页保持挂载，切换设置项不会丢失原有表单状态。
watch(
  [visible, activeTab],
  ([open, tab]) => {
    if (!open) loadedTabs.value.clear()
    if (open && tab) loadedTabs.value.add(tab)
  },
  { immediate: true }
)
</script>

<style lang="less">
.settings-modal.ant-modal {
  .ant-modal-content {
    border: 1px solid var(--gray-200);
    display: flex;
    flex-direction: column;
    position: relative;
    padding: 0;
    overflow: hidden;
  }

  .ant-modal-body {
    padding: 0;
  }
}

.settings-sider-nav .sider-item,
.settings-mobile-nav .nav-item {
  border: 0;
  background: transparent;
  font-family: inherit;

  &:focus-visible {
    outline: 2px solid var(--main-color);
    outline-offset: -2px;
  }
}

.settings-container {
  display: flex;
  height: min(calc(84 * var(--vh)), 840px);
  width: 100%;
  position: relative;

  @media (max-width: 900px) {
    flex-direction: column;
  }
}

.settings-close-btn {
  position: absolute;
  top: 10px;
  left: 14px;
  width: 32px;
  height: 32px;
  border: none;
  border-radius: 8px;
  background: var(--gray-50);
  color: var(--gray-700);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  z-index: 2;

  &:hover {
    background: var(--gray-200);
    color: var(--gray-900);
  }
}

.settings-sider {
  width: 176px;
  height: 100%;
  padding: 52px 10px 12px;
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  background: var(--gray-50);
  border-right: 1px solid var(--gray-150);

  @media (max-width: 900px) {
    display: none;
  }

  .settings-sider-nav {
    display: flex;
    flex-direction: column;
    gap: 8px;
    width: 100%;
  }

  .sider-item {
    width: 100%;
    padding: 8px 12px;
    cursor: pointer;
    transition:
      background-color 0.18s ease,
      color 0.18s ease,
      box-shadow 0.18s ease;
    text-align: left;
    font-size: 14px;
    font-weight: 500;
    border-radius: 9px;
    color: var(--gray-700);
    display: flex;
    align-items: center;
    gap: 10px;

    .icon {
      font-size: 14px; /* Slightly adjusted to align better, SettingView uses h() icon defaults */
      color: var(--gray-500);
      transition: color 0.18s ease;
    }

    &:hover {
      background: var(--gray-100);
      color: var(--gray-900);
    }

    &.activesec {
      background: linear-gradient(
        90deg,
        color-mix(in srgb, var(--main-500) 13%, var(--gray-0)) 0%,
        color-mix(in srgb, var(--main-500) 4%, var(--gray-0)) 100%
      );
      box-shadow: inset 2px 0 0 var(--main-600);
      color: var(--main-800);
      font-weight: 600;

      .icon {
        color: var(--main-color);
      }
    }
  }

}

/* Content Area */
:root.dark .settings-modal .settings-sider {
  background: var(--gray-0);
  border-right-color: var(--gray-150);
}

:root.dark .settings-modal .ant-modal-content {
  border-color: var(--border-surface);
  box-shadow: 0 28px 72px rgba(0, 0, 0, 0.5), var(--shadow-popover);
}

:root.dark .settings-modal .settings-content-wrapper {
  background: var(--gray-10);
}

.settings-content-wrapper {
  flex: 1;
  height: 100%;
  min-height: 0;
  max-width: calc(100% - 176px);
  min-width: 0;
  display: flex;
  flex-direction: column;
  background: var(--gray-0);
  padding: 0;

  @media (max-width: 900px) {
    max-width: 100%;
    height: auto;
    padding: 8px;
  }

  .settings-content {
    /* 顶部让出左上角悬浮关闭按钮区域（top 10px + 32px 高）；≤900px 由下方媒体查询保持紧凑内边距 */
    padding: 16px;
    padding-top: 50px;
    overflow-y: scroll;
    height: auto;
    flex: 1;
    min-height: 0;

    > div:has(> .async-panel-loading) {
      height: 100%;
    }

    @media (max-width: 900px) {
      height: auto;
      padding: 10px 12px 12px;
    }
  }
}

/* Mobile Styles */
.settings-mobile-nav {
  display: none;
  overflow-x: auto;
  border-bottom: 1px solid var(--gray-150);
  background: var(--gray-0);
  padding: 0;
  padding-left: 42px;
  flex-shrink: 0;

  @media (max-width: 900px) {
    display: flex;
  }

  .nav-item {
    padding: 12px 16px;
    white-space: nowrap;
    cursor: pointer;
    color: var(--gray-600);
    font-weight: 500;
    border-bottom: 2px solid transparent;
    transition: all 0.2s;

    &.active {
      color: var(--main-color);
      border-bottom-color: var(--main-color);
    }
  }
}
</style>
