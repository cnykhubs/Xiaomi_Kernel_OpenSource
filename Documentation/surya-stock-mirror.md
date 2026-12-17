# Import stock Surya audit files

The workflow `.github/workflows/mirror-surya-stock.yml` copies **only an audit
subset**, not the complete ROM dump or Git history, from GitLab's
`Android-Dumps/poco/surya` to `stock-surya-V14.0.1.0.SJGMIXM/` on this branch.
It verifies source commit `47617823f73a3288ee5d42c611e0e22a339512ab` and
selects `bootRE/ikconfig`, `boot`, `bootdts`, `dtbo`, `dtbodts`,
`vendor/lib/modules`, and selected fstab/init files. Any files over 100 MB are
omitted, and missing paths and omitted files are recorded in
`IMPORT-MANIFEST.txt`. This does not select the DT actually used by a phone.

Pushing a change to the workflow on this branch starts it automatically. It
also supports manual dispatch if present on the default branch, as required by
GitHub. A failed run can be retried using **Re-run jobs**. The built-in
`GITHUB_TOKEN` needs `contents: write`; repository Actions settings and branch
protection must permit the push. No Git LFS or separate GitHub App is required.

The workflow refuses to overwrite an existing destination folder and never
force-pushes. If the branch changes during import, its push fails safely.
GitHub storage, push limits, disk space, network or permissions may still cause
failure; verify the Actions result and manifest before relying on the copy.
The stock files are external data and are never executed by the workflow.
