const videoId = location.pathname.split('/').pop();
const volume = Math.min(1, Math.max(0, Number(new URLSearchParams(location.search).get('volume') ?? 1)));
let player = null;
let started = false;

function tell(type, detail, durationMs) {
  window.parent.postMessage({ source: 'break-bell-player', type, detail, durationMs }, '*');
}

window.addEventListener('message', (event) => {
  if (event.data?.type === 'volume' && typeof event.data.value === 'number') player?.setVolume(Math.round(event.data.value * 100));
});

window.onYouTubeIframeAPIReady = () => {
  player = new window.YT.Player('player', {
    videoId,
    width: '100%',
    height: '100%',
    playerVars: { autoplay: 1, controls: 0, playsinline: 1, rel: 0 },
    events: {
      onReady: ({ target }) => {
        target.setVolume(Math.round(volume * 100));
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
