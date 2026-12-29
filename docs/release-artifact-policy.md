# GitHub Pages public-content policy

The Pages workflow publishes a staged copy of the public site with its release
provenance record.

## Boundary

`scripts/public-artifact.py` stages the allowed files and verifies their bytes,
references, commit, and Pages archive. The builder and
`scripts/check-pages-artifact.py` share the font checks in
`scripts/public_inventory.py`.

The policy rejects:

- repository metadata and automation (`.git/`, `.github/`, `.agents/`, `.local/`,
  `scripts/`, and editor/cache directories);
- package manifests, dependency installs, configuration, and source attachments;
- maintainer material, including audit reports, templates, downloads and all
  documentation except the required `docs/organization-identity-approval.json`;
- any unexpected top-level path;
- a missing `release-provenance.json`.

Public runtime data under `assets/css/`, `assets/data/`, `assets/img/`,
`assets/js/`, and `assets/vendor/` remains allowed. `assets/audit/` and
`assets/docs/` are excluded by the copy policy and rejected if they reappear.

The shared stylesheet needs eleven WOFF2 subsets and three matching Open Font
License texts. Both checks require exactly those files in `assets/fonts/`,
with hashes matching the reviewed OverKill Hill revision recorded in
`scripts/public_inventory.py`. Preserve the license line endings. Keep source
metadata out of the public directory. Packaging these files leaves the current
Glee typography and stylesheet unchanged.

## Local check

Run the policy and transfer tests from the repository root. They use temporary
fixtures with the required records, fonts and licenses.

```bash
python3 -m unittest scripts.tests.test_public_inventory
python3 scripts/tests/test_public_artifact.py
```

The workflow's actual artifact check is the release evidence. A local fixture
can verify the validator's pass/fail behavior but is not a deployment.

## Validation evidence retention

The separate validation artifact requests 90 days of retention. Before deployment,
the workflow checks its effective expiration using authenticated GitHub artifact
and workflow-run metadata. Both responses must identify the current run and
release commit; missing or mismatched metadata blocks deployment.

GitHub's retention deadline is measured from the original workflow run's
`created_at`, not the later artifact upload or rerun start. The checker requires
at least 90 days from that timestamp, with no tolerance for a shorter period. An
upload made after validation therefore has less than 90 days remaining at upload
time. Artifacts must also be unexpired and have valid creation/expiration order.

The daily retention monitor checks successful Pages runs whose review windows
remain open and whose source includes the first 90-day retention-policy commit,
`edf2d3509e6b51cdd42ad36cd9ca1dd111cfd08e`. GitHub's commit comparison establishes
that ancestry; a release that predates the policy is excluded, while unavailable
or divergent ancestry fails the check. This avoids imposing a new artifact
requirement on older releases that did not promise 90-day retention. The monitor
reads workflow and artifact metadata only; it does not deploy, recreate missing
evidence, or change retention settings.

## Owner decision on alternate storage

On 2026-10-14, the owner deferred an alternate evidence store: it is not needed
for the current release. Keep the existing GitHub Actions 90-day retention
request and pre-deployment retention gate unchanged. The owner reports that
release `2ec769dac8f93b641fb70b4e458cdc7f26deb581` passed Pages run
`38492195326`, with validation artifact `11862551945` retained through
`2027-01-12T00:48:04Z`.

Do not create a repository, transfer evidence, grant access, delete evidence, or
weaken the gate for this release. Revisit the optional private-repository
fallback only if an actual repository or organization retention ceiling prevents
the approved 90-day period. Implementation then requires the owner to name the
private destination and explicitly approve its access scope; no destination or
reviewer list is approved by this deferral.
