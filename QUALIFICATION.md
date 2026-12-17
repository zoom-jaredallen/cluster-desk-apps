# Count release evidence offline

The source branch remains candidate-only. Installation policy and stable publishing are separate decisions. A signed qualification report is an attestation by an independently trusted key. A signature authenticates the report. The reviewer must inspect the underlying evidence before signing.

## Check a frozen revision

Use a clean trusted checkout and Python 3.11 or newer with OpenSSL 3. Keep all reports, reviewed packages and trust inputs outside the candidate tree. Obtain the host commit, policy digest and review public key independently. Never trust a key supplied in a candidate change. Use the verifier from a reviewed revision.

```sh
python3 -B -m unittest discover -s scripts
python3 -B scripts/screening.py --require-qualified \
  --evidence "$PRIVATE_REVIEW_DIRECTORY" --public-key "$REVIEW_KEY_HEX" \
  --host "$HOST_COMMIT" --policy "$POLICY_SHA256"
```

The counter requires the exact unsigned kit package bytes pinned in [packages.lock](packages.lock). A signed report for a different build is rejected even when its template and chart lock match. The counter verifies the candidate lock and checked-out catalog commit, the host commit, policy digest and detached signature. Without a review, the count is zero. The command with `--require-qualified` fails below twenty distinct screened projects. Operators are excluded. This does not publish an index or create an installation grant.

## Evidence files

- `review.json` contains exactly `format` set to `clusterdesk-qualification-v1`, `host` and `catalog` as full Git SHAs, `policy` as a prefixed SHA-256 and `applications` keyed by screened ID. `review.sig` is the detached raw Ed25519 signature over the exact bytes of the file. Supply the 32-byte public key in hexadecimal.
- Each application record contains `source` from `candidates.lock`, `package` as the digest of `<id>.package.json`, `task` from the screening inventory, `reviewed` as a UTC date, `checks` as the sorted complete list of release checks and `runs` as an array of prefixed digests. Include the actual verified kit package for each entry. Rebuild it independently and check the complete image inventory, upstream release and maintenance before signing.
- For each run supply `<digest without prefix>.json`. Fields are `id`, `package`, `task`, `scope`, `checks`, `native` and `observed`. Each scope is an array in profile, endpoint, option, Linux architecture and reconciler order. Every declared row must occur exactly once, with `native` true. An application without endpoints uses empty endpoint and option strings. Check the actual user task and recovery before recording a pass. Keep redacted underlying evidence with the reviewer.
- The [verifier](scripts/qualification.py) defines the exact check lists. Use UTC dates in YYYY-MM-DD form. The verifier rejects future, incomplete, changed and duplicate reports. Repeat native verification and review within 90 days. A different package, policy or host requires a new review.

The [tests](scripts/test_qualification.py) generate disposable signatures and synthetic results. They cannot count toward the catalog. Leave an unfinished application out of the signed set. A private health check cannot establish Plex account setup or playback.
