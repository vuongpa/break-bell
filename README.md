# Break Bell

An office break bell. At each break, every player computer rings the bell together. Then it reads the announcement aloud, reads each song's dedication, and plays the YouTube songs colleagues sent in. When the break is over, the music fades out.

```
 phone / laptop ──► https://<your-app>/        request page (public)
 admin          ──► https://<your-app>/admin   breaks, queue, players, sound
                              │
                    FastAPI (server/) + Redis
                              │  pairing, heartbeat, schedule and queue sync
          ┌───────────────────┼───────────────────┐
     Player A            Player B            Player C        (desktop/, Electron)
```

## Features

- **Shared schedule and queue.** All players follow one schedule and one queue. When a song starts on one player, it leaves the queue once, so no player repeats it.
- **Works offline.** Players correct for clock drift and keep the last schedule. They still ring on time when the network is down.
- **Spoken announcements.** Each break can have an announcement. Each song can have a dedication, read as "Lời nhắn của <name>: <note>" before the song. Players prepare the speech ahead of time and cache it.
- **Bell library.** Admins upload bell sounds on the **Sound** page, and each break picks the bell it rings. Deleting a bell sends its breaks back to the built-in bell.
- **Sound settings for every player.** The admin page sets the volume and the voice. Admins can also upload a voice sample to clone a voice.
- **Pick a break for a song.** The request page lists the upcoming music breaks (up to 14 days ahead), so a song can be set for a birthday or a special day. A song picked for a later break stays out of earlier breaks. If its break passes without playing it, it joins the next break. This needs no player update, because the server sends each player only the songs for its next break.
- **Two songs every break.** Each music break plays exactly two songs, however long they are. A song that runs past the end of the break plays to the end.
- **Orders close early.** A break stops taking songs 10 minutes before it starts, so players have time to save them. A song sent after that joins the following break.
- **Backup copy of each song.** A player that couldn't save a song opens `/play/<id>`. That page plays the copy kept by `server/tools/audio_cache.py`, and uses YouTube only when there's no copy. The script checks the queue and favourites every minute. It runs on an office machine behind Tailscale Funnel on port 8443.
- **Admins set the order.** On the **Queue** page, ↑ and ↓ move any song one place: inside its break, or into the break before or after. A full break swaps songs. After a move, every queued song keeps its break.
- **Favourites fill the gaps.** Anyone can add YouTube links to `/favourites`, a shared list of songs the office likes. When fewer than two songs are queued for a break, the server fills the empty spots with random favourites. Every player gets the same picks, each plays once, and they show up under Played.
- **Bell-only times.** Mark a time such as the start or end of work as *Bell only*. Players ring the bell and read the announcement, but play no music and leave the queue untouched.
- **Own times per office.** On the **Players** page, each player can ring a bell-only time (start or end of work) at its own hour. Breaks with music stay the same on every player. Changes reach the player within 30 seconds, with no app update.
- **Christmas theme.** The request and favourites pages load `bell/web/christmas/christmas.css`, plus `wander.js` for the five dancers running around the screen. Hover over or tap a dancer and it gets annoyed, shouts, then runs off. Remove both tags from both pages to turn the theme off. To rebuild the files, run `render.py` and `dance.py` (both need `bpy`), then `build.py export` and `animate.py`, in `design/christmas`.
- **Days off.** On days marked as off, the bell doesn't ring.
- **Auto-update on Windows.** Installed players check for a new release every hour. They install it when no break is on.

| Folder | Contents |
|---|---|
| `server/` | FastAPI app, plus the request and admin pages (`bell/web`). Deploys to Vercel. |
| `desktop/` | Electron + TypeScript player app for Windows, macOS and Linux. |
| `design/` | Domain model, design brief and UI review notes. |

## Install a player

1. Download `Break-Bell-Setup-<version>.exe` from [Releases](https://github.com/vuongpa/break-bell/releases/latest) and run it. The app isn't code-signed, so Windows SmartScreen asks first. Choose **More info → Run anyway**.
2. In the admin page, open **Players**, type a name and choose **Add player**. A 6-character pairing code appears. It's valid for 30 minutes.
3. In the app, enter the server address and the code, then choose **Connect**. The player shows as online in the admin page within 30 seconds.

Choose **Settings** in the app to:

- start the app with the computer,
- check for updates,
- disconnect the player.

## Deploy the server

The server is a Python FastAPI app that runs on Vercel and stores its data in Redis (for example Upstash).

```bash
cd server
vercel link        # root directory: server
vercel deploy --prod
```

Set these environment variables in the project:

| Variable | Purpose |
|---|---|
| `ADMIN_PASSWORD` | Password for `/admin` |
| `REDIS_URL` or `KV_URL` | Redis connection string, added automatically when you connect Upstash |
| `TTS_BASE_URL` | Base URL of an OpenAI-compatible speech API (`POST /v1/audio/speech`, plus `/v1/voices` for listing and uploading voices) |
| `TTS_API_KEY` | Bearer key for that API |
| `TTS_VOICE` | Optional default voice |

If the speech API is unavailable, the bell and music still play. Only the spoken parts are skipped.

## Development

```bash
cd server
uv sync
ADMIN_PASSWORD=admin-local uv run uvicorn app:app --port 3319   # uses in-memory Redis when REDIS_URL is unset
uv run pytest -q

cd ../desktop
npm ci
npm start          # on Linux: npm run build && npx electron . --no-sandbox
npm test
```

To build installers on your own machine, run `npm run dist:win`, `npm run dist:mac` or `npm run dist:linux`.

## Releases

Each push to `main` that changes `desktop/` runs the **Desktop app** workflow. It builds version `1.0.<run number>` for Windows and publishes it as a GitHub release with `latest.yml`. Installed Windows players update themselves from that release. macOS builds aren't signed, so build them locally with `npm run dist:mac` and update them by hand.

## Troubleshooting

| Symptom | Cause |
|---|---|
| Every label-owned song fails with "the owner doesn't allow it outside YouTube" | The server runs on `localhost` or an IP address. YouTube blocks embedding on those. On a real domain, these songs play. |
| Songs stop after about 45 seconds | YouTube cuts off its embedded player. Players save each queued song's audio ahead of the break with yt-dlp, which they download into their data folder by themselves and refresh every three days. A song only streams through YouTube if saving it failed, so check that the player computer can reach github.com and youtube.com. |
| One song is always skipped | The video owner turned off embedding, or the video is private or blocked in your region. Remove it in **Queue**. |
| `REDIS_URL is missing` on Vercel | Connect Redis to the project and redeploy. |
| The app returns to "Connect this player" | The player was removed in the admin page. Pair it again. |
| The bell doesn't ring while the computer sleeps | The app keeps itself running, but it can't keep the computer awake. Turn off sleep on player computers. |
