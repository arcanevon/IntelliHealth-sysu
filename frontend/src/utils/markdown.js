import DOMPurify from 'dompurify'
import { marked } from 'marked'

marked.use({
  gfm: true,
  breaks: true,
})

export function renderMarkdown(value) {
  const html = marked.parse(String(value ?? ''))
  return DOMPurify.sanitize(html)
}
