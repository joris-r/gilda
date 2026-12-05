(() => {
  // The Schedule's menu opens at once beside the occurrence clicked, and the Schedule shows its
  // weeks again once today changes. A Datastar action answers each click of the menu; the answer
  // of a click that is no longer the last, or of a menu closed meanwhile, is dropped here.
  const { url, association, timezone } = document.currentScript.dataset
  const menu = document.getElementById('occurrence-menu')
  const narrow = window.matchMedia('(max-width: 560px)')
  const GAP = 8
  let latest = 0
  let anchor = null

  // Beside the anchor: on its right when it fits, else on its left, above or below; inside the
  // window. On a narrow screen, the stylesheet spans the screen's width at its bottom.
  const place = () => {
    if (!menu) return
    if (narrow.matches || !anchor || !menu.matches(':popover-open')) {
      menu.style.cssText = ''
      return
    }
    // A refresh may have replaced the occurrence clicked: the menu keeps its place.
    if (!anchor.isConnected) return
    const rect = anchor.getBoundingClientRect()
    const width = document.documentElement.clientWidth
    const height = window.innerHeight
    const w = menu.offsetWidth
    const h = menu.offsetHeight
    const clamp = (value, size, room) => Math.max(GAP, Math.min(value, room - size - GAP))
    const sides = [
      { fits: rect.right + GAP + w <= width - GAP, left: rect.right + GAP, top: rect.top },
      { fits: rect.left - GAP - w >= GAP, left: rect.left - GAP - w, top: rect.top },
      { fits: rect.bottom + GAP + h <= height - GAP, left: rect.left, top: rect.bottom + GAP },
      { fits: rect.top - GAP - h >= GAP, left: rect.left, top: rect.top - GAP - h },
    ]
    const side = sides.find((candidate) => candidate.fits)
    menu.style.inset = 'auto'
    menu.style.margin = '0'
    if (side) {
      menu.style.left = `${clamp(side.left, w, width)}px`
      menu.style.top = `${clamp(side.top, h, height)}px`
    } else {
      menu.style.left = `${Math.max(GAP, (width - w) / 2)}px`
      menu.style.top = `${Math.max(GAP, (height - h) / 2)}px`
    }
  }

  // Opened at a slot, from My associations, its address naming its date, start and end: the
  // occurrence, or the obsolete registration, of that slot is in view and has a ring until the
  // user leaves the page, the weeks shown again included. Otherwise, on opening, the Today line
  // sits at the top of the window, below the header; without it, the Schedule stays at its top.
  history.scrollRestoration = 'manual'
  const params = new URLSearchParams(window.location.search)
  const slot = ['date', 'start', 'end'].map((name) => params.get(name) || '').join(' ')
  // Several members may hold an obsolete registration of the slot: the user's own comes first.
  const arrived = () => {
    if (!params.has('date')) return undefined
    const found = [...document.querySelectorAll('#weeks li.occ')].filter(
      (li) => li.dataset.slot === slot,
    )
    return found.find((li) => li.classList.contains('mine')) ?? found[0]
  }
  const ring = () => {
    const target = arrived()
    if (target && !target.classList.contains('arrived')) target.classList.add('arrived')
    return target
  }
  const header = document.querySelector('header.top')
  const target = ring()
  if (target) {
    const below = header ? header.getBoundingClientRect().height : 0
    const rect = target.getBoundingClientRect()
    const room = window.innerHeight - below
    const top = rect.top + window.scrollY - below - Math.max(0, (room - rect.height) / 2)
    window.scrollTo(0, Math.max(0, top))
    new MutationObserver(ring).observe(document.body, { childList: true, subtree: true })
  } else {
    const todayLine = document.querySelector('#weeks > .line.today')
    if (todayLine) {
      const below = header ? header.getBoundingClientRect().height : 0
      window.scrollTo(0, todayLine.getBoundingClientRect().top + window.scrollY - below)
    }
  }

  if (menu) {
    new MutationObserver(place).observe(menu, { childList: true, subtree: true })
    menu.addEventListener('toggle', place)
    window.addEventListener('resize', place)
  }

  window.gildaMenu = {
    // Called by a click on an occurrence: the menu shows its title and that the rest loads.
    open(el) {
      latest += 1
      el.dataset.click = String(latest)
      anchor = el
      const loading = document.getElementById('menu-loading')
      const body = document.getElementById('occurrence-menu-body')
      if (!menu || !loading || !body) return
      const fresh = loading.content.firstElementChild.cloneNode(true)
      fresh.querySelector('.menu-title').textContent = el.dataset.title
      body.replaceWith(fresh)
      if (!menu.matches(':popover-open')) menu.showPopover()
      place()
    },
    // Called by a click on an icon of the menu: its text shows under the names, in place of the
    // text shown, or hides when it is already shown.
    toggleText(el) {
      const text = document.getElementById('menu-text')
      text.hidden = !text.hidden && text.textContent === el.title
      text.textContent = el.title
    },
  }

  // What Datastar patches or runs for a click on an occurrence only counts for the last click,
  // while the menu is open.
  document.addEventListener('datastar-fetch', (event) => {
    const { el, type } = event.detail
    if (!(el instanceof Element) || !el.classList.contains('occ-body')) return
    if (['started', 'finished', 'error', 'retrying', 'retries-failed'].includes(type)) return
    if (el.dataset.click !== String(latest) || !menu || !menu.matches(':popover-open')) {
      event.stopImmediatePropagation()
    }
  }, true)

  // The weeks show again as they now are once today changes, or once the screen shows again
  // after being hidden then. It is fetched apart from Datastar's actions, so that a failure
  // shows no message.
  const today = () => {
    try {
      return new Intl.DateTimeFormat('en-CA', { timeZone: timezone }).format(new Date())
    } catch {
      return new Date().toISOString().slice(0, 10)
    }
  }
  const headers = {
    'Datastar-Request': 'true',
    ...(association ? { 'X-Association': association } : {}),
  }
  let known = today()
  let running = false

  const refresh = async () => {
    const weeks = document.getElementById('weeks')
    if (!weeks || running) return
    const previous = known
    known = today()
    running = true
    try {
      const query = new URLSearchParams({ from: weeks.dataset.from, to: weeks.dataset.to })
      const response = await fetch(`${url}?${query}`, { headers })
      if (response.status === 401) {
        window.location.href = '/'
        return
      }
      if (response.status === 404 && !association) {
        window.location.reload()
        return
      }
      if (!response.ok) {
        known = previous
        return
      }
      const parsed = new DOMParser().parseFromString(await response.text(), 'text/html')
      const fresh = parsed.getElementById('weeks')
      const current = document.getElementById('weeks')
      if (fresh && current) current.replaceWith(document.importNode(fresh, true))
    } catch {
      known = previous
    } finally {
      running = false
    }
  }

  const check = () => {
    if (!document.hidden && today() !== known) refresh()
  }

  setInterval(check, 30000)
  document.addEventListener('visibilitychange', check)
})()
