# Marketplace artwork

The [manifest](../artwork.json) pins reviewed PNGs to application IDs and their reviewed website URLs. The builder includes an image only with a matching offer. The publisher signs its digest in the card. The host verifies the blob and decodes it locally. No external image requests, app-name guessing or changes to Discover are needed. A new asset by itself never makes an application installable.

Use these images solely to identify the corresponding upstream application. The projects retain their trademarks. Displaying a product here implies no sponsorship. Keep the adjacent license files with copies and preserve the original source links. Check trademark terms again before public distribution.

| App | Source and basis for the review |
| --- | --- |
| Memos | [Official brand assets](https://usememos.com/brand), site favicon, MIT notice included. |
| Vikunja | Upstream launcher icon from the [frontend source](https://github.com/go-vikunja/vikunja/tree/67113626e3c40b7a09d08b7da52d5ce9b9903d76/frontend/originalMedia). Keep the AGPL notice and source available. |
| Gitea and code-server | Upstream product and PWA images from the respective MIT repositories. Retain both notices. |
| pgAdmin 4 | [pgAdmin project](https://www.pgadmin.org/licence/) product icon with PostgreSQL license notice. |
| Qdrant | Upstream full-color favicon. Follow the [brand guidelines](https://qdrant.tech/brand-resources/) for size and spacing. |
| zot | [CNCF project artwork](https://github.com/cncf/artwork/blob/main/LICENSE.md) under Linux Foundation trademark guidelines. |
| Seerr, Jellyfin, Headlamp, Open WebUI, Renovate, Stirling PDF and Valkey | Unmodified upstream PNGs. The manifest records the exact source revisions. Keep the adjacent notices, including the Open WebUI branding conditions. |
| EMQX and RustFS | Unmodified touch icons linked from the official project sites. The references document origin and do not grant trademark rights. |
| VictoriaMetrics and VictoriaLogs | Both upstream brand packs supply the same black icon. Use the VictoriaMetrics black mark for metrics and the official navigation icon for logs. Render the source SVGs at their original proportions inside 192 px PNGs. |
| Grafana and Plex | Use the Lucide dashboard chart and film symbols in place of brand marks. See the [Grafana trademark policy](https://grafana.com/trademark-policy/) and [Lucide notice](lucide.LICENSE). Plex remains pending. |

## Review before publication

Run `make validate` here. Each offer, including a pending one, must have a distinct pinned image for its own website. Keep the PNG static, within 512 × 512 pixels and at most 64 KiB. A valid image digest does not confer installation approval. Keep Meilisearch on the generic fallback until its [terms](https://www.meilisearch.com/terms-of-use) allow a reviewed asset.

To check the real artwork against a local Cluster Desk UI build, set `CLUSTER_DESK_ARTWORK` to this repository’s absolute `preview` directory. In Cluster Desk’s `web` directory run `npm run build` and `node --test --test-name-pattern="contain every catalog icon" tests/browser.test.mjs`. The browser test serves the PNGs through an isolated fixture. It checks Discover and Apps in light and dark themes at phone and desktop widths. Set `DESK_APPS_SHOTS` to an existing directory to save the captures for visual review.
