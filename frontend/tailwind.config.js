module.exports = {
  content: ["./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ground: '#11161d', // page
        card: '#1a212b',
        line: '#2e3845', // borders and dividers
        field: '#66758a', // input borders
        ink: '#f0f1ec', // text and primary buttons
        mute: '#aeb7c2', // secondary text
        off: '#3a4654', // unfilled bar segments
        // Viewing conditions only: never for buttons, links or decoration.
        good: '#62d392',
        fair: '#f2bd50',
        poor: '#f08470',
      },
      fontFamily: {
        sans: ['"Schibsted Grotesk"', '"Helvetica Neue"', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
