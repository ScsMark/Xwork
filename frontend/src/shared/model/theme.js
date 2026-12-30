import { computed, ref, watch } from 'vue'
import { defineStore } from 'pinia'
import { theme } from 'ant-design-vue'
import { usePreferredDark } from '@vueuse/core'

/** 字号按整体界面缩放实现：所有 px 控件、浮层与页面同比例放大，避免只放大局部文字。 */
export const FONT_SCALES = [
  { value: 'small', label: '小', hint: '90%', zoom: 0.9 },
  { value: 'normal', label: '标准', hint: '100%', zoom: 1 },
  { value: 'large', label: '大', hint: '110%', zoom: 1.1 },
  { value: 'xlarge', label: '特大', hint: '120%', zoom: 1.2 }
]
const fontScaleValues = FONT_SCALES.map((item) => item.value)

/** 内置配色皮肤：classic 沿用基础样式，其余四套使用超低饱和极简皮肤。 */
function cssColorToRgbChannels(color) {
  if (!color) return ''
  if (color.startsWith('#')) {
    let hex = color.slice(1)
    if (hex.length === 3) hex = hex.split('').map((c) => c + c).join('')
    if (hex.length < 6) return ''
    const n = parseInt(hex.slice(0, 6), 16)
    return `${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}`
  }
  const m = color.match(/rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)/)
  return m ? `${Number(m[1])}, ${Number(m[2])}, ${Number(m[3])}` : ''
}

export const PALETTES = [
  {
    value: 'ceramic',
    label: '素白陶瓷',
    hint: '纯粹黑白灰 · 极简耐看',
    swatches: ['#fafaf9', '#ffffff', '#f1f1ef', '#2b2d30']
  },
  {
    value: 'mist-blue',
    label: '冷雾烟蓝',
    hint: '一丝冰蓝气 · 清爽商务',
    swatches: ['#f7f9fb', '#ffffff', '#edf3f8', '#355b7e']
  },
  {
    value: 'celadon',
    label: '薄雾青瓷',
    hint: '极淡灰绿 · 呼应品牌',
    swatches: ['#f7f9f8', '#ffffff', '#eef4f1', '#34614f']
  },
  {
    value: 'oat',
    label: '燕麦奶白',
    hint: '温润暖米 · 纸感柔和',
    swatches: ['#faf9f6', '#ffffff', '#f2efe9', '#473b30']
  },
  {
    value: 'classic',
    label: '经典青绿',
    hint: '原平台青绿主题',
    swatches: ['#e9eeed', '#ffffff', '#dcebe8', '#176c6b']
  }
]
const paletteValues = PALETTES.map((item) => item.value)

function readNumber(key, fallback, min, max) {
  const stored = localStorage.getItem(key)
  if (stored === null || stored === '') return fallback
  const raw = Number(stored)
  if (!Number.isFinite(raw)) return fallback
  return Math.min(max, Math.max(min, raw))
}

/** 压缩本地上传背景图至最长边 1920px 的 JPEG，便于存入浏览器本地缓存。 */
export async function compressBackgroundImage(file) {
  if (!file || !file.type.startsWith('image/')) {
    throw new Error('请选择 JPG、PNG、WebP 等图片文件')
  }
  if (file.size > 25 * 1024 * 1024) {
    throw new Error('图片不能超过 25MB，请换一张较小的图片')
  }
  const objectUrl = URL.createObjectURL(file)
  try {
    const img = await new Promise((resolve, reject) => {
      const el = new Image()
      el.onload = () => resolve(el)
      el.onerror = () => reject(new Error('图片读取失败，请换一张图片重试'))
      el.src = objectUrl
    })
    const maxSide = 1920
    const scale = Math.min(1, maxSide / Math.max(img.naturalWidth || 1, img.naturalHeight || 1))
    const width = Math.max(1, Math.round((img.naturalWidth || 1) * scale))
    const height = Math.max(1, Math.round((img.naturalHeight || 1) * scale))
    const canvas = document.createElement('canvas')
    canvas.width = width
    canvas.height = height
    const ctx = canvas.getContext('2d')
    if (!ctx) throw new Error('当前浏览器不支持图片处理')
    ctx.fillStyle = '#ffffff'
    ctx.fillRect(0, 0, width, height)
    ctx.drawImage(img, 0, 0, width, height)
    return canvas.toDataURL('image/jpeg', 0.82)
  } finally {
    URL.revokeObjectURL(objectUrl)
  }
}

export const useThemeStore = defineStore('theme', () => {
  const modes = ['light', 'dark', 'auto']
  const savedMode = localStorage.getItem('theme')
  const themeMode = ref(modes.includes(savedMode) ? savedMode : 'light')
  const systemDark = usePreferredDark()
  const isDark = computed(() => themeMode.value === 'dark' || (themeMode.value === 'auto' && systemDark.value))
  const themeLabel = computed(() => ({
    light: '浅色模式', dark: '深色模式', auto: '自动（跟随浏览器）'
  })[themeMode.value])

  const savedFontScale = localStorage.getItem('font-scale')
  const fontScale = ref(fontScaleValues.includes(savedFontScale) ? savedFontScale : 'normal')
  const fontScaleOption = computed(
    () => FONT_SCALES.find((item) => item.value === fontScale.value) || FONT_SCALES[1]
  )
  const fontScaleLabel = computed(() => fontScaleOption.value.label)
  const fontZoom = computed(() => fontScaleOption.value.zoom)

  /** 将字号倍率同步到根节点变量与页面缩放，布局高度和浮层由 --ui-scale 抵消。 */
  function applyFontScale() {
    const scale = fontZoom.value
    if (typeof document === 'undefined') return
    document.documentElement.style.setProperty('--ui-scale', String(scale))
    document.documentElement.classList.toggle('ui-scaled', scale !== 1)
    if (document.body) document.body.style.zoom = scale === 1 ? '' : String(scale)
  }

  /** 保存字号档位，非法值回落到标准字号。 */
  function setFontScale(value) {
    const next = fontScaleValues.includes(value) ? value : 'normal'
    fontScale.value = next
    localStorage.setItem('font-scale', next)
  }

  applyFontScale()
  watch(fontZoom, applyFontScale, { flush: 'sync' })

  /** 从当前 CSS 色板装配控件主题，提供算法需要的实际色值。 */
  function createTheme() {
    const styles = getComputedStyle(document.documentElement)
    const css = (name) => styles.getPropertyValue(name).trim()
    return {
      algorithm: isDark.value ? theme.darkAlgorithm : theme.defaultAlgorithm,
      token: {
        fontFamily: css('--font-family'),
        fontSize: 14,
        fontWeightStrong: 600,
        colorPrimary: css('--main-color'),
        colorLink: css('--main-700'),
        colorLinkHover: css('--main-600'),
        colorLinkActive: css('--main-800'),
        colorSuccess: css('--color-success-500'),
        colorWarning: css('--color-warning-500'),
        colorError: css('--color-error-500'),
        colorInfo: css('--color-info-500'),
        colorText: css('--gray-900'),
        colorTextSecondary: css('--gray-600'),
        colorTextTertiary: css('--gray-500'),
        colorTextQuaternary: css('--gray-400'),
        colorTextLightSolid: css('--color-text-inverse'),
        colorBgContainer: css('--gray-0'),
        colorBgElevated: css('--color-bg-elevated'),
        colorBgLayout: css('--bg-page'),
        colorBorder: css('--border-surface-hover'),
        colorBorderSecondary: css('--border-surface'),
        colorSplit: css('--border-surface'),
        colorFillAlter: css('--gray-25'),
        controlOutline: css('--color-focus-ring'),
        borderRadius: 8,
        borderRadiusLG: 14,
        borderRadiusSM: 6,
        controlHeight: 38,
        controlHeightSM: 30,
        controlHeightLG: 44,
        boxShadow: css('--shadow-popover'),
        boxShadowSecondary: css('--shadow-popover'),
        boxShadowTertiary: css('--shadow-card'),
        wireframe: false
      },
      components: {
        Button: {
          controlOutlineWidth: 0,
          colorPrimary: css('--main-color'),
          borderRadius: parseFloat(css('--radius-control')),
          colorTextLightSolid: '#ffffff',
          colorPrimaryHover: css(isDark.value ? '--main-500' : '--main-600'),
          colorPrimaryActive: css(isDark.value ? '--main-400' : '--main-800'),
          colorError: css('--color-error-700'),
          colorErrorHover: css('--color-error-700'),
          colorErrorActive: css('--color-error-900'),
          primaryShadow: '0 1px 2px rgba(var(--shadow-ink-rgb), 0.16), 0 10px 20px -10px rgba(var(--accent-rgb), 0.55)'
        },
        Input: {
          activeBorderColor: css('--main-500'),
          hoverBorderColor: css('--border-surface-hover'),
          activeShadow: `0 0 0 3px ${css('--color-focus-ring')}`
        },
        Select: {
          controlItemBgActive: css('--main-50'),
          controlItemBgHover: css('--gray-50'),
          activeBorderColor: css('--main-500'),
          hoverBorderColor: css('--border-surface-hover'),
          activeOutlineColor: css('--color-focus-ring')
        },
        Modal: {
          borderRadiusLG: parseFloat(css('--radius-dialog')),
          fontSizeHeading5: 20,
          contentBg: css('--gray-0'),
          headerBg: css('--gray-0')
        },
        Tooltip: {
          colorBgDefault: css('--world-1'),
          colorTextLightSolid: '#f4f5fb'
        },
        Tag: { borderRadiusSM: 999 },
        Table: {
          colorBgContainer: css('--gray-0'),
          headerBg: css('--gray-25'),
          headerColor: css('--gray-600'),
          rowHoverBg: css('--main-30'),
          borderColor: css('--border-surface'),
          cellPaddingBlock: 14
        },
        Menu: {
          itemBorderRadius: 8,
          itemHeight: 38,
          itemSelectedBg: css('--main-40'),
          itemSelectedColor: css('--main-700'),
          itemHoverBg: css('--bg-sider-hover'),
          subMenuItemBg: 'transparent'
        },
        Tabs: {
          itemSelectedColor: css('--main-700'),
          itemHoverColor: css('--main-700'),
          inkBarColor: css('--main-700'),
          titleFontSize: 14
        },
        Pagination: {
          itemActiveBg: css('--main-40'),
          itemBg: 'transparent'
        },
        Form: { colorTextHeading: css('--gray-800') },
        Dropdown: {
          colorPrimary: css('--gray-900'),
          controlItemBgActive: css('--gray-100'),
          controlItemBgHover: css('--gray-50'),
          controlItemBgActiveHover: css('--gray-150')
        },
        Switch: {
          colorPrimary: css('--main-color'),
          colorTextLightSolid: css('--color-on-primary'),
          colorTextQuaternary: css(isDark.value ? '--gray-200' : '--gray-600'),
          colorTextTertiary: css(isDark.value ? '--gray-300' : '--gray-700')
        },
        Message: { borderRadiusLG: 8 },
        Notification: { borderRadiusLG: 8 },
        Alert: {
          borderRadiusLG: 8,
          colorSuccessBg: css('--gray-25'),
          colorSuccessBorder: css('--gray-150'),
          colorSuccess: css('--color-success-700'),
          colorInfoBg: css('--gray-25'),
          colorInfoBorder: css('--gray-150'),
          colorInfo: css('--main-color'),
          colorWarningBg: css('--gray-25'),
          colorWarningBorder: css('--gray-150'),
          colorWarning: css('--color-warning-900'),
          colorErrorBg: css('--gray-25'),
          colorErrorBorder: css('--gray-150'),
          colorError: css('--color-error-700')
        }
      }
    }
  }

  const savedPalette = localStorage.getItem('ui-palette')
  const palette = ref(paletteValues.includes(savedPalette) ? savedPalette : 'ceramic')
  const bgImage = ref(localStorage.getItem('ui-bg-image') || '')
  const bgImageName = ref(localStorage.getItem('ui-bg-name') || '')
  const bgEnabled = ref(localStorage.getItem('ui-bg-enabled') !== 'false')
  const bgVisibility = ref(readNumber('ui-bg-visibility', 0.28, 0, 0.85))
  const bgBlur = ref(readNumber('ui-bg-blur', 4, 0, 24))

  /** 将皮肤选择同步到根节点属性；极简皮肤开启极简质感层。 */
  function applyPaletteDom() {
    if (typeof document === 'undefined') return
    const root = document.documentElement
    root.dataset.palette = palette.value
    if (palette.value === 'classic') {
      delete root.dataset.uiSkin
    } else {
      root.dataset.uiSkin = 'minimal'
    }
  }

  /** 将背景图、遮罩浓度与模糊度同步为 CSS 变量；遮罩颜色取当前页面底色保证文字可读。 */
  function applyCustomBackground() {
    if (typeof document === 'undefined' || !document.body) return
    const root = document.documentElement
    const active = Boolean(bgImage.value && bgEnabled.value)
    if (!active) {
      delete root.dataset.customBg
      return
    }
    root.dataset.customBg = '1'
    const pageBg = getComputedStyle(root).getPropertyValue('--bg-page').trim()
    const rgb = cssColorToRgbChannels(pageBg) || '250, 250, 249'
    const veilAlpha = isDark.value ? 1 - bgVisibility.value * 0.9 : 1 - bgVisibility.value
    root.style.setProperty('--custom-bg-image', `url("${bgImage.value}")`)
    root.style.setProperty('--custom-bg-veil', `rgba(${rgb}, ${veilAlpha.toFixed(3)})`)
    root.style.setProperty('--custom-bg-sider', `rgba(${rgb}, 0.78)`)
    root.style.setProperty('--custom-bg-header-veil', `rgba(${rgb}, 0.86)`)
    root.style.setProperty('--custom-bg-blur', `${bgBlur.value}px`)
  }

  function setPalette(value) {
    palette.value = paletteValues.includes(value) ? value : 'ceramic'
    localStorage.setItem('ui-palette', palette.value)
  }

  /** 设置自定义背景图；返回是否成功写入 localStorage。 */
  function setBackgroundImage(dataUrl, name = '') {
    bgImage.value = dataUrl
    bgImageName.value = name || '自定义背景'
    bgEnabled.value = true
    localStorage.setItem('ui-bg-enabled', 'true')
    localStorage.setItem('ui-bg-name', bgImageName.value)
    try {
      localStorage.setItem('ui-bg-image', dataUrl)
      return true
    } catch {
      return false
    }
  }

  function clearBackgroundImage() {
    bgImage.value = ''
    bgImageName.value = ''
    localStorage.removeItem('ui-bg-image')
    localStorage.removeItem('ui-bg-name')
  }

  function setBgEnabled(value) {
    bgEnabled.value = Boolean(value)
    localStorage.setItem('ui-bg-enabled', String(bgEnabled.value))
  }

  function setBgVisibility(value) {
    bgVisibility.value = Math.min(0.85, Math.max(0, Number(value) || 0))
    localStorage.setItem('ui-bg-visibility', String(bgVisibility.value))
  }

  function setBgBlur(value) {
    bgBlur.value = Math.min(24, Math.max(0, Number(value) || 0))
    localStorage.setItem('ui-bg-blur', String(bgBlur.value))
  }

  updateDocumentTheme()
  applyPaletteDom()
  applyCustomBackground()
  const currentTheme = ref(createTheme())
  watch([isDark, palette], () => {
    updateDocumentTheme()
    applyPaletteDom()
    applyCustomBackground()
    currentTheme.value = createTheme()
  }, { flush: 'sync' })
  watch([bgImage, bgEnabled, bgVisibility, bgBlur], applyCustomBackground, { flush: 'sync' })

  /** 按浅色、深色、自动轮换用户选择。 */
  function toggleTheme() {
    setTheme(modes[(modes.indexOf(themeMode.value) + 1) % modes.length])
  }

  /** 保存主题选择；保留现有调用方的布尔明暗设置。 */
  function setTheme(mode) {
    if (typeof mode === 'boolean') mode = mode ? 'dark' : 'light'
    themeMode.value = mode
    localStorage.setItem('theme', mode)
  }

  // 更新 document 的主题类
  function updateDocumentTheme() {
    if (isDark.value) {
      document.documentElement.classList.add('dark')
    } else {
      document.documentElement.classList.remove('dark')
    }
  }

  return {
    themeMode,
    themeLabel,
    isDark,
    currentTheme,
    toggleTheme,
    setTheme,
    fontScale,
    fontScaleLabel,
    fontScaleOption,
    fontZoom,
    fontScaleOptions: FONT_SCALES,
    setFontScale,
    palette,
    palettes: PALETTES,
    setPalette,
    bgImage,
    bgImageName,
    bgEnabled,
    bgVisibility,
    bgBlur,
    setBackgroundImage,
    clearBackgroundImage,
    setBgEnabled,
    setBgVisibility,
    setBgBlur
  }
})
