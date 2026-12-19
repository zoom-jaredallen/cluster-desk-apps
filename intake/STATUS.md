# Marketplace application tracker

**100 distinct projects** · 12 qualified for Preview · 24 with lab trials only · 64 awaiting complete trials

See the [Pi5 and Kubelab test matrix](labs/README.md) for individual Helm, fixture and dry-run results.

| Evidence | AMD64 | ARM64 |
| --- | ---: | ---: |
| Lab or Preview | 36 | 36 |
| Of those, qualified for Preview | 12 | 12 |

The [receipt for signed Preview revision 5](preview-receipt.json) records the published package and its native test proof. Preview requires both architectures. Installation still depends on local policy.

Lab means the [initial](next-ten/README.md) or [expanded](native/README.md) trial passed for that profile. Partial means limited smoke checks only. Plex still needs account claim and playback. Pending means no complete test for the listed profile. Image metadata alone never counts as a test.

Screened entries have [Helm and image checks](helm/README.md). See the [native queue](native/QUEUE.md) for remaining work. Review and Recipe entries still have packaging or compatibility work. Supporting charts are excluded. [Nextcloud AIO](../review/nextcloud-aio.json) is tracked with Nextcloud. An app with several records appears once, with Preview taking precedence over earlier trials.

| Application | Helm chart | AMD64 | ARM64 | Stage |
| --- | --- | --- | --- | --- |
| [AlertiGate](helm/alertigate.json) | 2.4.1 | Pending | Pending | Screened |
| [Alertmanager](helm/alertmanager.json) | 2.6.0 | Pending | Pending | Screened |
| [Apache HertzBeat](helm/hertzbeat.json) | 1.8.1 | Pending | Pending | Screened |
| [Apache Polaris](helm/polaris.json) | 1.9.1 | Pending | Pending | Screened |
| [Apache Superset](helm/superset.json) | 0.22.7 | Pending | Pending | Screened |
| [Arkeep](helm/arkeep.json) | 0.13.2 | Pending | Pending | Screened |
| [Athens](helm/athens-proxy.json) | 0.19.0 | Pending | Pending | Screened |
| [Authelia](../review/authelia.json) | 0.11.23 | Pending | Pending | Review |
| [authentik](../review/authentik.json) | 2026.11.0 | Pending | Pending | Review |
| [Backstage](helm/backstage.json) | 2.13.0 | Pending | Pending | Screened |
| [BeaverDeck](helm/beaverdeck.json) | 2.2.12 | Pending | Pending | Screened |
| [Beszel](../review/beszel.json) | 0.1.11, 0.1.10 | Pending | Pending | Review |
| [BetterDB Monitor](helm/betterdb-monitor.json) | 0.60.0 | Pending | Pending | Screened |
| [CHouse UI](helm/chouse-ui.json) | 2.1.5 | Pending | Pending | Screened |
| [Cloudprober](native/cloudprober.json) | 1.14.31 | Lab | Lab | Lab |
| [CockroachDB](helm/cockroachdb.json) | 23.0.4 | Pending | Pending | Screened |
| [code-server](next-ten/code-server.json) | 3.63.0 | Lab | Lab | Lab |
| [Coder](helm/coder.json) | 2.40.2 | Pending | Pending | Screened |
| [EMQX](preview-receipt.json) | 6.3.3 | Preview | Preview | Preview |
| [Flagsmith](helm/flagsmith.json) | 0.86.0 | Pending | Pending | Screened |
| [Forgejo](native/forgejo.json) | 17.3.4 | Lab | Lab | Lab |
| [Gitea](next-ten/gitea.json) | 12.7.0 | Lab | Lab | Lab |
| [GoCD](helm/gocd.json) | 2.20.2 | Pending | Pending | Screened |
| [Grafana](preview-receipt.json) | 15.4.0 | Preview | Preview | Preview |
| [Grafana Loki](native/loki.json) | 22.4.0 | Lab | Lab | Lab |
| [Grafana Mimir](helm/mimir-distributed.json) | 6.2.3 | Pending | Pending | Screened |
| [Grafana Pyroscope](helm/pyroscope.json) | 2.5.1 | Pending | Pending | Screened |
| [Grafana Tempo](native/tempo.json) | 3.2.2 | Lab | Lab | Lab |
| [Graylog](helm/graylog.json) | 2.1.1 | Pending | Pending | Screened |
| [Harbor](helm/harbor.json) | 1.20.0 | Pending | Pending | Screened |
| [HashiCorp Vault](native/vault.json) | 0.35.0 | Lab | Lab | Lab |
| [Headlamp](preview-receipt.json) | 0.46.0 | Preview | Preview | Preview |
| [HiveMQ Edge](helm/hivemq-edge.json) | 0.1.40 | Pending | Pending | Screened |
| [Homarr](../applications/homarr/README.md) | 8.46.0 | Pending | Pending | Recipe |
| [Immich](../review/immich.json) | 0.13.4 | Pending | Pending | Review |
| [InfluxDB 3 Core](native/influxdb3-core.json) | 0.2.0 | Lab | Lab | Lab |
| [InvenTree](helm/inventree.json) | 0.4.44 | Pending | Pending | Screened |
| [Jaeger](native/jaeger.json) | 4.21.0 | Lab | Lab | Lab |
| [Jellyfin](preview-receipt.json) | 3.7.0 | Preview | Preview | Preview |
| [Jenkins](helm/jenkins.json) | 5.15.18 | Pending | Pending | Screened |
| [JupyterHub](helm/jupyterhub.json) | 4.5.0 | Pending | Pending | Screened |
| [Karakeep](helm/karakeep.json) | 0.36.0 | Pending | Pending | Screened |
| [Kestra](helm/kestra.json) | 2.1.0 | Pending | Pending | Screened |
| [Kpow Community Edition](helm/kpow-ce.json) | 1.0.88 | Pending | Pending | Screened |
| [Langfuse](helm/langfuse.json) | 2.4.1 | Pending | Pending | Screened |
| [LibreDB Studio](native/libredb-studio.json) | 0.1.133 | Lab | Lab | Lab |
| [Meilisearch](next-ten/meilisearch.json) | 0.42.0 | Lab | Lab | Lab |
| [Memos](next-ten/memos.json) | 1.0.0 | Lab | Lab | Lab |
| [Mercure](native/mercure.json) | 1.1.9 | Lab | Lab | Lab |
| [Microcks](helm/microcks.json) | 1.16.0 | Pending | Pending | Screened |
| [Milvus](helm/milvus.json) | 5.0.38 | Pending | Pending | Screened |
| [MockServer](native/mockserver.json) | 9.4.1 | Lab | Lab | Lab |
| [NATS](helm/nats.json) | 2.15.3 | Pending | Pending | Screened |
| [Neo4j](helm/neo4j.json) | 2026.11.0 | Pending | Pending | Screened |
| [NetBox](helm/netbox.json) | 8.5.0 | Pending | Pending | Screened |
| [Netdata](../review/netdata.json) | 3.7.185 | Pending | Pending | Review |
| [Nextcloud](helm/nextcloud.json) | 9.4.6 | Pending | Pending | Screened |
| [OliveTin](native/olivetin.json) | 4.0.0 | Lab | Lab | Lab |
| [OneUptime](helm/oneuptime.json) | 18.7.3 | Pending | Pending | Screened |
| [Open WebUI](preview-receipt.json) | 19.0.0 | Preview | Preview | Preview |
| [OpenBao](native/openbao.json) | 0.30.9 | Lab | Lab | Lab |
| [OpenCost](helm/opencost.json) | 2.5.36 | Pending | Pending | Screened |
| [OpenFGA](native/openfga.json) | 0.4.4 | Lab | Lab | Lab |
| [OpenProject](helm/openproject.json) | 15.0.4 | Pending | Pending | Screened |
| [OpenSearch](helm/opensearch.json) | 3.11.0 | Pending | Pending | Screened |
| [OpenSearch Dashboards](helm/opensearch-dashboards.json) | 3.10.0 | Pending | Pending | Screened |
| [Pangolin](helm/pangolin.json) | 0.4.0 | Pending | Pending | Screened |
| [Penpot](helm/penpot.json) | 1.17.0 | Pending | Pending | Screened |
| [Perses](helm/perses.json) | 0.24.2 | Pending | Pending | Screened |
| [pgAdmin 4](next-ten/pgadmin4.json) | 9.18.0 | Lab | Lab | Lab |
| [Plex Media Server](preview-receipt.json) | 1.9.0 | Partial | Partial | Pending |
| [Prometheus](helm/prometheus.json) | 31.3.1 | Pending | Pending | Screened |
| [Qdrant](next-ten/qdrant.json) | 1.20.3 | Lab | Lab | Lab |
| [Radar](helm/radar.json) | 1.24.1 | Pending | Pending | Screened |
| [Renovate](preview-receipt.json) | 47.31.1 | Preview | Preview | Preview |
| [Rocketadmin](helm/rocketadmin.json) | 1.0.45 | Pending | Pending | Screened |
| [RustFS](preview-receipt.json) | 1.0.7 | Preview | Preview | Preview |
| [SeaweedFS](../review/seaweedfs.json) | 4.58.0 | Pending | Pending | Review |
| [Seerr](preview-receipt.json) | 3.11.1 | Preview | Preview | Preview |
| [Semaphore UI](helm/semaphore.json) | 17.0.0 | Pending | Pending | Screened |
| [SFTPGo](native/sftpgo.json) | 0.49.0 | Lab | Lab | Lab |
| [SonarQube Community Build](helm/sonarqube.json) | 2026.6.1000 | Pending | Pending | Screened |
| [Stirling PDF](preview-receipt.json) | 4.1.0 | Preview | Preview | Preview |
| [SurrealDB](native/surrealdb.json) | 0.5.0 | Lab | Lab | Lab |
| [Thanos](helm/thanos.json) | 0.64.0 | Pending | Pending | Screened |
| [Trino](helm/trino.json) | 1.45.0 | Pending | Pending | Screened |
| [Trivy](helm/trivy.json) | 0.29.0 | Pending | Pending | Screened |
| [Unleash](helm/unleash.json) | 5.6.9 | Pending | Pending | Screened |
| [Valkey](preview-receipt.json) | 1.1.1 | Preview | Preview | Preview |
| [VictoriaLogs](preview-receipt.json) | 0.13.15 | Preview | Preview | Preview |
| [VictoriaMetrics](preview-receipt.json) | 0.53.0 | Preview | Preview | Preview |
| [VictoriaTraces](native/victoria-traces-single.json) | 0.1.13 | Lab | Lab | Lab |
| [Vikunja](next-ten/vikunja.json) | 2.6.0 | Lab | Lab | Lab |
| [vLLM](helm/vllm-stack.json) | 0.1.14 | Pending | Pending | Screened |
| [Weblate](helm/weblate.json) | 1.1.1 | Pending | Pending | Screened |
| [wger](helm/wger.json) | 2.1.0 | Pending | Pending | Screened |
| [Zammad](helm/zammad.json) | 20.0.2 | Pending | Pending | Screened |
| [Zigbee2MQTT](../review/zigbee2mqtt.json) | 2.14.4 | Pending | Pending | Review |
| [ZITADEL](helm/zitadel.json) | 10.5.0 | Pending | Pending | Screened |
| [zot](next-ten/zot.json) | 0.2.2 | Lab | Lab | Lab |
