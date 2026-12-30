<template>
  <section class="start-guide" aria-label="快速开始与最近记录">
    <div class="start-guide-tasks">
      <div class="start-guide-heading">
        <span class="start-guide-title">快速开始</span>
        <span class="start-guide-hint">点击填入输入框，可继续修改</span>
      </div>
      <div class="start-task-list">
        <button
          v-for="item in QUICK_PROMPTS"
          :key="item.label"
          type="button"
          class="start-task"
          :title="item.prompt"
          @click="$emit('select-prompt', item.prompt)"
        >
          <span class="start-task-icon">
            <component :is="item.icon" :size="15" aria-hidden="true" />
          </span>
          <span class="start-task-copy">
            <strong>{{ item.label }}</strong>
            <small>{{ item.description }}</small>
          </span>
        </button>
      </div>
    </div>

    <div class="start-guide-columns">
      <section class="start-guide-panel" aria-labelledby="start-agents-title">
        <header class="start-panel-header">
          <h2 id="start-agents-title">最近智能体</h2>
          <RouterLink :to="{ name: 'AgentManageComp' }" class="start-panel-link">全部</RouterLink>
        </header>
        <div v-if="recentAgents.length" class="start-agent-list">
          <button
            v-for="agent in recentAgents"
            :key="agentIdOf(agent)"
            type="button"
            class="start-agent"
            :class="{ current: isCurrentAgent(agent) }"
            :aria-current="isCurrentAgent(agent) ? 'true' : undefined"
            :title="agent.description || agent.name"
            @click="$emit('select-agent', agentIdOf(agent))"
          >
            <span class="start-agent-avatar" aria-hidden="true">
              <span class="start-agent-fallback">{{ initialOf(agent.name) }}</span>
              <img
                v-if="agent.icon"
                :src="agent.icon"
                alt=""
                loading="lazy"
                @error="hideBrokenIcon"
              />
            </span>
            <span class="start-agent-copy">
              <strong>{{ agent.name || '智能体' }}</strong>
              <small>{{ agent.description || '直接开始对话' }}</small>
            </span>
            <span v-if="isCurrentAgent(agent)" class="start-agent-current">当前</span>
          </button>
        </div>
        <p v-else class="start-guide-empty">暂无可用智能体</p>
      </section>

      <section class="start-guide-panel" aria-labelledby="start-sessions-title">
        <header class="start-panel-header">
          <h2 id="start-sessions-title">最近会话</h2>
        </header>
        <div v-if="recentThreads.length" class="start-session-list">
          <button
            v-for="thread in recentThreads"
            :key="thread.id"
            type="button"
            class="start-session"
            :title="thread.yuxi?.title || '新的对话'"
            @click="$emit('select-thread', thread.id)"
          >
            <span class="start-session-dot" aria-hidden="true"></span>
            <span class="start-session-title">{{ thread.yuxi?.title || '新的对话' }}</span>
            <span v-if="thread.status === 'in_progress'" class="start-session-state">运行中</span>
            <span v-else-if="thread.yuxi?.unread" class="start-session-state unread">新回复</span>
            <time v-if="formatSessionDate(thread)" class="start-session-date">
              {{ formatSessionDate(thread) }}
            </time>
          </button>
        </div>
        <p v-else class="start-guide-empty">还没有历史会话</p>
      </section>
    </div>
  </section>
</template>

<script setup>
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import { QUICK_PROMPTS } from '@/modules/home'
import { formatSessionDate, getSessionTimestamp } from '../model/sessionDates'

const props = defineProps({
  agents: { type: Array, default: () => [] },
  threads: { type: Array, default: () => [] },
  currentAgentId: { type: String, default: null }
})
defineEmits(['select-prompt', 'select-agent', 'select-thread'])

/** 按最近活跃时间排序，时间缺失时保持原列表顺序。 */
const orderedThreads = computed(() =>
  props.threads
    .filter((thread) => thread?.id && !thread.yuxi?.archived)
    .map((thread, index) => ({ thread, index, timestamp: getSessionTimestamp(thread) }))
    .sort((left, right) => {
      if (left.timestamp === null && right.timestamp === null) return left.index - right.index
      if (left.timestamp === null) return 1
      if (right.timestamp === null) return -1
      return right.timestamp - left.timestamp
    })
    .map((entry) => entry.thread)
)
const recentThreads = computed(() => orderedThreads.value.slice(0, 4))
const agentIdOf = (agent) => agent?.agent_id || agent?.id || ''
const isCurrentAgent = (agent) => {
  const id = agentIdOf(agent)
  return Boolean(id && id === props.currentAgentId)
}

const recentAgents = computed(() => {
  const ids = []
  const addId = (id) => {
    if (id && !ids.includes(id)) ids.push(id)
  }
  addId(props.currentAgentId)
  for (const thread of orderedThreads.value) {
    addId(thread.agent_id || thread.agent?.id)
    if (ids.length >= 3) break
  }
  const byId = new Map(props.agents.filter((agent) => agentIdOf(agent)).map((agent) => [agentIdOf(agent), agent]))
  const result = ids.map((id) => byId.get(id)).filter(Boolean)
  for (const agent of props.agents) {
    if (result.length >= 3) break
    const id = agentIdOf(agent)
    if (id && !result.some((item) => agentIdOf(item) === id)) result.push(agent)
  }
  return result.slice(0, 3)
})

function initialOf(name) {
  return String(name || '智').trim().slice(0, 1).toUpperCase()
}

function hideBrokenIcon(event) {
  event.currentTarget.style.display = 'none'
}
</script>

<style lang="less" scoped>
.start-guide {
  container-type: inline-size;
  container-name: start-guide;
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: 12px;
  text-align: left;
  animation: start-guide-in 0.32s ease both;
}

@keyframes start-guide-in {
  from {
    opacity: 0;
    transform: translateY(8px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.start-guide-heading {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
  padding: 0 2px 7px;
}

.start-guide-title {
  color: var(--ink-3, var(--gray-600));
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.12em;
}

.start-guide-hint {
  color: var(--ink-3, var(--gray-500));
  font-size: 11px;
  opacity: 0.82;
}

.start-task-list {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
}

.start-task {
  display: flex;
  align-items: center;
  gap: 9px;
  min-width: 0;
  padding: 10px;
  border: 1px solid var(--border, var(--border-surface));
  border-radius: 12px;
  background: var(--surface-glass, rgba(255, 255, 255, 0.7));
  color: var(--ink-1, var(--gray-900));
  text-align: left;
  cursor: pointer;
  backdrop-filter: blur(10px);
  transition:
    background-color 0.18s ease,
    border-color 0.18s ease,
    box-shadow 0.18s ease,
    transform 0.18s ease;

  &:hover {
    border-color: color-mix(in srgb, var(--accent, var(--main-600)) 32%, var(--border-surface));
    background: var(--gray-0);
    box-shadow:
      0 2px 4px rgba(var(--shadow-ink-rgb), 0.05),
      0 12px 24px -14px rgba(var(--shadow-ink-rgb), 0.34);
    transform: translateY(-1px);
  }

  &:focus-visible {
    outline: none;
    border-color: var(--accent, var(--main-700));
    box-shadow: 0 0 0 3px var(--color-focus-ring);
  }
}

.start-task-icon {
  display: inline-flex;
  flex: 0 0 28px;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: 8px;
  background: var(--accent-soft, rgba(var(--accent-rgb), 0.1));
  color: var(--accent-strong, var(--main-700));
}

.start-task-copy {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 1px;

  strong {
    overflow: hidden;
    font-size: 12.5px;
    font-weight: 650;
    line-height: 1.3;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  small {
    overflow: hidden;
    color: var(--ink-3, var(--gray-500));
    font-size: 11px;
    line-height: 1.35;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}

.start-guide-columns {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 10px;
}

.start-guide-panel {
  min-width: 0;
  padding: 10px 10px 8px;
  border: 1px solid var(--border, var(--border-surface));
  border-radius: 14px;
  background: var(--surface-glass, rgba(255, 255, 255, 0.66));
  backdrop-filter: blur(12px);
}

.start-panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 0 2px 4px;

  h2 {
    margin: 0;
    color: var(--ink-3, var(--gray-600));
    font-family: inherit;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.1em;
  }
}

.start-panel-link {
  color: var(--accent, var(--main-700));
  font-size: 11.5px;
  font-weight: 550;
  text-decoration: none;

  &:hover {
    color: var(--accent-strong, var(--main-800));
    text-decoration: underline;
  }
}

.start-agent-list,
.start-session-list {
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.start-agent,
.start-session {
  display: flex;
  align-items: center;
  width: 100%;
  min-width: 0;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: var(--ink-2, var(--gray-800));
  text-align: left;
  cursor: pointer;
  transition:
    background-color 0.16s ease,
    color 0.16s ease;

  &:hover {
    background: var(--accent-soft, rgba(var(--accent-rgb), 0.08));
    color: var(--ink-1, var(--gray-1000));
  }

  &:focus-visible {
    outline: 2px solid var(--accent, var(--main-600));
    outline-offset: -2px;
  }
}

.start-agent {
  gap: 8px;
  padding: 5px 6px;
}

.start-agent-avatar {
  position: relative;
  display: inline-flex;
  flex: 0 0 26px;
  align-items: center;
  justify-content: center;
  width: 26px;
  height: 26px;
  overflow: hidden;
  border-radius: 8px;
  background: linear-gradient(145deg, var(--world-3, #3c78a8), var(--world-1, #135a59));
  color: var(--mint, #c7d2fe);
  font-size: 11px;
  font-weight: 700;

  img {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
  }
}

.start-agent-copy {
  display: flex;
  min-width: 0;
  flex: 1;
  flex-direction: column;
  gap: 1px;

  strong,
  small {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  strong {
    font-size: 12.5px;
    font-weight: 600;
    line-height: 1.35;
  }

  small {
    color: var(--ink-3, var(--gray-500));
    font-size: 11px;
    line-height: 1.35;
  }
}

.start-agent-current {
  flex-shrink: 0;
  padding: 1px 6px;
  border-radius: 999px;
  background: var(--accent-soft, rgba(var(--accent-rgb), 0.1));
  color: var(--accent-strong, var(--main-700));
  font-size: 10px;
  font-weight: 650;
  line-height: 16px;
}

.start-session {
  gap: 8px;
  height: 32px;
  padding: 0 7px;
  font-size: 12.5px;
}

.start-session-dot {
  flex: 0 0 5px;
  width: 5px;
  height: 5px;
  border-radius: 999px;
  background: var(--accent, var(--main-600));
  opacity: 0.62;
}

.start-session-title {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.start-session-state {
  flex-shrink: 0;
  padding: 1px 6px;
  border-radius: 999px;
  background: var(--accent-soft, rgba(var(--accent-rgb), 0.1));
  color: var(--accent-strong, var(--main-700));
  font-size: 10px;
  font-weight: 650;
  line-height: 16px;

  &.unread {
    background: color-mix(in srgb, var(--accent-2, #c4633f) 13%, transparent);
    color: var(--accent-2, #c4633f);
  }
}

.start-session-date {
  flex-shrink: 0;
  color: var(--ink-3, var(--gray-500));
  font-size: 10.5px;
  font-variant-numeric: tabular-nums;
}

.start-guide-empty {
  margin: 0;
  padding: 12px 6px 10px;
  color: var(--ink-3, var(--gray-500));
  font-size: 12px;
  text-align: center;
}

@container start-guide (max-width: 880px) {
  .start-task {
    gap: 8px;
    padding: 9px;
  }

  .start-task-icon {
    flex-basis: 26px;
    width: 26px;
    height: 26px;
  }
}

@container start-guide (max-width: 760px) {
  .start-task-list {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .start-task-copy small {
    display: none;
  }
}

@container start-guide (max-width: 620px) {
  .start-guide-columns {
    grid-template-columns: minmax(0, 1fr);
  }

  .start-guide-hint {
    display: none;
  }
}

@media (max-height: 700px) {
  .start-task-copy small,
  .start-guide-hint {
    display: none;
  }

  .start-guide {
    gap: 8px;
    margin-top: 8px;
  }

  .start-task {
    padding: 7px 8px;
  }

  .start-guide-panel {
    padding: 8px 8px 6px;
  }
}

:global(:root.dark) .start-task:hover {
  background: var(--gray-10);
}
</style>