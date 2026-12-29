<template>
  <div class="page-header" :class="{ 'page-header--bordered': showBorder }">
    <div v-if="loading" class="page-header-loading-bar-wrapper">
      <div class="page-header-loading-bar"></div>
    </div>
    <div class="page-header-left">
      <div v-if="title || description" class="page-header-copy">
        <h1 v-if="title" class="page-header-title">{{ title }}</h1>
        <p v-if="description" class="page-header-desc">{{ description }}</p>
      </div>
      <nav
        v-if="tabs.length > 0"
        class="page-header-tabs"
        :class="{ 'page-header-tabs--standalone': !title }"
        :aria-label="ariaLabel"
      >
        <template v-for="item in tabs" :key="item.key">
          <RouterLink
            v-if="item.path"
            :to="item.path"
            class="tab-item"
            :class="{ active: activeKey === item.key }"
            @click="emitChange(item)"
          >
            {{ item.label }}
          </RouterLink>
          <button
            v-else
            type="button"
            class="tab-item"
            :class="{ active: activeKey === item.key }"
            :aria-pressed="activeKey === item.key"
            @click="emitChange(item)"
          >
            {{ item.label }}
          </button>
        </template>
      </nav>
    </div>
    <div v-if="$slots.info || $slots.actions" class="page-header-right">
      <slot name="info" />
      <slot name="actions" />
    </div>
  </div>
</template>

<script setup>
import { RouterLink } from 'vue-router'

defineProps({
  title: { type: String, default: '' },
  description: { type: String, default: '' },
  activeKey: { type: String, default: '' },
  tabs: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
  showBorder: { type: Boolean, default: false },
  ariaLabel: { type: String, default: '视图切换' }
})

const emit = defineEmits(['update:activeKey', 'change'])

function emitChange(item) {
  emit('update:activeKey', item.key)
  emit('change', item)
}
</script>

<style scoped lang="less">
.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  flex-shrink: 0;
  gap: 10px 18px;
  min-height: 68px;
  padding: 14px var(--page-padding);
  background: linear-gradient(
    180deg,
    color-mix(in srgb, var(--gray-0) 88%, transparent) 0%,
    color-mix(in srgb, var(--gray-0) 76%, transparent) 100%
  );
  backdrop-filter: blur(18px) saturate(135%);
  border-bottom: 1px solid color-mix(in srgb, var(--border-surface) 84%, transparent);
  box-shadow: 0 14px 32px -28px rgba(7, 38, 48, 0.32);
  position: sticky;
  top: 0;
  z-index: 1000;
  container-type: inline-size;
  container-name: page-header;

  &--bordered {
    border-bottom: 1px solid var(--border-surface);
    box-shadow:
      0 1px 0 rgba(255, 255, 255, 0.7) inset,
      0 14px 32px -28px rgba(7, 38, 48, 0.32);
  }
}

.page-header-left {
  display: flex;
  align-items: center;
  gap: 10px 14px;
  min-width: 0;
  max-width: 100%;
  flex-wrap: wrap;
}

.page-header-copy {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}

.page-header-title {
  margin: 0;
  font-size: 24px;
  font-weight: 750;
  line-height: 1.22;
  letter-spacing: -0.025em;
  color: var(--gray-2000);
  white-space: nowrap;
}

.page-header-desc {
  margin: 0;
  color: var(--gray-600);
  font-size: 13px;
  line-height: 1.55;
}

.page-header-tabs {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 4px;
  border: 1px solid color-mix(in srgb, var(--border-surface) 88%, transparent);
  border-radius: 12px;
  background: color-mix(in srgb, var(--gray-100) 68%, transparent);
  min-height: 38px;
  line-height: 18px;
  flex-wrap: wrap;
  min-width: 0;
}

.page-header-tabs--standalone {
  padding-left: 3px;
  margin-left: 0;
  border-left: 1px solid var(--border-surface);
}

.tab-item {
  display: inline-flex;
  align-items: center;
  height: 30px;
  padding: 0 13px;
  border: 1px solid transparent;
  border-radius: 8px;
  background: transparent;
  color: var(--gray-600);
  font-size: 13px;
  font-weight: 500;
  line-height: 1;
  text-decoration: none;
  cursor: pointer;
  transition:
    background-color 0.2s ease,
    color 0.2s ease,
    box-shadow 0.2s ease;

  &:hover {
    color: var(--main-700);
    background-color: color-mix(in srgb, var(--gray-0) 56%, transparent);
  }

  &.active {
    color: var(--main-800);
    background: var(--gray-0);
    box-shadow:
      inset 0 0 0 1px color-mix(in srgb, var(--main-500) 10%, transparent),
      0 1px 2px rgba(7, 38, 48, 0.06),
      0 5px 12px -8px rgba(4, 106, 130, 0.28);
    font-weight: 600;
  }
}

.page-header-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  max-width: 100%;
  margin-left: auto;
}

.page-header-loading-bar-wrapper {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 2px;
  z-index: 101;
  overflow: hidden;
  background: transparent;

  .page-header-loading-bar {
    height: 100%;
    background: var(--main-color);
    width: 100%;
    position: absolute;
    animation: page-header-loading-bar-anim 2s ease-in-out infinite;
  }
}

@keyframes page-header-loading-bar-anim {
  0%, 100% { opacity: 0.25; }
  50% { opacity: 0.7; }
}
/* 页头按自身可用宽度收放，字号倍率放大后也能保持单行布局。 */
@container page-header (max-width: 1120px) {
  .page-header-left {
    gap: 8px 10px;
  }
  .page-header-copy {
    gap: 2px;
  }
  .page-header-title {
    font-size: 21px;
    letter-spacing: -0.02em;
  }
  .page-header-desc {
    max-width: 280px;
    overflow: hidden;
    font-size: 12.5px;
    white-space: nowrap;
    text-overflow: ellipsis;
  }
  .page-header-tabs {
    gap: 2px;
    min-height: 34px;
    padding: 3px;
    border-radius: 10px;
  }
  .tab-item {
    height: 28px;
    padding: 0 9px;
    font-size: 12.5px;
  }
  .page-header-right {
    gap: 6px;
  }
}
@media (max-width: 767px) {
  .page-header {
    height: auto;
    flex-wrap: wrap;
    gap: 10px;
    padding-top: 12px;
    padding-bottom: 12px;
  }
  .page-header-title {
    font-size: 19px;
    white-space: normal;
  }
  .page-header-left {
    flex-wrap: wrap;
    width: 100%;
    gap: 10px;
  }
  .page-header-tabs {
    width: 100%;
    min-width: 0;
    margin: 0;
    height: auto;
    overflow-x: auto;
  }
  .tab-item {
    flex-shrink: 0;
  }
  .page-header-right {
    flex-wrap: wrap;
  }
}
</style>
