# Extractive span baseline, preliminary subset

This is a **custom pretrained-model baseline scored with the upstream official SQuAD v1.1 script** recommended by TyDiQA-GoldP. It is not the official TyDiQA baseline implementation and is not a leaderboard submission.

Model: https://huggingface.co/deepset/xlm-roberta-base-squad2

Pinned model revision: `a5fab9908c8d856e8c583fd41ba6d92444e46477`.
Publisher model license: CC-BY-4.0. Attribute deepset and model authors Branden Chan, Timo Möller, Malte Pietsch and Tanay Soni. Model card describes SQuAD 2.0 training, not Arabic task-specific training. It does not claim these Arabic results.

Scorer source, pinned upstream revision:
https://github.com/allenai/bi-att-flow/blob/49004549e9a88b78c359b31481afa7792dbb3f4a/squad/evaluate-v1.1.py

The scorer is downloaded separately for local execution; it is not copied into this repository. Metric normalization is the upstream scorer's English-style punctuation/article handling, not a newly invented Arabic score.

## Run and result

Deterministic first 100 Arabic validation IDs after lexicographic sorting, from the same previously viewed TyDiQA-GoldP validation distribution. This is a preliminary subset, not all 921 and not a new untouched test set. It was chosen by ID before inference, not after observing success. Fixed decoder: context-only spans up to 40 tokens, 384-token windows with stride 128, maximum raw start+end logit versus minimum CLS null score, threshold 0. No threshold tuning performed. This custom decoder is not the Transformers pipeline, and scores are logit margins, not calibrated probabilities.

Upstream scorer result: **42.0 exact match, 55.84558 token F1** on 100 questions. 14 empty answers. CPU latency excludes model loading: mean 1.003s, median 0.344s, p95 9.775s. Long contexts create multiple windows. No inference throughput or production-SLO claim.

The model/decoder remains evaluation-only. The serving default stays conservative quote mode. No claim of prompt-injection resistance, reliable unanswerable detection, source truth or cross-domain quality. The subset metric must not be directly compared to full-set quote containment as if it were the same task or sample.

Use a separate environment with `eval/span-requirements.txt`; Transformers 5 removed the question-answering pipeline, and current sentence-transformers 6 requires Transformers 5. The script uses direct model logits under Transformers 4.57.6. Install a suitable free CPU torch build separately.

```bash
PYTHONPATH=src python eval/span_baseline.py --source /path/validation.parquet --limit 100
python /path/to/upstream/evaluate-v1.1.py /tmp/tydiqa-span-gold.json /tmp/tydiqa-span-predictions.json
```

Private temporary files contain source questions/passages and predictions. Do not commit them. Committed evidence has IDs, offsets, margins, latencies and aggregate metrics only. Dataset source/rights caveats are in `DATA_SOURCES.md`. Full-set scoring, decoder tests, human error analysis and independent held-out review remain before promotion.
