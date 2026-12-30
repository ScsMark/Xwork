<template>
  <section class="appearance-settings-section" aria-labelledby="appearance-settings-title">
    <div class="settings-form-header">
      <div>
        <h3 id="appearance-settings-title">外观设置</h3>
        <p>调整界面明暗、配色皮肤、背景图与字体大小。偏好只保存在当前浏览器，立即生效，不影响其他成员。</p>
      </div>
    </div>

    <div class="appearance-body">
      <section class="appearance-group" aria-labelledby="appearance-theme-mode">
        <div class="appearance-group__copy">
          <h4 id="appearance-theme-mode">主题模式</h4>
          <p>选择浅色、深色界面，或跟随系统外观自动切换。</p>
        </div>
        <div class="appearance-options" role="radiogroup" aria-label="主题模式">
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
            <span class="appearance-option__icon" aria-hidden="true">
              <component :is="option.icon" :size="20" :stroke-width="1.8" />
            </span>
            <span class="appearance-option__copy">
              <strong>{{ option.label }}</strong>
              <small>{{ option.description }}</small>
            </span>
            <Check v-if="themeStore.themeMode === option.value" :size="17" class="appearance-option__check" aria-hidden="true" />
          </button>
        </div>
      </section>

      <section class="appearance-group" aria-labelledby="appearance-palette">
        <div class="appearance-group__copy">
          <h4 id="appearance-palette">配色皮肤</h4>
          <p>内置五套低饱和主题，深浅色模式下各自适配，切换后全站即时生效。</p>
        </div>
        <div class="palette-grid" role="radiogroup" aria-label="配色皮肤">
          <button
            v-for="item in themeStore.palettes"
            :key="item.value"
            type="button"
            role="radio"
            class="palette-card"
            :class="{ 'is-selected': themeStore.palette === item.value }"
            :aria-checked="themeStore.palette === item.value"
            @click="themeStore.setPalette(item.value)"
          >
            <span class="palette-preview" :style="{ background: item.swatches[0] }" aria-hidden="true">
              <span class="palette-preview__sider" :style="{ background: item.swatches[1] }"></span>
              <span class="palette-preview__main">
                <span class="palette-preview__bubble" :style="{ background: item.swatches[2] }"></span>
                <span class="palette-preview__line"></span>
                <span class="palette-preview__btn" :style="{ background: item.swatches[3] }"></span>
              </span>
            </span>
            <span class="palette-card__meta">
              <span class="palette-card__title">
                <strong>{{ item.label }}</strong>
                <Check v-if="themeStore.palette === item.value" :size="15" class="palette-card__check" aria-hidden="true" />
              </span>
              <small>{{ item.hint }}</small>
            </span>
          </button>
        </div>
      </section>

      <section class="appearance-group" aria-labelledby="appearance-font-scale">
        <div class="appearance-group__copy">
          <h4 id="appearance-font-scale">字体大小</h4>
          <p>调整界面字号，弹窗、抽屉、表格和侧栏同步适配。</p>
        </div>
        <div class="appearance-options appearance-options--font" role="radiogroup" aria-label="字体大小">
          <button
            v-for="option in themeStore.fontScaleOptions"
            :key="option.value"
            type="button"
            role="radio"
            class="appearance-option"
            :class="{ 'is-selected': themeStore.fontScale === option.value }"
            :aria-checked="themeStore.fontScale === option.value"
            @click="themeStore.setFontScale(option.value)"
          >
            <span class="appearance-option__font-preview" aria-hidden="true">{{ Math.round(option.zoom * 100) }}%</span>
            <span class="appearance-option__copy">
              <strong>{{ option.label }}</strong>
              <small>{{ option.hint }} 缩放</small>
            </span>
            <Check v-if="themeStore.fontScale === option.value" :size="17" class="appearance-option__check" aria-hidden="true" />
          </button>
        </div>
      </section>

      <section class="appearance-group" aria-labelledby="appearance-custom-bg">
        <div class="appearance-group__copy">
          <h4 id="appearance-custom-bg">自定义背景</h4>
          <p>上传一张本地图片作为界面背景，可调整显示浓度与模糊程度。图片会自动压缩后仅保存在当前浏览器。</p>
        </div>

        <div class="background-panel">
          <input
            ref="fileInputRef"
            type="file"
            accept="image/png,image/jpeg,image/webp,image/gif,image/bmp"
            class="background-file-input"
            aria-hidden="true"
            tabindex="-1"
            @change="handleFileChange"
          />

          <div class="background-uploader-row">
            <button
              type="button"
              class="background-dropzone"
              :class="{ 'is-dragging': isDragging, 'is-busy': isProcessing }"
              :disabled="isProcessing"
              @click="triggerFileSelect"
              @dragover.prevent="isDragging = true"
              @dragleave.prevent="isDragging = false"
              @drop.prevent="handleDrop"
            >
              <span class="background-dropzone__icon" aria-hidden="true">
                <ImagePlus v-if="!isProcessing" :size="22" :stroke-width="1.7" />
                <LoaderCircle v-else :size="22" class="is-spinning" :stroke-width="1.7" />
              </span>
              <span class="background-dropzone__copy">
                <strong>{{ isProcessing ? '正在压缩处理图片…' : (themeStore.bgImage ? '更换背景图片' : '点击或拖拽图片到此处') }}</strong>
                <small>支持 JPG、PNG、WebP 等格式，单张不超过 25MB</small>
              </span>
            </button>

            <div class="background-switches">
              <label class="background-toggle">
                <span>
                  <strong>启用背景图</strong>
                  <small>{{ themeStore.bgImage ? (themeStore.bgEnabled ? '当前已应用' : '已暂停显示') : '上传图片后可开启' }}</small>
                </span>
                <a-switch
                  :checked="Boolean(themeStore.bgImage && themeStore.bgEnabled)"
                  :disabled="!themeStore.bgImage || isProcessing"
                  aria-label="启用背景图"
                  @change="(checked) => themeStore.setBgEnabled(checked)"
                />
              </label>
              <button
                v-if="themeStore.bgImage"
                type="button"
                class="background-clear-btn"
                :disabled="isProcessing"
                @click="clearBackground"
              >
                <Trash2 :size="15" :stroke-width="1.8" />
                清除背景
              </button>
            </div>
          </div>

          <div v-if="themeStore.bgImage" class="background-controls">
            <div class="background-preview-bar">
              <img :src="themeStore.bgImage" alt="当前背景图预览" class="background-thumb" />
              <div class="background-preview-meta">
                <strong :title="themeStore.bgImageName">{{ themeStore.bgImageName || '自定义背景' }}</strong>
                <small>已自动压缩适配屏幕，前景文字区域会自动叠加底色遮罩以保持清晰</small>
              </div>
            </div>

            <div class="background-range-grid">
              <label class="background-range">
                <span class="background-range__head">
                  <span>背景显示强度</span>
                  <strong>{{ Math.round(themeStore.bgVisibility * 100) }}%</strong>
                </span>
                <input
                  type="range"
                  min="0"
                  max="85"
                  step="1"
                  :value="Math.round(themeStore.bgVisibility * 100)"
                  aria-label="背景显示强度"
                  @input="themeStore.setBgVisibility(Number($event.target.value) / 100)"
                />
                <small>越高越能看清原图，文字可读性会自动保护</small>
              </label>

              <label class="background-range">
                <span class="background-range__head">
                  <span>背景模糊程度</span>
                  <strong>{{ Math.round(themeStore.bgBlur) }}px</strong>
                </span>
                <input
                  type="range"
                  min="0"
                  max="20"
                  step="1"
                  :value="Math.round(themeStore.bgBlur)"
                  aria-label="背景模糊程度"
                  @input="themeStore.setBgBlur(Number($event.target.value))"
                />
                <small>轻微模糊可减少背景细节对阅读的干扰</small>
              </label>
            </div>
          </div>

          <p v-if="bgMessage" class="background-message" :class="{ 'is-error': bgMessageError }" role="status">{{ bgMessage }}</p>
        </div>
      </section>
    </div>
  </section>
</template>

<script setup>
import { ref } from 'vue'
import { Check, ImagePlus, Laptop, LoaderCircle, Moon, Sun, Trash2 } from '@lucide/vue'
import { compressBackgroundImage, useThemeStore } from '@/shared/model/theme'

const themeStore = useThemeStore()
const themeOptions = [
  { value: 'light', label: '浅色', description: '明亮清晰的浅色界面', icon: Sun },
  { value: 'dark', label: '深色', description: '柔和护眼的深色界面', icon: Moon },
  { value: 'auto', label: '跟随系统', description: '随系统深浅色偏好自动切换', icon: Laptop }
]

const fileInputRef = ref(null)
const isDragging = ref(false)
const isProcessing = ref(false)
const bgMessage = ref('')
const bgMessageError = ref(false)

function triggerFileSelect() {
  if (isProcessing.value) return
  fileInputRef.value?.click()
}

async function processFile(file) {
  if (!file) return
  isProcessing.value = true
  bgMessage.value = ''
  bgMessageError.value = false
  try {
    const dataUrl = await compressBackgroundImage(file)
    const persisted = themeStore.setBackgroundImage(dataUrl, file.name)
    bgMessage.value = persisted
      ? '背景图已应用，刷新页面后也会保留。'
      : '背景图已应用到当前页面，但图片偏大未能写入浏览器本地缓存，刷新后需重新选择。'
  } catch (error) {
    bgMessage.value = error instanceof Error ? error.message : '背景图处理失败，请换一张图片重试。'
    bgMessageError.value = true
  } finally {
    isProcessing.value = false
    isDragging.value = false
  }
}

function handleFileChange(event) {
  const input = event.target
  const file = input.files?.[0]
  processFile(file)
  input.value = ''
}

function handleDrop(event) {
  isDragging.value = false
  const file = event.dataTransfer?.files?.[0]
  if (file) processFile(file)
}

function clearBackground() {
  themeStore.clearBackgroundImage()
  bgMessage.value = ''
  bgMessageError.value = false
}
</script>

<style scoped lang="less">
.appearance-settings-section {
  width: 100%;
  min-width: 0;
  max-width: var(--settings-form-max, 100%);
  margin: 0 auto;
  container-type: inline-size;
  container-name: settings-form;
}

.appearance-body {
  display: flex;
  flex-direction: column;
  gap: 28px;
}

.appearance-group {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.appearance-group__copy {
  display: flex;
  flex-direction: column;
  gap: 5px;

  h4 {
    margin: 0;
    color: var(--gray-900);
    font-size: var(--text-size-large);
    font-weight: 600;
    line-height: 24px;
  }

  p {
    margin: 0;
    color: var(--gray-600);
    font-size: var(--text-size-small);
    line-height: 20px;
  }
}

.appearance-options {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.appearance-options--font {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

.appearance-option {
  position: relative;
  display: flex;
  min-width: 0;
  flex-direction: column;
  align-items: flex-start;
  gap: 10px;
  padding: 16px;
  border: 1px solid var(--gray-150);
  border-radius: 12px;
  background: var(--gray-0);
  color: var(--gray-700);
  font: inherit;
  text-align: left;
  cursor: pointer;
  transition: border-color 0.2s ease, background-color 0.2s ease, box-shadow 0.2s ease, transform 0.2s ease;

  &:hover {
    border-color: var(--main-400);
    background: var(--main-20);
    transform: translateY(-1px);
  }

  &.is-selected {
    border-color: var(--main-color);
    background: var(--main-20);
    box-shadow: 0 0 0 3px var(--main-30);
  }

  &:focus-visible {
    outline: 2px solid var(--color-focus-ring, var(--main-500));
    outline-offset: 2px;
  }

  &__icon {
    display: inline-flex;
    width: 38px;
    height: 38px;
    align-items: center;
    justify-content: center;
    border-radius: 10px;
    background: var(--main-40);
    color: var(--main-700);
  }

  &.is-selected &__icon {
    background: var(--main-color);
    color: var(--color-on-primary, #ffffff);
  }

  &__copy {
    display: flex;
    min-width: 0;
    flex-direction: column;
    gap: 4px;

    strong {
      color: var(--gray-900);
      font-size: var(--text-size);
      font-weight: 600;
    }

    small {
      color: var(--gray-600);
      font-size: var(--text-size-small);
      line-height: 18px;
    }
  }

  &__check {
    position: absolute;
    top: 14px;
    right: 14px;
    color: var(--main-700);
  }

  &__font-preview {
    display: inline-flex;
    height: 38px;
    align-items: center;
    color: var(--main-700);
    font-size: 22px;
    font-weight: 700;
    line-height: 1;
    letter-spacing: -0.02em;
  }
}

/* 配色皮肤卡片 */
.palette-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.palette-card {
  display: flex;
  min-width: 0;
  flex-direction: column;
  overflow: hidden;
  padding: 0;
  border: 1px solid var(--gray-150);
  border-radius: 12px;
  background: var(--gray-0);
  font: inherit;
  text-align: left;
  cursor: pointer;
  transition: border-color 0.2s ease, box-shadow 0.2s ease, transform 0.2s ease;

  &:hover {
    border-color: var(--main-400);
    box-shadow: var(--shadow-card, 0 6px 18px -8px rgba(0, 0, 0, 0.1));
    transform: translateY(-1px);
  }

  &.is-selected {
    border-color: var(--main-color);
    box-shadow: 0 0 0 3px var(--main-30);
  }

  &:focus-visible {
    outline: 2px solid var(--color-focus-ring, var(--main-500));
    outline-offset: 2px;
  }
}

.palette-preview {
  position: relative;
  display: flex;
  height: 74px;
  overflow: hidden;
  border-bottom: 1px solid rgba(0, 0, 0, 0.06);

  &__sider {
    width: 28%;
    height: 100%;
    flex: 0 0 auto;
    border-right: 1px solid rgba(0, 0, 0, 0.07);
  }

  &__main {
    display: flex;
    flex: 1;
    flex-direction: column;
    align-items: flex-end;
    justify-content: center;
    gap: 6px;
    padding: 10px 12px;
  }

  &__bubble {
    width: 78%;
    height: 18px;
    border: 1px solid rgba(0, 0, 0, 0.07);
    border-radius: 6px;
  }

  &__line {
    align-self: flex-start;
    width: 62%;
    height: 5px;
    border-radius: 999px;
    background: rgba(0, 0, 0, 0.24);
  }

  &__btn {
    width: 34%;
    height: 8px;
    border-radius: 4px;
  }
}

.palette-card__meta {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 3px;
  padding: 10px 12px 12px;
}

.palette-card__title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;

  strong {
    color: var(--gray-900);
    font-size: var(--text-size-small);
    font-weight: 600;
  }
}

.palette-card__check {
  flex: 0 0 auto;
  color: var(--main-700);
}

.palette-card__meta > small {
  overflow: hidden;
  color: var(--gray-600);
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* 自定义背景面板 */
.background-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 16px;
  border: 1px solid var(--gray-150);
  border-radius: 12px;
  background: var(--gray-0);
}

.background-file-input {
  display: none;
}

.background-uploader-row {
  display: grid;
  grid-template-columns: minmax(0, 1.3fr) minmax(200px, 1fr);
  gap: 16px;
  align-items: stretch;
}

.background-dropzone {
  display: flex;
  min-width: 0;
  align-items: center;
  gap: 14px;
  padding: 18px 16px;
  border: 1px dashed var(--gray-300);
  border-radius: 10px;
  background: var(--gray-25);
  color: var(--gray-700);
  font: inherit;
  text-align: left;
  cursor: pointer;
  transition: border-color 0.2s ease, background-color 0.2s ease;

  &:hover:not(:disabled),
  &.is-dragging {
    border-color: var(--main-500);
    background: var(--main-20);
  }

  &.is-busy {
    cursor: wait;
    opacity: 0.75;
  }

  &:focus-visible {
    outline: 2px solid var(--color-focus-ring, var(--main-500));
    outline-offset: 2px;
  }
}

.background-dropzone__icon {
  display: inline-flex;
  width: 42px;
  height: 42px;
  flex: 0 0 auto;
  align-items: center;
  justify-content: center;
  border-radius: 10px;
  background: var(--main-40);
  color: var(--main-700);
}

.background-dropzone__copy {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 4px;

  strong {
    color: var(--gray-900);
    font-size: var(--text-size);
    font-weight: 600;
  }

  small {
    color: var(--gray-600);
    font-size: var(--text-size-small);
    line-height: 18px;
  }
}

.background-switches {
  display: flex;
  min-width: 0;
  flex-direction: column;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 14px;
  border: 1px solid var(--border);
  border-radius: 10px;
}

.background-toggle {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  cursor: pointer;

  > span {
    display: flex;
    min-width: 0;
    flex-direction: column;
    gap: 3px;
  }

  strong {
    color: var(--gray-900);
    font-size: var(--text-size-small);
    font-weight: 600;
  }

  small {
    color: var(--gray-600);
    font-size: 12px;
  }
}

.background-clear-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 6px 10px;
  border: 1px solid var(--gray-200);
  border-radius: 8px;
  background: transparent;
  color: var(--gray-700);
  font: inherit;
  font-size: var(--text-size-small);
  cursor: pointer;

  &:hover:not(:disabled) {
    border-color: var(--color-error);
    color: var(--color-error);
  }
}

.background-controls {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding-top: 4px;
}

.background-preview-bar {
  display: flex;
  min-width: 0;
  align-items: center;
  gap: 12px;
}

.background-thumb {
  width: 72px;
  height: 46px;
  flex: 0 0 auto;
  border: 1px solid var(--border);
  border-radius: 8px;
  object-fit: cover;
}

.background-preview-meta {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 4px;

  strong {
    overflow: hidden;
    color: var(--gray-900);
    font-size: var(--text-size-small);
    font-weight: 600;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  small {
    color: var(--gray-600);
    font-size: 12px;
    line-height: 18px;
  }
}

.background-range-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.background-range {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 6px;

  input[type='range'] {
    width: 100%;
    margin: 2px 0;
    accent-color: var(--main-color);
    cursor: pointer;
  }

  small {
    color: var(--gray-600);
    font-size: 12px;
  }
}

.background-range__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  color: var(--gray-800);
  font-size: var(--text-size-small);

  strong {
    color: var(--main-700);
    font-weight: 600;
    font-variant-numeric: tabular-nums;
  }
}

.background-message {
  margin: 0;
  padding: 8px 12px;
  border-radius: 8px;
  background: var(--main-30);
  color: var(--main-700);
  font-size: var(--text-size-small);

  &.is-error {
    background: var(--color-error-50, rgba(255, 77, 79, 0.08));
    color: var(--color-error);
  }
}

.is-spinning {
  animation: appearance-spin 1s linear infinite;
}

@keyframes appearance-spin {
  to {
    transform: rotate(360deg);
  }
}

@media (prefers-reduced-motion: reduce) {
  .appearance-option,
  .palette-card,
  .is-spinning {
    animation: none;
    transition: none;
  }

  .appearance-option:hover,
  .palette-card:hover {
    transform: none;
  }
}

@container settings-form (max-width: 600px) {
  .palette-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .background-uploader-row,
  .background-range-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}

@container settings-form (max-width: 520px) {
  .appearance-options,
  .appearance-options--font {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
  }

  .appearance-option {
    padding: 12px;
  }

  .palette-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
