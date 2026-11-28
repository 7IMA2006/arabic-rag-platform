# Different-domain diagnostic: classical religious Arabic

## What was tested

The unchanged pinned deepset XLM-R span model and decoder were run locally on all **274 QRCD v1.1 original holdout question-passage pairs**, not used for fitting or threshold tuning. This is a genuine change from encyclopedic Wikipedia to classical Qur'anic Arabic, but it is not a business/medical/legal evaluation and does not establish general Arabic coverage. The model remains evaluation-only; no theological answers or reference text are published here and the system is not a religious authority.

Primary dataset repository:
https://github.com/RanaMalhas/QRCD

Primary license:
https://github.com/RanaMalhas/QRCD/blob/main/LICENSE.md

Pinned revision: `459f974b26afc2c839c0be33009687cc72615e2b`.
Original file: `dataset/qrcd_v1.1_test.json`.
Original source SHA-256: `4948e10387de9e5673d415818e4d44b1f753013cfbc30cfc4c361c132b9fa982`.

The primary license file heading says CC-BY-ND, but its operative dataset link/text says **CC-BY-NC-ND-4.0**; use the restrictive linked terms, not the looser mirror metadata. Code/model license is separate. The original dataset was downloaded and converted privately for local noncommercial analysis. No original/adapted dataset, passage, question, answer, per-example text or prediction is redistributed. Only this aggregate analysis and provenance are published. Dataset rights are not relabeled as repository MIT. Source describes expert annotation and Tanzil simple-clean text; follow its original attribution and restrictions if obtaining it.

## Aggregate result and scoring caveat

The generic SQuAD v1.1 evaluator used in the other experiments gives **EM 1.45985 and token F1 3.79469**, with **250 empty predictions out of 274**. The QRCD-specific official scorer uses different Arabic normalization/segmentation and multi-answer measures. It was NOT run here. Therefore these are **generic cross-domain diagnostics, not official QRCD benchmark metrics**, and must not be ranked against QRCD leaderboard results. The original 274-pair holdout also differs from the smaller shared-task evaluation variant.

Most predictions abstained even with a gold passage. That is a failure to transfer to this domain, not successful safety behavior. The check does not test retrieval, unanswerable calibration, religious interpretation, provenance truth, or human-perceived quality. Model pretraining exposure cannot be ruled out. No model/threshold changes were made after seeing this result.

## Other leads screened, not claimed evaluated

- MAQA: https://doi.org/10.7910/dvn/y2jbez and its primary paper https://link.springer.com/article/10.1007/s13278-023-01077-w describe scraped medical Q&A. Free-form answers are not a ready span-QA benchmark; source-platform rights and patient-context concerns need further review.
- FALAH: https://huggingface.co/datasets/imaneumabderahmane/FALAH describes 104 expert-reviewed first-aid Q&A pairs and source derivation from medical portals. It is free-form, small, research-oriented and not a basis for autonomous medical use. Not evaluated here.
- M2LAMQA: https://huggingface.co/datasets/bahbib/M2LAMQA_Dataset declares CC-BY-NC-4.0 and research-only scraped consultation content. Not used.
- ASER primary paper: https://dl.acm.org/doi/10.1145/3579047 describes human-authored span QA over Al Jazeera news. Dataset access/license were not established in this pass, so not downloaded or scored.
- Sutur: https://huggingface.co/datasets/fr3on/sutur-arabic-books-qa describes CC-BY-4.0 book-derived QA, but questions are model/code generated and not a substitute for independent human evaluation. Not used.

Independent human review and rights-cleared non-religious business-domain evaluation remain open. This negative transfer result is evidence against broad readiness, not a reason to hide failures or select a better-looking subset.
