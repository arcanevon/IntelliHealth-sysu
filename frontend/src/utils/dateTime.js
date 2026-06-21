const HAS_TIMEZONE = /(Z|[+-]\d{2}:\d{2})$/i

export function formatChinaDateTime(value) {
  if (!value) return ''

  const raw = String(value)
  const normalized = HAS_TIMEZONE.test(raw) ? raw : `${raw}Z`
  const date = new Date(normalized)
  if (Number.isNaN(date.getTime())) return raw

  return new Intl.DateTimeFormat('zh-CN', {
    timeZone: 'Asia/Shanghai',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  })
    .format(date)
    .replaceAll('/', '-')
}
