# How to read the lab results

The [matrix](README.md) covers the 100 projects in the [application tracker](../STATUS.md) at catalog commit [7cb24a4](https://github.com/zoom-jaredallen/cluster-desk-apps/tree/7cb24a4). The refresh began on 18 December 2026 UTC and continued on 19 December. The [previous results](https://github.com/zoom-jaredallen/cluster-desk-apps/blob/7cb24a4/intake/labs/results.json) remain available. The tests used disposable namespaces and synthetic data. They did not change the signed catalog, installed application versions, automatic upgrade settings or Marketplace UI.

## Scope

The live group includes the 12 unblocked Preview revision 4 packages, the 24 other lab profiles, and two new experiments with NATS and Alertmanager. Plex was excluded from testing. No operator or supporting service counts as a separate application.

For each live run we checked the archive digest, rendered the chart with Helm 3.19, verified workload images, restricted networking, used tokenless service accounts and bounded resources. We used empty local-path volumes where needed. The application tests used loopback port forwards and temporary credentials. Kubelab runs used architecture selectors with a test-only toleration for its AMD64 node. The Pi5 has a single ARM64 node.

For a Helm result, the K3s Helm controller installed the pinned chart with the test values. We checked the actual scheduling architecture and running image against the index or its platform manifest, exercised the app, replaced the pod and checked again. For Renovate we ran two distinct jobs from a suspended schedule with local-only dry runs. We removed the test releases and namespaces and checked temporary storage cleanup. The matrix uses the latest completed attempt per target.

Memos, Meilisearch and pgAdmin 4 require special handling.

- Memos and Meilisearch derive a version label from the image tag. A digest in the tag makes that label invalid. We kept the tag in the label and pinned the workload image after rendering.
- pgAdmin 4 ignores the Kubelab placement values. We applied the placement to its rendered workload on Kubelab. Pi5 could use the original chart. The database was a temporary PostgreSQL service restricted to the test client.
- The fixture results for those cases prove only that the changed workload ran. They cannot authorize the upstream chart for deployment.

## What the checks exercised

| Application | Test |
| --- | --- |
| Alertmanager | Submit duplicate alerts, check one alert and its silence, then resubmit after restart and verify the silence survived. No external notifications or receiver delivery test. |
| NATS | Publish and receive on an allowed subject and check rejection on a restricted subject. No JetStream persistence test. |
| Headlamp | Check that the root page identifies Headlamp. No cluster-wide account was granted. |
| Jellyfin, Seerr, Stirling PDF, Open WebUI | Check the public information or health endpoint and a marker file on the app volume. No media playback, identity integrations, document conversion or model inference. |
| Grafana | Sign in, save a dashboard, retrieve it and check database health and anonymous denial. |
| Valkey, EMQX, RustFS | Verify authenticated access, denied requests and the retained key, MQTT payload or signed S3 object. |
| VictoriaMetrics, VictoriaLogs, Loki | Ingest and query a synthetic sample or log. Check log retention settings or tenant requirements where applicable. |
| Renovate | Process a local Git repository without changing its branch, commit or files. |
| Forgejo, Gitea, code-server, zot | Check a private Git push and clone, a protected workspace file or a registry upload and digest pull. |
| Memos, Vikunja, SFTPGo | Verify a private note and attachment, a task with an attachment or authenticated file transfer. |
| pgAdmin 4, LibreDB Studio | Register a disposable PostgreSQL service and enumerate databases or authenticate and run a local SQLite query. |
| Meilisearch, Qdrant, InfluxDB 3 Core, SurrealDB | Check a restricted search, nearest vector, aggregate query or scoped record. |
| Jaeger, Tempo, VictoriaTraces | Ingest and query parent and child spans. Jaeger re-ingests on restart because the profile uses memory. |
| Vault, OpenBao, OpenFGA | Exercise unseal, scoped access and revocation or an isolated authorization model with allow and deny cases. |
| Mercure, MockServer, Cloudprober, OliveTin | Check private event delivery and isolation, a matched and unmatched request, probe counters or a fixed action with input validation. |

NATS and Alertmanager used single instances with configuration reloaders off. The NATS disruption budget was off. These checks leave the full upstream configurations and the outstanding [acceptance tasks](../native/QUEUE.md) for further review.

## Preflight group

For the remaining 61 candidates we checked the reviewed archives against each server version and discovered APIs. We excluded Helm test hooks from workload submission. For each admissible profile we sent only namespaced Deployments, StatefulSets, DaemonSets, Jobs and CronJobs to the Kubernetes API with strict validation and server-side dry run. We confirmed that no workloads were created and removed the test namespaces. Admission does not exercise scheduling, storage, credentials, custom resource controllers, image pulls or the app itself.

Both servers accepted 175 workload objects across 58 applications. These checks identified the following issues.

- Rocketadmin 1.0.45 puts `initialDelaySeconds` inside `readinessProbe.httpGet`. Kubelab rejected that unknown field and Pi5 rejected the same workload. Resolve the chart issue before a live trial.
- Authelia and Immich stopped at the repository's schema policy before rendering.
- Pi5 lacked the MongoDBCommunity API used by Graylog and the Elasticsearch API used by Zammad. The standard workload dry runs exclude those custom resources.
- Six intake profiles still render mutable tags. The [queue](../native/QUEUE.md) records the individual image and integration blockers.

## Storage and stability

During the December 18–19 refresh, all initial Pi5 trials used the microSD system disk for local-path claims. Trials labeled SSD use the separate NVMe-backed Longhorn class. No cluster default, application upgrade setting or K3s data directory changed. Earlier results are shown separately and never contribute to the refreshed pass count.

Run a single application at a time on Pi5, including its prerequisites. Keep the lock until all test pods, claims and volumes are gone. Confirm the Pi5 identity, existing workload readiness and controller restart counters before continuing. Stop on controller instability. After recovery, observe at least three minutes of steady readiness before attempting another trial. Do not overlap cold pulls or start a run while disk I/O is saturated.

Use [the Pi5 storage checks](../../scripts/lab_storage.py) for new trials. Verify the mounted device and free space on every schedulable Longhorn disk, inject the selected class through the chart's upstream setting or a new retained claim, then render and inspect. Require a matching claim UID, PV, CSI volume and running SSD replica after installation and after restart. Compare hashed identities across both observations. Never change an existing claim or silently use local-path when SSD verification fails.

During the code-server and Forgejo runs we observed slow API calls, controller lease renewal timeouts and restarts. Heavy microSD I/O coincided with these events. The Pi5 firmware reported no throttling or undervoltage. The tests were paused for recovery. Moving only application volumes does not remove image unpacking or K3s database writes from the system disk.

At 01:48:08 UTC on 19 December, one KubeVirt controller and the CDI operator both reported lease renewal timeouts and restarted during the Headlamp trial. Headlamp passed the app checks and cleanup. The post-run health check stopped the queue. Eleven Pi5 profiles still have earlier results only. Both labs had no leftover test namespaces or volumes. The restart is a host stability issue and the observations do not establish its cause.

Forgejo 17.3.4 passed its Pi5 install on microSD but failed replacement readiness. The fresh SSD trial passed installation and restart with the same claim, PV and Longhorn volume. We also scaled the application to zero and waited for the old pod to terminate before starting its replacement. The storage change alone cannot explain the improvement. The cached image avoided a new pull.

## Additional compatibility checks

The isolated signed Seerr setup used native K3s Helm with a pending local-path claim. Guided review, duplicate confirmation with a single operation owner, fresh update observation, application API access via port forwarding and cleanup passed on all three targets. A Pi5 operation read had timed out on an earlier attempt. The revised test limits retries to the same read. The local session and appearance were isolated. The initial browser claim list was simulated. A separate [Kubelab ARM64 browser test](WORKFLOWS.md) exercised the real scoped claims endpoint and changed the mounted claim in YAML. Existing ingress paths and authenticated browser Open require independent verification.

On all three targets a separate tokenless StatefulSet fixture preserved its generated claim through pod replacement and workload removal. A bounded Job backed up a synthetic marker. Two restores verified it against the original credential. Kubernetes denied the fixture identity access to Secrets in another namespace and pod creation in its own namespace. This does not qualify application-specific backup or rollback.

The public-info readiness override for Jellyfin passed both Kubelab architectures, including identity checks and a restart. The API server proxy returned 502 in isolated namespaces despite successful application responses through port forwarding. The alternative uses the chart's own readiness setting. It is excluded from the signed Preview catalog and the original profile's counts.

## Rerun notes

The first VictoriaLogs probe lacked its pod reference. The Mercure test needed another Caddy configuration key and the concurrent subscriber helper. PostgreSQL needed a writable data subdirectory for its unprivileged user. Renovate needed a clean test process to load the dry-run helper. These were runner issues. Fresh runs used the corrected fixtures.

The live Stirling PDF claim confirmed that Pi5 stores local-path data on the microSD system disk. The K3s image store uses the same disk. The NVMe drive backs Longhorn. Only the separate Jellyfin diagnostic used this SSD.

On Pi5, concurrent image extraction and volume provisioning caused long waits on the microSD system disk. Meilisearch timed out during pod replacement. Grafana restarted during its first database migrations. Both completed a fresh serial run with the same workload settings and more time for readiness. The successful Grafana run took 143 seconds from setup to cleanup. For this hardware, run one installation at a time and wait for startup and migrations to finish. The existing host and storage configuration stayed in place.

Gitea passed the initial private push and clone on Pi5 but the replacement failed to become ready. The fresh test scaled the disposable Deployment to zero, waited for the old pod to disappear and scaled it to one. The new pod could clone the same private commit. Use one writer for this local-volume configuration. The retry alone cannot establish why the earlier process failed.

The first Pi5 Mercure check after pod replacement failed to distinguish the two subscriptions. The clean run allowed more time for both subscribers to connect. It verified delivery to the authorized subscriber, no delivery to the unrelated subscription and rejection of anonymous publishing before and after restart.

The original disposable PostgreSQL target for pgAdmin failed to restart during initialization. The Pi5 audit log showed that AppArmor denied signals from pg_ctl and postgres. We kept the security policy unchanged. The successful target used a memory-backed temporary database, initialized it with initdb and started postgres directly with password authentication. pgAdmin itself used the pinned chart and microSD storage. Connecting, listing databases and reconnecting passed. This does not qualify a bundled PostgreSQL installer or PostgreSQL durability.

Renovate exhausted the five-minute job deadline during the initial image pull and startup. Once the pinned image was cached, two dry runs completed under the same deadline. Treat this as a warm-cache pass. Pre-pull the reviewed digest or allow for cold-start time before relying on a short job deadline on Pi5.

K3s reported that downloading and unpacking the 1.35 GB Open WebUI image on Pi5 took 11 minutes and 54 seconds with an empty image cache for this version. Its installation test needed a longer wait than the smaller charts. Keep download time separate from application health checks.

## Jellyfin on Pi5

On 19 December the default profile passed an isolated Pi5 install and a restart. Both checks returned HTTP 200 on the public information and health endpoints. A marker survived pod replacement. This was a fresh local-path test on microSD. Retain the issue until repeated cold trials explain the earlier failure.

In the previous run Jellyfin's default profile did not pass on Pi5. After a container exit with code 133 while applying a database migration, the replacement process stopped making visible progress at the same migration. In this trial on empty storage the app returned HTTP 503 on `/System/Info/Public` while `/health` returned HTTP 200 on 16 paired checks over four minutes. Kubernetes reported the pod ready. Check the public API as well as the health endpoint before directing users to the app. Both Kubelab trials passed. We did not modify any existing media library or database.

Two diagnostic trials used separate empty volumes. Neither replaced the primary result.

| Pi5 trial | Storage for settings and library | Result |
| --- | --- | --- |
| Original chart values | Local-path on microSD | The container exited with code 133. After restart the pod became ready but the API stayed unavailable. |
| Disable .NET tiered compilation | Local-path on microSD | The connection closed and the pod lost readiness. |
| Original chart values | Longhorn on NVMe | Both claims bound. The container again exited with code 133 and failed readiness. |

Pi5 kernel audit logs also recorded denied abort signals for Jellyfin. That observation does not explain what triggered the original abort. No security policy was changed.

The SSD trial used the same archive and Helm values digests as the primary trial. Only the separately provisioned claims changed. Images and the K3s runtime stayed on microSD. Both Longhorn claims and volumes were removed. This rules out moving application data alone as a sufficient fix. It does not establish the underlying cause.

## Evidence boundaries

These are operator observations. The checker validates structure, source fingerprints, times, archive and image pins, distinct pods and cleanup claims. It cannot authenticate the observations. Use the separate [qualification process](../../QUALIFICATION.md) for promotion. A native Helm pass does not exercise the managed Marketplace install button, Open after refresh, a chart upgrade, rollback or an off-site restore.

Run `python3 -B scripts/lab_matrix.py` from the repository root. After a new lab run, replace the appropriate observations and run `python3 -B scripts/lab_matrix.py --update`. Do not copy results between targets or substitute new digests into an old record. Never commit secrets, cluster credentials, endpoint addresses, live logs, raw Kubernetes objects or test values.
