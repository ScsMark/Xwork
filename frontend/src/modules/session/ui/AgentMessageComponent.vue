<template>
  <div v-if="message.type === 'human' && message.input_origin" class="message-origin">
    <component
      :is="message.input_origin.target ? 'button' : 'span'"
      :type="message.input_origin.target ? 'button' : undefined"
      class="message-origin-label"
      :title="message.input_origin.label"
      @click="message.input_origin.target && emit('open-session', message.input_origin.target)"
    >
      <GitBranch :size="13" aria-hidden="true" />
      <span>由 {{ message.input_origin.label }} 创建</span>
      <ArrowUpRight v-if="message.input_origin.target" :size="12" aria-hidden="true" />
    </component>
  </div>
  <div v-if="message.type === 'human' && messageImages.length" class="message-image">
    <img
      v-for="(image, index) in messageImages"
      :key="index"
      :src="image"
      alt="用户上传的图片"
      @click="openImagePreview(image, '用户上传的图片')"
    />
  </div>
  <div
    class="message-box"
    :class="[
      message.type,
      { 'has-attachments': message.type === 'human' && messageAttachments.length }
    ]"
  >
    <!-- 用户消息 -->
    <button
      v-if="message.type === 'human'"
      type="button"
      class="message-copy-btn human-copy"
      :class="{ 'is-copied': isCopied }"
      :aria-label="isCopied ? '已复制消息' : '复制消息'"
      :title="isCopied ? '已复制' : '复制消息'"
      @click="copyToClipboard(message.content)"
    >
      <Check v-if="isCopied" size="14" />
      <Copy v-else size="14" />
    </button>
    <UserMessageText
      v-if="message.type === 'human'"
      :key="message.id"
      :content="message.content"
      :mention="mention"
      @toggle="emit('toggle-user-message', $event)"
    />

    <p v-else-if="message.type === 'system'" class="message-text-system">{{ message.content }}</p>

    <!-- 助手消息 -->
    <div v-else-if="message.type === 'ai'" class="assistant-message">
      <!-- 消息内容 -->
      <ReferenceAnnotatedAnswer
        v-if="messageContent"
        :key="message.id"
        :streaming="isProcessing"
        :content="message.content"
        :message="message"
        :thread-id="threadId"
        :widgets-disabled="widgetsDisabled || isProcessing"
        :widget-action="widgetAction"
      />

      <!-- 错误提示块 -->
      <div v-if="displayError" class="error-hint">
        <span v-if="getErrorMessage">{{ getErrorMessage }}</span>
        <span v-else-if="message.error_type === 'interrupted'">回答生成已中断</span>
        <span v-else-if="message.error_type === 'unexpect'">生成过程中出现异常</span>
        <span v-else>{{ message.error_type || '未知错误' }}</span>
      </div>
    </div>
  </div>

  <div
    v-if="message.type === 'human' && messageAttachments.length"
    class="human-message-attachments"
  >
    <div
      v-for="attachment in messageAttachments"
      :key="attachment.fileId"
      class="message-attachment-file"
    >
      <div class="message-attachment-icon">
        <FileTypeIcon :name="attachment.name" :size="18" />
      </div>
      <div class="message-attachment-body">
        <div class="message-attachment-name" :title="attachment.name">
          {{ attachment.name }}
        </div>
        <div class="message-attachment-meta">{{ attachment.meta }}</div>
      </div>
    </div>
  </div>

  <ChatImageViewer :src="imagePreview.src" :alt="imagePreview.alt" @close="closeImagePreview" />
</template>

<script setup>
import { computed, ref } from 'vue'
import { Check, Copy, GitBranch, ArrowUpRight } from '@lucide/vue'
import ChatImageViewer from '@/shared/ui/ChatImageViewer.vue'
import ReferenceAnnotatedAnswer from '@/modules/session/ui/ReferenceAnnotatedAnswer.vue'
import UserMessageText from './UserMessageText.vue'
import { MessageProcessor } from '@/modules/session/model/messageProcessor'
import { normalizeAttachmentPreviews } from '@/shared/lib/file_utils'
import FileTypeIcon from '@/shared/ui/FileTypeIcon.vue'

const props = defineProps({
  widgetAction: { type: Function, default: null },
  widgetsDisabled: Boolean,
  threadId: { type: String, default: '' },
  message: {
    type: Object,
    required: true
  },
  // 是否正在处理中
  isProcessing: {
    type: Boolean,
    default: false
  },
  mention: {
    type: Object,
    default: () => null
  }
})

const emit = defineEmits(['open-session', 'toggle-user-message'])

// 图片全屏预览
const imagePreview = ref({ src: '', alt: '' })

const openImagePreview = (src, alt = '') => {
  if (!src) return
  imagePreview.value = { src, alt }
}

const closeImagePreview = () => {
  imagePreview.value = { src: '', alt: '' }
}

// 复制状态
const isCopied = ref(false)

const copyToClipboard = async (text) => {
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(text)
    } else {
      // 降级处理：使用传统的 execCommand 方法
      const textArea = document.createElement('textarea')
      textArea.value = text
      textArea.style.position = 'fixed'
      textArea.style.left = '-999999px'
      textArea.style.top = '-999999px'
      document.body.appendChild(textArea)
      textArea.focus()
      textArea.select()
      const successful = document.execCommand('copy')
      document.body.removeChild(textArea)
      if (!successful) throw new Error('execCommand failed')
    }
    isCopied.value = true
    setTimeout(() => {
      isCopied.value = false
    }, 2000)
  } catch (err) {
    console.error('Failed to copy: ', err)
  }
}

// 错误消息处理
const displayError = computed(() => {
  return !!(props.message.error_type || props.message.extra_metadata?.error_type ||
    props.message.execution_status === 'failed' ||
    (props.message.execution_status === 'incomplete' && props.message.extra_metadata?.waiting_kind !== 'cooperation'))
})

const getErrorMessage = computed(() => {
  // 优先使用直接的 error_message 字段
  if (props.message.error_message) {
    return props.message.error_message
  }

  // 其次从 extra_metadata 中获取具体的错误信息
  if (props.message.extra_metadata?.error_message) {
    return props.message.extra_metadata.error_message
  }

  if (props.message.execution_status === 'incomplete') return '回答生成已中断'
  if (props.message.execution_status === 'failed') return '生成过程中出现异常'

  // 对于已知的错误类型，返回默认提示
  switch (props.message.error_type) {
    case 'interrupted':
      return '回答生成已中断'
    case 'unexpect':
      return '生成过程中出现异常'
    case 'agent_error':
      return '智能体获取失败'
    default:
      return null
  }
})

const messageAttachments = computed(() =>
  normalizeAttachmentPreviews(props.message.extra_metadata?.attachments)
)
const messageImages = computed(() => props.message.image_urls || [])

const messageContent = computed(() => MessageProcessor.parseAssistantMessageBody(props.message).content)
</script>

<style lang="less" scoped>
.message-box {
  display: inline-block;
  border-radius: 1.5rem;
  margin: 0.8rem 0;
  padding: 0.625rem 1.25rem;
  user-select: text;
  word-break: break-word;
  word-wrap: break-word;
  font-size: 14px;
  line-height: 1.65;
  box-sizing: border-box;
  color: var(--gray-900);
  max-width: 100%;
  position: relative;
  letter-spacing: 0.25px;

  &.human {
    max-width: min(82%, calc(100% - 40px));
    color: #ffffff;
    background: var(--gradient-primary);
    align-self: flex-end;
    border: 1px solid transparent;
    border-radius: 18px 18px 4px 18px;
    padding: 11px 16px;
    line-height: 1.7;
    box-shadow: 0 6px 18px rgba(var(--accent-rgb), 0.14);

    :deep(.mention-ref-token) {
      color: rgba(255, 255, 255, 0.94);
      background: rgba(255, 255, 255, 0.12);
    }

    code {
      background: rgba(255, 255, 255, 0.18);
      color: #ffffff;
    }
  }

  &.ai {
    color: var(--gray-900);
    width: 100%;
    text-align: left;
    margin: 8px 0;
    padding: 16px 20px;
    background: var(--gray-0);
    border: 1px solid var(--border, var(--border-surface));
    border-radius: 14px 14px 14px 4px;
    box-shadow: var(--shadow-card);
    line-height: 1.78;
    letter-spacing: 0.012em;

    :deep(.message-md) {
      h1, h2, h3, h4 {
        margin: 1.15em 0 0.5em;
        color: var(--gray-1000);
        font-weight: 650;
        line-height: 1.35;
        letter-spacing: -0.01em;
        &:first-child { margin-top: 0; }
      }
      h1 { font-size: 20px; }
      h2 { font-size: 17px; }
      h3, h4 { font-size: 15px; }
      blockquote {
        margin: 12px 0;
        padding: 8px 12px;
        border-left: 3px solid var(--main-400);
        border-radius: 0 8px 8px 0;
        background: color-mix(in srgb, var(--main-500) 6%, transparent);
        color: var(--gray-800);
      }
      a:hover {
        text-decoration: underline;
        text-underline-offset: 3px;
      }
    }
  }

  &.human.has-attachments {
    margin-bottom: 0.375rem;
  }

  .message-copy-btn {
    width: 26px;
    height: 26px;
    padding: 0;
    border: 1px solid var(--border, var(--border-surface));
    border-radius: 7px;
    background: color-mix(in srgb, var(--gray-0) 92%, transparent);
    cursor: pointer;
    color: var(--gray-500);
    transition: color 0.18s ease, border-color 0.18s ease, opacity 0.18s ease;
    display: flex;
    align-items: center;
    justify-content: center;
    opacity: 0;
    flex-shrink: 0;

    &:hover {
      border-color: var(--border-surface-hover);
      color: var(--main-700);
      background: var(--gray-0);
    }

    &:focus-visible {
      opacity: 1;
      outline: 2px solid var(--main-500);
      outline-offset: 2px;
    }

    &.is-copied {
      color: var(--color-success-600, var(--color-success-500));
      opacity: 1;
    }

    &.human-copy {
      position: absolute;
      left: -34px;
      bottom: 6px;
    }
  }

  &:hover {
    .message-copy-btn {
      opacity: 1;
    }
  }

  .message-text-system {
    max-width: 100%;
    margin-bottom: 0;
    white-space: pre-line;
    color: var(--gray-600);
    font-style: italic;
    font-size: 14px;
    padding: 8px 12px;
    background-color: var(--gray-50);
    border-left: 3px solid var(--gray-300);
    border-radius: 4px;
  }

  .assistant-message {
    width: 100%;
  }

  .error-hint {
    margin: 10px 0;
    padding: 10px 14px;
    border: 1px solid var(--color-error-100);
    border-radius: 10px;
    font-size: 13px;
    display: flex;
    align-items: center;
    gap: 8px;
    background-color: var(--color-error-50);
    color: var(--color-error-500);
    span {
      line-height: 1.5;
    }
  }
}

.human-message-attachments {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  justify-content: flex-end;
  align-self: flex-end;
  max-width: 95%;
  margin-bottom: 0.8rem;
}

.message-attachment-file {
  width: 220px;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 0.625rem;
  padding: 0.625rem 0.75rem;
  border: 1px solid var(--gray-200);
  border-radius: 0.625rem;
  background: var(--gray-0);
  box-shadow: 0 1px 2px var(--shadow-1);
}

.message-attachment-icon {
  width: 2rem;
  height: 2rem;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  border-radius: 0.5rem;
  color: var(--main-color);
  background: var(--main-50);
}

:global(:root.dark .message-attachment-file) {
  border-color: transparent;
  box-shadow: none;
}

.message-attachment-body {
  min-width: 0;
  flex: 1;
}

.message-attachment-name {
  overflow: hidden;
  color: var(--gray-900);
  font-size: 0.875rem;
  line-height: 1.25rem;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.message-attachment-meta {
  margin-top: 0.125rem;
  color: var(--gray-500);
  font-size: 0.75rem;
  line-height: 1rem;
}

// 多模态消息样式
@media (hover: none), (pointer: coarse) {
  .message-box .message-copy-btn {
    opacity: 1;
  }
}
.message-image {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  align-items: flex-start;
  gap: 6px;
  margin-left: auto;

  img {
    max-width: 100%;
    max-height: 200px;
    object-fit: contain;
    cursor: pointer;
    border-radius: 12px;
    border: 1px solid var(--gray-200);
  }
}
</style>

<style scoped lang="less">
.message-origin { display: flex; justify-content: flex-end; margin: 4px 0 6px; }
.message-origin-label {
  display: inline-flex; align-items: center; gap: 5px; max-width: 100%;
  padding: 2px 0; border: 0; background: transparent; color: var(--color-text-secondary);
  font: inherit; font-size: 12px; line-height: 1.5; text-align: left;
  span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  svg { flex-shrink: 0; }
}
button.message-origin-label {
  cursor: pointer;
  &:hover { color: var(--color-text); }
  &:focus-visible { outline: 2px solid var(--main-300); outline-offset: 2px; border-radius: 3px; }
}
</style>
