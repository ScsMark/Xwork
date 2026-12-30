const DAY_MS = 24 * 60 * 60 * 1000

/** 兼容秒级时间戳、毫秒时间戳和 ISO 字符串，取不到时返回 null。 */
export function getSessionTimestamp(session) {
  const raw =
    session?.last_active_at ??
    session?.updated_at ??
    session?.created_at ??
    session?.yuxi?.updated_at ??
    session?.yuxi?.created_at
  if (raw === null || raw === undefined || raw === '') return null
  if (typeof raw === 'number') {
    if (!Number.isFinite(raw)) return null
    return raw < 1e12 ? raw * 1000 : raw
  }
  const parsed = Date.parse(raw)
  return Number.isNaN(parsed) ? null : parsed
}

const startOfDay = (date) => new Date(date.getFullYear(), date.getMonth(), date.getDate()).getTime()

/** 将未置顶会话按今天 / 昨天 / 近 7 天 / 更早分组；无时间字段时退化为单组。 */
export function groupSessionsByDate(sessions, now = new Date()) {
  const todayStart = startOfDay(now)
  const buckets = [
    { key: 'today', label: '今天', items: [] },
    { key: 'yesterday', label: '昨天', items: [] },
    { key: 'week', label: '近 7 天', items: [] },
    { key: 'earlier', label: '更早', items: [] }
  ]
  let hasAnyDate = false
  for (const session of sessions) {
    const timestamp = getSessionTimestamp(session)
    if (timestamp === null) {
      buckets[3].items.push(session)
      continue
    }
    hasAnyDate = true
    if (timestamp >= todayStart) buckets[0].items.push(session)
    else if (timestamp >= todayStart - DAY_MS) buckets[1].items.push(session)
    else if (timestamp >= todayStart - 6 * DAY_MS) buckets[2].items.push(session)
    else buckets[3].items.push(session)
  }
  if (!hasAnyDate && sessions.length) {
    return [{ key: 'all', label: '', items: sessions }]
  }
  return buckets.filter((bucket) => bucket.items.length)
}

/** 空态最近会话右侧的轻量时间标签。 */
export function formatSessionDate(session, now = new Date()) {
  const timestamp = getSessionTimestamp(session)
  if (timestamp === null) return ''
  const todayStart = startOfDay(now)
  if (timestamp >= todayStart) {
    const date = new Date(timestamp)
    return `${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`
  }
  if (timestamp >= todayStart - DAY_MS) return '昨天'
  const date = new Date(timestamp)
  return `${date.getMonth() + 1}/${date.getDate()}`
}