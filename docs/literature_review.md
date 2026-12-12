# Literature Review — Secret Detection in Source Repositories

**Project:** CYS5021 Term Project, Topic 07
**Document status:** Draft v0.3. Bibliographic metadata checked by the AI on 2026-12-11/12. **Reading of full texts by the team: pending** (see Section 8)
**BibTeX:** [references.bib](references.bib). Citation keys appear in square brackets, e.g. [meli2019howbad]

---

## 1. Search protocol

This is a focused review supporting an experimental project, not a systematic
literature review.

- **Sources searched:** web search targeting publisher pages (NDSS, USENIX,
  IEEE/ACM conference pages), arXiv, the NSF Public Access Repository, DOI
  resolvers, and official documentation (MITRE CWE, OWASP, git-scm.com, the
  Gitleaks repository).
- **Date of search:** 2026-12-11.
- **Search themes:** secret leakage in public repositories; secret-detection
  techniques (regular expressions, entropy, machine learning); comparisons of
  detection tools; secret-detection datasets; secret-management and prevention
  practices; evaluation methodology for detectors and classifiers.
- **Inclusion criteria:** peer-reviewed venue or authoritative technical
  source; directly relevant to detecting, preventing or evaluating hard-coded
  secrets, or to the evaluation methods used here; metadata verifiable online.
- **Exclusions:** vendor blog posts without data, unreviewed tool comparisons,
  and sources whose authorship or venue could not be confirmed.

**Result:** 15 sources: 9 peer-reviewed publications, 1 textbook and 5
authoritative technical or industry sources.

## 2. Prevalence and impact of leaked secrets

**Meli, McNiece and Reaves (NDSS 2019)** [meli2019howbad] carried out the
reference large-scale measurement. They combined GitHub search with a public
snapshot covering about 13% of open-source repositories. They deliberately
restricted detection to private key files and 11 high-impact platforms whose
keys have distinctive formats, so that their conservative techniques stayed
accurate. They report secret leakage in over 100,000 repositories and thousands
of new unique secrets leaked per day. Committed key files and API keys embedded
in code were the main causes. *Relevance:* this motivates the problem and the
choice of provider-specific secret categories. Their restriction to
distinctively formatted keys also illustrates the trade-off between precision
and coverage.

**Rahman, Parnin and Williams (ICSE 2019)** [rahman2019sevensins] identified
"hard-coded secret" as one of seven security smells in infrastructure-as-code
scripts and built a linter (SLIC) to detect them. They report that a hard-coded
secret can persist for up to 98 months, with a median lifetime of 20 months.
*Relevance:* this supports the threat-model assumption that secrets persist in
history and motivates including configuration-style files in the benchmark.

**Krause et al. (USENIX Security 2023)** [krause2023pushed] took the
developer's perspective. They surveyed 109 developers and interviewed 14
developers who had experienced leaks. 30.3% of participants had encountered
code-secret leaks. *Relevance:* leaks are common even among experienced
developers, which supports evaluating preventive (pre-commit) controls and
not only after-the-fact scanning.

**MITRE CWE-798** [mitre_cwe798] gives the standard weakness classification
for hard-coded credentials. **GitGuardian's State of Secrets Sprawl 2026**
[gitguardian2026sprawl] reports 28.65 million new hard-coded secrets in public
GitHub commits in 2025 (+34% year over year). It also reports that 64% of
secrets found valid in 2022 were still valid in January 2026. This is a
**vendor report (grey literature)**. It is used for motivation only, never as
evidence for a methodological choice.

## 3. Detection techniques

Three families recur in the literature:

1. **Pattern matching (regular expressions).** Provider-specific patterns
   exploit fixed prefixes and lengths. Generic patterns match keyword
   assignments (`password = "..."`). Meli et al. used distinctive formats for
   high precision [meli2019howbad].
2. **Entropy heuristics.** These flag random-looking strings. **Sinha et al.
   (MSR 2015)** [sinha2015detecting] outlined several methods for detecting
   API keys in source code and evaluated them on a sample of GitHub projects.
   They also listed manual prevention and fix mechanisms and sketched combined
   tool support. *Relevance:* this is an early comparison of detection
   approaches and a precedent for combining detection with prevention.
3. **Machine-learning filtering.** **Saha et al. (COMSNETS 2020)**
   [saha2020secrets] paired an extensive regular-expression list (covering
   API keys, private keys, client secrets and generic passwords) with
   classifiers to separate real secrets from false positives. A voting
   ensemble of logistic regression, naive Bayes and SVM reduced false positives
   considerably. *Relevance:* this establishes that pure regular expressions
   generate many false positives, especially for generic passwords. That is
   the weakness our lookalike classes are designed to measure. Machine
   learning is explicitly **out of scope** for this project.

**Gitleaks** [gitleaks_repo] combines curated rules, per-rule keywords,
optional per-rule entropy thresholds, stopwords and allowlists. Its `git` mode
scans the patches produced by `git log -p`, so it covers the full history. Its
README states that the project is now feature-complete, with future releases
limited to security patches, and that the author's focus has moved to a
successor project. This affects the external validity of any Gitleaks result
(see the methodology, Section 11).

## 4. Tool comparisons and benchmark datasets

**SecretBench (Basak et al., MSR 2023)** [basak2023secretbench] is a labelled
dataset of 97,479 candidate secrets, of which 15,084 are true secrets. They
were mined from 818 public GitHub repositories and labelled manually, and
cover 49 languages and 311 file types. **Basak et al. (ESEM 2023)**
[basak2023comparative] used it to compare five open-source and four
proprietary tools. On that benchmark, GitHub Secret Scanner had the highest
precision (75%), followed by Gitleaks (46%). Gitleaks had the highest recall
(88%). The authors attribute false positives to generic regular expressions and
ineffective entropy calculation, and recommend choosing tools according to the
secret types present in a project.

*Relevance and positioning:*

- These numbers are the closest prior evidence about Gitleaks. They come from
  a different dataset, tool version and labelling procedure, so our results
  will **not** be directly comparable. They can only be discussed side by
  side.
- **SecretBench cannot be used in this project.** It contains secrets mined
  from public repositories, which conflicts with the constraint that no real
  credentials are used. This motivates a **synthetic** benchmark with
  ground truth that is known by construction.
- The ESEM recommendation to choose tools by secret type supports our
  **per-category** analysis.

## 5. Prevention and secret-management practices

**Basak et al. (IEEE SecDev 2022)** [basak2022practices] derived 24 practices
in six categories from a grey-literature review. Local environment variables
and external secret-management services are the most recommended ways to keep
secrets out of code. Version-control scanning tools and short-lived secrets
are recommended to avoid and limit exposure. The **OWASP Secrets Management
Cheat Sheet** [owasp_secrets_cheatsheet] recommends:

- running detection at the developer level (IDE or pre-commit hook);
- using one standard test secret per secret type to reduce false positives;
- re-evaluating tools and possibly running several;
- balancing entropy-based detection so human-made passwords are not missed.

For incident response it prescribes revoke, rotate, delete and log, and warns
that rewriting Git history has side effects. The **Git documentation**
[git_githooks] specifies that a non-zero exit of a `pre-commit` hook aborts the
commit. It also states that hooks can be bypassed with `--no-verify` and live
in the local hooks directory. *Relevance:* these sources define the prevention
workflow we implement and its known limitation (bypass, per-clone
installation).

## 6. Evaluation methodology

- **Saito and Rehmsmeier (PLoS ONE 2015)** [saito2015precision] show that on
  imbalanced data, precision–recall analysis is more informative than ROC
  analysis. In our benchmark the ratio of secrets to lookalikes is a design
  choice, so precision depends on it. We therefore also report recall and the
  false-positive rate, which do not depend on that ratio.
- **Wohlin et al. (2012)** [wohlin2012experimentation] provide the standard
  framework for experiments in software engineering, including the
  classification of threats to validity used in the methodology document.

## 7. Synthesis and research gap

| Study | Data | Ground truth | Compares to a simple baseline? | History-only secrets analysed separately? | Lookalike negatives designed a priori? |
|-------|------|-------------|-------------------------------|---------------------------------------|---------------------------------------|
| Meli et al. 2019 | Real public GitHub | Manual/automatic validation of a sample | No | No | No |
| Sinha et al. 2015 | Sample of GitHub projects | Manual | Compares several methods | Not reported in the abstract | No |
| Saha et al. 2020 | Repository scan output | Manual labels | Regex vs regex + ML | Not reported in the abstract | No |
| Basak et al. 2023 (SecretBench, ESEM) | 818 real repositories | Manual labels | Tool vs tool | Not reported in the abstract | No |
| **This project** | **Synthetic, generated locally** | **Known by construction** | **Yes (regex baseline)** | **Yes** | **Yes** |

The "not reported" cells reflect what we verified from abstracts and metadata.
The team must confirm them against the full texts before the final report.

**Gap addressed.** Within the sources reviewed, tool evaluations rely on real
repositories with manual labels. That approach gives realism, but labels are
uncertain, real secrets are involved, and the setup is hard to reproduce. We
did not find a controlled study that:

1. quantifies what a curated tool such as Gitleaks adds over a transparent,
   frozen regular-expression baseline;
2. under fully known ground truth;
3. with history-only secrets and a priori lookalike classes analysed
   separately.

The project contributes such a controlled, reproducible benchmark. It does not
claim to replace evaluations on real data; it complements them. External
validity is therefore its main limitation.

## 8. Verification status of references

| Key | Type | Verified via | Read in full by team? |
|-----|------|-------------|----------------------|
| meli2019howbad | Peer-reviewed (NDSS) | NDSS PDF, DOI | TODO |
| basak2023secretbench | Peer-reviewed (MSR) | arXiv, NSF PAR (pages 347–351), Crossref (DOI 10.1109/MSR59073.2023.00053) | TODO |
| basak2023comparative | Peer-reviewed (ESEM) | arXiv, author page DOI | TODO |
| sinha2015detecting | Peer-reviewed (MSR) | Author PDF, DOI record | TODO |
| saha2020secrets | Peer-reviewed (COMSNETS) | Author PDF, AMiner record (DOI not yet confirmed) | TODO |
| krause2023pushed | Peer-reviewed (USENIX Security) | USENIX page, CISPA record (pages 2527–2544) | TODO |
| basak2022practices | Peer-reviewed (SecDev) | NSF PAR (pages 69–76), arXiv | TODO |
| rahman2019sevensins | Peer-reviewed (ICSE) | ICSE page, library record (pages 164–175; DOI not yet confirmed) | TODO |
| saito2015precision | Peer-reviewed (PLoS ONE) | PMC, DOI | TODO |
| wohlin2012experimentation | Textbook (Springer) | Springer, Lund University record | TODO |
| mitre_cwe798 | Authoritative standard | cwe.mitre.org | n/a |
| owasp_secrets_cheatsheet | Authoritative guidance | cheatsheetseries.owasp.org | n/a |
| gitleaks_repo | Tool documentation | github.com/gitleaks/gitleaks | n/a |
| git_githooks | Official documentation | git-scm.com | n/a |
| gitguardian2026sprawl | Industry report (grey literature) | gitguardian.com, press coverage | n/a |
