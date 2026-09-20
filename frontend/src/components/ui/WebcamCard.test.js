import { render, screen, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import WebcamCard from './WebcamCard';

const embedCam = { id: 'levi-north', aurora_probability: null, detected_colors: [], confidence: null };
const imageCam = { id: 'kiruna-allsky', aurora_probability: 0.62, detected_colors: ['Green'], confidence: 0.85 };
const brightCam = { id: 'skibotn-allsky', aurora_probability: null, detected_colors: [], confidence: null };

test('shows a compact tile and no popup until clicked', () => {
  render(<WebcamCard webcam={imageCam} />);
  expect(screen.getByRole('button', { name: /open kiruna all-sky/i })).toBeInTheDocument();
  expect(screen.getByText('62% aurora')).toBeInTheDocument();
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
});

test('clicking an image camera opens a popup with the frame and detection details', async () => {
  render(<WebcamCard webcam={imageCam} />);
  await userEvent.click(screen.getByRole('button', { name: /open kiruna all-sky/i }));

  const dialog = screen.getByRole('dialog', { name: /kiruna all-sky/i });
  expect(dialog).toBeInTheDocument();
  expect(screen.getByAltText(/latest sky view from kiruna all-sky/i)).toBeInTheDocument();
  expect(screen.getByText('Aurora probability')).toBeInTheDocument();
  expect(screen.getByText('Green')).toBeInTheDocument();
  expect(screen.getByText(/confidence 85%/i)).toBeInTheDocument();
});

test('clicking a stream opens the embed in the popup, muted and autoplaying', async () => {
  render(<WebcamCard webcam={embedCam} />);
  await userEvent.click(screen.getByRole('button', { name: /open levi, north view/i }));

  const frame = screen.getByTitle(/live view from levi, north view/i);
  expect(frame.getAttribute('src')).toContain('https://www.youtube.com/embed/rKfecmmzzw0');
  expect(frame.getAttribute('src')).toContain('autoplay=1');
  expect(frame.getAttribute('src')).toContain('mute=1');
});

test('does not load a stream until the popup is opened', () => {
  render(<WebcamCard webcam={embedCam} />);
  expect(screen.queryByTitle(/live view from/i)).not.toBeInTheDocument();
});

test('a bright-sky camera explains the missing detection', async () => {
  render(<WebcamCard webcam={brightCam} />);
  await userEvent.click(screen.getByRole('button', { name: /open skibotn all-sky/i }));
  expect(screen.getByText(/detection only runs after dark/i)).toBeInTheDocument();
});

describe('closing the popup', () => {
  async function openIt() {
    render(<WebcamCard webcam={imageCam} />);
    await userEvent.click(screen.getByRole('button', { name: /open kiruna all-sky/i }));
    expect(screen.getByRole('dialog')).toBeInTheDocument();
  }

  test('with the close button', async () => {
    await openIt();
    await userEvent.click(screen.getByRole('button', { name: 'Close' }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  test('with Escape, returning focus to the tile', async () => {
    await openIt();
    fireEvent.keyDown(document, { key: 'Escape' });
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /open kiruna all-sky/i })).toHaveFocus();
  });

  test('by clicking the backdrop, but not the panel', async () => {
    await openIt();
    fireEvent.click(screen.getByRole('dialog'));
    expect(screen.getByRole('dialog')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('dialog').parentElement);
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  test('restores page scroll', async () => {
    await openIt();
    expect(document.body.style.overflow).toBe('hidden');
    await userEvent.click(screen.getByRole('button', { name: 'Close' }));
    expect(document.body.style.overflow).not.toBe('hidden');
  });
});
