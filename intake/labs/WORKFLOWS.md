# Marketplace browser verification

**19 December 2026 UTC.** No application in this refresh has a complete browser acceptance result on the deployed Cluster Desk consoles. The [lab matrix](README.md) records chart compatibility separately. An unverified workflow may have worked on an earlier host or with a different configuration. A CLI pass cannot change the browser result.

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
