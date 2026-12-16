# Plex Media Server

Candidate for offline review only. The private StatefulSet uses separate existing volumes for writable configuration and read-only media. The service account disables token mounting. Private claiming, controller behavior, native playback and remount after restart remain unverified.

## First useful task

Claim the server privately and test direct play on a TV. Separate config from read-only media.

[Upstream project](https://github.com/plexinc/pms-docker/tree/master/charts/plex-media-server) · [Chart archive](https://github.com/plexinc/pms-docker/releases/download/helm-chart-1.9.0/plex-media-server-1.9.0.tgz) · [Evidence](evidence.json)
