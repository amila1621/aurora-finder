import { render, screen } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import App from './App';
import { AuthProvider } from './context/AuthContext';

// In jsdom there's no real backend to connect to, so the dashboard socket
// never resolves its first snapshot — App should render the loading screen
// rather than crash. App relies on routing (useSearchParams) and auth
// context, both normally supplied by index.js, so the test provides them too.
test('renders loading state before the first snapshot arrives', () => {
  render(
    <BrowserRouter>
      <AuthProvider>
        <App />
      </AuthProvider>
    </BrowserRouter>
  );
  const loadingMessage = screen.getByText(/connecting to aurora finder/i);
  expect(loadingMessage).toBeInTheDocument();
});
