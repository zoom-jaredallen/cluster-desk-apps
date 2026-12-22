# Cluster Desk Marketplace

Cluster Desk hosts subscribe to the [signed Preview catalog](https://github.com/zoom-jaredallen/cluster-desk-apps/pkgs/container/cluster-desk-apps) by default from RC68. [Preview revision 6](https://github.com/zoom-jaredallen/cluster-desk-apps/actions/runs/50955941254) includes signed icons for all 13 listings. Grafana and Plex use alternative symbols. Twelve have native profiles. Plex is pending. The 14 source recipes include Homarr, which remains outside Preview. A listing never grants access to a cluster. Stable publication and automatic upgrades are disabled.

Jellyfin package 1.0.2 keeps the official 3.7.0 chart and pinned image. It runs as UID and GID 16542 with a matching filesystem group. Use a writable settings claim of at least 4 GiB with at least 2 GiB free and a separate read-only media claim. For existing data, verify permissions and backups first. Existing installations and their approvals stay unchanged.

The [application tracker](intake/STATUS.md) covers **100 distinct projects**. It separates AMD64 and ARM64 lab results from published Preview qualification. Twenty-four projects have lab trials only. Twelve have signed Preview profiles. The other 64 await complete trials.

The [Helm compatibility report](intake/labs/CHARTS.md) groups chart review needs by version. The [Pi5 and Kubelab test matrix](intake/labs/README.md) distinguishes live Helm installs, modified test workloads and server-side dry runs for all 100 projects. [Test notes](intake/labs/METHOD.md) describe what each check proves. The [compatibility issue log](intake/labs/COMPATIBILITY.md) tracks failures, workarounds and retest criteria.

Browse [71 application charts in 12 categories](intake/helm/CATALOG.md) and 15 supporting charts. [16 applications completed native trials](intake/native/README.md) on ARM64 and AMD64. [55 await native trials](intake/native/QUEUE.md). These charts remain outside signed Preview.

See the [ten new application trials](intake/next-ten/README.md) for native ARM64 and AMD64 results, and [catalog artwork](preview/icons/README.md) for reviewed image sources. These records do not change the signed catalog.

## Refresh the application tracker

Run `python3 -B scripts/app_status.py --update` after updating trial evidence. Use `--json` for a machine-readable inventory. Candidate CI checks that the committed table matches the recorded evidence. The signed package version takes priority over a newer recipe or chart under review.

After publication, the Helm workflow returns a `marketplace-app-status` artifact with the report, JSON inventory and receipt. The committed tracker stays at its recorded revision until refreshed. To verify a downloaded signed snapshot, run `python3 -B scripts/app_status.py --snapshot /path/to/preview.json` with the publisher's Python dependencies. To refresh the receipt and table together, add `--update` and review both changes. The receipt is an unsigned summary of the verified snapshot. It cannot authorize installation.

## Promote an application

1. Review the source, rights to redistribute chart contents, template, locked images, approved inputs and evidence. Reproduce the package with the pinned kit. Its digest must match `packages.lock`. Add the exact package under `preview/packages/` and its presentation and decision to [offers.json](preview/offers.json). Keep private credentials, real volumes, local keys and cluster identities out of Git.
2. Use `pending` with a short blocker for an unavailable app, `local` for an app that requires exact site qualification or `withdrawn` to remove it. Twelve apps have a `preview` native test profile. Plex must remain pending. Any broader profile needs a reviewed change to both the policy and the native task.
3. Run candidate checks on a review branch. After merging a decision to main, the [workflow](.github/workflows/helm-watch.yml) evaluates the catalog. A normal manual dispatch can retry from a clean first attempt. A rehearsal never signs. Scheduled checks run daily at 02:17 UTC.
4. For eligible minor and patch updates the job checks immutable sources, identical chart contents except version, locked images, deterministic rendering and matching resource scope. Both native jobs must pass against the same input fingerprint. Native candidates use the K3s Helm controller, including charts distributed over OCI. Assembly reconstructs the packages independently and compares the previous signed revision. Missing evidence, changed dependencies, scope drift, a major change or a different image requires review. A no-op issues no new revision.
5. Only the publisher job can access the main-only environment and the Preview key. It verifies its signature against [preview.pub](preview.pub), writes the revision to GHCR, verifies the layer digest and moves the Preview channel. It holds no cluster credentials. Hosts verify the artifact on startup and every six hours. They make their own authorization, storage and admission decisions.

## Native Preview qualification

[The first run](https://github.com/zoom-jaredallen/cluster-desk-apps/actions/runs/50024697797) qualified Headlamp, Jellyfin and Stirling PDF. [The second run](https://github.com/zoom-jaredallen/cluster-desk-apps/actions/runs/50031833391) passed all 14 additional native Linux jobs on disposable AMD64 and ARM64 runners.

The [native Seerr rehearsal](https://github.com/zoom-jaredallen/cluster-desk-apps/actions/runs/50173362233) passed on [ARM64](https://github.com/zoom-jaredallen/cluster-desk-apps/actions/runs/50173362233/job/154727154622) and [AMD64](https://github.com/zoom-jaredallen/cluster-desk-apps/actions/runs/50173362233/job/154727154748) without Flux. The [candidate build](https://github.com/zoom-jaredallen/cluster-desk-apps/actions/runs/50173363803) reproduced package 1.0.1 with digest `sha256:70ed2d51d48124d73ae09dd9f50699f4e7a2e63eefaa12907921c2f9c2abf79d`. The chart and application image are unchanged from package 1.0.0. That earlier package used Flux. The rehearsal did not publish a Preview revision or modify installations.

| Application | Pinned chart | Test in each environment |
| --- | --- | --- |
| EMQX | 6.3.3 | Deny anonymous and incorrect logins. Publish and retrieve a retained MQTT message. |
| Open WebUI | 19.0.0 | Check the health endpoint in offline mode and verify a marker on the data volume. |
| Renovate | 47.31.1 | Keep the schedule suspended. Run a bounded local dry run with egress denied and verify the Git fixture stays unchanged. |
| RustFS | 1.0.7 | Write a signed S3 object, reject anonymous access and verify its SHA-256 digest on readback. |
| Seerr | 3.11.1 | Verify the official OCI digest and submit the archive to native K3s Helm. Read public settings and verify a marker on the configuration volume. |
| Valkey | 1.1.1 | Require authentication, deny unauthorized keys and deletion, and retrieve an allowed key. |
| VictoriaMetrics Single | 0.53.0 | Import a sample, then query its value without using the query cache. |

The tests exercise three Helm revisions, a restart for long-running workloads and controller removal. Existing claims must survive until namespace cleanup. The K3s rehearsal alternates the unmodified archive with a disposable repack that changes only a comment in Chart.yaml. A later update must exercise the original and proposed releases on both architectures before signing. These checks cover the listed tasks only. They do not establish full application recovery or Stable eligibility.

Use `rehearse=true` and `profile=seerr` to run just this app without publishing. On main, `enroll=true` runs pinned profiles. A controller change or the Jellyfin non-root transition additionally requires an explicit profile, matching old and new digests in [the transition record](preview/transitions.json), a new package version, and both native jobs. The prior package stays in signed history. No installed release changes ownership. Ordinary scans compare upstream releases. A newer Renovate chart that changes the application version or defaults stays in review. The comparison verifies both Valkey ConfigMap checksums independently before comparing their contents. Secret values exist only on disposable runners. The public profiles contain references to synthetic resource names.

## Verify and recover

The OCI repository is `ghcr.io/zoom-jaredallen/cluster-desk-apps`. [Revision 1](https://github.com/zoom-jaredallen/cluster-desk-apps/actions/runs/50024697797) used manifest `sha256:6d345aee82de4dad2ace2520aa3115e21b93f494c7f704566073e56f872d5ac5`. With ORAS 1.3.0 and jq installed, run the following in a clean checkout. The pinned trust anchor must come from an independently trusted revision.

```sh
export RUNNER_TEMP="$(mktemp -d)" BOOTSTRAP=false JOBS='[]'
python3 -m venv "$RUNNER_TEMP/py"
"$RUNNER_TEMP/py/bin/python" -m pip install --only-binary=:all: cryptography==46.0.5
scripts/registry.sh pull
"$RUNNER_TEMP/py/bin/python" scripts/preview.py build
```

The reader checks the previous signature before comparing it with the local decisions. Never replace the verification key with one supplied by the registry. Recover by publishing corrected decisions under a higher revision. Withdraw local approvals immediately if an offline consumer could retain an affected version. Freeze publishing on key compromise and rotate the host trust anchor separately. The stable 20-app gate remains independent.

## Application candidates

| Application | Private review scope | What still needs proof |
| --- | --- | --- |
| [Stirling PDF](applications/stirling-pdf/README.md) | Dedicated tokenless Pod with persistent settings | Temporary file expiry and production delivery on both architectures |
| [Jellyfin](applications/jellyfin/README.md) | Offline rendering with writable configuration and read-only media | Direct play, restart and restore on both architectures |
| [Homarr](applications/homarr/README.md) | Pending outside the pilot. Chart-managed database and an existing encryption Secret | Claim ownership, account restrictions and paired recovery |
| [Plex](applications/plex/README.md) | StatefulSet with writable configuration and read-only media | Private setup and playback after restart |
| [Headlamp](applications/headlamp/README.md) | Private dashboard with no automatic token or cluster binding | Restricted sign-in, namespace denial and logout |
| [Seerr](applications/seerr/README.md) | Native K3s Helm with the official OCI chart and an existing settings claim | Media integration, request approval and recovery |
| [VictoriaMetrics](applications/victoria-metrics-single/README.md) | Single server with an existing data claim and a vendored template library | Restrict access and verify durable ingestion and restore |
| [Open WebUI](applications/open-webui/README.md) | One dedicated volume for the initializer and chat data, bundled applications disabled | Private model integration, session key continuity and chat recovery |
| [Valkey](applications/valkey/README.md) | Private authenticated TCP, append-only log, restricted key prefix | Credential rotation and independent recovery evidence |
| [RustFS](applications/rustfs/README.md) | Signed S3 requests, dedicated data and log volumes | Recheck console isolation, rotation and recovery |
| [Renovate](applications/renovate/README.md) | Suspended schedule and an existing configuration Secret | Scheduled dry run with limited repository credentials and independent zero-write verification |
| [EMQX](applications/emqx/README.md) | Single MQTT broker, two private Services, dedicated account and separate dashboard and MQTT Secrets | Credential rotation, access isolation and independent storage restore |
| [Grafana](applications/grafana/README.md) | Dedicated dashboard storage and an administrator Secret | Private browser route and live data source recovery |
| [VictoriaLogs](applications/victoria-logs-single/README.md) | Single-server log ingestion and querying | Managed access and recovery with retained logs |

## Screening and native checks

[Screening inventory](screening.json) records 20 application projects across 21 charts. Beszel uses two charts. Homarr is on hold. Operators and the built-in controllers are outside this count. Each record identifies the intended first task, project source, archive hash and image index observations from a sample render. The observations cover the sampled options only. Seventeen HTTP archives matched indexed digests. The four OCI records include registry manifest pins and independently compared archive bytes for [Seerr](https://docs.seerr.dev/getting-started/kubernetes/), [Beszel Hub](https://github.com/henrygd/beszel/blob/main/supplemental/helm/beszel-hub/README.md), [Beszel Agent](https://github.com/henrygd/beszel/blob/main/supplemental/helm/beszel-agent/README.md) and [Immich](https://github.com/immich-app/immich-charts/blob/main/README.md). Dates in this inventory use UTC. Recheck maintenance, provenance, helper images and runtime downloads before promotion.

Run `python3 scripts/screening.py` for counts. The candidate-only format has no stable channel. An offline [qualification check](QUALIFICATION.md) can verify separately signed evidence. With no evidence, `python3 scripts/screening.py --require-qualified` rejects promotion. A successful render alone contributes zero eligible apps.

On 17 December 2026 disposable native AMD64 tests with the pilot chart and image pins verified Jellyfin authenticated media bytes, a two-page authenticated Stirling PDF merge and Plex server identity. The test used ephemeral storage, private access and bounded resources. A subsequent isolated AMD64 Stirling PDF test rotated a synthetic credential, compared six files after a cold restore to a separate namespace and merged again without the bootstrap Secret. An ARM64 Plex test retained its unclaimed server identity across a replacement Pod. Personal Plex account setup and playback remain pending. Production delivery and equivalent recovery across both architectures remain open. These observations do not qualify a template revision. Plex 1.9.0 declares appVersion 1.43.0 while its selected container is pinned to a 1.43.3 build.

Guided trials installed the unchanged Seerr and Open WebUI packages on native ARM64 and AMD64 using direct Flux and K3s respectively. The operator signed a target-specific placement on the reserved worker. Earlier tests with repackaged overrides have different hashes and remain separate. Temporary trust, test data and private HTTP probes establish controller delivery only. Application tasks, recovery, release authority and independent evidence remain open.

Valkey, RustFS and Renovate passed the signed browser installation flow on K3s with temporary trust on ARM64 and AMD64. Valkey rejected anonymous requests, keys outside the permitted prefix and deletion. RustFS passed a signed object round trip, denied anonymous access and failed to connect on the isolated console port. Both recovered the saved data after Pod replacement. Renovate remained suspended. A separate local dry run on each architecture used synthetic Git data without a repository token. No scheduled execution was tested.

### Recheck both Linux architectures

Run `python3 -B scripts/images.py --metadata /path/to/metadata` with independently collected registry metadata outside Git. For each of the 30 screened image references, save the original index bytes, both Linux child manifests and their two configuration blobs as `<sha256 hex>.json`. Use the digest from the parent descriptor when retrieving each child. Preserve raw bytes. Keep registry credentials, response headers, configuration contents and metadata files private.

The checker verifies parent and child digests, descriptor sizes, media types, CPU variants and the platform recorded inside each configuration. It rejects missing or ambiguous platforms. A successful check establishes metadata consistency only. Verify image selection in the rendered chart and run the installed workload on each architecture independently. In particular, the Nextcloud AIO chart still renders mutable references.

## Choosing a home-lab default

Start with the upstream chart and its smallest supported persistent layout. Keep credentials private, pin reviewed images, and explain changes to storage, exposure or permissions. Leave the other settings at their chart defaults. Do not make users configure database internals to install an application. Keep alternate database choices in advanced Helm values when the resulting profile has been tested. Switching databases on an existing installation requires a separate migration and recovery review.

For a single Gitea instance, the SQLite profile stores its database on the existing data volume and explicitly disables the four PostgreSQL and Valkey subcharts. The upstream defaults enable PostgreSQL HA and a Valkey cluster. For authentik, the pinned 2026.11.0 chart includes PostgreSQL with `enabled: false`. The [upstream deployment guide](https://docs.goauthentik.io/install-config/install/kubernetes/) reserves the bundled database for demonstrations and tests. A separate lab comparison enables it with the chart's PostgreSQL version pinned by digest. The production review still requires a managed database.

Run `python3 -B scripts/database_lab.py --archives "$DIRECTORY" --metadata "$METADATA"` with the two pinned review archives and the index, manifests and configurations named by [postgres-lab.lock](postgres-lab.lock). As with the other render checks, run offline. Omitting `--metadata` skips the additional registry verification. The comparison supplies a loopback base URL for the isolated authentik test, generates synthetic credentials in memory, renders twice, checks the generated database host and password wiring, and verifies the claim size. It does not install either chart or count a qualification.

## Blocked applications

[Review inputs](review/) cover the other nine projects and ten component charts. Each records the upstream archive, exact image index and Linux platform digests, synthetic values, prerequisites and acceptance task. The values exercise the chart for review. They can produce Secrets, external Services, privileged roles or workloads with mutable image references. Never install these inputs. They are excluded from candidate packaging and qualification.

Run `python3 scripts/review.py` to verify coverage, component identities and input hashes. For a fresh comparison, place each independently verified archive under `<chart-name>.tgz` in a local directory. In an isolated, unprivileged environment with no network or credentials, Helm 3.19.0 and PyYAML 6, run `python3 scripts/review.py --archives "$DIRECTORY"`. The command checks schema references before Helm runs. It renders self-contained charts twice and compares aggregate results to [review.lock](review.lock). It keeps rendered values and generated secrets out of the repository. Eight charts reproduce offline. Authelia and Immich depend on remote JSON Schema definitions. Require self-contained upstream archives before accepting these two renders. Authelia uses a pre-existing Secret reference and authentik disables managed outposts. The checker compares exact active container references with the review inventory, including initializers. Eight projects have image pins in their review settings. Six of those projects independently reproduced all active images offline. Nextcloud AIO hardcodes an external Service and still uses six mutable images. Standalone Helm test Pods are reported separately and are outside these runtime checks. A clean report does not establish that referenced credentials exist or that an application is safe to install.

The lock distinguishes chart-created claims and Secrets from external Pod references. It lists Service ports and references by name without recording Secret keys or values. An optional reference may still appear. A port in a Service does not prove a process listens. The checker rejects a refresh that omits a required mount or exceeds the reviewed limits. The schema blockers include the count and digest of external references. Nothing fetches those references during review.

| Area | What the review exercises |
| --- | --- |
| Gitea | SQLite on one existing volume, rootless containers, an existing admin Secret and a separate TLS mount. The loopback hostname is for a fixture. Check both exposed ports. |
| SeaweedFS and Netdata | Three SeaweedFS claim templates replace host paths and the chart no longer creates cluster RBAC. Netdata still exposes host mounts and requires separate privilege review. |
| Zigbee2MQTT and Beszel | Validate a new settings claim and separate hub and agent bindings. Inspect actual device and network access before use. |
| authentik, Authelia and Immich | Check server and worker resources independently. Authelia and Immich still stop at the schema boundary. |

The network-only Zigbee2MQTT fixture removes privileged mode, disables privilege escalation and drops Linux capabilities for the app and migration helper. The render checker counts privileged containers and requests for SYS_ADMIN or ALL as host access, including in initialization containers. Pairing, persistent migration and a dedicated account remain open. No physical coordinator was connected.

An isolated authentik trial showed that a successful first startup was insufficient. Without a base URL the server could fail on restart. The lab check now requires the chart to render the loopback URL in the application Secret. A deployed profile needs the actual verified URL, durable signing material and a tested recovery path.

A project leaves review only when a candidate directory replaces it and all catalog checks pass. Moving to the candidate channel still requires separate evidence for release qualification.

## Run the gates

- `make validate` checks the input locks, screening, coverage and offline tests.
- `make render KIT=/path/to/deskapp ARCHIVES=/path/to/charts` uses the trusted developer kit, Helm 3.19.0 and PyYAML 6. Supply archives named `<chart-name>.tgz`. Use the same isolated environment as the blocked review checks. Each eligible package must reproduce byte for byte and match [packages.lock](packages.lock). CI runs the same double build on Linux AMD64. Review any digest change against an independent clean build before updating the lock. A placement override needs its own trial and cannot qualify the unchanged package. Each candidate must reject incompatible placement and withhold approval for denied authorization and missing image evidence.
- `make qualify` reads signed observations from isolated targets using `EVIDENCE`, `PUBLIC_KEY`, `HOST` and `POLICY` as documented in [qualification](QUALIFICATION.md). It does not run workloads. `make verify-catalog` also enforces the 20-application threshold.

## Reproduce from this checkout

Use Python 3.11 or newer and OpenSSL 3 for the optional local signing exercise. The repository uses JSON syntax for its YAML documents. The recipe tree contains no chart archives. The signed OCI layer includes the exact pilot archives and public fixture renders. Lab-only icons, cluster credentials and private keys stay local.

```sh
python3 -I scripts/candidates.py
python3 -I scripts/candidates.py --output out
python3 scripts/rehearse.py
```

The first command checks the candidate inventory and exact source hashes. The second produces compact, deterministic source bundles in a **new** directory. The third exercises a synthetic v1 index, temporary Ed25519 identities, a revision floor, rejection of altered bytes and recovery at a higher revision. Run the exercise on reviewed local sources only. It deletes its temporary files. It has no publication target.

[Schema lock](schema.lock) records the reviewed development revision. The [review branch](https://github.com/zoom-jaredallen/cluster-desk/tree/codex/app-marketplace) contains its source. A stable developer kit release is pending. If provided independently with the reviewed executable, use `python3 scripts/candidates.py --kit /trusted/path/deskapp` and `python3 scripts/rehearse.py --kit /trusted/path/deskapp`. The first also checks each template and expected simulated decision. The second tests the kit's offline and staged OCI layer verifier. Source bundles and simulated decisions confer no deployment authority.

See [contributions and retirement](CONTRIBUTING.md), [security](SECURITY.md) and [licensing](LICENSE).

## Development kit pins

Build from a clean archive of the pinned commit. A previously generated `cmd/deskapp/preview/dist` directory is embedded in local builds and changes the binary hash. The optional local verification path checks the binary SHA-256 before execution. Obtain the trusted source revision and schema independently, compare the schema hash with schema.lock and use Go 1.26.4 with `CGO_ENABLED=0 go build -trimpath -buildvcs=false -o deskapp ./cmd/deskapp` in a clean checkout. Never trust a proposed change to the lock as authority to run a new executable. The read-only workflow builds the pinned kit, verifies the schema and simulations, and renders the private Jellyfin, Plex and Stirling PDF examples. Homarr remains pending. This is a personal project. Automated checks are required. Additional maintainers and external review are optional.
