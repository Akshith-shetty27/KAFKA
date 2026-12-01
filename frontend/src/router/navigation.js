/**
 * Navigation items for the signed-in app header: HOME · PREPARE · INTERVIEW ·
 * PROGRESS · ASK KAFKA · SETTINGS. Practice is part of Prepare (each track's
 * question list lives at /prepare/<track>), which keeps the bar short.
 */
export const appNav = [
  { label: 'Home', to: { name: 'dashboard' } },
  // `match`: path prefixes that also count as "this section" for highlighting. Prepare covers the
  // track hub, each track's question list (/prepare/coding…) and the question pages.
  { label: 'Prepare', to: { name: 'prepare' }, match: ['/prepare', '/questions'] },
  { label: 'Interview', to: { name: 'interview' }, match: ['/interview'] },
  { label: 'Progress', to: { name: 'progress' } },
  { label: 'Ask Kafka', to: { name: 'ask' }, match: ['/ask'] },
  { label: 'Settings', to: { name: 'settings' }, icon: 'settings' },
]

/** Anchor links on the public landing page. */
export const publicNav = [
  { label: 'How it works', to: { name: 'landing', hash: '#method' } },
  { label: 'Tracks', to: { name: 'landing', hash: '#prepare' } },
  { label: 'About', to: { name: 'landing', hash: '#about' } },
]
