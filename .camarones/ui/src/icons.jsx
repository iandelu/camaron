import { ChevronRight, X, Check, TriangleAlert, CircleAlert, Info, ExternalLink, Search, CircleHelp } from 'lucide-react'

// One icon per concept; it grows with the screens that need one.
export const ICONS = {
  next: ChevronRight,
  close: X,
  ok: Check,
  warn: TriangleAlert,
  bad: CircleAlert,
  info: Info,
  external: ExternalLink,
  search: Search,
  help: CircleHelp,
}

// Beside its word an icon is decoration; alone it carries the label.
export function Icon({ name, size = 16, label, className }) {
  const Glyph = ICONS[name]
  if (!Glyph) throw new Error(`unknown icon: ${name}`)
  const a11y = label ? { role: 'img', 'aria-label': label } : { 'aria-hidden': 'true' }
  return <Glyph size={size} strokeWidth={1.5} className={className} {...a11y} />
}
