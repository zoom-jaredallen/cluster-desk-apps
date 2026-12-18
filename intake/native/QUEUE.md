# Native qualification queue

The [source directory](../helm/CATALOG.md) links each project to its pinned archive, image inventory and acceptance task. The [preflight results](preflight.lock) cover all 71 application charts using the intake values. This queue describes what to prepare before running each remaining native trial. It records review needs, not observed application failures.

## Image pinning

Of the 55 remaining profiles, 49 render every observed workload image by digest. The chart archives remain unchanged. The offline checks compare all rendered container and init container references with the reviewed set. This excludes Helm tests and workloads created later by an operator or application.

Six profiles still have tags that can move. Their recorded image manifests are useful for comparison only. Keep them out of installation until the rendered references are immutable.

- CHouse UI and Karakeep's Meilisearch dependency copied a tag plus digest into a version label. The resulting label was invalid.
- CockroachDB and OpenSearch rejected the digest-bearing version during templating. Keep version checks enabled.
- Grafana Mimir's rendered images differed from the expected references after applying the proposed values. Resolve the subchart overrides before testing.
- wger copied its server tag and digest into a version label. Only the server still uses a tag. Check upstream support for a separate digest value.

## Latest intake

All ten require native tasks and recovery checks on both architectures. The dependency hosts and Secret names are synthetic. These discovery values do not provision databases or credentials.

| Chart | Next check before deployment |
| --- | --- |
| [NetBox](../helm/netbox.json) | Verify database and cache access using PostgreSQL and Valkey fixtures. Bind stable application keys and admin credentials through existing Secrets. Review the worker's API access. |
| [Weblate](../helm/weblate.json) | Supply PostgreSQL through a private Secret. Keep the chart's Valkey service isolated and restore a repository and its translations together. |
| [Flagsmith](../helm/flagsmith.json) | Bind existing Django and database Secrets, limit API and frontend identities and verify client key scope. |
| [wger](../helm/wger.json) | Resolve the server pin, replace example credentials and review key generation, scheduled sync and database recovery. Use synthetic health data only. |
| [GoCD](../helm/gocd.json) | The profile disables ingress and NodePort access. Scope controller permissions and isolate agents from host credentials. |
| [Apache HertzBeat](../helm/hertzbeat.json) | Exercise the bundled PostgreSQL and time series storage with private endpoints and no outbound notifications. Check the chart and runtime versions separately. |
| [Apache Polaris](../helm/polaris.json) | Review bootstrap identity and durable catalog storage. Verify warehouse access against private object storage. |
| [AlertiGate](../helm/alertigate.json) | Resolve nonrepeatable bootstrap output, narrow worker permissions and prevent automated incident actions. |
| [BeaverDeck](../helm/beaverdeck.json) | Restrict cluster access before running the read-only workload test. Review the persistence setting. |
| [Kpow Community Edition](../helm/kpow-ce.json) | Confirm license requirements and isolate read-only credentials for a test Kafka broker. |

## Single-service fixtures

| Chart | Next check before deployment |
| --- | --- |
| [Athens](../helm/athens-proxy.json) | Use a single cache mount. Seed an isolated module source and cut access for the second fetch. |
| [Backstage](../helm/backstage.json) | Replace the default account and supply a local catalog item with no external integrations. |
| [BetterDB Monitor](../helm/betterdb-monitor.json) | Create a restricted Valkey endpoint with known hit counters. |
| [CHouse UI](../helm/chouse-ui.json) | Supply a private ClickHouse Secret with read-only grants and a write-denial fixture. |
| [HiveMQ Edge](../helm/hivemq-edge.json) | Provide the referenced configuration and pin a private authenticated listener. |
| [Neo4j](../helm/neo4j.json) | Pin credentials and remove external access before checking memory and durable graph storage. |
| [Nextcloud](../helm/nextcloud.json) | Resolve dedicated tokenless identity without unnecessary RBAC. Test the built-in database with retained storage. |
| [Perses](../helm/perses.json) | Limit provisioning permissions, persist dashboards and provide a local metrics source. |
| [Rocketadmin](../helm/rocketadmin.json) | Bind stable credentials and two restricted database tables. |
| [Semaphore UI](../helm/semaphore.json) | Replace generated credentials and isolate localhost-only execution without infrastructure credentials. |
| [Trino](../helm/trino.json) | Give the coordinator and worker dedicated identities, memory budgets and local datasets. |

## Multi-service and data recovery

| Chart | Next check before deployment |
| --- | --- |
| [Alertmanager](../helm/alertmanager.json) | Pin the reloader and provide a local receiver. Prevent outbound notifications. |
| [Arkeep](../helm/arkeep.json) | Bind the required Secret and two empty test directories. Verify a restore outside the source path. |
| [CockroachDB](../helm/cockroachdb.json) | Review TLS bootstrap, jobs, renewal schedules and role bindings before testing transactions. |
| [Graylog](../helm/graylog.json) | Resolve the MongoDB custom resource, search backend and generated credentials. |
| [Harbor](../helm/harbor.json) | Isolate registry ingress, pin all eight images and test coordinated recovery of registry data and metadata. |
| [InvenTree](../helm/inventree.json) | Check worker, database and attachment recovery together using a private stock ledger. |
| [Karakeep](../helm/karakeep.json) | Remove ingress and bind stable search credentials. Restore bookmarks before rebuilding the index. |
| [Microcks](../helm/microcks.json) | Review ingress, identity and storage across all five images before importing a local API. |
| [Milvus](../helm/milvus.json) | Bound memory and storage across the database and helpers before a vector reload. |
| [NATS](../helm/nats.json) | Pin both images and configure distinct publish and subscribe permissions. |
| [OneUptime](../helm/oneuptime.json) | Disable external notifications and review scheduled jobs and recovery of the backing services. |
| [OpenProject](../helm/openproject.json) | Review migration jobs and cron credentials and remove ingress before a two-project test. |
| [OpenSearch](../helm/opensearch.json) | Review initial credentials, kernel requirements and memory before TLS indexing. |
| [OpenSearch Dashboards](../helm/opensearch-dashboards.json) | Scope the RoleBinding and provide a private OpenSearch index with restricted credentials. |
| [Penpot](../helm/penpot.json) | Plan a consistent restore of files and database state. Isolate the viewer from editor credentials. |
| [Apache Superset](../helm/superset.json) | Pin initialization inputs, inspect the initialization Job and exercise row restrictions with two users. |
| [Unleash](../helm/unleash.json) | Stabilize credentials and use an isolated database and read-only client key. |
| [Zammad](../helm/zammad.json) | Resolve Elasticsearch custom resources, database credentials and scheduled work before ticket isolation checks. |
| [ZITADEL](../helm/zitadel.json) | The kubectl helper is pinned for Kubernetes 1.36. Review initialization jobs, generated secrets and OIDC redirect policy. |

## Workload creation, broad access and hardware

| Chart | Next check before deployment |
| --- | --- |
| [Coder](../helm/coder.json) | Bound workspace creation to the fixture namespace and lock dynamically launched images. |
| [Jenkins](../helm/jenkins.json) | Lock plugins and agent images and confine the build agent to a disposable namespace. |
| [JupyterHub](../helm/jupyterhub.json) | Review cluster roles, the image puller and dynamically spawned notebooks. Check isolation between two users. |
| [Kestra](../helm/kestra.json) | Eliminate privileged or host access and restrict execution to a built-in local task. |
| [Langfuse](../helm/langfuse.json) | Resolve ClickHouse and database credentials and narrow cluster roles and migration hooks. |
| [Grafana Mimir](../helm/mimir-distributed.json) | Review CRDs and admission webhooks outside shared labs before tenant tests. |
| [OpenCost](../helm/opencost.json) | Restrict cluster reads and provide controlled allocation metrics. |
| [Pangolin](../helm/pangolin.json) | Isolate routing and identity resources without public exposure or shared gateway changes. |
| [Prometheus](../helm/prometheus.json) | Remove cluster-wide discovery and scrape only the private metrics fixture. |
| [Grafana Pyroscope](../helm/pyroscope.json) | Review CRD ownership and discovery roles before sending synthetic profiles. |
| [Radar](../helm/radar.json) | Model minimum namespace reads and confirm denial in an unrelated namespace. |
| [SonarQube Community Build](../helm/sonarqube.json) | Eliminate host-level initialization and review database credentials and memory requirements. |
| [Thanos](../helm/thanos.json) | Bind private object storage before testing deduplication. Optional alert rules are off in the lab profile. |
| [Trivy](../helm/trivy.json) | Pin the scan database and limit service account access to the fixture. |
| [vLLM](../helm/vllm-stack.json) | Review CRD ownership, pin model artifacts, verify CPU features and bound memory on each architecture. |
