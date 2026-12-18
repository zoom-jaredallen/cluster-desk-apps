# Helm chart intake

**18 December 2026 · 71 application charts across 12 categories · 15 supporting charts**

The immutable source records retain their intake state. [16 native trials](../native/README.md) and the [remaining 55 applications](../native/QUEUE.md) are tracked separately. Only separately signed [Preview decisions](../../preview/offers.json) can reach Marketplace. Nothing here grants installation, triggers a test cluster or upgrades an installed release. The [existing trials](../next-ten/README.md) remain a separate workstream.

[Browse by category](CATALOG.md) or search the chart names, descriptions and tags from the repository root.

```sh
python3 -B scripts/helm_intake.py --category ai
python3 -B scripts/helm_intake.py --query sql
python3 -B scripts/helm_intake.py --category developer --query git
```

## What passed

- Each entry links to the project and an upstream repository index or a versioned [Artifact Hub](https://artifacthub.io/docs/topics/repositories/) record marked official under a verified publisher. Include project-designated maintainers such as Grafana Community. A stable chart version published within 180 days of the snapshot is a maintenance signal. It gives no assurance about the support lifetime of every bundled image.
- Verify the chart archive against its index or OCI chart layer. Match the name, version and declared application version. Keep OCI manifest and archive digests separate. vLLM declares no application version, so the CPU image is specified in the fixture.
- Render the reviewed archive with Helm 3.19.0, Kubernetes 1.34 capabilities, the chart ID as release and namespace, CRDs included and Helm test hooks excluded. Keep schema validation enabled. The records capture a resource inventory and exact rendered container references, including init containers. Store no rendered secrets. The small values overrides are inputs for discovery only.
- For each image, match the immutable registry index to its Linux AMD64 and ARM64 child manifests and check each image configuration. The 177 image references resolve to 172 distinct pinned references. A tag in the rendered chart can still move. Use the recorded digest during qualification and stop on drift. Dynamically launched jobs, notebook servers, plugins, operator-created workloads and model downloads require separate review.
- Count the standard Nextcloud chart as an alternative packaging route for the existing Nextcloud AIO project. Count the 15 supporting charts separately. These figures measure charts and do not increase the qualified application count.

## Latest intake

[Ten additional candidates](../native/QUEUE.md#latest-intake) cover fitness, translation, network inventory, development, monitoring, data catalogs and messaging. Each record includes the official chart source, project site, Helm values, image pins for both platforms and a task for native testing. These ten have static checks only. Follow the [application tracker](../STATUS.md) for per-architecture results.

## First native test groups

| Group | Start with | Main question |
| --- | --- | --- |
| Private services | SFTPGo, Forgejo, InfluxDB 3 Core, SurrealDB, OliveTin | Can a single image, restricted account and private Service deliver the task with durable state? Disable arbitrary commands and host mounts for OliveTin. |
| Daily use | Nextcloud, Karakeep, InvenTree, Penpot, OpenProject | Can the chart's supported storage and database options survive restart and restore? Test first sign-in, attachment recovery and tenant isolation. |
| Data and development | Neo4j, OpenSearch, Milvus, Jenkins, Harbor | Check memory, CPU features, storage, TLS and the permissions needed by helpers or build agents. |
| AI | vLLM, JupyterHub, Langfuse | Pin model artifacts and dynamically launched images. Check CPU instruction sets and memory independently on both machines. Langfuse needs a separate ClickHouse endpoint in this render. |
| Broader permissions | Loki, Prometheus, SonarQube, Kestra, network gateways, collectors | Review cluster-wide RBAC, host access, webhooks, jobs and external listeners. Keep unsupported privileges blocked. |

Use the task in each record as the acceptance check. Start from the upstream chart, prefer built-in storage and database options where suitable and keep version-specific changes minimal. Resolve secret references, protect initial access, review service accounts, plan retained volumes and disable unintended routes before installation. Some chart defaults expose a service, use temporary storage or create credentials. **Do not deploy these fixtures directly.**

Test private install, an unauthorized request, the task, restart, an explicit version change, rollback, restore and cleanup on both native architectures. Confirm managed Open after a refresh. Verify chart and logo rights before shipping assets. Follow [candidate review](../../CONTRIBUTING.md) and [qualification](../../QUALIFICATION.md). Move the record out of this index when it becomes a recipe and regenerate the browse list and digest. Enrollment requires a separate Preview decision. No automatic upgrades.

## Reproduce the checks

Run `make validate` for offline metadata checks. For deeper inspection provide upstream archives as `<id>.tgz` and raw registry index, manifest and config responses as `<sha256 hex>.json`. Use the exact recorded digest for every download. The optional checks require Helm 3.19.0 and PyYAML 6. No chart archives, executable layers or signing keys belong in this folder.

```sh
python3 -B scripts/helm_intake.py --archives "$ARCHIVES" --blobs "$BLOBS"
```

After reviewing changes, run `python3 -B scripts/helm_intake.py --update` and inspect the resulting Git diff. Advance the snapshot date only after refreshing the evidence for every entry. The index in [catalog.yaml](../../catalog.yaml) pins the canonical JSON record digests. The digest detects changes during review. It does not authenticate a publisher. Review upstream ownership, maintenance, versions and profile differences again when refreshing a record. The chart source and publisher links are evidence for reviewers. The validator never downloads from contributed URLs.

## Deferred examples

- n8n has duplicate JSON keys in a values schema. Nautobot references an external schema. Recheck a corrected upstream chart before enrollment.
- Opik renders an additional image in a custom resource. Account for operator-created workloads before qualifying it.
- Community-only charts and releases missing either native platform stay outside this batch. Plex retains its existing pending decision.
