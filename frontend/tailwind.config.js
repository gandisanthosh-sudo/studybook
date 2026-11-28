/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        obsidian: '#060813',
        navy: '#0b1023',
        indigoGlow: '#6366f1',
        violetGlow: '#8b5cf6',
      },
    },
  },
  plugins: [],
}
