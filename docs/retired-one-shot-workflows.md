# Retired one-shot repair workflows — 29 December 2026

The five August 15 one-shot source patch workflows listed below are removed from the active workflow directory. Each had a self-path push trigger, write permission, and a `git push` step. They were not ongoing CI. Rerunning an old string replacement against today's application could overwrite current fixes or trigger deployment.

- Retired workflow originals are preserved exactly in Git history at [27e0ee8](https://github.com/nightowlhoothoot83-create/Raven-Sharp-Content-Creator/tree/27e0ee8ea4bc41055ffe81a24b0099ab40404c56/.github/workflows).
- [apply-mobile-brand-fix.yml](https://github.com/nightowlhoothoot83-create/Raven-Sharp-Content-Creator/blob/27e0ee8ea4bc41055ffe81a24b0099ab40404c56/.github/workflows/apply-mobile-brand-fix.yml)
- [fix-owner-legacy-login-20260815.yml](https://github.com/nightowlhoothoot83-create/Raven-Sharp-Content-Creator/blob/27e0ee8ea4bc41055ffe81a24b0099ab40404c56/.github/workflows/fix-owner-legacy-login-20260815.yml)
- [fix-persistent-raven-shell-20260815.yml](https://github.com/nightowlhoothoot83-create/Raven-Sharp-Content-Creator/blob/27e0ee8ea4bc41055ffe81a24b0099ab40404c56/.github/workflows/fix-persistent-raven-shell-20260815.yml)
- [hotfix-login-500-20260815.yml](https://github.com/nightowlhoothoot83-create/Raven-Sharp-Content-Creator/blob/27e0ee8ea4bc41055ffe81a24b0099ab40404c56/.github/workflows/hotfix-login-500-20260815.yml)
- [persist-raven-shell-20260815.yml](https://github.com/nightowlhoothoot83-create/Raven-Sharp-Content-Creator/blob/27e0ee8ea4bc41055ffe81a24b0099ab40404c56/.github/workflows/persist-raven-shell-20260815.yml)

Main at that revision already contains the intended mobile branding visibility, approved studio header/auth markers, and legacy password/owner record migration. The historic failed shell repair had no available job log (GitHub returned 410); its old patch is not replayed. Keep the currently deployed source instead of attempting to reproduce an obsolete historical template.

No frontend, backend, login, billing, provider, branding, deployment target, or active product behavior is changed. Keep `test-and-build.yml` active; it performs provider-free Python import, local health and rendering/FFmpeg checks. The two separate pending Content Creator PRs are not merged or modified by this cleanup. Any future repair should be a normal reviewed source patch with tests, not a self-mutating workflow.
