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
        colorLink: css('--main-color'),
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
          primaryShadow: '0 1px 2px rgba(10, 30, 29, 0.16), 0 10px 20px -10px rgba(15, 84, 83, 0.55)'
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
          colorTextLightSolid: '#effaf7'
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

  updateDocumentTheme()
  const currentTheme = ref(createTheme())
  watch(isDark, () => {
    updateDocumentTheme()
    currentTheme.value = createTheme()
  }, { flush: 'sync' })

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
    setFontScale
  }
})
