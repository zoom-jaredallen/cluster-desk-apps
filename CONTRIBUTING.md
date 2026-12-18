# Candidate review

1. Use an upstream-owned or explicitly endorsed chart. Record the project, archive, version, SHA-256, chart-specific maintenance within 180 days, issue responsiveness, signature status and distribution terms. Record OCI manifest and chart layer separately. Exclude operators from the application count.
2. Create an application directory with the same five files as Jellyfin. Use a stable ID and a new template version for each reviewed change. Require both Linux native platform digests for every rendered, helper and runtime image. Use synthetic references only.
3. Update the catalog and run `python3 scripts/candidates.py --update`. Review the checksum diff, rerun without `--update` and compare two clean builds. Verify the Helm render using pinned inputs in an isolated environment. Block any unreviewed access, resources, missing bindings or changing output.
4. Submit a pull request with the first useful task, failed-install recovery, restore and cleanup evidence. The owner reviews changes to sources, dependencies, data and privileges. Additional reviewers are optional. Candidate checks run read-only. Never provide credentials to untrusted jobs.
5. Stable publication is disabled. A released validator, clean consumer verification, native tests on both architectures, vulnerability and license review and separate release authorization are prerequisites. Revisit ownership and independent approvals if the project expands.

## Lab results

After each test batch, refresh the [lab matrix](intake/labs/METHOD.md#evidence-boundaries) and update the [compatibility issue log](intake/labs/COMPATIBILITY.md#maintaining-the-log). Preserve failures that required a workaround even if the final attempt succeeded.

## Maintenance and retirement

Check links and upstream changes weekly. Review release activity and support monthly. Open a scoped proposal for version, platform, policy or migration changes. Freeze new use immediately if trust or support is lost. Keep exact prior references available for inventory and recovery. Document the replacement, migration, retention and retirement date before removing a candidate. Restore previous content at a higher revision. Never reduce a consumer's revision floor.

## Namespace defaults

Set `spec.deployment.namespace.chartDefault` only when upstream documents a specific namespace default for this chart version. Include the upstream reference in the candidate README. An example namespace in an install command or a Helm release namespace variable does not establish a default. Omit this optional field otherwise. Cluster Desk then uses the lowercase application ID, including hyphens. Keep `suggestedName` for compatibility with the alpha schema. Neither field authorizes namespace creation.
