# Marketplace lab results

**Chart compatibility only.** These trials use command-line automation. They do not certify installation through Cluster Desk. See [browser workflow evidence and missing checks](WORKFLOWS.md).

In this refresh of 100 projects, **23 passed native K3s Helm on all three targets**. Including isolated workload fixtures, 26 passed live application checks on every target.

Pi5 ran K3s 1.37.3. Kubelab ran K3s 1.36.3. The [observations](results.json) include UTC times, archive and values digests, image identities and hashed pod IDs. The [test notes](METHOD.md) describe the checks and limitations.

| Target | Helm | Fixture | Held | Earlier only | Preflight only | Pending |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pi5 ARM64 | 24 | 2 | 0 | 12 | 61 | 1 |
| Kubelab ARM64 | 34 | 3 | 0 | 1 | 61 | 1 |
| Kubelab AMD64 | 34 | 3 | 0 | 1 | 61 | 1 |

Earlier results predate the cluster refresh or use a superseded package. They remain visible and do not count as new passes. See [storage and stability](METHOD.md#storage-and-stability) for the Pi5 media used. The earlier Jellyfin runs used package 1.0.1. The [Jellyfin SSD comparison](METHOD.md#jellyfin-on-pi5) is separate. See [rerun notes](METHOD.md#rerun-notes) for earlier cache and startup issues.

## Compatibility follow-up

The [issue log](COMPATIBILITY.md) tracks proposed fixes, workarounds and retest criteria. These exceptions reflect the latest recorded attempt on each target.

- **Dry run · Missing API** (Pi5 ARM64) — Graylog, Zammad
- **Dry run · Mutable tag** (all targets) — CHouse UI, CockroachDB, Grafana Mimir, Karakeep, OpenSearch, wger
- **Earlier Helm** (Pi5 ARM64) — HashiCorp Vault, InfluxDB 3 Core, LibreDB Studio, MockServer, Open WebUI, OpenBao, Qdrant, RustFS, Stirling PDF, SurrealDB, Vikunja
- **Earlier Helm** (all targets) — Jellyfin
- **Fixture** (Kubelab ARM64, Kubelab AMD64) — pgAdmin 4
- **Fixture** (all targets) — Meilisearch, Memos
- **Rejected** (all targets) — Rocketadmin
- **Schema** (all targets) — Authelia, Immich

## Reading the table

- **Helm** means the native controller installed the chart, the app check passed twice on different pods and cleanup completed. Renovate ran two local dry runs with scheduling suspended.
- **Fixture** means the workload passed with a change after rendering. **Held** identifies an incomplete live check. Neither counts toward the Helm total.
- **Dry run** means Kubernetes accepted the rendered workload objects without creating them. Kubelab shares one API server across both architectures. Its dry-run result appears in both columns.
- **Mutable tag** and **Missing API** flag additional blockers even when workload admission succeeded. **Rejected** means strict admission failed. **Schema** means the chart failed the offline schema policy.
- **SSD** means the mounted claim, PV and Longhorn volume identities matched at install and restart and their running replicas were verified on the Pi5 NVMe disk. The K3s image store remains on microSD.
- **Pending** means deliberately skipped. Plex remains blocked.

These results do not grant installation or automatic upgrades. See [qualification status](../STATUS.md) for signed Preview availability and the [review queue](../native/QUEUE.md) for individual prerequisites.

## Application results

| Application | Chart | Pi5 ARM64 | Kubelab ARM64 | Kubelab AMD64 | Deployed Marketplace UI |
| --- | --- | --- | --- | --- | --- |
| [AlertiGate](../helm/alertigate.json) | 2.4.1 | Dry run | Dry run | Dry run | Unverified |
| [Alertmanager](../helm/alertmanager.json) | 2.6.0 | Helm | Helm | Helm | Unverified |
| [Apache HertzBeat](../helm/hertzbeat.json) | 1.8.1 | Dry run | Dry run | Dry run | Unverified |
| [Apache Polaris](../helm/polaris.json) | 1.9.1 | Dry run | Dry run | Dry run | Unverified |
| [Apache Superset](../helm/superset.json) | 0.22.7 | Dry run | Dry run | Dry run | Unverified |
| [Arkeep](../helm/arkeep.json) | 0.13.2 | Dry run | Dry run | Dry run | Unverified |
| [Athens](../helm/athens-proxy.json) | 0.19.0 | Dry run | Dry run | Dry run | Unverified |
| [Authelia](../../review/authelia.json) | 0.11.23 | Schema | Schema | Schema | Unverified |
| [authentik](../../review/authentik.json) | 2026.11.0 | Dry run | Dry run | Dry run | Unverified |
| [Backstage](../helm/backstage.json) | 2.13.0 | Dry run | Dry run | Dry run | Unverified |
| [BeaverDeck](../helm/beaverdeck.json) | 2.2.12 | Dry run | Dry run | Dry run | Unverified |
| [Beszel](../../review/beszel.json) | 0.1.11, 0.1.10 | Dry run | Dry run | Dry run | Unverified |
| [BetterDB Monitor](../helm/betterdb-monitor.json) | 0.60.0 | Dry run | Dry run | Dry run | Unverified |
| [CHouse UI](../helm/chouse-ui.json) | 2.1.5 | Dry run · Mutable tag | Dry run · Mutable tag | Dry run · Mutable tag | Unverified |
| [Cloudprober](../native/cloudprober.json) | 1.14.31 | Helm | Helm | Helm | Unverified |
| [CockroachDB](../helm/cockroachdb.json) | 23.0.4 | Dry run · Mutable tag | Dry run · Mutable tag | Dry run · Mutable tag | Unverified |
| [code-server](../next-ten/code-server.json) | 3.63.0 | Helm | Helm | Helm | Unverified |
| [Coder](../helm/coder.json) | 2.40.2 | Dry run | Dry run | Dry run | Unverified |
| [EMQX](../preview-receipt.json) | 6.3.3 | Helm | Helm | Helm | Unverified |
| [Flagsmith](../helm/flagsmith.json) | 0.86.0 | Dry run | Dry run | Dry run | Unverified |
| [Forgejo](../native/forgejo.json) | 17.3.4 | Helm · SSD | Helm | Helm | Unverified |
| [Gitea](../next-ten/gitea.json) | 12.7.0 | Helm | Helm | Helm | Unverified |
| [GoCD](../helm/gocd.json) | 2.20.2 | Dry run | Dry run | Dry run | Unverified |
| [Grafana](../preview-receipt.json) | 15.4.0 | Helm | Helm | Helm | Unverified |
| [Grafana Loki](../native/loki.json) | 22.4.0 | Helm · SSD | Helm | Helm | Unverified |
| [Grafana Mimir](../helm/mimir-distributed.json) | 6.2.3 | Dry run · Mutable tag | Dry run · Mutable tag | Dry run · Mutable tag | Unverified |
| [Grafana Pyroscope](../helm/pyroscope.json) | 2.5.1 | Dry run | Dry run | Dry run | Unverified |
| [Grafana Tempo](../native/tempo.json) | 3.2.2 | Helm · SSD | Helm | Helm | Unverified |
| [Graylog](../helm/graylog.json) | 2.1.1 | Dry run · Missing API | Dry run | Dry run | Unverified |
| [Harbor](../helm/harbor.json) | 1.20.0 | Dry run | Dry run | Dry run | Unverified |
| [HashiCorp Vault](../native/vault.json) | 0.35.0 | Earlier Helm | Helm | Helm | Unverified |
| [Headlamp](../preview-receipt.json) | 0.46.0 | Helm | Helm | Helm | Unverified |
| [HiveMQ Edge](../helm/hivemq-edge.json) | 0.1.40 | Dry run | Dry run | Dry run | Unverified |
| [Homarr](../../applications/homarr/README.md) | 8.46.0 | Dry run | Dry run | Dry run | Unverified |
| [Immich](../../review/immich.json) | 0.13.4 | Schema | Schema | Schema | Unverified |
| [InfluxDB 3 Core](../native/influxdb3-core.json) | 0.2.0 | Earlier Helm | Helm | Helm | Unverified |
| [InvenTree](../helm/inventree.json) | 0.4.44 | Dry run | Dry run | Dry run | Unverified |
| [Jaeger](../native/jaeger.json) | 4.21.0 | Helm | Helm | Helm | Unverified |
| [Jellyfin](../preview-receipt.json) | 3.7.0 | Earlier Helm | Earlier Helm | Earlier Helm | Unverified |
| [Jenkins](../helm/jenkins.json) | 5.15.18 | Dry run | Dry run | Dry run | Unverified |
| [JupyterHub](../helm/jupyterhub.json) | 4.5.0 | Dry run | Dry run | Dry run | Unverified |
| [Karakeep](../helm/karakeep.json) | 0.36.0 | Dry run · Mutable tag | Dry run · Mutable tag | Dry run · Mutable tag | Unverified |
| [Kestra](../helm/kestra.json) | 2.1.0 | Dry run | Dry run | Dry run | Unverified |
| [Kpow Community Edition](../helm/kpow-ce.json) | 1.0.88 | Dry run | Dry run | Dry run | Unverified |
| [Langfuse](../helm/langfuse.json) | 2.4.1 | Dry run | Dry run | Dry run | Unverified |
| [LibreDB Studio](../native/libredb-studio.json) | 0.1.133 | Earlier Helm | Helm | Helm | Unverified |
| [Meilisearch](../next-ten/meilisearch.json) | 0.42.0 | Fixture | Fixture | Fixture | Unverified |
| [Memos](../next-ten/memos.json) | 1.0.0 | Fixture · SSD | Fixture | Fixture | Unverified |
| [Mercure](../native/mercure.json) | 1.1.9 | Helm | Helm | Helm | Unverified |
| [Microcks](../helm/microcks.json) | 1.16.0 | Dry run | Dry run | Dry run | Unverified |
| [Milvus](../helm/milvus.json) | 5.0.38 | Dry run | Dry run | Dry run | Unverified |
| [MockServer](../native/mockserver.json) | 9.4.1 | Earlier Helm | Helm | Helm | Unverified |
| [NATS](../helm/nats.json) | 2.15.3 | Helm | Helm | Helm | Unverified |
| [Neo4j](../helm/neo4j.json) | 2026.11.0 | Dry run | Dry run | Dry run | Unverified |
| [NetBox](../helm/netbox.json) | 8.5.0 | Dry run | Dry run | Dry run | Unverified |
| [Netdata](../../review/netdata.json) | 3.7.185 | Dry run | Dry run | Dry run | Unverified |
| [Nextcloud](../helm/nextcloud.json) | 9.4.6 | Dry run | Dry run | Dry run | Unverified |
| [OliveTin](../native/olivetin.json) | 4.0.0 | Helm | Helm | Helm | Unverified |
| [OneUptime](../helm/oneuptime.json) | 18.7.3 | Dry run | Dry run | Dry run | Unverified |
| [Open WebUI](../preview-receipt.json) | 19.0.0 | Earlier Helm | Helm | Helm | Unverified |
| [OpenBao](../native/openbao.json) | 0.30.9 | Earlier Helm | Helm | Helm | Unverified |
| [OpenCost](../helm/opencost.json) | 2.5.36 | Dry run | Dry run | Dry run | Unverified |
| [OpenFGA](../native/openfga.json) | 0.4.4 | Helm | Helm | Helm | Unverified |
| [OpenProject](../helm/openproject.json) | 15.0.4 | Dry run | Dry run | Dry run | Unverified |
| [OpenSearch](../helm/opensearch.json) | 3.11.0 | Dry run · Mutable tag | Dry run · Mutable tag | Dry run · Mutable tag | Unverified |
| [OpenSearch Dashboards](../helm/opensearch-dashboards.json) | 3.10.0 | Dry run | Dry run | Dry run | Unverified |
| [Pangolin](../helm/pangolin.json) | 0.4.0 | Dry run | Dry run | Dry run | Unverified |
| [Penpot](../helm/penpot.json) | 1.17.0 | Dry run | Dry run | Dry run | Unverified |
| [Perses](../helm/perses.json) | 0.24.2 | Dry run | Dry run | Dry run | Unverified |
| [pgAdmin 4](../next-ten/pgadmin4.json) | 9.18.0 | Helm | Fixture | Fixture | Unverified |
| [Plex Media Server](../preview-receipt.json) | 1.9.0 | Pending | Pending | Pending | Pending |
| [Prometheus](../helm/prometheus.json) | 31.3.1 | Dry run | Dry run | Dry run | Unverified |
| [Qdrant](../next-ten/qdrant.json) | 1.20.3 | Earlier Helm | Helm | Helm | Unverified |
| [Radar](../helm/radar.json) | 1.24.1 | Dry run | Dry run | Dry run | Unverified |
| [Renovate](../preview-receipt.json) | 47.31.1 | Helm | Helm | Helm | Unverified |
| [Rocketadmin](../helm/rocketadmin.json) | 1.0.45 | Rejected | Rejected | Rejected | Unverified |
| [RustFS](../preview-receipt.json) | 1.0.7 | Earlier Helm | Helm | Helm | Unverified |
| [SeaweedFS](../../review/seaweedfs.json) | 4.58.0 | Dry run | Dry run | Dry run | Unverified |
| [Seerr](../preview-receipt.json) | 3.11.1 | Helm | Helm | Helm | Unverified |
| [Semaphore UI](../helm/semaphore.json) | 17.0.0 | Dry run | Dry run | Dry run | Unverified |
| [SFTPGo](../native/sftpgo.json) | 0.49.0 | Helm · SSD | Helm | Helm | Unverified |
| [SonarQube Community Build](../helm/sonarqube.json) | 2026.6.1000 | Dry run | Dry run | Dry run | Unverified |
| [Stirling PDF](../preview-receipt.json) | 4.1.0 | Earlier Helm | Helm | Helm | Unverified |
| [SurrealDB](../native/surrealdb.json) | 0.5.0 | Earlier Helm | Helm | Helm | Unverified |
| [Thanos](../helm/thanos.json) | 0.64.0 | Dry run | Dry run | Dry run | Unverified |
| [Trino](../helm/trino.json) | 1.45.0 | Dry run | Dry run | Dry run | Unverified |
| [Trivy](../helm/trivy.json) | 0.29.0 | Dry run | Dry run | Dry run | Unverified |
| [Unleash](../helm/unleash.json) | 5.6.9 | Dry run | Dry run | Dry run | Unverified |
| [Valkey](../preview-receipt.json) | 1.1.1 | Helm · SSD | Helm | Helm | Unverified |
| [VictoriaLogs](../preview-receipt.json) | 0.13.15 | Helm · SSD | Helm | Helm | Unverified |
| [VictoriaMetrics](../preview-receipt.json) | 0.53.0 | Helm · SSD | Helm | Helm | Unverified |
| [VictoriaTraces](../native/victoria-traces-single.json) | 0.1.13 | Helm · SSD | Helm | Helm | Unverified |
| [Vikunja](../next-ten/vikunja.json) | 2.6.0 | Earlier Helm | Helm | Helm | Unverified |
| [vLLM](../helm/vllm-stack.json) | 0.1.14 | Dry run | Dry run | Dry run | Unverified |
| [Weblate](../helm/weblate.json) | 1.1.1 | Dry run | Dry run | Dry run | Unverified |
| [wger](../helm/wger.json) | 2.1.0 | Dry run · Mutable tag | Dry run · Mutable tag | Dry run · Mutable tag | Unverified |
| [Zammad](../helm/zammad.json) | 20.0.2 | Dry run · Missing API | Dry run | Dry run | Unverified |
| [Zigbee2MQTT](../../review/zigbee2mqtt.json) | 2.14.4 | Dry run | Dry run | Dry run | Unverified |
| [ZITADEL](../helm/zitadel.json) | 10.5.0 | Dry run | Dry run | Dry run | Unverified |
| [zot](../next-ten/zot.json) | 0.2.2 | Helm · SSD | Helm | Helm | Unverified |
