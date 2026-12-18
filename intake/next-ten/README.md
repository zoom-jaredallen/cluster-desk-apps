# Ten application trials on native K3s

18 December 2026 · Helm 3.19.0 · K3s v1.36.3+k3s1 · Catalog base `e57c72a`

All ten applications ran on native Linux ARM64 and AMD64. These are lab results. They give no authority to sign or install an application. No changes to Preview, existing installed apps, Plex, Stable or automatic upgrades are implied.

## What was tested

Each run used a fresh namespace, private ClusterIP services, isolated application traffic, temporary Secrets where needed, bounded resources and fresh local-path storage. Local access used a loopback port-forward to the workload. A disposable PostgreSQL pod served as the pgAdmin test target. Its access was limited to the pgAdmin workload. The K3s Helm controller received the chart archive and Helm values. We checked the scheduled node architecture and the running application image against the recorded index or platform digest. No emulator or Flux controller was used for the tests.

We repeated each application task after pod replacement, a manual change in requested CPU from 100m to 110m and a return to 100m. We removed the HelmChart and checked the identities of retained claims. With writers stopped, we copied the data to new claims, installed the same chart against those copies and repeated the read check. Finally we checked the attached claims, application service account, absence of an injected API token, private service types and image identity. Test namespaces and their volumes were removed.

This exercises a Helm configuration revision, not an upstream version migration. A local copy onto new volumes does not prove off-site backup recovery. The recorded initial values hashes include lab-only placement. The portable values omit node selectors and tolerations. The Gitea values include the correction discovered during the trial. Neither profile is an installation grant.

## Results and remaining conditions

| Record | Task repeated on both architectures | Before publication |
| --- | --- | --- |
| [Memos](memos.json) | Signed in, saved a private note with an attachment, rejected anonymous reading and checked the restored file bytes. | The chart also uses the image tag in a Kubernetes label. Resolve digest pinning without invalid labels. Protect first registration and establish reproducible packaging from the upstream source directory. |
| [Grafana](grafana.json) | Signed in, wrote and reloaded a dashboard, and rejected anonymous access. | The dashboard had no live data source. Verify the guided data source experience and private browser route. |
| [Vikunja](vikunja.json) | Created a project and task, attached a file, completed the task and checked file bytes on restore. | Bind the private URL and keep the two claims distinct. A trial restore initially replaced the database map key as well as its value. Updating only the two existingClaim fields restored the data. |
| [Gitea](gitea.json) | Pushed over HTTPS, cloned a private repository, compared commit and file, rejected anonymous access and checked for SSH listeners. | The default rolling rollout hit the queue lock on both nodes. Recreate recovered cleanly with brief downtime. Keep the one-writer setting. Replace the isolated test certificate, verify client trust and account for the residual SSH Service. |
| [pgAdmin 4](pgadmin4.json) | Authenticated to pgAdmin, registered a disposable database, reconnected after restore and enumerated databases. The database also answered a direct SELECT 1. | The official chart ignored placement values. We pre-bound the claim and added a fixture-only toleration to the AMD64 Deployment. Block that tainted-node profile until placement can be handled through approved inputs. |
| [code-server](code-server.json) | Checked the login gate and session, then used pod exec to write and reread a workspace file. | Exercise editing through the browser, enforce private HTTPS and terminal isolation, and reproduce packaging from upstream source. |
| [VictoriaLogs Single](victoria-logs-single.json) | Inserted a JSON line and retrieved it with LogsQL. | Verify retention expiry, capacity enforcement and client isolation beyond the temporary deny policy. |
| [Meilisearch](meilisearch.json) | Indexed a document, searched using a restricted key and denied a write with that key. | Digest-bearing image tags caused invalid object labels. Resolve immutable delivery before admission. |
| [zot](zot.json) | Rejected an anonymous upload, pushed a synthetic OCI image and checked a pull by digest and its configuration. | Verify authenticated TLS through a real private client route. |
| [Qdrant](qdrant.json) | Inserted three vectors, verified the nearest result and blocked anonymous collection access. | Verify peer isolation and native snapshot import. The trial used a volume copy. |

## Recheck offline

Run `python3 -B scripts/lab_intake.py` from the repository root. The check verifies the shape, time order, platform and image consistency of the recorded evidence. It cannot authenticate observations or stand in for native execution. For a render check, supply the reviewed archives as `<app-id>.tgz` and run `python3 -B scripts/lab_intake.py --archives /path/to/archives` with Helm 3.19.0 and PyYAML 6. The source charts include a content digest so that packaging timestamps may vary. Two renders per profile must match the recorded portable render. The test-image inventory includes optional Helm test Pods. They were never run during install.

Use the normal [candidate review](../../CONTRIBUTING.md) and [release evidence checks](../../QUALIFICATION.md) before enrollment. Verify redistribution terms, supply chain and scans. Complete the supported template bindings, negative planner and admission cases, same-package checks, failed-install recovery and managed Open after refresh on each platform. The [reviewed artwork](../../preview/icons/README.md) travels with signed cards once the relevant applications are approved.
