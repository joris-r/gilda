// The light/dark switch of the mockups: light unless the viewer chose dark.
(() => {
  const root = document.documentElement
  let theme = 'light'
  try {
    theme = localStorage.getItem('mockup-theme') || 'light'
  } catch (e) {}
  root.dataset.theme = theme

  document.addEventListener('DOMContentLoaded', () => {
    const button = document.createElement('button')
    button.type = 'button'
    button.className = 'mockup-theme'
    const label = () => {
      button.textContent = root.dataset.theme === 'dark' ? 'Light' : 'Dark'
    }
    label()
    button.addEventListener('click', () => {
      root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark'
      try {
        localStorage.setItem('mockup-theme', root.dataset.theme)
      } catch (e) {}
      label()
    })
    document.querySelector('.mockup').prepend(button)
  })
})()
