# Marketplace lab results

In this refresh of 100 projects, **11 passed native K3s Helm on all three targets**. Including isolated workload fixtures, 13 passed live application checks on every target.

Pi5 ran K3s 1.37.3. Kubelab ran K3s 1.36.3. The [observations](results.json) include UTC times, archive and values digests, image identities and hashed pod IDs. The [test notes](METHOD.md) describe the checks and limitations.

| Target | Helm | Fixture | Held | Earlier only | Preflight only | Pending |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pi5 ARM64 | 12 | 1 | 0 | 25 | 61 | 1 |
| Kubelab ARM64 | 35 | 3 | 0 | 0 | 61 | 1 |
| Kubelab AMD64 | 35 | 3 | 0 | 0 | 61 | 1 |

Earlier results predate the cluster refresh. They remain visible and do not count as new passes. See [storage and stability](METHOD.md#storage-and-stability) for the Pi5 media used. The [Jellyfin SSD comparison](METHOD.md#jellyfin-on-pi5) is separate. See [rerun notes](METHOD.md#rerun-notes) for earlier cache and startup issues.

## Compatibility follow-up

The [issue log](COMPATIBILITY.md) tracks proposed fixes, workarounds and retest criteria. These exceptions reflect the latest recorded attempt on each target.

- **Dry run · Missing API** (Pi5 ARM64) — Graylog, Zammad
- **Dry run · Mutable tag** (all targets) — CHouse UI, CockroachDB, Grafana Mimir, Karakeep, OpenSearch, wger
- **Earlier Fixture** (Pi5 ARM64) — Memos
- **Earlier Helm** (Pi5 ARM64) — Grafana Loki, Grafana Tempo, HashiCorp Vault, Headlamp, InfluxDB 3 Core, Jaeger, LibreDB Studio, MockServer, NATS, OliveTin, Open WebUI, OpenBao, OpenFGA, Qdrant, RustFS, SFTPGo, Stirling PDF, SurrealDB, Valkey, VictoriaLogs, VictoriaMetrics, VictoriaTraces, Vikunja, zot
- **Fixture** (Kubelab ARM64, Kubelab AMD64) — Memos, pgAdmin 4
- **Fixture** (all targets) — Meilisearch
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

| Application | Chart | Pi5 ARM64 | Kubelab ARM64 | Kubelab AMD64 |
| --- | --- | --- | --- | --- |
| [AlertiGate](../helm/alertigate.json) | 2.4.1 | Dry run | Dry run | Dry run |
| [Alertmanager](../helm/alertmanager.json) | 2.6.0 | Helm | Helm | Helm |
| [Apache HertzBeat](../helm/hertzbeat.json) | 1.8.1 | Dry run | Dry run | Dry run |
| [Apache Polaris](../helm/polaris.json) | 1.9.1 | Dry run | Dry run | Dry run |
| [Apache Superset](../helm/superset.json) | 0.22.7 | Dry run | Dry run | Dry run |
| [Arkeep](../helm/arkeep.json) | 0.13.2 | Dry run | Dry run | Dry run |
| [Athens](../helm/athens-proxy.json) | 0.19.0 | Dry run | Dry run | Dry run |
| [Authelia](../../review/authelia.json) | 0.11.23 | Schema | Schema | Schema |
| [authentik](../../review/authentik.json) | 2026.11.0 | Dry run | Dry run | Dry run |
| [Backstage](../helm/backstage.json) | 2.13.0 | Dry run | Dry run | Dry run |
| [BeaverDeck](../helm/beaverdeck.json) | 2.2.12 | Dry run | Dry run | Dry run |
| [Beszel](../../review/beszel.json) | 0.1.11, 0.1.10 | Dry run | Dry run | Dry run |
| [BetterDB Monitor](../helm/betterdb-monitor.json) | 0.60.0 | Dry run | Dry run | Dry run |
| [CHouse UI](../helm/chouse-ui.json) | 2.1.5 | Dry run · Mutable tag | Dry run · Mutable tag | Dry run · Mutable tag |
| [Cloudprober](../native/cloudprober.json) | 1.14.31 | Helm | Helm | Helm |
| [CockroachDB](../helm/cockroachdb.json) | 23.0.4 | Dry run · Mutable tag | Dry run · Mutable tag | Dry run · Mutable tag |
| [code-server](../next-ten/code-server.json) | 3.63.0 | Helm | Helm | Helm |
| [Coder](../helm/coder.json) | 2.40.2 | Dry run | Dry run | Dry run |
| [EMQX](../preview-receipt.json) | 6.3.3 | Helm | Helm | Helm |
| [Flagsmith](../helm/flagsmith.json) | 0.86.0 | Dry run | Dry run | Dry run |
| [Forgejo](../native/forgejo.json) | 17.3.4 | Helm · SSD | Helm | Helm |
| [Gitea](../next-ten/gitea.json) | 12.7.0 | Helm | Helm | Helm |
| [GoCD](../helm/gocd.json) | 2.20.2 | Dry run | Dry run | Dry run |
| [Grafana](../preview-receipt.json) | 15.4.0 | Helm | Helm | Helm |
| [Grafana Loki](../native/loki.json) | 22.4.0 | Earlier Helm | Helm | Helm |
| [Grafana Mimir](../helm/mimir-distributed.json) | 6.2.3 | Dry run · Mutable tag | Dry run · Mutable tag | Dry run · Mutable tag |
| [Grafana Pyroscope](../helm/pyroscope.json) | 2.5.1 | Dry run | Dry run | Dry run |
| [Grafana Tempo](../native/tempo.json) | 3.2.2 | Earlier Helm | Helm | Helm |
| [Graylog](../helm/graylog.json) | 2.1.1 | Dry run · Missing API | Dry run | Dry run |
| [Harbor](../helm/harbor.json) | 1.20.0 | Dry run | Dry run | Dry run |
| [HashiCorp Vault](../native/vault.json) | 0.35.0 | Earlier Helm | Helm | Helm |
| [Headlamp](../preview-receipt.json) | 0.46.0 | Earlier Helm | Helm | Helm |
| [HiveMQ Edge](../helm/hivemq-edge.json) | 0.1.40 | Dry run | Dry run | Dry run |
| [Homarr](../../applications/homarr/README.md) | 8.46.0 | Dry run | Dry run | Dry run |
| [Immich](../../review/immich.json) | 0.13.4 | Schema | Schema | Schema |
| [InfluxDB 3 Core](../native/influxdb3-core.json) | 0.2.0 | Earlier Helm | Helm | Helm |
| [InvenTree](../helm/inventree.json) | 0.4.44 | Dry run | Dry run | Dry run |
| [Jaeger](../native/jaeger.json) | 4.21.0 | Earlier Helm | Helm | Helm |
| [Jellyfin](../preview-receipt.json) | 3.7.0 | Helm | Helm | Helm |
| [Jenkins](../helm/jenkins.json) | 5.15.18 | Dry run | Dry run | Dry run |
| [JupyterHub](../helm/jupyterhub.json) | 4.5.0 | Dry run | Dry run | Dry run |
| [Karakeep](../helm/karakeep.json) | 0.36.0 | Dry run · Mutable tag | Dry run · Mutable tag | Dry run · Mutable tag |
| [Kestra](../helm/kestra.json) | 2.1.0 | Dry run | Dry run | Dry run |
| [Kpow Community Edition](../helm/kpow-ce.json) | 1.0.88 | Dry run | Dry run | Dry run |
| [Langfuse](../helm/langfuse.json) | 2.4.1 | Dry run | Dry run | Dry run |
| [LibreDB Studio](../native/libredb-studio.json) | 0.1.133 | Earlier Helm | Helm | Helm |
| [Meilisearch](../next-ten/meilisearch.json) | 0.42.0 | Fixture | Fixture | Fixture |
| [Memos](../next-ten/memos.json) | 1.0.0 | Earlier Fixture | Fixture | Fixture |
| [Mercure](../native/mercure.json) | 1.1.9 | Helm | Helm | Helm |
| [Microcks](../helm/microcks.json) | 1.16.0 | Dry run | Dry run | Dry run |
| [Milvus](../helm/milvus.json) | 5.0.38 | Dry run | Dry run | Dry run |
| [MockServer](../native/mockserver.json) | 9.4.1 | Earlier Helm | Helm | Helm |
| [NATS](../helm/nats.json) | 2.15.3 | Earlier Helm | Helm | Helm |
| [Neo4j](../helm/neo4j.json) | 2026.11.0 | Dry run | Dry run | Dry run |
| [NetBox](../helm/netbox.json) | 8.5.0 | Dry run | Dry run | Dry run |
| [Netdata](../../review/netdata.json) | 3.7.185 | Dry run | Dry run | Dry run |
| [Nextcloud](../helm/nextcloud.json) | 9.4.6 | Dry run | Dry run | Dry run |
| [OliveTin](../native/olivetin.json) | 4.0.0 | Earlier Helm | Helm | Helm |
| [OneUptime](../helm/oneuptime.json) | 18.7.3 | Dry run | Dry run | Dry run |
| [Open WebUI](../preview-receipt.json) | 19.0.0 | Earlier Helm | Helm | Helm |
| [OpenBao](../native/openbao.json) | 0.30.9 | Earlier Helm | Helm | Helm |
| [OpenCost](../helm/opencost.json) | 2.5.36 | Dry run | Dry run | Dry run |
| [OpenFGA](../native/openfga.json) | 0.4.4 | Earlier Helm | Helm | Helm |
| [OpenProject](../helm/openproject.json) | 15.0.4 | Dry run | Dry run | Dry run |
| [OpenSearch](../helm/opensearch.json) | 3.11.0 | Dry run · Mutable tag | Dry run · Mutable tag | Dry run · Mutable tag |
| [OpenSearch Dashboards](../helm/opensearch-dashboards.json) | 3.10.0 | Dry run | Dry run | Dry run |
| [Pangolin](../helm/pangolin.json) | 0.4.0 | Dry run | Dry run | Dry run |
| [Penpot](../helm/penpot.json) | 1.17.0 | Dry run | Dry run | Dry run |
| [Perses](../helm/perses.json) | 0.24.2 | Dry run | Dry run | Dry run |
| [pgAdmin 4](../next-ten/pgadmin4.json) | 9.18.0 | Helm | Fixture | Fixture |
| [Plex Media Server](../preview-receipt.json) | 1.9.0 | Pending | Pending | Pending |
| [Prometheus](../helm/prometheus.json) | 31.3.1 | Dry run | Dry run | Dry run |
| [Qdrant](../next-ten/qdrant.json) | 1.20.3 | Earlier Helm | Helm | Helm |
| [Radar](../helm/radar.json) | 1.24.1 | Dry run | Dry run | Dry run |
| [Renovate](../preview-receipt.json) | 47.31.1 | Helm | Helm | Helm |
| [Rocketadmin](../helm/rocketadmin.json) | 1.0.45 | Rejected | Rejected | Rejected |
| [RustFS](../preview-receipt.json) | 1.0.7 | Earlier Helm | Helm | Helm |
| [SeaweedFS](../../review/seaweedfs.json) | 4.58.0 | Dry run | Dry run | Dry run |
| [Seerr](../preview-receipt.json) | 3.11.1 | Helm | Helm | Helm |
| [Semaphore UI](../helm/semaphore.json) | 17.0.0 | Dry run | Dry run | Dry run |
| [SFTPGo](../native/sftpgo.json) | 0.49.0 | Earlier Helm | Helm | Helm |
| [SonarQube Community Build](../helm/sonarqube.json) | 2026.6.1000 | Dry run | Dry run | Dry run |
| [Stirling PDF](../preview-receipt.json) | 4.1.0 | Earlier Helm | Helm | Helm |
| [SurrealDB](../native/surrealdb.json) | 0.5.0 | Earlier Helm | Helm | Helm |
| [Thanos](../helm/thanos.json) | 0.64.0 | Dry run | Dry run | Dry run |
| [Trino](../helm/trino.json) | 1.45.0 | Dry run | Dry run | Dry run |
| [Trivy](../helm/trivy.json) | 0.29.0 | Dry run | Dry run | Dry run |
| [Unleash](../helm/unleash.json) | 5.6.9 | Dry run | Dry run | Dry run |
| [Valkey](../preview-receipt.json) | 1.1.1 | Earlier Helm | Helm | Helm |
| [VictoriaLogs](../preview-receipt.json) | 0.13.15 | Earlier Helm | Helm | Helm |
| [VictoriaMetrics](../preview-receipt.json) | 0.53.0 | Earlier Helm | Helm | Helm |
| [VictoriaTraces](../native/victoria-traces-single.json) | 0.1.13 | Earlier Helm | Helm | Helm |
| [Vikunja](../next-ten/vikunja.json) | 2.6.0 | Earlier Helm | Helm | Helm |
| [vLLM](../helm/vllm-stack.json) | 0.1.14 | Dry run | Dry run | Dry run |
| [Weblate](../helm/weblate.json) | 1.1.1 | Dry run | Dry run | Dry run |
| [wger](../helm/wger.json) | 2.1.0 | Dry run · Mutable tag | Dry run · Mutable tag | Dry run · Mutable tag |
| [Zammad](../helm/zammad.json) | 20.0.2 | Dry run · Missing API | Dry run | Dry run |
| [Zigbee2MQTT](../../review/zigbee2mqtt.json) | 2.14.4 | Dry run | Dry run | Dry run |
| [ZITADEL](../helm/zitadel.json) | 10.5.0 | Dry run | Dry run | Dry run |
| [zot](../next-ten/zot.json) | 0.2.2 | Earlier Helm | Helm | Helm |
