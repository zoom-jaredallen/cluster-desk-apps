# Cluster Desk application candidates

Review-only recipes for Kubernetes home labs. **No stable packages or installation grants exist.** The four fixtures use synthetic references. Never deploy a source bundle.

| Application | Private review scope | What still needs proof |
| --- | --- | --- |
| [Stirling PDF](applications/stirling-pdf/README.md) | Dedicated tokenless Pod with persistent settings | Temporary file expiry, credential rotation and recovery |
| [Jellyfin](applications/jellyfin/README.md) | Offline rendering with writable configuration and read-only media | Direct play, restart and restore on both architectures |
| [Homarr](applications/homarr/README.md) | Pending outside the pilot. Chart-managed database and an existing encryption Secret | Claim ownership, account restrictions and paired recovery |
| [Plex](applications/plex/README.md) | StatefulSet with writable configuration and read-only media | Private setup and playback after restart |

## Screening and native checks

[Screening inventory](screening.json) records 20 application projects across 21 charts. Beszel uses two charts. Homarr is on hold. Operators and the built-in controllers are outside this count. Each record identifies the intended first task, project source, archive hash and image index observations from a sample render. The observations cover the sampled options only. The indexed date records the archive metadata we matched by digest. Recheck maintenance, provenance, helper images and runtime downloads before promotion.

Run `python3 scripts/screening.py` for counts. The candidate-only format has no stable channel. An offline [qualification check](QUALIFICATION.md) can verify separately signed evidence. With no evidence, `python3 scripts/screening.py --require-qualified` rejects promotion. A successful render alone contributes zero eligible apps.

On 17 December 2026 disposable native AMD64 tests with the pilot chart and image pins verified Jellyfin authenticated media bytes, a two-page authenticated Stirling PDF merge and Plex server identity. The test used ephemeral storage, private access and bounded resources. Personal Plex playback, mounted storage recovery, signed package delivery and support across both architectures remain open. These observations do not qualify a template revision. Plex 1.9.0 declares appVersion 1.43.0 while its selected container is pinned to a 1.43.3 build.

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

The optional local verification path checks the binary SHA-256 before execution. Obtain the trusted source revision and schema independently, compare the schema hash with schema.lock and use Go 1.26.4 with `CGO_ENABLED=0 go build -trimpath -buildvcs=false -o deskapp ./cmd/deskapp` in a clean checkout. Never trust a proposed change to the lock as authority to run a new executable. The read-only workflow builds the pinned kit, verifies the schema and simulations, and renders the private Jellyfin, Plex and Stirling PDF examples. Homarr remains pending. This is a personal project. Automated checks are required. Additional maintainers and external review are optional.
