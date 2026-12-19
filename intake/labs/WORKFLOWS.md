# Marketplace browser verification

## Managed Preview 5 installation checks

**19 December 2026 UTC.** The deployed, isolated Cluster Desk host accepted 12 signed Preview apps on both Kubelab architectures through Chrome. All 12 AMD64 and 11 ARM64 checks passed through Installed and Apps after reload. Open WebUI on ARM64 remained in startup and the run stopped on controller instability. The original shared console and Pi5 were outside this run. The [lab matrix](README.md) tracks CLI evidence separately. Its final column reserves full acceptance for the complete workflow below, including launch, data recovery and applicable user tasks.

| Application | Chart | ARM64 | AMD64 | Additional checks |
| --- | --- | --- | --- | --- |
| EMQX | 6.3.3 | Ready | Ready | MQTT login, denial and retained message |
| Grafana | 15.4.0 | Ready | Ready | Generated credentials, admin login and dashboard write/read |
| Headlamp | 0.46.0 | Ready | Ready | HTTP health only |
| Jellyfin | 3.7.0 | Ready | Ready | Two health checks 10 seconds apart, zero restarts |
| Open WebUI | 19.0.0 | Paused | Ready | AMD64 private page reloaded. ARM64 stopped before readiness |
| Renovate | 47.31.1 | Suspended | Suspended | No scheduled execution or repository access |
| RustFS | 1.0.7 | Ready | Ready | S3 object write/read, checksum and anonymous denial |
| Seerr | 3.11.1 | Ready | Ready | YAML claim validation and HTTP settings. ARM64 private page reloaded |
| Stirling PDF | 4.1.0 | Ready | Ready | HTTP health passed. PDF rotation needs authentication on both targets |
| Valkey | 1.1.1 | Ready | Ready | Authenticated read/write, key and command restrictions |
| VictoriaLogs | 0.13.15 | Ready | Ready | Wrote and queried a synthetic log entry |
| VictoriaMetrics | 0.53.0 | Ready | Ready | Wrote and queried a synthetic metric |

Cluster Desk builds `452072b` and `13efe4f` used the verified revision 5 cache, managed certificate authentication, namespace-specific approvals and real native K3s Helm delivery. The host repo records confirmations, package and values digests, workload checks, retained claim counts and cleanup in `docs/development/app-marketplace/installer-review/evidence/managed-preview-5.json`. Only Grafana used guided Secret and claim creation. Other required resources were disposable prerequisites. The two extra Grafana and VictoriaLogs checks are repeat installations. Independent client tests used private port forwarding. No new HTTPS routes were published. Plex remains pending and automatic upgrades remain disabled.

## Earlier local installer results · 19 December 2026 UTC

Chromium used the production frontend and a local isolated Cluster Desk server with real K3s clusters. The server used temporary signed approvals. Apps and Installed showed each accepted operation. CLI-created prerequisites are separate from installer capabilities. Deployed console permissions, launcher routes and functional qualification remain open. The application repo holds the original receipts and retests under `docs/development/app-marketplace/installer-review/evidence/browser-*.json`.

| Application | Chart | Kubelab ARM64 | Kubelab AMD64 | Pi5 ARM64 | Check |
| --- | --- | --- | --- | --- | --- |
| EMQX | 6.3.3 | Ready | Ready | Paused | Broker and discovery endpoints. MQTT login pending |
| Grafana | 15.4.0 | Ready | Ready | Paused | Browser generated immutable credentials and provisioned 2 GiB. Admin login and HTTP health passed |
| Headlamp | 0.46.0 | Ready | Ready | Ready | HTTP health, no storage |
| Jellyfin | 3.7.0 | Candidate only | Both passed | Paused | Preview failed on ARM64. Non-root candidate passed twice at /health on each Kubelab architecture |
| Open WebUI | 19.0.0 | Ready | Ready | Paused | Offline profile, HTTP health |
| Renovate | 47.31.1 | Suspended | Suspended | No confirmation | Suspended CronJob. No repository access or execution |
| RustFS | 1.0.7 | Ready | Ready | Paused | Two claims and HTTP readiness. S3 authentication pending |
| Seerr | 3.11.1 | Ready | Ready | Ready | Actual settings mount and HTTP response. Kubelab ARM64 also exercised a YAML claim change |
| Stirling PDF | 4.1.0 | Ready | Ready | Paused | HTTP health. Document conversion pending |
| Valkey | 1.1.1 | Ready | Ready | Paused | Authenticated readiness and owned TCP endpoints. Independent client pending |
| VictoriaLogs | 0.13.15 | Ready | Ready | Ready | HTTP health |
| VictoriaMetrics | 0.53.0 | Ready | Ready | Hold | HTTP health passed. Pi5 controllers restarted during cleanup |
| Plex | Pending | Blocked | Blocked | Blocked | No account claim or playback |

Kubelab’s ten storage-dependent profiles passed on a temporary AMD64 SSD class. All claims, volumes and the class were cleaned up. Existing storage defaults were preserved. Pi5’s new volumes used NVMe. Keep Pi5 paused after controller lease failures during VictoriaMetrics cleanup. Monitor all six affected deployments with `scripts/lab_storage.py` through cleanup and cooldown. K3s remains on microSD. Seven subsequent read-only checks from 07:15:41 to 07:18:48 UTC found all eight controller pods ready with unchanged UIDs and restart counts. This verifies recovery at idle. Testing remains paused. No installed upgrade or catalog publication was triggered.

### Reproduce the Jellyfin candidate

Apply [the lab patch](jellyfin-nonroot.patch) only in a disposable copy of the catalog at `422b5fe`. Add the verified archive from the chart lock as `applications/jellyfin/chart.tgz` in that copy. Run `deskapp application pack applications/jellyfin jellyfin-lab.json` with the locked Helm version. Expect SHA-256 `06a51f15443d3ecddc5aa8e5a172d1ff9285b89702f76606e64845a267b4a818`. Keep the output separate from Preview. Never reuse the current package’s approval for these changed values.

Use fresh 4 GiB settings and read-only media claims. The dedicated non-root UID avoids sharing the original user’s inotify budget. A formatted 2 GiB settings claim provided only 1.9 GiB free. Verify at least 2 GiB free and suitable permissions before considering existing data. The candidate returned HTTP 200 and Healthy twice ten seconds apart on each architecture with no restarts. Pi5 remains untested for this candidate.

## Isolated Seerr pilot

Seerr chart 3.11.1, application v3.5.2. Archive `sha256:1cb1afb188503bcbbd453f7f2b982b65cd6813c5bd5d97ef3f595d0e9bb643fc`. See the [isolated test server](https://github.com/zoom-jaredallen/cluster-desk/blob/63d5840/internal/app/application_install_live_test.go) and [browser actions](https://github.com/zoom-jaredallen/cluster-desk/blob/63d5840/web/tests/market-native.mjs).

| Check | Kubelab ARM64 | Kubelab AMD64 | Pi5 ARM64 |
| --- | --- | --- | --- |
| Signed test catalog, review and confirmation with native K3s Helm | Passed | Passed | Passed |
| Install with a pre-created delayed-binding claim and simulated browser claim list | Passed | Passed | Passed |
| Real browser claim list, NVMe storage and mapped YAML edit | Passed | Unverified | Paused |
| Browser inventory after refresh, same operation and namespace | Passed | Unverified | Paused |
| Service check via port forward | Passed | Passed | Passed |
| Browser Open through the deployed host and real route | Unverified | Unverified | Unverified |

For the revised Kubelab ARM64 run, the harness created the namespace, policy and two empty NVMe-backed claims. The browser read real claim identities from Cluster Desk. It chose `draft`, rejected a locked replica override and a missing volume, then changed the chart's `config.persistence.existingClaim` to `settings` through YAML. The guided form selected the matching UID. The confirmation carried the reviewed claim name and UID. Repeated confirmation returned the same operation and owner. The live pod mounted only `settings`. The app API responded and the fixture was removed.

The isolated server used its own signing and approval material and a disposable journal. The browser used a local test session. The launcher address list was empty by design. No test account, credential, personal media or production data was required. These checks cover claim reuse, editing one mapped field and private access. They cannot establish provisioning, credential generation, replica scaling or a usable browser destination.

## Acceptance on a deployed host

For every chart, profile and target, record the host revision, catalog pin, effective values digest, timestamps, prerequisite owner, applicable steps, observed results and cleanup. Keep simulations and external preparation visible. Record why a step does not apply. Missing evidence leaves the workflow unverified.

| User action | Evidence required |
| --- | --- |
| Find and configure | Real login, signed catalog, expected namespace, compatible stable version and architecture |
| Prepare credentials | Generate when offered, reuse independently, check references and application authentication, verify redaction and retry without rotation |
| Choose storage | Check default and alternate StorageClass, size, access mode, binding, mounted PV and retained data after restart |
| Configure replicas | Verify supported non-default count and readiness, or prove an unsafe choice is rejected and document the fixed limit |
| Edit values | Change a supported field in the form and YAML, reject an invalid path, compare review and read-only preview against the live objects |
| Install and return | Confirm through the console, check one owner, Installed and Apps across scopes, reload and verify the entry again |
| Use and recover | Open the real private browser route or exercise the native protocol, perform a useful task, test a recoverable failure and account for retained data |

See the [host verification guide](https://github.com/zoom-jaredallen/cluster-desk/blob/63d5840/docs/development/app-marketplace/helm-compatibility.md#test-the-installed-product). Plex stays pending. No browser test should enable automatic upgrades.
