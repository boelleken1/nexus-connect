const v = (name) => `rgb(var(--${name}) / <alpha-value>)`

export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        fg: v('fg'),
        muted: v('muted'),
        faint: v('faint'),
        edge: v('edge'),
        surface: v('surface'),
        brand: { DEFAULT: v('brand'), soft: v('accent') },
        accent: { DEFAULT: v('accent'), soft: v('fg') },
        signal: v('ok'),
        blood: v('bad'),
        candle: v('warn'),
      },
      fontFamily: {
        sans: ['Outfit', 'ui-sans-serif', 'system-ui', 'Segoe UI', 'sans-serif'],
        mono: ['"IBM Plex Mono"', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
      },
      keyframes: {
        rise: { from: { opacity: '0', transform: 'translateY(14px)' }, to: { opacity: '1', transform: 'none' } },
        drop: { from: { opacity: '0', transform: 'translateY(-16px)' }, to: { opacity: '1', transform: 'none' } },
        fade: { from: { opacity: '0' }, to: { opacity: '1' } },
        drift: { '0%,100%': { transform: 'translate3d(0,0,0) scale(1)' }, '50%': { transform: 'translate3d(2%,-3%,0) scale(1.06)' } },
        ring: { '0%': { transform: 'scale(.6)', opacity: '.7' }, '100%': { transform: 'scale(1.8)', opacity: '0' } },
        draw: { to: { strokeDashoffset: '0' } },
        ripple: { from: { transform: 'scale(0)', opacity: '.45' }, to: { transform: 'scale(1)', opacity: '0' } },
        spin: { to: { transform: 'rotate(360deg)' } },
        leave: { to: { opacity: '0', transform: 'translateY(-18px) scale(.97)' } },
      },
      animation: {
        rise: 'rise .6s cubic-bezier(.2,.7,.2,1) both',
        drop: 'drop .6s cubic-bezier(.2,.7,.2,1) both',
        fade: 'fade .5s ease both',
        drift: 'drift 18s ease-in-out infinite',
        ring: 'ring 3.2s cubic-bezier(.2,.6,.3,1) infinite',
        draw: 'draw 1s ease forwards',
        ripple: 'ripple .6s ease-out forwards',
        leave: 'leave .55s cubic-bezier(.5,0,.8,.4) forwards',
      },
    },
  },
  plugins: [],
}
