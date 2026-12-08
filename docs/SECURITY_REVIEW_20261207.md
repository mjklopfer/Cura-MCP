# Contributor security and workflow review - 2026-12-07

Scope: PR #1 at 3a17013b4db73e1823e2790123f0affacd24e2f2 and PR #2 at ddbbc1504c7052e1b36df7324608d5dcd50a3d5c, against main 2d74c2ff836e763bc58cf006d335ac6091651b8f. Workflow commits are integrated separately before Linux changes; original authorship is retained.

Manual source review found no added backdoor, remote command listener, telemetry destination, credential upload endpoint, embedded secret or confidential operational file in these diffs. The existing loopback authentication is retained. Linux credential access uses local libsecret/Secret Service and fails without a plaintext fallback. Python process launches use argument arrays. POSIX address reuse does not enable SO_REUSEPORT or remote binding. Screenshots and diagnostics can contain user-visible information and must not be published automatically.

Two defects were corrected during integration:

- Named active-job confirmations now bind the job UUID and state as well as the endpoint/action. A different job with the same printer state cannot reuse the token. Missing unique job identity fails closed. Queue operations retain queued-only checks.
- Slice waits require an available toolpath and positive duration estimate before reporting success; Done alone is insufficient after an engine failure.

The new printer-action test also needed isolation from workstation printer configuration; it now uses a temporary nonexistent origin-config path so the mock cannot be overridden by a developer's real printer. No pause, abort, queue delete or upload is used for live acceptance testing.

Validation: 17 Node tests passed; 47 Python tests passed with 2 skipped before Linux integration. Privacy scanner passed with no findings. Regression tests cover changed-job token reuse, missing UUID and Done without a toolpath. These checks reduce risk; they are not a proof that all possible vulnerabilities are absent. Platform live results are recorded separately.

Final combined validation: Ubuntu initially passed 20 Node and 55 Python tests; the final credential-store regression suite contains 57 Python tests, plus live workflow/folder/keyring checks. Windows live workflow and full-ornament slicing passed. A native small-model engine-transport caveat and pending live macOS acceptance remain documented in TESTED.md. UFP completion reporting was also corrected with bounded export-specific deadlines. No additional network listener or credential export was introduced by the contributor changes.

Hosted Linux runners lack a desktop Secret Service. Tests now use a loopback-only anonymous HTTP worker and never open desktop credential stores on POSIX. Public GET requests can explicitly report an unavailable credential store without authentication; writes and pairing still fail closed when the store is unavailable. This is not a plaintext credential fallback.
