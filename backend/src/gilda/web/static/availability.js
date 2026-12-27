(() => {
  // `data-saved` holds the preference saved last, or the one the selector was loaded with. Each
  // answer to a save shows it: that of a success once it holds the value saved.
  const show = (el) => {
    const value = el.dataset.saved
    el.value = value
    el.className = value ? `preference-${value}` : ''
  }
  const selectors = 'select[id^="preference-"], select[id^="member-preference-"]'

  /** Run by the answer to a save that worked. */
  window.gildaPreferenceSaved = (id, value) => {
    const el = document.getElementById(id)
    if (!el) return
    el.dataset.saved = value
    show(el)
  }
  /** Run once the selectors are loaded again. */
  window.gildaPreferencesLoaded = () => document.querySelectorAll(selectors).forEach(show)

  document.addEventListener('datastar-fetch', ({ detail: { el, type } }) => {
    if (type !== 'finished' || !el.matches(selectors)) return
    const shown = document.getElementById(el.id)
    if (shown) show(shown)
  })
})()
