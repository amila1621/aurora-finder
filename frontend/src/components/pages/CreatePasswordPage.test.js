import { StrictMode } from 'react';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import CreatePasswordPage from './CreatePasswordPage';
import { AuthProvider } from '../../context/AuthContext';
import { getMe, getSessionStatus, postSetPassword } from '../../services/apiClient';

jest.mock('../../services/apiClient', () => ({
  ...jest.requireActual('../../services/apiClient'),
  getSessionStatus: jest.fn(),
  getMe: jest.fn(),
  postSetPassword: jest.fn(),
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
  localStorage.clear(); // a successful sign-in stores a token, which the next test's AuthProvider would pick up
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

// A signup token as the server issues them: header.payload.signature, payload carrying the account's email.
const signupToken = (email) => `h.${btoa(JSON.stringify({ sub: '7', email })).replace(/=+$/, '')}.s`;

function openSignupLink(email = 'person@example.com') {
  const token = signupToken(email);
  window.history.replaceState(null, '', `/create-password#token=${token}`);
  renderPage('/create-password');
  return token;
}

describe('the password form', () => {
  test('shows which email the password is for', () => {
    openSignupLink('person@example.com');
    expect(screen.getByLabelText(/this password is for/i)).toHaveValue('person@example.com');
  });

  test('omits the email block when the token carries none', () => {
    window.history.replaceState(null, '', '/create-password#token=abc.def.ghi');
    renderPage('/create-password');
    expect(screen.queryByLabelText(/this password is for/i)).not.toBeInTheDocument();
  });

  test('masks the password until asked to show it', async () => {
    openSignupLink();
    const field = screen.getByLabelText('Password');
    await userEvent.type(field, 'hunter22hunter');
    expect(field).toHaveAttribute('type', 'password');

    const toggle = screen.getByRole('button', { name: /show password/i });
    expect(toggle).toHaveAttribute('aria-pressed', 'false');
    await userEvent.click(toggle);
    expect(field).toHaveAttribute('type', 'text');
    expect(toggle).toHaveAttribute('aria-pressed', 'true');

    await userEvent.click(toggle);
    expect(field).toHaveAttribute('type', 'password');
  });

  test('validates as the user types and only enables submit for an acceptable password', async () => {
    openSignupLink();
    const submit = screen.getByRole('button', { name: /set password/i });
    const field = screen.getByLabelText('Password');
    expect(submit).toBeDisabled();

    await userEvent.type(field, 'short');
    expect(submit).toBeDisabled();
    expect(screen.getByText(/at least 8 characters/i).closest('li')).toHaveClass('text-gray-400');
    expect(screen.getByText('Weak')).toBeInTheDocument();

    await userEvent.type(field, 'enough1');
    expect(screen.getByText(/at least 8 characters/i).closest('li')).toHaveClass('text-green-400');
    expect(submit).toBeEnabled();
  });

  test('flags a password that is too long', async () => {
    openSignupLink();
    await userEvent.type(screen.getByLabelText('Password'), 'x'.repeat(73));
    expect(screen.getByText(/too long \(max 72 characters\)/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /set password/i })).toBeDisabled();
  });

  test('submits the token and password, then logs in', async () => {
    postSetPassword.mockResolvedValue({ access_token: 'access' });
    getMe.mockResolvedValue({ email: 'person@example.com', tier: 'premium' });
    const token = openSignupLink();

    await userEvent.type(screen.getByLabelText('Password'), 'a-good-password');
    await userEvent.click(screen.getByRole('button', { name: /set password/i }));

    expect(postSetPassword).toHaveBeenCalledWith(token, 'a-good-password');
  });

  test('shows the server error when it rejects the link', async () => {
    postSetPassword.mockRejectedValue(new Error('Invalid or expired signup link'));
    openSignupLink();

    await userEvent.type(screen.getByLabelText('Password'), 'a-good-password');
    await userEvent.click(screen.getByRole('button', { name: /set password/i }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid or expired signup link');
  });
});
