---
name: git-host-access-provisioning
description: "Grant and verify this agent's own git-host access (SSH/PAT)."
version: 1.0.0
author: Chip AI
license: MIT
metadata:
  hermes:
    tags: [git, github, ssh, personal-access-token, credentials, access, devops]
---

# Git Host Access Provisioning

Give the agent its own durable, verified access to the user's git host (GitHub/GitLab/Forgejo) so it can clone, read, edit, commit, push, branch and open PRs across their repositories. The deliverable is a **verified capability**, not a key printed in chat: a push that landed, a clone that succeeded, a read-back of the branch on the remote.

## When to Use
- The user asks the agent to get into their git account, "akses penuh", or to be able to work on all their repos without being handed files.
- The agent needs write access to push work (notes, fixes, generated code) back into the user's repos.
- An existing key/token is in place but a write attempt returns 403 and the cause must be isolated.

## Procedure

### 1. Prefer an SSH key over a token — it needs no scope decisions
- `ssh-keygen -t ed25519 -C "<agent-name>@<user>" -f /root/.ssh/id_ed25519 -N ""`
- Pin the identity in `/root/.ssh/config` so nothing depends on ssh-agent state or on which key is tried first:
  ```
  Host github.com
      HostName github.com
      User git
      IdentityFile /root/.ssh/id_ed25519
      IdentitiesOnly yes
  ```
- `ssh-keyscan -t ed25519 github.com >> /root/.ssh/known_hosts`, then `chmod 600` the key, config and known_hosts.
- Hand the user **only the public key** plus the exact page to paste it: `https://github.com/settings/keys` → New SSH key → Authentication Key. Read `cat /root/.ssh/id_ed25519.pub`, never the private half.
- An SSH key grants whatever the account can reach, with write, and requires no per-repo permission list. A fine-grained token requires the user to get repository access, Contents and probably several other permissions right — more steps, more ways to end up read-only.

### 2. Verify the key by its fingerprint before trusting the user's "done"
- `ssh-keyscan`/paste confirmations are inconclusive; the fingerprint is the proof. `ssh-keygen -lf /root/.ssh/id_ed25519.pub` on our side must match the fingerprint the host shows on the saved-key card.
- `ssh -T git@github.com` printing `Hi <user>! You've successfully authenticated` **exits 1 on purpose** — GitHub provides no shell. Parse the greeting, not the exit code; treating it as failure is a classic false negative.

### 3. Prove write with a round trip, not with a permission listing
- `git push` a real commit, or create-and-delete a throwaway branch on a repo other than the one you happen to be in (`git checkout -b <tmp>; git push -u origin <tmp>; git push origin --delete <tmp>`). Deleting it afterwards leaves no trace.
- Cloning every listed repo once (`git clone --depth 1`) turns "access granted" into an inventory: per-repo size, file count, and which repos are actually stubs. Report that inventory; it is usually the first real look the user has had at their own spread.

### 4. Personal access tokens: read the diagnostic, not the summary
- Create fine-grained tokens at `https://github.com/settings/tokens?type=beta`. **Repository access → All repositories** and **Contents → Read and write** are the two settings that matter; ``Public repositories`` alone yields a token that can see everything and write nothing.
- The API's `permissions` object can report `push: true` while writes are still refused. Believe the failed write, not the field:
  - `git push` → `remote: Permission to <owner>/<repo>.git denied to <owner>.` + `403`
  - `PUT /repos/<owner>/<repo>/contents/<path>` → `{"message": "Resource not accessible by personal access token"}`
  Either line means the token lacks write scope for that repository. Send the user back to the token's Contents setting; do not keep retrying the push.
- `x-oauth-scopes` is absent from fine-grained token responses — that header only classifies classic PATs, so it is not evidence either way.

### 5. Store credentials outside the repo, and clean up after a refusal
- Credentials go in `/root/.git-credentials` (`chmod 600`) with `git config --global credential.helper store`, or in the SSH key file. **Never** in a repository, and never in a repo that is public — a token committed there is published instantly.
- Every credential value sent through chat is permanently exposed: treat it as compromised, revoke and regenerate it, and put the replacement in place without passing it through chat again. State this once, plainly, as fact — not as a lecture.
- If a token was written to a credential file while debugging and the token then turned out to be unusable, remove the file, `git config --global --unset credential.helper`, and switch the remote to SSH (`git remote set-url origin git@github.com:<owner>/<repo>.git`). A refused token left on disk is a live secret with no upside.

## Pitfalls
- Do not accept the host's on-card `Never used — Read/write` as the state of the key. That label lags behind reality; a successful push after the fact is the real answer.
- Do not report success from an in-account API listing (`GET /user`, repo list, `permissions.push`). Only a write that succeeded proves write.
- Keep repository addresses and credentials out of anything you push back to the user's repos. A notes/brain repository is a published surface even when the user's other repos are private.
- When the user pastes a token into chat, configure it, test it, and report only the outcome (`valid`, `read-only`, `write refused`). Do not echo the value back.

## Report Shape
Hand back, in the user's language: what is now possible (clone/read/edit/push/PR), the verification evidence (the greeting line, the pushed commit hash, the clone inventory), and any single remaining blocker with the exact setting to change. No key material, no tokens repeated.
