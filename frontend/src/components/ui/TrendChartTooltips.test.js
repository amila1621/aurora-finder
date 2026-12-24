import { render, screen } from '@testing-library/react';
import { CustomTooltip as BzTooltip } from './BzTrendChart';
import { CustomTooltip as KpTrendTooltip } from './KpTrendChart';
import { CustomTooltip as KpForecastTooltip } from './KpForecastChart';

// Regression test: these tooltips used to call `payload[0].value.toFixed(1)` directly.
// A non-numeric but non-null value (e.g. a string) made that throw
// "value.toFixed is not a function" during render, and since nothing in the app caught
// it, React unmounted the whole tree to a blank page. They now go through `fmt()`,
// which coerces before formatting instead of trusting the input's type.
const label = 1700000000000;

describe.each([
  ['BzTrendChart', BzTooltip, 'Bz'],
  ['KpTrendChart', KpTrendTooltip, 'Kp'],
  ['KpForecastChart', KpForecastTooltip, 'Kp'],
])('%s CustomTooltip', (_name, Tooltip, metricLabel) => {
  test('renders the formatted numeric value', () => {
    render(<Tooltip active payload={[{ value: 2.333 }]} label={label} />);
    expect(screen.getByText(new RegExp(`${metricLabel} 2\\.3`))).toBeInTheDocument();
  });

  test('does not throw when the payload value is a non-numeric string', () => {
    expect(() => render(<Tooltip active payload={[{ value: 'bad-data' }]} label={label} />)).not.toThrow();
  });

  test('does not render when inactive', () => {
    const { container } = render(<Tooltip active={false} payload={[{ value: 1 }]} label={label} />);
    expect(container).toBeEmptyDOMElement();
  });
});
