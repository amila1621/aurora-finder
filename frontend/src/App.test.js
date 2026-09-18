import { render, screen } from '@testing-library/react';
import App from './App';

// In jsdom there's no real backend to connect to, so the dashboard socket
// never resolves its first snapshot — App should render the loading screen
// rather than crash.
test('renders loading state before the first snapshot arrives', () => {
  render(<App />);
  const loadingMessage = screen.getByText(/connecting to auroraint/i);
  expect(loadingMessage).toBeInTheDocument();
});
