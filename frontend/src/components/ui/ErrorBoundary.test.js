import { render, screen } from '@testing-library/react';
import ErrorBoundary from './ErrorBoundary';

function Bomb() {
  throw new Error('boom');
}

test('renders children when nothing throws', () => {
  render(
    <ErrorBoundary>
      <p>all good</p>
    </ErrorBoundary>
  );
  expect(screen.getByText('all good')).toBeInTheDocument();
});

test('shows a reload prompt instead of unmounting the whole tree when a child throws', () => {
  // React logs the caught error to the console by default; keep test output clean.
  jest.spyOn(console, 'error').mockImplementation(() => {});

  render(
    <ErrorBoundary>
      <Bomb />
    </ErrorBoundary>
  );

  expect(screen.getByText(/something went wrong/i)).toBeInTheDocument();
  expect(screen.getByRole('button', { name: /reload/i })).toBeInTheDocument();

  console.error.mockRestore();
});
