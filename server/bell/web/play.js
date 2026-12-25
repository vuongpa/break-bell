const AUDIO_CACHE = 'https://x99.tailc66c29.ts.net:8443';
const CACHE_TIMEOUT_MS = 8000;

const videoId = location.pathname.split('/').pop();
let volume = Math.min(1, Math.max(0, Number(new URLSearchParams(location.search).get('volume') ?? 1)));
let applyVolume = () => {};

function tell(type, detail, durationMs) {
  window.parent.postMessage({ source: 'break-bell-player', type, detail, durationMs }, '*');
}

window.addEventListener('message', (event) => {
  if (event.data?.type !== 'volume' || typeof event.data.value !== 'number') return;
  volume = event.data.value;
  applyVolume();
});

function playYouTube() {
  let player = null;
  let started = false;
  window.onYouTubeIframeAPIReady = () => {
    player = new window.YT.Player('player', {
      videoId,
      width: '100%',
      height: '100%',
      playerVars: { autoplay: 1, controls: 0, playsinline: 1, rel: 0 },
      events: {
        onReady: ({ target }) => {
          applyVolume = () => target.setVolume(Math.round(volume * 100));
          applyVolume();
          target.playVideo();
        },
        onStateChange: ({ data }) => {
          if (data === 1 && !started) {
            started = true;
            tell('playing', undefined, Math.round((player.getDuration() || 0) * 1000));
          }
          if (data === 0) tell('ended');
        },
        onError: ({ data }) => tell('error', data),
      },
    });
  };

  const script = document.createElement('script');
  script.src = 'https://www.youtube.com/iframe_api';
  document.head.append(script);
}

function playCachedCopy() {
  const audio = new Audio(`${AUDIO_CACHE}/${videoId}.webm`);
  let state = 'loading';
  const useYouTube = () => {
    if (state !== 'loading') return;
    state = 'youtube';
    clearTimeout(timer);
    audio.removeAttribute('src');
    audio.load();
    playYouTube();
  };
  const timer = setTimeout(useYouTube, CACHE_TIMEOUT_MS);

  audio.addEventListener('playing', () => {
    if (state !== 'loading') return;
    state = 'playing';
    clearTimeout(timer);
    document.getElementById('player').style.background = `url(https://i.ytimg.com/vi/${videoId}/hqdefault.jpg) center / contain no-repeat`;
    tell('playing', undefined, Math.round((audio.duration || 0) * 1000));
  });
  audio.addEventListener('ended', () => tell('ended'));
  audio.addEventListener('error', () => (state === 'playing' ? tell('error', 5) : useYouTube()));

  applyVolume = () => (audio.volume = Math.min(1, Math.max(0, volume)));
  applyVolume();
  audio.play().catch(useYouTube);
}

playCachedCopy();
