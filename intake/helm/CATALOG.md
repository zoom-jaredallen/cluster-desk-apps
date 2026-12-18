# Marketplace chart candidates

All entries are awaiting native tests. [Review conditions and test groups](README.md). Select a project to visit its website or a chart version to inspect its source, images, values and acceptance task.

[AI](#ai) · [Analytics](#analytics) · [Automation](#automation) · [Databases](#databases) · [Developer](#developer) · [Messaging](#messaging) · [Monitoring](#monitoring) · [Networking](#networking) · [Observability](#observability) · [Productivity](#productivity) · [Security](#security) · [Storage](#storage) · [Supporting components](#supporting-components)

## AI

| Project | Chart | Function | Tags |
| --- | --- | --- | --- |
| [JupyterHub](https://jupyterhub.readthedocs.io/) | [4.5.0](jupyterhub.json) | Give each user a private notebook server for interactive computing. | notebooks, python |
| [Langfuse](https://langfuse.com/) | [2.4.1](langfuse.json) | Trace language model requests and compare prompt versions. | llm, tracing |
| [vLLM](https://docs.vllm.ai/) | [0.1.14](vllm-stack.json) | Serve language models through an OpenAI-compatible API. | inference, cpu |

## Analytics

| Project | Chart | Function | Tags |
| --- | --- | --- | --- |
| [Apache Superset](https://superset.apache.org/) | [0.22.7](superset.json) | Explore datasets and publish interactive charts and dashboards. | sql, dashboards |
| [BetterDB Monitor](https://betterdb.com/) | [0.60.0](betterdb-monitor.json) | Inspect cache performance and memory use for Redis or Valkey. | redis, valkey |
| [CHouse UI](https://github.com/daun-gatal/chouse-ui/) | [2.1.5](chouse-ui.json) | Explore ClickHouse tables and run queries in a browser. | clickhouse, sql |
| [LibreDB Studio](https://github.com/libredb/libredb-studio/) | [0.1.133](libredb-studio.json) | Browse database schemas and edit SQL queries in a web workspace. | sql, editor |
| [OpenSearch Dashboards](https://opensearch.org/platform/opensearch-dashboards/) | [3.10.0](opensearch-dashboards.json) | Explore OpenSearch indexes and build visual dashboards. | search, dashboards |
| [Rocketadmin](https://rocketadmin.com/) | [1.0.45](rocketadmin.json) | Build an administration interface for an existing database. | sql, admin |
| [Trino](https://trino.io/) | [1.45.0](trino.json) | Query multiple data sources through one SQL engine. | sql, distributed |

## Automation

| Project | Chart | Function | Tags |
| --- | --- | --- | --- |
| [Kestra](https://kestra.io/) | [2.1.0](kestra.json) | Schedule workflows and inspect each task's inputs and results. | workflows, scheduling |
| [Semaphore UI](https://semaphoreui.com/) | [17.0.0](semaphore.json) | Run Ansible playbooks and manage automation jobs from a browser. | ansible, workflows |

## Databases

| Project | Chart | Function | Tags |
| --- | --- | --- | --- |
| [CockroachDB](https://www.cockroachlabs.com/) | [23.0.4](cockroachdb.json) | Store relational data in a distributed SQL database. | sql, distributed |
| [InfluxDB 3 Core](https://docs.influxdata.com/influxdb3/core/) | [0.2.0](influxdb3-core.json) | Store and query sensor readings and other time-series data. | time-series, iot |
| [Milvus](https://milvus.io/) | [5.0.38](milvus.json) | Find similar items by searching a database of embeddings. | ai, vectors |
| [Neo4j](https://neo4j.com/) | [2026.11.0](neo4j.json) | Explore relationships between people, devices or other connected records. | graph, cypher |
| [OpenSearch](https://opensearch.org/) | [3.11.0](opensearch.json) | Index documents and search their text and structured fields. | search, logs |
| [SurrealDB](https://surrealdb.com/) | [0.5.0](surrealdb.json) | Store connected records and documents in a multi-model database. | documents, graph |

## Developer

| Project | Chart | Function | Tags |
| --- | --- | --- | --- |
| [Athens](https://github.com/gomods/athens/) | [0.19.0](athens-proxy.json) | Cache Go modules for repeatable builds. | go, cache |
| [Backstage](https://backstage.io/) | [2.13.0](backstage.json) | Organize software services, owners and documentation in a developer portal. | portal, documentation |
| [Coder](https://coder.com/) | [2.40.2](coder.json) | Create remote development workspaces from templates. | workspaces, ide |
| [Forgejo](https://forgejo.org/) | [17.3.4](forgejo.json) | Host Git repositories, issues and code reviews. | git, collaboration |
| [Harbor](https://goharbor.io/) | [1.20.0](harbor.json) | Store container images and Helm charts in private projects. | oci, registry |
| [Jenkins](https://www.jenkins.io/) | [5.15.18](jenkins.json) | Automate builds and tests with pipelines. | ci, builds |
| [Microcks](https://microcks.io/) | [1.16.0](microcks.json) | Turn API specifications into mock services and contract tests. | api, mocking |
| [MockServer](https://www.mock-server.com/) | [9.4.1](mockserver.json) | Simulate HTTP services and check requests during integration tests. | api, mocking |
| [SonarQube Community Build](https://www.sonarsource.com/products/sonarqube/) | [2026.6.1000](sonarqube.json) | Inspect source code for bugs and maintainability problems. | quality, ci |
| [Unleash](https://getunleash.io/) | [5.6.9](unleash.json) | Control feature availability independently of application deployments. | feature-flags, api |

## Messaging

| Project | Chart | Function | Tags |
| --- | --- | --- | --- |
| [HiveMQ Edge](https://www.hivemq.com/products/hivemq-edge/) | [0.1.40](hivemq-edge.json) | Connect field devices to an MQTT broker and route telemetry. | iot, mqtt |
| [Mercure](https://mercure.rocks/) | [1.1.9](mercure.json) | Push live updates to browser clients through server-sent events. | events, http |
| [NATS](https://nats.io/) | [2.15.3](nats.json) | Exchange messages between services using subjects and subscriptions. | events, pubsub |

## Monitoring

| Project | Chart | Function | Tags |
| --- | --- | --- | --- |
| [Alertmanager](https://prometheus.io/docs/alerting/latest/alertmanager/) | [2.6.0](alertmanager.json) | Group related alerts and route notifications to the right receiver. | alerts, prometheus |
| [Cloudprober](https://cloudprober.org/) | [1.14.31](cloudprober.json) | Check the availability and latency of network services. | uptime, probes |
| [OneUptime](https://oneuptime.com/) | [18.7.3](oneuptime.json) | Monitor services, manage incidents and publish status pages. | uptime, incidents |
| [OpenCost](https://www.opencost.io/) | [2.5.36](opencost.json) | Estimate Kubernetes resource costs by workload and namespace. | cost, kubernetes |
| [Perses](https://perses.dev/) | [0.24.2](perses.json) | Build dashboards for metrics from multiple data sources. | metrics, dashboards |
| [Prometheus](https://prometheus.io/) | [31.3.1](prometheus.json) | Collect time-series metrics and evaluate alerting rules. | metrics, alerts |
| [Radar](https://radarhq.io/) | [1.24.1](radar.json) | Explore Kubernetes resources and their relationships in a visual map. | kubernetes, topology |
| [Thanos](https://thanos.io/) | [0.64.0](thanos.json) | Query multiple Prometheus servers and retain historical metrics. | metrics, prometheus |

## Networking

| Project | Chart | Function | Tags |
| --- | --- | --- | --- |
| [Pangolin](https://pangolin.net/) | [0.4.0](pangolin.json) | Give authorized users access to private services through a secure gateway. | private-access, tunnels |

## Observability

| Project | Chart | Function | Tags |
| --- | --- | --- | --- |
| [Grafana Loki](https://grafana.com/oss/loki/) | [22.4.0](loki.json) | Store and query logs using labels and LogQL. | logs, grafana |
| [Grafana Mimir](https://grafana.com/oss/mimir/) | [6.2.3](mimir-distributed.json) | Store and query Prometheus metrics for multiple tenants. | metrics, grafana |
| [Grafana Pyroscope](https://grafana.com/oss/pyroscope/) | [2.5.1](pyroscope.json) | Track CPU and memory usage by function over time. | profiles, grafana |
| [Grafana Tempo](https://grafana.com/oss/tempo/) | [3.2.2](tempo.json) | Store distributed traces and retrieve them by trace ID. | tracing, grafana |
| [Graylog](https://graylog.org/) | [2.1.1](graylog.json) | Search and analyze logs from servers and applications. | logs, search |
| [Jaeger](https://www.jaegertracing.io/) | [4.21.0](jaeger.json) | Follow a request across services with distributed traces. | tracing, telemetry |
| [VictoriaTraces](https://docs.victoriametrics.com/victoriatraces/) | [0.1.13](victoria-traces-single.json) | Store and search traces with a single VictoriaTraces server. | tracing, telemetry |

## Productivity

| Project | Chart | Function | Tags |
| --- | --- | --- | --- |
| [InvenTree](https://inventree.org/) | [0.4.44](inventree.json) | Track parts, stock levels and bills of materials. | inventory, parts |
| [Karakeep](https://karakeep.com/) | [0.36.0](karakeep.json) | Save links and notes in a searchable personal library. | bookmarks, search |
| [OliveTin](https://www.olivetin.app/) | [4.0.0](olivetin.json) | Run predefined tasks from buttons in a browser. | automation, home-lab |
| [OpenProject](https://www.openproject.org/) | [15.0.4](openproject.json) | Plan projects with work packages, boards and timelines. | planning, team |
| [Penpot](https://penpot.app/) | [1.17.0](penpot.json) | Design interfaces and share interactive prototypes with collaborators. | design, team |
| [Zammad](https://zammad.org/) | [20.0.2](zammad.json) | Manage customer requests in a shared ticket queue. | support, team |

## Security

| Project | Chart | Function | Tags |
| --- | --- | --- | --- |
| [HashiCorp Vault](https://developer.hashicorp.com/vault/) | [0.35.0](vault.json) | Manage application secrets and issue temporary credentials. | secrets, identity |
| [OpenBao](https://openbao.org/) | [0.30.9](openbao.json) | Store secrets and control access with policies. | secrets, identity |
| [OpenFGA](https://openfga.dev/) | [0.4.4](openfga.json) | Check access to resources using relationships between users and objects. | authorization, api |
| [Trivy](https://trivy.dev/) | [0.29.0](trivy.json) | Check container images and dependencies for known vulnerabilities. | scanning, containers |
| [ZITADEL](https://zitadel.com/) | [10.5.0](zitadel.json) | Provide single sign-on and manage identities for web applications. | oidc, sso |

## Storage

| Project | Chart | Function | Tags |
| --- | --- | --- | --- |
| [Arkeep](https://arkeep.io/) | [0.13.2](arkeep.json) | Manage backup jobs for self-hosted services from one dashboard. | backups, home-lab |
| [Nextcloud](https://nextcloud.com/) | [9.4.6](nextcloud.json) | Sync files across devices and share folders with other people. | files, collaboration |
| [SFTPGo](https://sftpgo.com/) | [0.49.0](sftpgo.json) | Transfer files over SFTP or a web client with per-user access controls. | sftp, files |

## Supporting components

| Project | Chart | Function | Tags |
| --- | --- | --- | --- |
| [Argo Workflows](https://argo-workflows.readthedocs.io/) | [2.0.22](argo-workflows.json) | Coordinate container tasks as Kubernetes workflows. | workflows, kubernetes |
| [Blackbox Exporter](https://github.com/prometheus/blackbox_exporter/) | [12.1.1](prometheus-blackbox-exporter.json) | Probe services from outside the monitored process. | prometheus, probes |
| [Consul](https://developer.hashicorp.com/consul/) | [2.1.1](consul.json) | Register services and look up healthy endpoints. | discovery, networking |
| [Error Pages](https://github.com/tarampampam/error-pages/) | [4.2.8](error-pages.json) | Serve custom error pages behind a reverse proxy. | http, networking |
| [Fluent Bit](https://fluentbit.io/) | [0.59.0](fluent-bit.json) | Route logs and metrics with a lightweight collector. | logs, telemetry |
| [Fluentd](https://www.fluentd.org/) | [0.6.0](fluentd.json) | Collect and transform logs before routing them to storage. | logs, telemetry |
| [GitLab Runner](https://docs.gitlab.com/runner/) | [0.96.0](gitlab-runner.json) | Run pipeline jobs from a GitLab instance. | ci, developer |
| [Grafana Alloy](https://grafana.com/oss/alloy/) | [1.17.0](alloy.json) | Collect metrics, logs and traces for remote analysis. | telemetry, grafana |
| [JSON Exporter](https://github.com/prometheus-community/json_exporter/) | [0.20.2](prometheus-json-exporter.json) | Expose selected JSON fields as Prometheus metrics. | prometheus, json |
| [OAuth2 Proxy](https://oauth2-proxy.github.io/oauth2-proxy/) | [10.7.4](oauth2-proxy.json) | Require sign-in before forwarding requests to an application. | oidc, security |
| [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) | [0.185.0](opentelemetry-collector.json) | Receive, process and export application telemetry. | telemetry, tracing |
| [Pushgateway](https://github.com/prometheus/pushgateway/) | [3.11.2](prometheus-pushgateway.json) | Retain metrics from short-lived jobs for Prometheus scrapes. | prometheus, metrics |
| [SNMP Exporter](https://github.com/prometheus/snmp_exporter/) | [9.22.0](prometheus-snmp-exporter.json) | Collect network device metrics using SNMP. | prometheus, snmp |
| [Telegraf](https://www.influxdata.com/time-series-platform/telegraf/) | [1.8.80](telegraf.json) | Collect and forward measurements from devices and services. | metrics, iot |
| [Vector](https://vector.dev/) | [0.64.0](vector.json) | Transform and route telemetry between services. | logs, telemetry |
