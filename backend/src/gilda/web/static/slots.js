// `time` moved by as much as `from` moved to `to`, around the clock; an empty `time` stays empty.
window.gildaShiftTime = (time, from, to) => {
  if (!time) return time
  const minutes = (hhmm) => Number(hhmm.slice(0, 2)) * 60 + Number(hhmm.slice(3, 5))
  const day = 24 * 60
  const moved = (minutes(time) + minutes(to) - minutes(from) + day) % day
  const two = (n) => String(n).padStart(2, '0')
  return `${two(Math.floor(moved / 60))}:${two(moved % 60)}`
}
