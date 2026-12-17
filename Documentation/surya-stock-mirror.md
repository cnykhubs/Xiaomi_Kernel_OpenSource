# Mirror stock Surya dump

`.github/workflows/mirror-surya-stock.yml` mirrors the GitLab repository
`Android-Dumps/poco/surya` to a **separate, dedicated GitHub repository**.
It checks that source branch `V14.0.1.0.SJGMIXM` exists before pushing and
refuses the kernel repository as the destination.

**Warning:** `git push --mirror` force-updates and deletes destination refs to
match the source. Use an empty repository dedicated to this mirror; do not use
a repository with work that must be preserved. The job is manual and requires
typing `MIRROR` for every run. It does not change the kernel branch.

## Setup and run

1. Create a dedicated empty destination repository. Install a GitHub App with
   **Contents: Read and write** access to that repository only.
2. In this kernel repository's GitHub Actions settings, set repository variable
   `MIRROR_APP_ID` to the app ID and repository secret `MIRROR_APP_PRIVATE_KEY`
   to its private key. Configure these only in GitHub's settings, not in chat.
3. Run **Mirror Surya stock dump** from the Actions tab, choose the branch with
   the workflow, enter `owner/repository` as destination and type `MIRROR`.
   GitHub requires a `workflow_dispatch` workflow to exist on the repository's
   default branch before it can be dispatched; if this branch is not the
   default, the workflow must also be present on the default branch. This
   session does not alter the default branch.
4. Check the job log and verify the source branch and target repository after
   completion. Set the destination's default branch to `V14.0.1.0.SJGMIXM` if
   needed; Git does not mirror GitHub's repository settings.

The job attempts to mirror Git LFS objects too. GitHub file-size, storage,
repository rules, branch protection, permission, time, or network limits may
prevent a full mirror. An unsuccessful job must not be treated as a complete
copy. No source files, user data, or private credentials are embedded here.
