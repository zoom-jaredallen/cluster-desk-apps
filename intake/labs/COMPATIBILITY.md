# Marketplace compatibility issues

Updated 19 December 2026 UTC against the [100-app lab run](https://github.com/zoom-jaredallen/cluster-desk-apps/tree/86eef67/intake/labs). Start with **Jellyfin on Pi5** and **immutable image selection**. The first affects an existing Preview app. The second could unblock several charts without maintaining forks.

The [current exceptions](README.md#compatibility-follow-up) come from the latest recorded runs. This log also retains earlier failures, workarounds and proposed improvements. A workaround stays open until the ordinary deployment path passes. A closed issue clears only the check described here. [Qualification](../../QUALIFICATION.md) remains separate.

## Open blockers

Numbers identify issues permanently. Scope each hold to the affected chart, configuration and target. The [matrix](README.md#application-results) lists chart versions and results by architecture.

| ID | Affected deployment and evidence | Proposed improvement | Close when |
| --- | --- | --- | --- |
| C01 | [Jellyfin 3.7.0 on Pi5](METHOD.md#jellyfin-on-pi5) passed the latest microSD run after earlier exits with code 133 during migration on both microSD and NVMe. After restart on microSD, health returned 200 while public info returned 503. Both Kubelab architectures passed. | Check public info before offering Open. Compare runtime, migration logs and security events with Kubelab ARM64. The cause is unknown. Keep AppArmor enabled. | Fresh Pi5 installs complete migration on each advertised storage class. Public info returns the expected server identity before and after restart. |
| C02 | [Memos and Meilisearch](METHOD.md#scope) needed changes after rendering on all targets. [CHouse UI, Karakeep and wger](../native/QUEUE.md#image-pinning) have a related label problem. A digest in the tag produces an invalid label. | Prefer upstream values that separate image digest from version metadata. Request upstream support where missing. Include dependency images. | Each chart renders valid labels and pinned images through values alone. Verify each affected chart through native Helm on both architectures. |
| C03 | [CockroachDB and OpenSearch](../native/QUEUE.md#image-pinning) reject digest-bearing versions. Grafana Mimir rendered unexpected images. | Keep version checks enabled. Separate version comparison from image selection and inspect Mimir subchart overrides. | Two renders match the reviewed image inventory, including helpers and init containers, with both platform manifests verified. |
| C04 | [pgAdmin 4 on Kubelab](../next-ten/README.md#results-and-remaining-conditions) ignored placement values. Only the Pi5 run used native Helm without a workload patch. | Check upstream node selector and toleration support. Detect ignored placement before creating storage. | Both Kubelab targets schedule the unchanged chart on the intended architecture and reconnect after restart without manually patching workloads. |
| C05 | [Rocketadmin 1.0.45](METHOD.md#preflight-group) placed initialDelaySeconds under httpGet. Both API servers rejected the workload. | Use an upstream chart with the delay on the probe itself. | Strict server dry runs accept the workload on both clusters and the actual readiness check works. |
| C06 | [Authelia](../../review/authelia.json) and [Immich](../../review/immich.json) stopped at offline schema validation. | Prefer self-contained upstream schemas. Keep remote retrieval and validation bypasses disabled. | The two archives each validate and render offline with valid inputs and reject an intentionally invalid input. |
| C07 | [Graylog and Zammad on Pi5](METHOD.md#preflight-group) need MongoDBCommunity and Elasticsearch APIs respectively. Ordinary workload dry runs missed those resources. | Check all required API kinds during planning. Offer a chart-supported external service when available. Avoid silently installing operators. | A missing API yields an actionable explanation before installation. With prerequisites present, the full resource set validates and the application connects. |
| C08 | [InfluxDB 3 Core on Kubelab](../native/README.md#influxdb-recovery-boundary) returned 401 after restoring under a different name and reverting to chart 0.1.1. | Preserve node identity and data paths across recovery. Keep renamed rollback unavailable until verified. | A restored copy survives the supported rollback and return on each architecture. The original authorized token reads the expected records. |

## Workarounds to retest

These cases passed a narrower test. The [rerun notes](METHOD.md#rerun-notes) document the conditions.

| ID | Observation | Improvement and acceptance check |
| --- | --- | --- |
| C09 | Pi5 Grafana migrations and Meilisearch replacement struggled under concurrent I/O. Both passed serially. Open WebUI took nearly 12 minutes to pull. | Record image download, extraction, claim binding and migration times separately. Compare serial and concurrent runs with fresh claims on microSD and Longhorn. Record the image store device independently. Only recommend a storage default after repeated cold starts. |
| C10 | Pi5 Renovate missed its five-minute deadline with an empty cache. Two cached runs passed. | Test a reviewed pre-pull or a bounded startup allowance. Require a cold and a warm dry run with no repository changes. Keep scheduling disabled. |
| C11 | Pi5 Gitea needed a full stop before restart. [Earlier Kubelab trials](../next-ten/README.md#results-and-remaining-conditions) encountered a queue lock during rolling replacement. | Prefer an upstream single-writer strategy and explain downtime. Verify private clone and commit identity after replacement on all three targets without manual scaling. |
| C12 | The disposable PostgreSQL service for pgAdmin failed during Pi5 initialization. Audit logs recorded denied signals. A memory-backed database started directly passed. | Repeat with the intended persistent database and existing security policy. Require normal initialization, credential checks and data recovery after restart before claiming database durability. |
| C13 | Pi5 Mercure needed more time for both subscriptions to connect. | Wait for a connection acknowledgement from both test clients before publishing. Repeat before and after restart and verify only the authorized subscriber receives the event. |
| C14 | [Tempo on Kubelab AMD64](../native/README.md#results-and-limits) initially failed to mount default storage. Explicit local storage worked. | Check storage topology against node placement before installation. Verify a new claim mounts on each advertised target and retained traces survive replacement. |

## Improvements to test next

These are gaps in coverage. They do not establish application defects.

| ID | Scope | Proposed check |
| --- | --- | --- |
| C15 | Managed installation and access | Run each eligible signed package through Marketplace on both labs. Verify the proposed namespace, storage, Secrets, private route, Open after refresh and cleanup. Record sign-in or permission failures separately from application failures. |
| C16 | [Application checks](METHOD.md#what-the-checks-exercised) | Extend health checks with synthetic tasks. Convert a PDF, exercise a Seerr request, test authorized local media in Jellyfin and run a small supported model in Open WebUI. Record resource limits and retained state. |
| C17 | NATS and Alertmanager | Test pinned reloaders, restricted subjects and an isolated receiver. Check JetStream persistence only if offered. Keep outbound notifications off. |
| C18 | [Homarr](../../applications/homarr/README.md), [authentik](../../review/authentik.json), [Beszel](../../review/beszel.json), [Netdata](../../review/netdata.json), [SeaweedFS](../../review/seaweedfs.json) and [Zigbee2MQTT](../../review/zigbee2mqtt.json) | Follow the linked reviews for service accounts, host access, recovery and device requirements. Demonstrate each task with the least necessary permissions. Record unsupported configurations before offering installation. |
| C19 | [Reproducible chart rendering](../native/README.md#how-to-interpret-the-evidence) | Compare two clean renders and an upgrade render. Explain differences, bind existing Secrets where supported and verify helper images for each server version. Fail review on unexpected identity, access or credential changes. |
| C20 | Pending storage was unavailable in guided setup. | The host branch now lists pending filesystem claims and checks the exact signed class and claim. Verify the production account can read the class and access the new volume before enabling a profile. |
| C21 | A guided install was accepted twice under one operation, but the browser runner failed during teardown. | The test now supplies the appearance policy. Keep duplicate-confirmation identity assertions and a clean browser exit in the test. |
| C22 | The existing Kubelab Seerr route requested authentication. Pi5 retained an ingress without a backing Service at inspection time. | Check live Service, certificate and endpoint ownership and test Open after refreshing an authenticated browser. A disposable private API check cannot clear this gate. |
| C23 | Pi5 CDI and KubeVirt controllers missed lease renewals during high microSD I/O. Lease timeouts recurred during the Headlamp trial. | Pause on instability, serialize tests, verify NVMe replica placement and recheck controller health before and after each run. The image store is still on microSD. Recheck under cold image extraction without lost leases or restarts. |
| C24 | Forgejo installed on Pi5 but the replacement pod backed off on microSD. | Forgejo 17.3.4 passed on NVMe with a full stop before replacement. Verify the normal chart upgrade strategy before closing the original issue. |
| C25 | The Jellyfin service proxy returned 502 despite a healthy pod API on Kubelab. | Check the chart-native public-info readiness path on all three targets. Keep the original signed package unchanged until requalification. |
| C26 | All namespaces hid signed installation records in Installed and Apps. Temporary CLI trials have no persistent host record. | The host review branch checks visible journal records and live namespace UIDs. A fresh isolated Seerr install on Kubelab ARM64 appeared in both views after reload. Verify both deployed consoles with a persistent managed release, a private app, and a restricted administrator. Check that no launch URL appears for an unverified route. |
| C27 | The CLI trials supply credentials and claims outside the product. Setup currently reuses approved references. | Track secret generation, safe reuse, class selection and provisioning independently in the [workflow checks](WORKFLOWS.md). Complete each applicable step in a browser, verify the live binding and confirm retry preserves the original identity. |
| C28 | The private workload adapter requires one replica and the editor exposes a subset of chart values. | Map supported inputs, keep sensitive and immutable fields locked and qualify scaling only for safe profiles. Inspect a reviewed non-default setting on a live workload and test allowed replica changes separately from rejected ones. |
| C29 | 19 December 2026 · Stirling PDF 4.1.0 on Kubelab ARM64 and AMD64 reached HTTP health on SSD. Anonymous PDF rotation returned 401 on both. | Qualify a generated bootstrap Secret through upstream `envs` references. Verify authenticated merge, rotation and cold restore on both targets. [Managed checks](WORKFLOWS.md#managed-preview-5-installation-checks) |
| C30 | 19 December 2026 · Grafana 15.4.0 on Kubelab ARM64 briefly reported an incompatible binding during NVMe claim creation. A later plan passed without changing the claim. | Show pending provisioning while binding is incomplete. Test that a wrong class or changed UID still blocks installation. [Managed checks](WORKFLOWS.md#managed-preview-5-installation-checks) |
| C33 | 19 December 2026 · Open WebUI 19.0.0 on Kubelab ARM64 with NVMe storage timed out before readiness. A worker heartbeat lagged and controllers restarted. The cause is unconfirmed. | Keep tests paused. Check resource history and controller leases. Require placement on a worker with capacity, a clean UI retry and stable controllers through cleanup. [Managed checks](WORKFLOWS.md#managed-preview-5-installation-checks) |

## Resolved on isolated Kubelab · 19 December 2026

- **C31** · A scoped administrator saw Details for installable apps. Build `13efe4f` checked installer grants and kept the exact namespace check. Confirmed in Chrome on the [managed host](WORKFLOWS.md#managed-preview-5-installation-checks).
- **C32** · Open WebUI 19.0.0 on AMD64 retried when the fixture blocked API traffic from its Helm Job. Allowing only chart-specific installer and removal Jobs to reach the API restored the original operation. No second confirmation or workload egress was needed. [Managed checks](WORKFLOWS.md#managed-preview-5-installation-checks)

Use the [native queue](../native/QUEUE.md) for remaining per-chart prerequisites. Plex stays pending by owner request. Account claim and playback are excluded.

## Maintaining the log

After each run, refresh the [matrix](METHOD.md#evidence-boundaries), reconcile its exceptions here and record retries even when the final attempt passed. For a new issue, use the next unused ID and include the date, app and chart, target, storage if relevant, observed symptom, proposed change and passing check. Link sanitized evidence. Keep suspected causes distinct from observations.

When a check passes, move its entry to a dated **Resolved** section with the version, targets and evidence link. Split partially fixed groups so unresolved configurations stay visible. Reopen the same ID if the issue returns. Keep credentials, internal endpoints and raw logs out of this repository.
