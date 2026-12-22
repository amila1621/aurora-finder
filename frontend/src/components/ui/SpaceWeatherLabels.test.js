import React from 'react';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import BzWidget from './BzWidget';
import KpGaugeWidget from './KpGaugeWidget';

test('Bz shows the average and, separately, the latest reading in Finnish time', () => {
  render(
    <MemoryRouter>
      <BzWidget bz={-2.04} latest={0.13} latestTime="2026-12-22T15:37:00" locked />
    </MemoryRouter>
  );
  expect(screen.getByText('-2.0')).toBeInTheDocument();
  expect(screen.getByText('10-min average')).toBeInTheDocument();
  expect(screen.getByText('Latest 0.1 nT at 17:37')).toBeInTheDocument();
});

test('Kp says whether it is the live estimate or the 3-hour value', () => {
  const { rerender } = render(<KpGaugeWidget kp={1.33} timeTag="2026-12-22T15:24:00" estimated />);
  expect(screen.getByText('Live estimate 17:24')).toBeInTheDocument();
  rerender(<KpGaugeWidget kp={0.33} timeTag="2026-12-22T12:00:00" />);
  expect(screen.getByText('3-hour value from 14:00')).toBeInTheDocument();
});
