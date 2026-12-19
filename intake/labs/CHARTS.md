# Helm chart compatibility

Conditional 4 · Held 3 · Lab 6 · Pending 1 · Preflight 1 · Published 5 · Retest 25 · Review 55

Use the [lab matrix](README.md) for target results and the [issue log](COMPATIBILITY.md) for fixes. This report cannot approve an installation, upgrade or promotion.

Held covers a failed live check, admission rejection or schema block. Conditional means a workload needed changes or a cluster lacked an API. Lab and Published require native Helm checks on all three targets. Published also requires Preview evidence. Review and Preflight still need live checks. Retest has older results on at least one target. Pending is excluded from testing.

## Values paths

- [Kubernetes 1.36.3](paths-1.36.3.json) · 460 observed · 523 unproven · 73 rejected · 0 skipped
- [Kubernetes 1.37.3](paths-1.37.3.json) · 460 observed · 523 unproven · 73 rejected · 0 skipped

Each offline Helm 3.19.0 probe changes one candidate from chart defaults or a local schema. Observed means the marker reached at least one target field. Unproven includes disabled dependencies and settings already at the tested value. Rejected means a render, label check or image check failed. Check every workload and the full diff before adopting a path. A declared dependency can be disabled.

Rebuild with `python3 scripts/chart_paths.py ARCHIVES --kubernetes VERSION` using the pinned local archives and PyYAML with LibYAML. Save the JSON for each version and run `python3 scripts/compatibility.py --update`. CI checks inventory coverage and source hashes. It does not regenerate or attest the probes.

## Application review

Flags describe the original [intake renders](../helm/README.md), including subcharts. Overrides used during trials may resolve them. Identity means a workload lacked a verified dedicated tokenless account. Claims include StatefulSet templates. Images means mutable references. Separate profile means there is no matching intake render. No flags does not establish compatibility.

Database options come from declared dependencies and defaults, including disabled options. Test upstream SQLite first when appropriate, then an upstream bundled database. A separate database requires a reviewed connection, backup and recovery plan. Release-owned Secrets and claims require a retention decision. Retained templates still require testing the actual StorageClass.

Read and write flags describe role rules, not effective access. Review bindings, identity, token use, sensitive resources and cross-namespace denial. A job requires bounded duration, retries, cleanup and an idempotence check. Unsupported hooks remain blocked.

| Application | Chart | Tracker | Result | Intake review |
| --- | --- | --- | --- | --- |
| [AlertiGate](../helm/alertigate.json) | 2.4.1 | Screened | Review | identity, claims, secrets, jobs, namespace RBAC, cluster RBAC, cluster-access, external-db-option, init-review, projected-inputs, read-review, release-secret, retained-pvc, retained-secret, retained-template, sensitive-grant, write-review |
| [Alertmanager](../helm/alertmanager.json) | 2.6.0 | Screened | Lab | identity, claims, retained-template |
| [Apache HertzBeat](../helm/hertzbeat.json) | 1.8.1 | Screened | Review | identity, claims, retained-pvc |
| [Apache Polaris](../helm/polaris.json) | 1.9.1 | Screened | Review | identity, projected-inputs |
| [Apache Superset](../helm/superset.json) | 0.22.7 | Screened | Review | identity, claims, secrets, jobs, hooks, bundled-db-option, cache-option, hook-review, init-review, job-cleanup, release-secret, retained-template, unbounded-job |
| [Arkeep](../helm/arkeep.json) | 0.13.2 | Screened | Review | identity, claims, external-db-option, retained-pvc |
| [Athens](../helm/athens-proxy.json) | 0.19.0 | Screened | Review | identity, secrets, release-secret |
| [Authelia](../../review/authelia.json) | 0.11.23 | Review | Held | Separate profile |
| [authentik](../../review/authentik.json) | 2026.11.0 | Review | Review | Separate profile |
| [Backstage](../helm/backstage.json) | 2.13.0 | Screened | Review | identity, bundled-db-option |
| [BeaverDeck](../helm/beaverdeck.json) | 2.2.12 | Screened | Review | identity, cluster RBAC, broad-grant, cluster-access, read-review, sensitive-grant, write-review |
| [Beszel](../../review/beszel.json) | 0.1.11, 0.1.10 | Review | Review | Separate profile |
| [BetterDB Monitor](../helm/betterdb-monitor.json) | 0.60.0 | Screened | Review | identity |
| [CHouse UI](../helm/chouse-ui.json) | 2.1.5 | Screened | Review | claims, images, retained-pvc, sqlite-option |
| [Cloudprober](../native/cloudprober.json) | 1.14.31 | Lab | Lab | identity, cluster RBAC, images, broad-grant, cluster-access, read-review |
| [CockroachDB](../helm/cockroachdb.json) | 23.0.4 | Screened | Review | identity, claims, jobs, hooks, namespace RBAC, cluster RBAC, images, cluster-access, hook-review, init-review, job-cleanup, projected-inputs, read-review, retained-template, sensitive-grant, unbounded-job, unsupported-hook, write-review |
| [code-server](../next-ten/code-server.json) | 3.63.0 | Lab | Lab | Separate profile |
| [Coder](../helm/coder.json) | 2.40.2 | Screened | Review | identity, namespace RBAC, public access review, write-review |
| [EMQX](../preview-receipt.json) | 6.3.3 | Preview | Published | Separate profile |
| [Flagsmith](../helm/flagsmith.json) | 0.86.0 | Screened | Review | identity, secrets, bundled-db-option, init-review, release-secret |
| [Forgejo](../native/forgejo.json) | 17.3.4 | Lab | Lab | identity, claims, secrets, images, init-review, release-secret, retained-pvc |
| [Gitea](../next-ten/gitea.json) | 12.7.0 | Lab | Lab | Separate profile |
| [GoCD](../helm/gocd.json) | 2.20.2 | Screened | Review | identity, claims, cluster RBAC, broad-grant, cluster-access, read-review, release-pvc, write-review |
| [Grafana](../preview-receipt.json) | 15.4.0 | Preview | Published | Separate profile |
| [Grafana Loki](../native/loki.json) | 22.4.0 | Lab | Retest | identity, claims, cluster RBAC, images, cluster-access, retained-template |
| [Grafana Mimir](../helm/mimir-distributed.json) | 6.2.3 | Screened | Review | identity, claims, secrets, jobs, hooks, namespace RBAC, cluster RBAC, extensions, images, cluster-access, hook-review, job-cleanup, projected-inputs, read-review, release-pvc, release-secret, retained-template, sensitive-grant, unbounded-job, write-review |
| [Grafana Pyroscope](../helm/pyroscope.json) | 2.5.1 | Screened | Review | identity, namespace RBAC, cluster RBAC, extensions, cluster-access, read-review, sensitive-grant |
| [Grafana Tempo](../native/tempo.json) | 3.2.2 | Lab | Retest | identity, images |
| [Graylog](../helm/graylog.json) | 2.1.1 | Screened | Conditional | identity, claims, secrets, namespace RBAC, init-review, read-review, release-secret, retained-secret, retained-template, sensitive-grant, write-review |
| [Harbor](../helm/harbor.json) | 1.20.0 | Screened | Review | identity, claims, secrets, public access review, init-review, release-secret, retained-pvc, retained-template |
| [HashiCorp Vault](../native/vault.json) | 0.35.0 | Lab | Retest | identity, claims, cluster RBAC, images, cluster-access, retained-template |
| [Headlamp](../preview-receipt.json) | 0.46.0 | Preview | Retest | Separate profile |
| [HiveMQ Edge](../helm/hivemq-edge.json) | 0.1.40 | Screened | Review | identity, secrets, release-secret |
| [Homarr](../../applications/homarr/README.md) | 8.46.0 | Recipe | Review | Separate profile |
| [Immich](../../review/immich.json) | 0.13.4 | Review | Held | Separate profile |
| [InfluxDB 3 Core](../native/influxdb3-core.json) | 0.2.0 | Lab | Retest | identity, images |
| [InvenTree](../helm/inventree.json) | 0.4.44 | Screened | Review | identity, claims, init-review, release-pvc |
| [Jaeger](../native/jaeger.json) | 4.21.0 | Lab | Retest | identity, images |
| [Jellyfin](../preview-receipt.json) | 3.7.0 | Preview | Published | Separate profile |
| [Jenkins](../helm/jenkins.json) | 5.15.18 | Screened | Review | identity, claims, secrets, namespace RBAC, init-review, projected-inputs, read-review, release-pvc, release-secret, sensitive-grant, write-review |
| [JupyterHub](../helm/jupyterhub.json) | 4.5.0 | Screened | Review | identity, claims, secrets, jobs, hooks, namespace RBAC, cluster RBAC, public access review, cluster-access, hook-review, init-review, job-cleanup, read-review, release-pvc, release-secret, sensitive-grant, unbounded-job, write-review |
| [Karakeep](../helm/karakeep.json) | 0.36.0 | Screened | Review | identity, claims, secrets, public access review, images, release-pvc, release-secret, retained-template |
| [Kestra](../helm/kestra.json) | 2.1.0 | Screened | Review | identity, host |
| [Kpow Community Edition](../helm/kpow-ce.json) | 1.0.88 | Screened | Preflight | No flags |
| [Langfuse](../helm/langfuse.json) | 2.4.1 | Screened | Review | identity, claims, secrets, jobs, hooks, cluster RBAC, bundled-db-option, cache-option, cluster-access, hook-review, init-review, job-cleanup, release-pvc, retained-secret, retained-template, unbounded-job, write-review |
| [LibreDB Studio](../native/libredb-studio.json) | 0.1.133 | Lab | Retest | secrets, images, bundled-db-option, release-secret |
| [Meilisearch](../next-ten/meilisearch.json) | 0.42.0 | Lab | Conditional | Separate profile |
| [Memos](../next-ten/memos.json) | 1.0.0 | Lab | Retest | Separate profile |
| [Mercure](../native/mercure.json) | 1.1.9 | Lab | Lab | secrets, images, release-secret |
| [Microcks](../helm/microcks.json) | 1.16.0 | Screened | Review | identity, claims, secrets, public access review, release-pvc, release-secret |
| [Milvus](../helm/milvus.json) | 5.0.38 | Screened | Review | identity, claims, secrets, release-secret, retained-pvc, retained-template |
| [MockServer](../native/mockserver.json) | 9.4.1 | Lab | Retest | identity, public access review, images |
| [NATS](../helm/nats.json) | 2.15.3 | Screened | Retest | identity |
| [Neo4j](../helm/neo4j.json) | 2026.11.0 | Screened | Review | identity, claims, secrets, public access review, projected-inputs, release-secret, retained-template |
| [NetBox](../helm/netbox.json) | 8.5.0 | Screened | Review | identity, claims, namespace RBAC, bundled-db-option, cache-option, external-db-option, init-review, projected-inputs, read-review, release-pvc |
| [Netdata](../../review/netdata.json) | 3.7.185 | Review | Review | Separate profile |
| [Nextcloud](../helm/nextcloud.json) | 9.4.6 | Screened | Review | identity, secrets, bundled-db-option, cache-option, external-db-option, release-secret |
| [OliveTin](../native/olivetin.json) | 4.0.0 | Lab | Retest | identity, images |
| [OneUptime](../helm/oneuptime.json) | 18.7.3 | Screened | Review | identity, claims, secrets, jobs, namespace RBAC, public access review, init-review, read-review, retained-secret, retained-template, unbounded-job |
| [Open WebUI](../preview-receipt.json) | 19.0.0 | Preview | Retest | Separate profile |
| [OpenBao](../native/openbao.json) | 0.30.9 | Lab | Retest | identity, claims, cluster RBAC, images, cluster-access, retained-template |
| [OpenCost](../helm/opencost.json) | 2.5.36 | Screened | Review | identity, cluster RBAC, cluster-access, read-review |
| [OpenFGA](../native/openfga.json) | 0.4.4 | Lab | Retest | identity, namespace RBAC, images, bundled-db-option, read-review |
| [OpenProject](../helm/openproject.json) | 15.0.4 | Screened | Review | identity, claims, secrets, jobs, public access review, init-review, release-pvc, release-secret, retained-secret, retained-template, unbounded-job |
| [OpenSearch](../helm/opensearch.json) | 3.11.0 | Screened | Review | identity, claims, images, init-review, retained-template |
| [OpenSearch Dashboards](../helm/opensearch-dashboards.json) | 3.10.0 | Screened | Review | identity, namespace RBAC |
| [Pangolin](../helm/pangolin.json) | 0.4.0 | Screened | Review | identity, claims, secrets, namespace RBAC, cluster RBAC, public access review, cluster-access, init-review, read-review, release-pvc, release-secret, sensitive-grant, sqlite-option, write-review |
| [Penpot](../helm/penpot.json) | 1.17.0 | Screened | Review | identity, claims, release-pvc |
| [Perses](../helm/perses.json) | 0.24.2 | Screened | Review | identity, namespace RBAC, read-review |
| [pgAdmin 4](../next-ten/pgadmin4.json) | 9.18.0 | Lab | Conditional | Separate profile |
| [Plex Media Server](../preview-receipt.json) | 1.9.0 | Pending | Pending | Separate profile |
| [Prometheus](../helm/prometheus.json) | 31.3.1 | Screened | Review | identity, claims, cluster RBAC, cluster-access, read-review, release-pvc |
| [Qdrant](../next-ten/qdrant.json) | 1.20.3 | Lab | Retest | Separate profile |
| [Radar](../helm/radar.json) | 1.24.1 | Screened | Review | identity, cluster RBAC, broad-grant, cluster-access, read-review, sensitive-grant, write-review |
| [Renovate](../preview-receipt.json) | 47.31.1 | Preview | Published | Separate profile |
| [Rocketadmin](../helm/rocketadmin.json) | 1.0.45 | Screened | Held | identity, claims, secrets, bundled-db-option, release-pvc, release-secret |
| [RustFS](../preview-receipt.json) | 1.0.7 | Preview | Retest | Separate profile |
| [SeaweedFS](../../review/seaweedfs.json) | 4.58.0 | Review | Review | Separate profile |
| [Seerr](../preview-receipt.json) | 3.11.1 | Preview | Published | Separate profile |
| [Semaphore UI](../helm/semaphore.json) | 17.0.0 | Screened | Review | identity, claims, secrets, bundled-db-option, release-pvc, release-secret, sqlite-option |
| [SFTPGo](../native/sftpgo.json) | 0.49.0 | Lab | Retest | identity, images |
| [SonarQube Community Build](../helm/sonarqube.json) | 2026.6.1000 | Screened | Review | identity, secrets, host, init-review, release-secret |
| [Stirling PDF](../preview-receipt.json) | 4.1.0 | Preview | Retest | Separate profile |
| [SurrealDB](../native/surrealdb.json) | 0.5.0 | Lab | Retest | identity, images |
| [Thanos](../helm/thanos.json) | 0.64.0 | Screened | Review | identity, claims, projected-inputs, retained-template |
| [Trino](../helm/trino.json) | 1.45.0 | Screened | Review | identity |
| [Trivy](../helm/trivy.json) | 0.29.0 | Screened | Review | claims, secrets, namespace RBAC, release-secret, retained-template |
| [Unleash](../helm/unleash.json) | 5.6.9 | Screened | Review | identity, claims, secrets, bundled-db-option, release-secret, retained-template |
| [Valkey](../preview-receipt.json) | 1.1.1 | Preview | Retest | Separate profile |
| [VictoriaLogs](../preview-receipt.json) | 0.13.15 | Preview | Retest | Separate profile |
| [VictoriaMetrics](../preview-receipt.json) | 0.53.0 | Preview | Retest | Separate profile |
| [VictoriaTraces](../native/victoria-traces-single.json) | 0.1.13 | Lab | Retest | identity, claims, images, retained-template |
| [Vikunja](../next-ten/vikunja.json) | 2.6.0 | Lab | Retest | Separate profile |
| [vLLM](../helm/vllm-stack.json) | 0.1.14 | Screened | Review | identity, claims, secrets, extensions, release-pvc, release-secret |
| [Weblate](../helm/weblate.json) | 1.1.1 | Screened | Review | claims, secrets, bundled-db-option, cache-option, init-review, release-pvc, release-secret |
| [wger](../helm/wger.json) | 2.1.0 | Screened | Review | identity, claims, secrets, jobs, hooks, namespace RBAC, images, bundled-db-option, cache-option, hook-review, init-review, job-cleanup, release-pvc, release-secret, retained-template, sensitive-grant, unbounded-job, unsupported-hook, write-review |
| [Zammad](../helm/zammad.json) | 20.0.2 | Screened | Conditional | identity, claims, secrets, jobs, bundled-db-option, cache-option, init-review, release-secret, retained-template, unbounded-job |
| [Zigbee2MQTT](../../review/zigbee2mqtt.json) | 2.14.4 | Review | Review | Separate profile |
| [ZITADEL](../helm/zitadel.json) | 10.5.0 | Screened | Review | identity, secrets, jobs, hooks, namespace RBAC, bundled-db-option, hook-review, init-review, job-cleanup, read-review, release-secret, sensitive-grant, unbounded-job, unsupported-hook, write-review |
| [zot](../next-ten/zot.json) | 0.2.2 | Lab | Retest | Separate profile |
