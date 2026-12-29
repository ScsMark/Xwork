<template>
  <div class="settings-page appearance-settings">
    <header class="settings-header">
      <div class="settings-header-copy">
        <h3 class="settings-section-title">外观设置</h3>
        <p class="settings-section-description">主题与字号只保存在当前浏览器，立即生效，不影响其他成员。</p>
      </div>
    </header>

    <section class="settings-section-block">
      <h4 class="settings-section-title">主题模式</h4>
      <div class="settings-form-panel" role="radiogroup" aria-label="主题模式">
        <div class="settings-form-row">
          <div class="settings-form-copy">
            <div class="settings-form-label">界面配色</div>
            <p class="settings-form-description">选择深色可减少夜间眩光；跟随系统会随操作系统外观自动切换。</p>
          </div>
          <div class="settings-form-control appearance-control">
            <div class="appearance-options is-theme">
              <button
                v-for="option in themeOptions"
                :key="option.value"
                type="button"
                role="radio"
                class="appearance-option"
                :class="{ 'is-selected': themeStore.themeMode === option.value }"
                :aria-checked="themeStore.themeMode === option.value"
                @click="themeStore.setTheme(option.value)"
              >
                <component :is="option.icon" :size="16" aria-hidden="true" />
                <span>{{ option.label }}</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="settings-section-block">
      <h4 class="settings-section-title">字体大小</h4>
      <div class="settings-form-panel" role="radiogroup" aria-label="字体大小">
        <div class="settings-form-row">
          <div class="settings-form-copy">
            <div class="settings-form-label">界面字号</div>
            <p class="settings-form-description">按比例整体缩放菜单、正文、按钮与弹窗，避免局部放大造成错位。</p>
          </div>
          <div class="settings-form-control appearance-control">
            <div class="appearance-options is-scale">
              <button
                v-for="option in themeStore.fontScaleOptions"
                :key="option.value"
                type="button"
                role="radio"
                class="appearance-option"
                :class="['is-scale-' + option.value, { 'is-selected': themeStore.fontScale === option.value }]"
                :aria-checked="themeStore.fontScale === option.value"
                @click="themeStore.setFontScale(option.value)"
              >
                <span class="appearance-option-label">Aa</span>
                <span>{{ option.label }}</span>
              </button>
            </div>
            <p class="appearance-current">当前：{{ themeStore.fontScaleLabel }}（{{ themeStore.fontScaleOption.hint }}）</p>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { Monitor, Moon, Sun } from '@lucide/vue'
import { useThemeStore } from '@/shared/model/theme'

const themeStore = useThemeStore()

const themeOptions = [
  { value: 'light', label: '浅色', icon: Sun },
  { value: 'dark', label: '深色', icon: Moon },
  { value: 'auto', label: '跟随系统', icon: Monitor }
]
</script>

<style scoped lang="less">
.appearance-settings {
  display: flex;
  flex-direction: column;
  gap: 24px;

  .settings-section-block {
    margin-bottom: 0;
  }

  .settings-section-block > .settings-section-title {
    margin-bottom: 8px;
    font-size: 14px;
  }
}

.appearance-control {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 8px;
}

.appearance-options {
  display: grid;
  flex: none;
  gap: 6px;

  &.is-theme {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  &.is-scale {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}

.appearance-option {
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  min-width: 76px;
  padding: 8px 10px;
  border: 1px solid var(--border-surface);
  border-radius: 8px;
  background: var(--gray-0);
  color: var(--gray-700);
  font-family: inherit;
  font-size: 13px;
  line-height: 1.4;
  cursor: pointer;
  transition: border-color 0.15s ease, background-color 0.15s ease, color 0.15s ease;

  &:hover {
    border-color: var(--border-surface-hover);
    background: var(--gray-25);
    color: var(--gray-900);
  }

  &:focus-visible {
    outline: 2px solid var(--main-color);
    outline-offset: 2px;
  }

  &.is-selected {
    border-color: var(--main-color);
    background: var(--main-30);
    color: var(--main-700);
    font-weight: 500;
  }
}

.appearance-option-label {
  line-height: 1;

  .is-scale-small & {
    font-size: 12px;
  }

  .is-scale-normal & {
    font-size: 14px;
  }

  .is-scale-large & {
    font-size: 16px;
  }

  .is-scale-xlarge & {
    font-size: 18px;
  }
}

.appearance-current {
  margin: 0;
  color: var(--color-text-secondary);
  font-size: 12px;
  line-height: 1.4;
}

@container settings-form (max-width: 520px) {
  .appearance-control {
    align-items: flex-start;
  }
}

@media (max-width: 480px) {
  .appearance-options {
    width: 100%;

    &.is-scale {
      grid-template-columns: repeat(4, minmax(0, 1fr));
    }
  }

  .appearance-option {
    min-width: 0;
    padding: 8px 4px;
  }
}
</style>