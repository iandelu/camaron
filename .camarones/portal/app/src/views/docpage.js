// A doc page's decisions, pure: which banners it carries, its neighbours in the reading order, a new page's path.

// d: the page as api/doc returns it; row: its entry in the docs index; lang: the reader's ('' = English).
// Each banner: { tone, key } (+ code: the cited files a stale page lost; draft: the one that carries Confirm; adr: the
// accepted decision that covers the page, which the banner links to).
export function pageBanners(d, row, lang) {
  const out = []
  const i18n = lang ? (row.i18n || {})[lang] : ''
  if (lang && !d.exists) out.push({ tone: 'info', key: 'noTranslation' })
  if (lang && d.exists && i18n === 'outdated') out.push({ tone: 'warn', key: 'outdatedTranslation' })
  if (d.trust === 'needs-reconfirm') out.push({ tone: 'warn', key: 'banner.needs-reconfirm' })
  if (d.fresh === 'suspect' || d.fresh === 'stale')
    out.push({ tone: 'warn', key: 'banner.' + d.fresh, code: [...(d.freshness?.missing || []), ...(d.freshness?.changed || [])].join(', ') })
  if (d.trust === 'draft' && row.space !== 'notes') out.push({ tone: 'note', key: 'banner.draft', draft: true })   // quiet: every fresh project is drafts
  for (const { id, title, path, kind, implementation } of d.decisions || [])
    out.push({ tone: 'info', key: kind === 'new' && implementation === 'pending' ? 'banner.adrPending' : 'banner.adr', adr: { id, title, path } })
  return out
}

// The lede under the H1: the description of the page as read (api/doc gives a translation's own, else the English
// page's), so the Spanish view does not show the docs index's English one.
export const pageLede = (d, row) => d.description || row.description || ''

export function pager(order, path) {
  const i = order.indexOf(path)
  return i < 0 ? null : { prev: order[i - 1] || null, next: order[i + 1] || null }
}

// What the view keeps of a page read again behind it: nothing while it is being edited, so the editor saves over the
// version it opened (its sha) and a change made meanwhile is still a conflict.
export const landPage = (cur, got, editing) => (editing ? cur : got)

export const newPagePath = (title) => 'guides/' + title.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') + '.md'

// A save (`sha`) or a confirm (`body_sha`) the server refused because the page changed since it was read (409 with the
// version the file has now): that version, so the person can save over it. null for any other failure (a busy page,
// a bad input, no server).
export const pageConflict = (e, field = 'sha') =>
  e?.status === 409 && typeof e.data?.[field] === 'string' ? e.data[field] : null

// A refused save's body says the confirmation the page carries now. One the editor did not open with (a person
// confirmed it meanwhile) is lost by saving over it: who signed it ('' when unnamed), else null.
export function confirmedMeanwhile(d, data) {
  const now = data?.confirmed
  if (!now) return null
  const was = d?.confirmed
  return was && was.at === now.at && was.body_sha === now.body_sha ? null : (now.by || '')
}
