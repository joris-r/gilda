// What every page does around its requests: they say who the page is for, a button waits for the
// answer to what it sent, and the messages of refusals leave at the next try.

// Each action, Datastar's or a script's, gives the user this page was loaded for: another may have
// signed in since, from another tab. Datastar has no option for all its actions at once.
const send = window.fetch
window.fetch = (resource, options) => {
  const { viewer } = document.documentElement.dataset
  const headers = new Headers(options?.headers)
  if (!viewer || !headers.has('Datastar-Request')) return send(resource, options)
  headers.set('Gilda-Viewer', viewer)
  return send(resource, { ...options, headers })
}

/** Hides the messages of refusals inside `place`. */
window.hideMessages = (place) => {
  for (const message of place.querySelectorAll('[data-message]')) message.hidden = true
}

/** The button whose click, or whose submit of the form `el`, sent a request. One with
 * `data-attr:disabled` tells itself when it waits, in that expression. */
function sender(el) {
  const button = el.matches('form') ? el.querySelector('button[type="submit"]') : el
  if (!button?.matches('button') || button.matches('.occ-body')) return null
  return button.hasAttribute('data-attr:disabled') ? null : button
}

const waiting = new Map()

document.addEventListener('datastar-fetch', ({ detail: { type, el } }) => {
  if (type === 'started') {
    let place = el.closest('dialog, [popover], [data-fresh]')
    while (place) {
      window.hideMessages(place)
      place = place.parentElement?.closest('dialog, [popover], [data-fresh]')
    }
    const button = sender(el)
    if (!button) return
    waiting.set(el, { button, focused: document.activeElement === button })
    button.disabled = true
  } else if (type === 'finished' && waiting.has(el)) {
    const { button, focused } = waiting.get(el)
    waiting.delete(el)
    button.disabled = false
    // A button loses the focus once disabled.
    if (focused && document.activeElement === document.body) button.focus()
  }
})

// The answer to another request may patch a button that waits, and so enable it.
new MutationObserver(() => {
  for (const { button } of waiting.values()) if (!button.disabled) button.disabled = true
}).observe(document, { subtree: true, attributes: true, attributeFilter: ['disabled'] })

// A dialog opens without the messages of its last tries.
document.addEventListener(
  'toggle',
  (event) => {
    if (event.target.matches('dialog')) window.hideMessages(event.target)
  },
  true,
)
