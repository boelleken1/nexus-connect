let ctx: AudioContext | null = null

export function chime() {
  try {
    const Ctor = window.AudioContext
    if (!Ctor) return
    ctx = ctx ?? new Ctor()
    if (ctx.state === 'suspended') void ctx.resume()
    const now = ctx.currentTime
    ;[660, 990].forEach((freq, i) => {
      const osc = ctx!.createOscillator()
      const gain = ctx!.createGain()
      osc.type = 'sine'
      osc.frequency.value = freq
      gain.gain.setValueAtTime(0.0001, now + i * 0.12)
      gain.gain.exponentialRampToValueAtTime(0.05, now + i * 0.12 + 0.02)
      gain.gain.exponentialRampToValueAtTime(0.0001, now + i * 0.12 + 0.5)
      osc.connect(gain).connect(ctx!.destination)
      osc.start(now + i * 0.12)
      osc.stop(now + i * 0.12 + 0.55)
    })
  } catch {
    return
  }
}
