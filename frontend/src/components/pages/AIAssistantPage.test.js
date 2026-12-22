import { render, screen } from '@testing-library/react';
import AIAssistantPage from './AIAssistantPage';

jest.mock('../ui/ChatPanel', () => ({ location }) => <div>chat for {JSON.stringify(location)}</div>);

test('the Ask tab passes the shown location to the chat', () => {
  render(<AIAssistantPage chatLocation={{ place: 'kemi' }} />);
  expect(screen.getByText('chat for {"place":"kemi"}')).toBeInTheDocument();
});
