import { useEffect, useRef } from 'react'

// A deterministic wireframe landscape. Draw only on mount or resize.
function paint(canvas) {
  const w = canvas.clientWidth,
    h = canvas.clientHeight
  if (!w || !h) return
  const scale = Math.max(2, window.devicePixelRatio)
  canvas.width = w * scale
  canvas.height = h * scale
  const ctx = canvas.getContext('2d')
  ctx.scale((w * scale) / 760, (h * scale) / 250)
  const { sin, cos, PI } = Math
  let seed = 37
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647
  const point = (x, y, r, color) => {
    ctx.fillStyle = color
    ctx.beginPath()
    ctx.arc(x, y, r, 0, 2 * PI)
    ctx.fill()
  }
  const orbit = (x, y, rx, ry, angle) => {
    ctx.beginPath()
    ctx.ellipse(x, y, rx, ry, angle, 0, PI * 2)
    ctx.lineWidth = 0.75
    ctx.strokeStyle = '#9382ec66'
    ctx.stroke()
    for (const a of [3.72, 4.81, 5.55]) {
      const px = x + rx * cos(a) * cos(angle) - ry * sin(a) * sin(angle)
      const py = y + rx * cos(a) * sin(angle) + ry * sin(a) * cos(angle)
      point(px, py, 5, '#ffffff95')
      point(px, py, 2.6, '#8873f0')
    }
  }
  orbit(574, 150, 171, 128, -0.44)
  orbit(590, 156, 241, 98, -0.4)
  for (let i = 0; i < 340; i++) point(random() * 760, random() * 250, random() * 1.1, '#8471ee58')
  function surface(x, t, b) {
    const peak = (cx, s) => Math.exp(-(((x - cx) / s) ** 2))
    if (b === 0)
      return (
        162 + 78 * t - 92 * peak(420 + 105 * t, 96) + 24 * sin(x / 77 + t * 2) - 53 * peak(765, 85)
      )
    if (b === 1)
      return (
        161 +
        102 * t -
        110 * peak(660 - 120 * t, 102 + 38 * t) +
        16 * sin(x / 65 - 4 * t) -
        36 * peak(258 - 30 * t, 80)
      )
    return (
      235 +
      61 * t +
      28 * sin(x / 73 + 2 * t) -
      62 * peak(785 - t * 85, 115) -
      31 * peak(370 + t * 140, 102)
    )
  }
  for (let b = 0; b < 3; b++) {
    const colors = [
      ['#9687fc', '#7867ee'],
      ['#5f6bfa', '#7132ee'],
      ['#4659ef', '#3e5bef'],
    ][b]
    const grad = ctx.createLinearGradient(210, 0, 750, 0)
    grad.addColorStop(0, colors[0])
    grad.addColorStop(1, colors[1])
    for (let j = 0; j <= 80; j++) {
      const t = j / 80
      ctx.beginPath()
      for (let x = 0; x <= 760; x += 2) ctx.lineTo(x, surface(x, t, b))
      ctx.lineWidth = 0.55
      ctx.strokeStyle = grad
      ctx.globalAlpha = 0.88 - 0.4 * t
      ctx.stroke()
      ctx.lineTo(760, 320)
      ctx.lineTo(0, 320)
      ctx.closePath()
      ctx.fillStyle = grad
      ctx.globalAlpha = 0.035
      ctx.fill()
    }
    ctx.globalAlpha = 0.32
    for (let i = 0; i < 215; i++) {
      const x = i * 4.6 - 130
      ctx.beginPath()
      for (let j = 0; j <= 80; j++) {
        const t = j / 80,
          px = x + 75 * t * cos(x / 124 + b)
        ctx.lineTo(px, surface(px, t, b))
      }
      ctx.lineWidth = 0.53
      ctx.strokeStyle = grad
      ctx.stroke()
    }
    ctx.globalAlpha = 1
    for (let i = 0; i < 150; i++) {
      const x = random() * 760
      point(x, surface(x, random(), b), 0.4 + random(), '#ffffffc9')
    }
  }
  for (const [x, y, r] of [
    [601, 35, 6],
    [425, 28, 5],
    [715, 113, 8],
    [462, 129, 7],
    [279, 114, 4],
    [529, 191, 5],
  ]) {
    ctx.beginPath()
    for (let i = 0; i < 8; i++) {
      const a = (i * PI) / 4,
        d = i % 2 === 0 ? r : r * 0.28
      ctx.lineTo(x + d * cos(a), y + d * sin(a))
    }
    ctx.fillStyle = y < 100 ? '#8465f5' : 'white'
    ctx.fill()
  }
}
export default function Wave() {
  const ref = useRef(null)
  useEffect(() => {
    const observer = new ResizeObserver(() => paint(ref.current))
    observer.observe(ref.current)
    return () => observer.disconnect()
  }, [])
  return <canvas ref={ref} aria-hidden="true" />
}
