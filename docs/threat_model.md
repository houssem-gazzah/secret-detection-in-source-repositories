# Threat Model — Secret Detection in Source Repositories

**Project:** CYS5021 Term Project, Topic 07
**Document status:** Draft v0.3 (Phase 1, corrected during Phase 02). Instructor approval: **obtained** (confirmed by the student on 2026-12-12, D-024)
**Related documents:** [research_proposal.md](research_proposal.md), [experimental_methodology.md](experimental_methodology.md)

---

## 1. System under consideration

A software project is developed by a small team using Git. Developers edit files
locally, stage changes, create commits and (in the real-world scenario) push them
to a shared remote such as a hosted Git platform. The application integrates with
third-party services (cloud provider, payment provider, messaging API, source
hosting API, database) and therefore needs **credentials** at runtime.

The weakness studied is the accidental inclusion of those credentials in
version-controlled files, which MITRE classifies as **CWE-798: Use of Hard-coded
Credentials** [mitre_cwe798]. Because Git stores every committed revision, a
credential remains retrievable from history after it is deleted from the current
files, unless history is rewritten.

## 2. Protected assets

| ID | Asset | Why it matters |
|----|-------|----------------|
| A1 | Cloud access keys (e.g., AWS-style access key IDs; an ID alone is not a complete secret, but it identifies the account and is a credential-related exposure) | Compute, storage and data access; direct financial cost when abused |
| A2 | Source-hosting tokens (e.g., GitHub-style personal access tokens) | Write access to code; a route to supply-chain compromise |
| A3 | Messaging/SaaS tokens (e.g., Slack-style bot tokens) | Access to internal communication and data |
| A4 | Payment-provider secret keys (e.g., Stripe-style keys) | Financial transactions and customer data |
| A5 | Generic API keys (no vendor prefix) | Access to internal or third-party APIs |
| A6 | Private keys (PEM blocks: RSA, EC, OpenSSH) | Server authentication, signing, decryption |
| A7 | Database connection strings with embedded passwords | Direct data access |
| A8 | Generic passwords in assignments or config files | Account or service access |
| A9 | The integrity of the repository history itself | Remediation requires history rewriting, which has side effects [owasp_secrets_cheatsheet] |

In this project all of A1–A8 are represented only by **synthetic values**
(Section 7).

## 3. Threat event: accidental credential exposure

The threat is **not** an intrusion into the repository. It is a developer
error that an attacker can then exploit:

1. **Introduction:** a developer hard-codes a credential in a source or config
   file, or commits a file that contains one (`.env`, key file, config dump).
2. **Persistence:** the credential is recorded in a commit. Removing it in a later
   commit does not remove it from history.
3. **Exposure:** the repository, or a copy of it, becomes readable by a party who
   should not have the credential (it is made public, forked, cloned to an
   untrusted machine, shared with a contractor, or leaked).
4. **Discovery:** the attacker searches the content, including history
   (`git log -p`), for credential patterns.
5. **Abuse:** the attacker uses the credential until it is revoked or rotated.

Prior work documents each step: large-scale leakage across public repositories
[meli2019howbad], developers' own leak experiences [krause2023pushed], and how
long hard-coded secrets persist in code [rahman2019sevensins]. Industry
monitoring reports that leaked secrets often stay valid long after exposure
[gitguardian2026sprawl]. That source is vendor grey literature and is used only
as context.

## 4. Threat actors

| ID | Actor | Capability | Motivation |
|----|-------|-----------|------------|
| T1 | Opportunistic external scanner | Automated pattern search over public repositories and their history | Resource abuse (e.g., cloud compute), resale of credentials |
| T2 | Targeted external attacker | Obtains a specific repository copy (public fork, leaked archive, compromised developer laptop) and analyses full history | Access to a specific organisation |
| T3 | Insider or contractor with read access | Reads repositories legitimately but should not hold production credentials | Privilege escalation, misuse |

All three actors are assumed to be able to run the same kind of tools that
defenders use (regular expressions, entropy heuristics, off-the-shelf scanners).
The detection question is therefore whether the defender finds the secret
**before** the attacker does.

## 5. Attack surface

| Surface | In scope? | Notes |
|---------|-----------|-------|
| Added lines in every commit reachable from repository refs (full history) | **Yes** | Primary surface. Includes secrets later deleted ("history-only") |
| Content at the current HEAD | **Yes** | A subset of the above, reported separately |
| Staged changes before a commit is created | **Yes** (prevention part only) | Target of the pre-commit control |
| Multiple file types (source, `.env`, YAML, JSON, properties, Dockerfile, Markdown) | **Yes** | Varied textual contexts |
| Commit messages, tags, branch names | No | Out of scope; documented as a limitation |
| Binary files, archives, images, encoded or encrypted blobs | No | Out of scope |
| CI logs, build artefacts, container images, package registries | No | Different surface; out of scope |
| Issue trackers, chat, wikis | No | Out of scope |
| Unreachable or dangling Git objects, reflog | No | Out of scope |

## 6. Assumptions

- **AS1:** Secrets are committed as plaintext strings in text files. No
  obfuscation, encoding or splitting across lines, except PEM private-key
  blocks, which are multi-line by nature.
- **AS2:** The attacker has read access to the full Git history of the exposed
  copy.
- **AS3:** The defender controls the repository and may run scanners locally
  and install client-side hooks.
- **AS4:** A detector "succeeds" for a secret if it reports the commit, file
  and line where the secret was introduced. Validating whether a credential
  is live is **out of scope and prohibited** in this project.
- **AS5:** Developers may bypass client-side hooks (`git commit --no-verify`).
  Hooks are not distributed with a clone by default, because they live in the
  local hooks directory [git_githooks].

## 7. Trust boundaries and the risks created by the experiment itself

The experiment must not create the risk it studies:

| Risk | Control |
|------|---------|
| A synthetic value accidentally matches a real live credential | Values are generated pseudo-randomly with long random parts, so a collision is negligible. They are **never** tested against any provider API |
| Synthetic tokens pushed to a hosted platform are flagged by the platform's secret scanning, or forwarded to the provider | Generated benchmark repositories and any unredacted scanner output are **never pushed** to any hosted platform. They are excluded via `.gitignore`. Only **redacted** scanner reports are kept as evidence. The project's own source code contains generators, not literal token strings |
| Scanning third-party repositories | Not done. Only repositories generated by the team are scanned |
| Tool supply chain (tampered scanner binary) | Pin the Gitleaks version, record the SHA-256 checksum of the binary used, and compare it with the release's official `checksums.txt` |

## 8. Security controls evaluated

| Control | Type | Evaluated as |
|---------|------|-------------|
| History scanner, Gitleaks default configuration [gitleaks_repo] | Detective | Detector D1 |
| History scanner, custom regular-expression baseline | Detective | Detector D2 (baseline) |
| Pre-commit hook running a scanner on staged changes | Preventive | Prevention workflow (secondary evaluation) |
| Revocation and rotation after a leak [owasp_secrets_cheatsheet] | Corrective | Discussed, not tested (no real credentials exist) |

## 9. Security objectives and measurable success criteria

| Objective | Metric | Rationale |
|-----------|--------|-----------|
| O1: Find exposed secrets | Recall, overall and per category | A missed secret is residual risk the attacker can exploit |
| O2: Keep alerts actionable | Precision and false-positive rate on lookalikes | Developers ignore noisy tools, and false positives are a known weakness of secret scanners [basak2023comparative; saha2020secrets] |
| O3: Cover history, not only HEAD | Recall on history-only secrets | Deleting a secret does not remove it (Section 3) |
| O4: Be usable in a workflow | Scan duration; pre-commit added latency | A slow control is less likely to be adopted |
| O5: Prevent introduction | Pre-commit block rate and false-block rate | Shifting detection left (OWASP recommends developer-level detection [owasp_secrets_cheatsheet]) |

## 10. Scope boundaries (summary)

**In scope:** synthetic, locally generated Git repositories; plaintext secrets in
text files; full commit history; two detectors (Gitleaks default and a regex
baseline); a client-side pre-commit control.

**Out of scope:** real credentials of any kind; any third-party or public
repository; credential validation; obfuscated or encoded secrets; non-Git
surfaces; server-side push protection; remediation by history rewriting (only
discussed).
