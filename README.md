# Cluster Desk application candidates

Review-only recipes for Kubernetes home labs. **No stable packages or installation grants exist.** The eight fixtures use synthetic references. Never deploy a source bundle.

| Application | Private review scope | What still needs proof |
| --- | --- | --- |
| [Stirling PDF](applications/stirling-pdf/README.md) | Dedicated tokenless Pod with persistent settings | Temporary file expiry and production delivery on both architectures |
| [Jellyfin](applications/jellyfin/README.md) | Offline rendering with writable configuration and read-only media | Direct play, restart and restore on both architectures |
| [Homarr](applications/homarr/README.md) | Pending outside the pilot. Chart-managed database and an existing encryption Secret | Claim ownership, account restrictions and paired recovery |
| [Plex](applications/plex/README.md) | StatefulSet with writable configuration and read-only media | Private setup and playback after restart |
| [Headlamp](applications/headlamp/README.md) | Private dashboard with no automatic token or cluster binding | Restricted sign-in, namespace denial and logout |
| [Seerr](applications/seerr/README.md) | Direct Flux delivery from a pinned OCI repository with existing settings | Media integration, request approval and recovery |
| [VictoriaMetrics](applications/victoria-metrics-single/README.md) | Single server with an existing data claim and a vendored template library | Restrict access and verify durable ingestion and restore |
| [Open WebUI](applications/open-webui/README.md) | One dedicated volume for the initializer and chat data, bundled applications disabled | Private model integration, session key continuity and chat recovery |

## Screening and native checks

[Screening inventory](screening.json) records 20 application projects across 21 charts. Beszel uses two charts. Homarr is on hold. Operators and the built-in controllers are outside this count. Each record identifies the intended first task, project source, archive hash and image index observations from a sample render. The observations cover the sampled options only. Seventeen HTTP archives matched indexed digests. The four OCI records include registry manifest pins and independently compared archive bytes for [Seerr](https://docs.seerr.dev/getting-started/kubernetes/), [Beszel Hub](https://github.com/henrygd/beszel/blob/main/supplemental/helm/beszel-hub/README.md), [Beszel Agent](https://github.com/henrygd/beszel/blob/main/supplemental/helm/beszel-agent/README.md) and [Immich](https://github.com/immich-app/immich-charts/blob/main/README.md). Dates in this inventory use UTC. Recheck maintenance, provenance, helper images and runtime downloads before promotion.

Run `python3 scripts/screening.py` for counts. The candidate-only format has no stable channel. An offline [qualification check](QUALIFICATION.md) can verify separately signed evidence. With no evidence, `python3 scripts/screening.py --require-qualified` rejects promotion. A successful render alone contributes zero eligible apps.

On 17 December 2026 disposable native AMD64 tests with the pilot chart and image pins verified Jellyfin authenticated media bytes, a two-page authenticated Stirling PDF merge and Plex server identity. The test used ephemeral storage, private access and bounded resources. A subsequent isolated AMD64 Stirling PDF test rotated a synthetic credential, compared six files after a cold restore to a separate namespace and merged again without the bootstrap Secret. An ARM64 Plex test retained its unclaimed server identity across a replacement Pod. Personal Plex account setup and playback remain pending. Production delivery and equivalent recovery across both architectures remain open. These observations do not qualify a template revision. Plex 1.9.0 declares appVersion 1.43.0 while its selected container is pinned to a 1.43.3 build.

Guided trials exercised a Seerr Flux release and an Open WebUI K3s release on native ARM64 and AMD64. Each used disposable trust, architecture-specific test settings and isolated data. Both reached ready endpoints and answered restricted HTTP clients. Test packages with scheduling overrides have distinct hashes. These trials do not qualify the published candidate bytes. No administrator, media credentials, model endpoint or production signing keys are distributed here.

## Blocked applications

[Review inputs](review/) cover the other 13 projects and 14 component charts. Each records the upstream archive, exact image index and Linux platform digests, synthetic values, prerequisites and acceptance task. The values exercise the chart for review. They can produce Secrets, external Services, privileged roles or workloads with mutable image references. Never install these inputs. They are excluded from candidate packaging and qualification.

Run `python3 scripts/review.py` to verify coverage, component identities and input hashes. For a fresh comparison, place each independently verified archive under `<chart-name>.tgz` in a local directory. In an isolated, unprivileged environment with no network or credentials, Helm 3.19.0 and PyYAML 6, run `python3 scripts/review.py --archives "$DIRECTORY"`. The command checks schema references before Helm runs. It renders self-contained charts twice and compares aggregate results to [review.lock](review.lock). It keeps rendered values and generated secrets out of the repository. Twelve charts reproduce offline. Authelia and Immich depend on remote JSON Schema definitions. Require self-contained upstream archives before accepting these two renders. Authelia uses a pre-existing Secret reference, authentik disables managed outposts and the Renovate schedule is suspended. The checker compares exact active container references with the review inventory, including initializers. Twelve projects have image pins in their review settings. Ten of those projects independently reproduced all active images offline. Nextcloud AIO hardcodes an external Service and still uses six mutable images. Standalone Helm test Pods are reported separately and are outside these runtime checks. A clean report does not establish that referenced credentials exist or that an application is safe to install.

A project leaves review only when a candidate directory replaces it and all catalog checks pass. Moving to the candidate channel still requires separate evidence for release qualification.

## Run the gates

- `make validate` checks the input locks, screening, coverage and offline tests.
- `make render KIT=/path/to/deskapp ARCHIVES=/path/to/charts` uses the trusted developer kit, Helm 3.19.0 and PyYAML 6. Supply archives named `<chart-name>.tgz`. Use the same isolated environment as the blocked review checks. Each eligible package must reproduce byte for byte and match [packages.lock](packages.lock). CI runs the same double build on Linux AMD64. Review any digest change against an independent clean build before updating the lock. A placement override needs its own trial and cannot qualify the unchanged package. Each candidate must reject incompatible placement and withhold approval for denied authorization and missing image evidence.
- `make qualify` reads signed observations from isolated targets using `EVIDENCE`, `PUBLIC_KEY`, `HOST` and `POLICY` as documented in [qualification](QUALIFICATION.md). It does not run workloads. `make verify-catalog` also enforces the 20-application threshold.

## Reproduce from this checkout

Use Python 3.11 or newer and OpenSSL 3 for the optional local signing exercise. The repository uses JSON syntax for its YAML documents. No chart archives, logos, cluster credentials or private keys are distributed.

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
