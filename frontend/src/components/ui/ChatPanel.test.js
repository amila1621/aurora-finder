import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import ChatPanel from './ChatPanel';
import { postChatMessage } from '../../services/apiClient';

jest.mock('../../services/apiClient', () => ({
  postChatMessage: jest.fn(),
}));

beforeEach(() => {
  // jsdom doesn't implement Element.scrollTo, which the panel calls to follow new messages.
  Element.prototype.scrollTo = jest.fn();
  postChatMessage.mockResolvedValue({ reply: 'Looks clear.', remaining: null });
});
afterEach(() => jest.clearAllMocks());

async function ask(location) {
  render(
    <MemoryRouter>
      <ChatPanel location={location} />
    </MemoryRouter>
  );
  await userEvent.type(screen.getByLabelText(/ask the aurora assistant/i), 'Is it clear?');
  await userEvent.click(screen.getByRole('button', { name: /send message/i }));
  await screen.findByText('Looks clear.');
}

test('sends the location the dashboard is showing along with the message', async () => {
  await ask({ place: 'kemi' });
  expect(postChatMessage).toHaveBeenCalledWith('Is it clear?', { place: 'kemi' });
});

test('sends browser coordinates for a device location', async () => {
  await ask({ lat: 48.2, lon: 16.4 });
  expect(postChatMessage).toHaveBeenCalledWith('Is it clear?', { lat: 48.2, lon: 16.4 });
});

test('sends no location for the default', async () => {
  await ask(null);
  expect(postChatMessage).toHaveBeenCalledWith('Is it clear?', null);
});
