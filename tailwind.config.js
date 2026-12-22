/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './templates/**/*.html',
    './core/templates/**/*.html',
    './users/templates/**/*.html',
    './finance/templates/**/*.html',
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          black: '#0A2218',
          red: '#11B24B',
          white: '#F8FBF9',
          green: '#0B7A33',
          gold: '#B77B23',
        },
        ukweli: {
          ink: '#0A2218',
          green: '#11B24B',
          forest: '#0B7A33',
          gold: '#B77B23',
          white: '#F8FBF9',
        }
      },
      fontFamily: {
        sans: ['Oswald', 'system-ui', 'sans-serif'],
        display: ['Oswald', 'system-ui', 'sans-serif'],
      },
      borderWidth: {
        '3': '3px',
        '4': '4px',
      }
    }
  },
  plugins: [],
}
