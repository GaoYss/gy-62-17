export function formatTime(value) {
  return value ? new Date(value).toLocaleString('zh-CN') : ''
}

export function formatLastVisit(value) {
  return formatTime(value) || '暂无'
}

export function formatPendingCount(count) {
  return count > 0 ? count : '无'
}

export function getPendingBadgeClass(count) {
  return count > 0 ? 'badge pending' : 'badge'
}
