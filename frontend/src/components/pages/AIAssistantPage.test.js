import { render, screen } from '@testing-library/react';
import AIAssistantPage from './AIAssistantPage';

jest.mock('../ui/ChatPanel', () => ({ location }) => <div>chat for {JSON.stringify(location)}</div>);
jest.mock('../ui/AuroraScoreWidget', () => () => <div>aurora score</div>);

test('the AI tab is just the chat, with no aurora score card', () => {
  render(<AIAssistantPage chatLocation={{ place: 'kemi' }} />);
  expect(screen.getByText('chat for {"place":"kemi"}')).toBeInTheDocument();
  expect(screen.queryByText('aurora score')).not.toBeInTheDocument();
});
