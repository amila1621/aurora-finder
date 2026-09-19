import { StrictMode } from 'react';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import CreatePasswordPage from './CreatePasswordPage';
import { AuthProvider } from '../../context/AuthContext';
import { getSessionStatus } from '../../services/apiClient';

jest.mock('../../services/apiClient', () => ({
  ...jest.requireActual('../../services/apiClient'),
  getSessionStatus: jest.fn(),
}));

function renderPage(url) {
  // StrictMode on purpose: it double-runs effects, which is what broke a naive read-then-scrub of the fragment.
  return render(
    <StrictMode>
      <MemoryRouter initialEntries={[url]}>
        <AuthProvider>
          <CreatePasswordPage />
        </AuthProvider>
      </MemoryRouter>
    </StrictMode>
  );
}

afterEach(() => {
  window.history.replaceState(null, '', '/');
  jest.clearAllMocks();
});

test('admin-issued #token link shows the password form without polling Stripe, then scrubs the fragment', () => {
  window.history.replaceState(null, '', '/create-password#token=abc.def.ghi');
  renderPage('/create-password');

  expect(screen.getByText(/create your password/i)).toBeInTheDocument();
  expect(getSessionStatus).not.toHaveBeenCalled();
  expect(window.location.hash).toBe('');
});

test('with neither a token nor a checkout session it shows the missing-session error', () => {
  renderPage('/create-password');
  expect(screen.getByText(/missing checkout session/i)).toBeInTheDocument();
});
