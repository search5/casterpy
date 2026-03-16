/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: 'class',
  content: ['./src/casterpy/frontend/**/*.{html,js}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['-apple-system', 'BlinkMacSystemFont', '"Segoe UI"', 'sans-serif'],
      },
      colors: {
        brand: {
          purple: '#B94FE0',
          'purple-dark': '#9A3DC4',
        },
      },
    },
  },
}
