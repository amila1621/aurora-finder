import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import LocationPicker from './LocationPicker';

const places = [
  { id: 'kemi', name: 'Kemi', city: 'Kemi, Finland' },
  { id: 'rovaniemi', name: 'Rovaniemi', city: 'Rovaniemi, Finland' },
];

function setup(props = {}) {
  const handlers = { onSelectDefault: jest.fn(), onSelectPlace: jest.fn(), onSelectDevice: jest.fn() };
  render(
    <LocationPicker
      places={places}
      selection={{ kind: 'default' }}
      defaultPlaceId="rovaniemi"
      currentCity="Rovaniemi, Finland"
      loading={false}
      locating={false}
      {...handlers}
      {...props}
    />
  );
  return handlers;
}

test('shows the default place selected and marks it as the default', () => {
  setup();
  expect(screen.getByRole('combobox', { name: /location/i })).toHaveValue('rovaniemi');
  expect(screen.getByRole('option', { name: 'Rovaniemi (default)' })).toBeInTheDocument();
});

test('choosing another place selects it', async () => {
  const { onSelectPlace } = setup();
  await userEvent.selectOptions(screen.getByRole('combobox'), 'kemi');
  expect(onSelectPlace).toHaveBeenCalledWith('kemi');
});

test('choosing the default place goes back to the default feed', async () => {
  const { onSelectDefault } = setup({ selection: { kind: 'place', id: 'kemi' } });
  await userEvent.selectOptions(screen.getByRole('combobox'), 'rovaniemi');
  expect(onSelectDefault).toHaveBeenCalled();
});

test('"Use my location" asks for the device location', async () => {
  const { onSelectDevice } = setup();
  await userEvent.selectOptions(screen.getByRole('combobox'), screen.getByRole('option', { name: /use my location/i }));
  expect(onSelectDevice).toHaveBeenCalled();
});

test('shows "Your location" while a device location is active', () => {
  setup({ selection: { kind: 'device', lat: 1, lon: 2 }, currentCity: 'Your location' });
  expect(screen.getByRole('combobox')).toHaveValue('__device__');
  expect(screen.getByRole('option', { name: 'Your location' })).toBeInTheDocument();
});

test('is disabled while waiting for the browser to answer', () => {
  setup({ locating: true });
  expect(screen.getByRole('combobox')).toBeDisabled();
});
