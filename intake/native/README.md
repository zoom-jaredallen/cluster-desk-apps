# Native Helm trials · 18 December 2026

**16 applications ran on both ARM64 and AMD64 in Kubelab.** The [other 45](QUEUE.md) have static checks only. The 15 supporting charts have a separate review path. None of this batch is signed for installation. [Preview](../../preview/offers.json) is unchanged. Plex stays pending and automatic upgrades stay off.

## Results and limits

Each link opens the exact values, chart pins and per-architecture observations. The chart versions below use the same pinned application image throughout a trial. A successful chart transition says nothing about migrating data between application versions.

| Application | Task verified on each architecture | Remaining limitation |
| --- | --- | --- |
| [Forgejo](forgejo.json) | Pushed a private commit over HTTPS, cloned the matching commit and file and denied anonymous repository access. | SQLite, a disposable TLS certificate and a referenced admin Secret. Readiness needs HTTPS. The SSH Service remains even with both SSH listeners off. Review trusted access before exposure. |
| [SFTPGo](sftpgo.json) | Transferred a file, read back the same bytes, checked host key continuity and rejected a second user's access. The admin API refused anonymous access. | Plan host key custody and a private TCP endpoint. Browser access alone cannot test SFTP. |
| [InfluxDB 3 Core](influxdb3-core.json) | Wrote two values and recovered count 2 and mean 5 via SQL. Anonymous queries failed. | Local file storage only. See the recovery failure below. |
| [SurrealDB](surrealdb.json) | Traversed a stored relationship. Anonymous access and the other namespace returned no protected data. | Single RocksDB instance. Verify scoped non-admin access and backup export. |
| [OliveTin](olivetin.json) | Ran a fixed echo action. Invalid input and an unknown action failed. | No host mounts or interpolated commands. Private, unauthenticated, stateless fixture. Require access control before opening it. |
| [Grafana Loki](loki.json) | Recovered a labeled log entry. A query without a tenant header failed. | One replica with file storage. A tenant header alone does not authenticate the caller. |
| [Grafana Tempo](tempo.json) | Retrieved the same two-span trace by ID after OTLP ingestion and restore. | Explicit local storage required here. The initial default storage selection failed to mount on AMD64. |
| [VictoriaTraces](victoria-traces-single.json) | Found both OTLP spans through the query API after indexing and recovery. | Allow time for visibility. Review authentication and retention. |
| [Mercure](mercure.json) | Delivered a private event to a signed subscriber, denied an unrelated topic and rejected anonymous publishing. | Use separate publisher and subscriber keys. Confirm replay of earlier events and browser origins. |
| [LibreDB Studio](libredb-studio.json) | Anonymous SQL failed. An authenticated SQLite query returned the expected constant without echoing the password. | The database was in memory. Saved connection credential handling still needs a separate test. |
| [HashiCorp Vault](vault.json) and [OpenBao](openbao.json) | Initialized, unsealed, read a persisted value with a narrow policy, denied a second path and denied the token after revocation. | Disposable single-share bootstrap. The trial allows sealed readiness during setup. Production needs secure key custody and readiness after unseal. |
| [OpenFGA](openfga.json) | Granted, checked and revoked a relation using pre-shared authentication. | Repeated in memory. No durable authorization store tested. |
| [Cloudprober](cloudprober.json) | Metrics distinguished a responding local endpoint from a refused connection. | A refusal does not establish timeout behavior. Add a controlled delayed target. |
| [Jaeger](jaeger.json) | Sent an OTLP parent and child and queried the trace after each transition. | Re-ingested into memory. No retention across restarts claimed. |
| [MockServer](mockserver.json) | A matched request returned the expected body and an unmatched request returned 404 with the local service Host header. | The forwarded port as Host triggered a proxy attempt and 502. Keep egress isolated and review proxy behavior. Use ClusterIP and a private empty configuration. |

### InfluxDB recovery boundary

Chart 0.2.0 required an explicit upgrade acknowledgement. Only the disposable 3.12.3 installation received that acknowledgement. It is absent from the reusable profile. A restored copy worked under a new workload name with the original node ID. Chart 0.1.1 derived identity from the pod name and the same token returned HTTP 401 on that renamed copy. Returning to the current chart recovered access. The recorded 0.2.0 → 0.1.1 → 0.2.0 cycle used the original name and volume, with the data directory set explicitly for 0.1.1. Preserve node identity and block renamed rollback until tested.

## How to interpret the evidence

1. Verify the upstream chart archive and the referenced image index, child manifests and configurations. The [preflight](preflight.lock) compares the intake values with Kubernetes 1.36.3 using Helm 3.19.0. This complements the 1.34.0 [source checks](../helm/README.md).
2. Render the intake values twice and simulate an upgrade render. Eighteen charts varied between the two runs, including ZITADEL. ZITADEL originally selected a kubectl helper by cluster version. The registry had no alpine/k8s 1.36.3 tag. The lab profile now pins the 1.36.8 index and verifies both Linux variants. Thanos now omits its optional PrometheusRule because the lab lacks that API. Both fixes use upstream values. Verify helper compatibility separately for other Kubernetes versions. Forgejo requires existing credentials and InfluxDB requires an upgrade decision. Equal resource inventories do not establish identical manifests or upgrade safety.
3. For the selected trials, install unmodified upstream archives with reviewed overrides through K3s HelmChart on native workers in separate temporary namespaces. Use private Services, tokenless accounts, restricted network policies, loopback port forwards, disposable credentials and bounded resources. The lab alone supplied placement, tolerations and fixture inputs. The stored values omit placement and are unsuitable for direct deployment.
4. Check image and native architecture, run the task, replace the pod and repeat, change the CPU request from 100m to 110m and revert it. Stop writers and remove the chart. For the 11 volume-backed profiles, copy data to fresh local claims and verify the new bindings before repeating the task. Reinstall the other five from empty state. Application-specific limits above still apply.
5. Manually deploy the prior chart and return to the current chart. Check the Helm release versions, fresh pods and task results. Audit the final image, service type and identity. Remove the chart, isolated namespace and test volumes. No changes to installed user applications are involved.
6. Before enrollment, resolve the remaining limitations, review redistribution and icons, package and sign the exact inputs and complete [qualification](../../QUALIFICATION.md), including managed installation, direct access and refresh where applicable. These observations are unsigned and do not confer installation authority.

## Offline verification

Run from the repository root. Supply local archives named by application ID with the .tgz extension. Use all 76 sources for the intake check, 61 app archives for preflight and the matching previous chart for each trial. Supply the registry metadata described in the [intake guide](../helm/README.md).

```sh
make validate
python3 -B scripts/helm_intake.py --archives "$ARCHIVES" --blobs "$BLOBS"
python3 -B scripts/native_trials.py --preflight "$ARCHIVES" --archives "$ARCHIVES" --previous "$PREVIOUS"
```

CI checks the canonical JSON digests in [trials.lock](trials.lock), both platform records, ordered phases, image pins and distinct pod identities. Offline rendering also checks the portable profile against both archives, with Helm test hooks excluded. These checks cannot reproduce live task results. Refresh observations only from a new isolated run and review any lock change separately.
