/** @type {import('tailwindcss').Config} */
const token = (name) => `rgb(var(--c-${name}) / <alpha-value>)`

export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Figtree"', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        serif: ['"Newsreader"', 'Georgia', 'serif'],
        mono: ['"Spline Sans Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      colors: {
        cream: token('cream'),
        paper: token('paper'),
        line: token('line'),
        ink: token('ink'),
        muted: token('muted'),
        accent: token('accent'),
        accentSoft: token('accentSoft'),
        warm: token('warm'),
        confirmed: token('confirmed'),
        unclear: token('unclear'),
        missing: token('missing'),
      },
      boxShadow: {
        soft: '0 1px 2px rgb(var(--c-shadow) / 0.04), 0 10px 28px -20px rgb(var(--c-shadow) / 0.22)',
        lift: '0 1px 2px rgb(var(--c-shadow) / 0.04), 0 28px 64px -34px rgb(var(--c-shadow) / 0.28)',
      },
      keyframes: {
        rise: { '0%': { opacity: '0', transform: 'translateY(10px)' }, '100%': { opacity: '1', transform: 'translateY(0)' } },
        fade: { '0%': { opacity: '0' }, '100%': { opacity: '1' } },
        pulseSoft: { '0%, 100%': { opacity: '0.45' }, '50%': { opacity: '1' } },
      },
      animation: {
        rise: 'rise 0.35s cubic-bezier(0.22, 0.8, 0.3, 1) both',
        fade: 'fade 0.4s ease-out both',
        pulseSoft: 'pulseSoft 2.5s ease-in-out infinite',
      },
    },
  },
  plugins: [],
}
