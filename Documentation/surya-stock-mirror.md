# Copy the Surya stock dump into this branch

The workflow `.github/workflows/mirror-surya-stock.yml` imports a **snapshot**
of GitLab's `Android-Dumps/poco/surya` into the dedicated folder
`stock-surya-V14.0.1.0.SJGMIXM/` on
`arena/4e725e92-xiaomi-kernel-opensource`. It does not replace the kernel tree,
create a branch, or mirror Git history. It verifies the source branch resolves
to commit `47617823f73a3288ee5d42c611e0e22a339512ab` and checks that ikconfig,
modules and decompiled DTBOs are present.

The workflow runs when its workflow file is pushed on this branch, and supports
manual dispatch when GitHub makes it available. GitHub requires a
`workflow_dispatch` workflow to also exist on the default branch for manual
dispatch; this session does not change the default branch. A failed push event
run can be retried using **Re-run jobs** in Actions. The workflow requests the
built-in `GITHUB_TOKEN` with `contents: write`; repository Actions settings and
branch protection must allow it to push.

It refuses to overwrite an existing destination folder, and pushes without
force, so a concurrent branch update results in failure rather than data loss.
The source is external data and is never executed by this workflow. The folder
may significantly increase repository size. GitHub rejects regular Git files
over 100 MB; the workflow fails before committing rather than omitting them.
Repository size, push limits, LFS, disk space, time or network access may also
prevent a complete copy. Check the Actions result and source commit before
considering the snapshot present. An unsuccessful job does not prove the stock
dump has been imported.
