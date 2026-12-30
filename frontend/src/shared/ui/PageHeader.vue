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
  min-height: 64px;
  padding: 12px var(--page-padding);
  background: color-mix(in srgb, var(--page, var(--bg-page)) 86%, transparent);
  backdrop-filter: blur(14px) saturate(120%);
  border-bottom: 1px solid var(--border, var(--border-surface));
  box-shadow: none;
  position: sticky;
  top: 0;
  z-index: 1000;
  container-type: inline-size;
  container-name: page-header;

  &--bordered {
    border-bottom: 1px solid var(--border, var(--border-surface));
    box-shadow: none;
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
  font-family: var(--font-display);
  font-size: 27px;
  font-weight: 700;
  line-height: 1.15;
  letter-spacing: 0.005em;
  color: var(--ink-1, var(--gray-2000));
  white-space: nowrap;
}

.page-header-desc {
  margin: 0;
  color: var(--ink-3, var(--gray-600));
  font-size: 13px;
  line-height: 1.5;
}

.page-header-tabs {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 3px;
  border: 1px solid var(--border, var(--border-surface));
  border-radius: 8px;
  background: var(--surface-glass, rgba(255, 255, 255, 0.68));
  min-height: 34px;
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
  height: 28px;
  padding: 0 12px;
  border: 1px solid transparent;
  border-radius: 6px;
  background: transparent;
  color: var(--ink-3, var(--gray-600));
  font-size: 12.5px;
  font-weight: 500;
  line-height: 1;
  text-decoration: none;
  cursor: pointer;
  transition:
    background-color 0.2s ease,
    color 0.2s ease,
    box-shadow 0.2s ease;

  &:hover {
    color: var(--ink-1, var(--main-700));
    background-color: color-mix(in srgb, var(--gray-0) 60%, transparent);
  }

  &.active {
    color: var(--ink-1, var(--main-800));
    background: var(--gray-0);
    box-shadow: 0 1px 2px rgba(var(--shadow-ink-rgb), 0.08);
    font-weight: 650;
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
