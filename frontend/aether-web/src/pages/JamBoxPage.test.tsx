import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { JamBoxPage } from './JamBoxPage';

describe('JamBoxPage', () => {
  beforeEach(() => {
    Object.defineProperty(URL, 'createObjectURL', {
      configurable: true,
      value: vi.fn((file: File) => `blob:local/${file.name}`),
    });
    Object.defineProperty(URL, 'revokeObjectURL', {
      configurable: true,
      value: vi.fn(),
    });
  });

  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  function addFiles(files: File[]) {
    fireEvent.change(screen.getByLabelText('Add local audio or video files'), {
      target: { files },
    });
  }

  it('keeps selected audio and video in a local filterable playlist', () => {
    const audio = new File(['audio'], 'mix.mp3', { type: 'audio/mpeg' });
    const video = new File(['video'], 'session.mp4', { type: 'video/mp4' });

    render(<JamBoxPage />);
    addFiles([audio, video]);

    expect(screen.getByRole('button', { name: /mix\.mp3/ })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /session\.mp4/ })).toBeInTheDocument();
    expect(URL.createObjectURL).toHaveBeenCalledTimes(2);

    fireEvent.click(screen.getByRole('tab', { name: 'Video' }));

    expect(screen.queryByRole('button', { name: /mix\.mp3/ })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /session\.mp4/ })).toBeInTheDocument();
  });

  it('stops and rewinds the active local audio', () => {
    const pause = vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(() => {});
    render(<JamBoxPage />);
    addFiles([new File(['audio'], 'quiet-track.ogg', { type: 'audio/ogg' })]);

    const player = screen.getByLabelText('Audio player: quiet-track.ogg') as HTMLAudioElement;
    Object.defineProperty(player, 'currentTime', { configurable: true, writable: true, value: 18 });
    fireEvent.click(screen.getByRole('button', { name: 'Stop' }));

    expect(pause).toHaveBeenCalled();
    expect(player.currentTime).toBe(0);
  });

  it('clears the playlist and releases local object URLs', () => {
    const revokeObjectURL = URL.revokeObjectURL as ReturnType<typeof vi.fn>;
    vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(() => {});
    render(<JamBoxPage />);
    addFiles([new File(['audio'], 'one.mp3', { type: 'audio/mpeg' })]);

    fireEvent.click(screen.getByRole('button', { name: 'Clear' }));

    expect(screen.getByText('Your playlist is waiting.')).toBeInTheDocument();
    expect(revokeObjectURL).toHaveBeenCalledWith('blob:local/one.mp3');
  });

  it('rejects non-media files without adding them to the playlist', () => {
    render(<JamBoxPage />);
    addFiles([new File(['text'], 'notes.txt', { type: 'text/plain' })]);

    expect(screen.getByRole('alert')).toHaveTextContent('1 file skipped');
    expect(screen.getByText('Your playlist is waiting.')).toBeInTheDocument();
    expect(URL.createObjectURL).not.toHaveBeenCalled();
  });
});