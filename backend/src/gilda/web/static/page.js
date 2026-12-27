// What every page does around its requests: a button waits for the answer to what it sent, and
// the messages of refusals leave at the next try.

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
