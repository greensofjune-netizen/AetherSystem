import { useEffect, useRef, useState, type ChangeEvent, type DragEvent } from 'react';
import {
  Badge,
  Body1,
  Button,
  Caption1,
  Tab,
  TabList,
  Title1,
} from '@fluentui/react-components';
import {
  ArrowUploadRegular,
  MusicNote2Regular,
  StopRegular,
  VideoRegular,
} from '@fluentui/react-icons';
import './jambox.css';

type MediaKind = 'audio' | 'video';
type PlaylistFilter = 'all' | MediaKind;

interface LocalTrack {
  id: string;
  name: string;
  kind: MediaKind;
  size: number;
  url: string;
}

const MAX_PLAYLIST_FILES = 100;

function formatFileSize(bytes: number): string {
  if (bytes < 1_000_000) return `${Math.max(1, Math.round(bytes / 1_000))} KB`;
  return `${(bytes / 1_000_000).toFixed(1)} MB`;
}

export function JamBoxPage() {
  const [tracks, setTracks] = useState<LocalTrack[]>([]);
  const [activeTrackId, setActiveTrackId] = useState('');
  const [filter, setFilter] = useState<PlaylistFilter>('all');
  const [error, setError] = useState('');
  const [isPlaying, setIsPlaying] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);
  const mediaElement = useRef<HTMLMediaElement | null>(null);
  const objectUrls = useRef<string[]>([]);
  const nextId = useRef(0);
  const activeTrack = tracks.find(track => track.id === activeTrackId);
  const visibleTracks = tracks.filter(track => filter === 'all' || track.kind === filter);

  useEffect(() => () => {
    objectUrls.current.forEach(url => URL.revokeObjectURL(url));
  }, []);

  function addFiles(fileList: FileList | File[]) {
    const files = Array.from(fileList);
    const incoming: LocalTrack[] = [];
    const rejected: string[] = [];

    for (const file of files) {
      const kind = file.type.startsWith('audio/')
        ? 'audio'
        : file.type.startsWith('video/')
          ? 'video'
          : null;
      if (!kind || tracks.length + incoming.length >= MAX_PLAYLIST_FILES) {
        rejected.push(file.name);
        continue;
      }
      const url = URL.createObjectURL(file);
      objectUrls.current.push(url);
      incoming.push({
        id: `local-track-${nextId.current++}`,
        name: file.name,
        kind,
        size: file.size,
        url,
      });
    }

    if (incoming.length > 0) {
      setTracks(current => [...current, ...incoming]);
      setActiveTrackId(current => current || incoming[0].id);
    }
    setError(
      rejected.length > 0
        ? `${rejected.length} file${rejected.length === 1 ? '' : 's'} skipped. Choose audio or video files; playlist limit is ${MAX_PLAYLIST_FILES}.`
        : '',
    );
  }

  function onFileChange(event: ChangeEvent<HTMLInputElement>) {
    if (event.currentTarget.files) addFiles(event.currentTarget.files);
    event.currentTarget.value = '';
  }

  function onDrop(event: DragEvent<HTMLElement>) {
    event.preventDefault();
    addFiles(event.dataTransfer.files);
  }

  function stopPlayback() {
    if (mediaElement.current) {
      mediaElement.current.pause();
      mediaElement.current.currentTime = 0;
    }
    setIsPlaying(false);
  }

  function clearPlaylist() {
    stopPlayback();
    objectUrls.current.forEach(url => URL.revokeObjectURL(url));
    objectUrls.current = [];
    setTracks([]);
    setActiveTrackId('');
    setError('');
  }

  return (
    <main className="jambox-page">
      <header className="jambox-heading">
        <div>
          <span className="jambox-kicker"><span /> Aether listening room</span>
          <Title1>Jam Box</Title1>
          <Body1>Make a little room for sound and moving pictures.</Body1>
        </div>
        <Badge appearance="outline" color="success">Local playback · nothing uploaded</Badge>
      </header>

      <section
        className="jambox-studio"
        aria-label="Local media player"
        onDragOver={event => event.preventDefault()}
        onDrop={onDrop}
      >
        <div className="jambox-stage">
          {activeTrack?.kind === 'video' ? (
            <video
              key={activeTrack.id}
              ref={element => { mediaElement.current = element; }}
              className="jambox-video"
              src={activeTrack.url}
              controls
              playsInline
              aria-label={`Video player: ${activeTrack.name}`}
              onPlay={() => setIsPlaying(true)}
              onPause={() => setIsPlaying(false)}
              onEnded={() => setIsPlaying(false)}
            />
          ) : activeTrack?.kind === 'audio' ? (
            <div className={`jambox-audio-scene ${isPlaying ? 'is-playing' : ''}`}>
              <div className="jambox-record" aria-hidden="true"><span /></div>
              <div className="jambox-now-playing">
                <span>NOW PLAYING</span>
                <strong>{activeTrack.name}</strong>
                <Caption1>Audio · {formatFileSize(activeTrack.size)}</Caption1>
              </div>
              <audio
                key={activeTrack.id}
                ref={element => { mediaElement.current = element; }}
                src={activeTrack.url}
                controls
                aria-label={`Audio player: ${activeTrack.name}`}
                onPlay={() => setIsPlaying(true)}
                onPause={() => setIsPlaying(false)}
                onEnded={() => setIsPlaying(false)}
              />
            </div>
          ) : (
            <div className="jambox-empty-stage">
              <div className="jambox-empty-mark" aria-hidden="true"><MusicNote2Regular /><VideoRegular /></div>
              <strong>Soundcheck when you’re ready</strong>
              <Caption1>Your playlist stays on this device.</Caption1>
              <Button icon={<ArrowUploadRegular />} onClick={() => fileInput.current?.click()}>
                Add local media
              </Button>
            </div>
          )}
        </div>

        <aside className="jambox-controls" aria-label="Playback and playlist controls">
          <div className="jambox-control-heading">
            <div>
              <span className="jambox-kicker">YOUR SESSION</span>
              <strong>{tracks.length ? `${tracks.length} ${tracks.length === 1 ? 'track' : 'tracks'}` : 'No media loaded'}</strong>
            </div>
            <span className={`jambox-signal ${isPlaying ? 'is-playing' : ''}`} aria-label={isPlaying ? 'Playback active' : 'Playback stopped'} />
          </div>
          <div className="jambox-action-row">
            <Button
              appearance="primary"
              icon={<ArrowUploadRegular />}
              onClick={() => fileInput.current?.click()}
            >
              Add media
            </Button>
            <Button
              appearance="secondary"
              icon={<StopRegular />}
              disabled={!activeTrack}
              onClick={stopPlayback}
            >
              Stop
            </Button>
            <Button appearance="subtle" disabled={!tracks.length} onClick={clearPlaylist}>
              Clear
            </Button>
          </div>
          <input
            ref={fileInput}
            className="jambox-file-input"
            type="file"
            accept="audio/*,video/*"
            multiple
            aria-label="Add local audio or video files"
            onChange={onFileChange}
          />
          {error && <p className="jambox-error" role="alert">{error}</p>}
          <TabList
            className="jambox-filters"
            selectedValue={filter}
            onTabSelect={(_event, data) => setFilter(data.value as PlaylistFilter)}
            aria-label="Filter playlist"
          >
            <Tab value="all">All</Tab>
            <Tab value="audio" icon={<MusicNote2Regular />}>Audio</Tab>
            <Tab value="video" icon={<VideoRegular />}>Video</Tab>
          </TabList>
          <ol className="jambox-playlist" aria-label="Local playlist">
            {visibleTracks.map((track, index) => (
              <li key={track.id}>
                <button
                  type="button"
                  className={`jambox-track ${track.id === activeTrackId ? 'is-active' : ''}`}
                  aria-pressed={track.id === activeTrackId}
                  onClick={() => {
                    stopPlayback();
                    setActiveTrackId(track.id);
                  }}
                >
                  <span className="jambox-track-index">{String(index + 1).padStart(2, '0')}</span>
                  <span className="jambox-track-icon" aria-hidden="true">
                    {track.kind === 'audio' ? <MusicNote2Regular /> : <VideoRegular />}
                  </span>
                  <span className="jambox-track-copy"><strong>{track.name}</strong><Caption1>{track.kind} · {formatFileSize(track.size)}</Caption1></span>
                  <span className="jambox-track-state">{track.id === activeTrackId ? 'SELECTED' : ''}</span>
                </button>
              </li>
            ))}
            {visibleTracks.length === 0 && (
              <li className="jambox-playlist-empty">{tracks.length ? 'No items in this mode.' : 'Your playlist is waiting.'}</li>
            )}
          </ol>
          <Caption1 className="jambox-local-note">Local files are played by your browser and are not sent to Aether.</Caption1>
        </aside>
      </section>
      <p className="jambox-footer-note">Choose what plays. Stop playback or clear the session whenever you like.</p>
    </main>
  );
}