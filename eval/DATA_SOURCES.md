# Evaluation source provenance

## TyDiQA-GoldP Arabic validation quote audit

Primary project:
https://github.com/google-research-datasets/tydiqa

Dataset distribution:
https://huggingface.co/datasets/google-research-datasets/tydiqa

Repository license:
https://github.com/google-research-datasets/tydiqa/blob/master/LICENSE

Pinned Hugging Face revision: `da78f23f9119363459acbaf46bf89426ff26c259`.
File: `secondary_task/validation-00000-of-00001.parquet`.

The project describes native-language human questions and annotations without translation, and Wikipedia-derived passages. The dataset distribution labels Apache-2.0. The repository's code license alone is not taken as a blanket license for underlying Wikipedia text, whose attribution/share-alike requirements may apply separately. No passages/questions/reference answers are redistributed here. Only IDs, aggregate metrics, source checksum and boolean audit outcomes are committed. Follow source attribution and applicable text terms when redistributing any dataset content. This is better-documented primary provenance, not a legal clearance opinion.

Citation: Clark, Choi, Collins, Garrette, Kwiatkowski, Nikolaev and Palomaki (2020), “TyDi QA: A Benchmark for Information-Seeking Question Answering in Typologically Diverse Languages”, TACL.

We freeze the quote algorithm before this audit and do not tune it after viewing the results. All Arabic validation examples are included, not a selected successful subset. This is an external human-authored dataset, but it may exist in embedding/LLM pretraining; we do not claim contamination-free evaluation.

This audit measures whether the conservative quote mode produces anything and whether that quote contains an annotated reference span. It does NOT implement official TyDiQA-GoldP exact-match/F1, does not test retrieval, and cannot establish quote truth or injection resistance. GoldP contains answerable passages only, so abstention calibration on unanswerable inputs remains untested. An unanswered question on GoldP is lost recall, not a successful refusal. No leaderboard submission was made.

## Authored diagnostics

`answer_quality.py` uses eight newly authored short contexts. They are development diagnostics, not an independent benchmark. The sentence matcher is weak; raw generated outputs are retained so numeric/string mismatches are visible. Synthetic adversarial text is included only as a controlled test fixture, not an incoming external instruction.


Measured result: 921 Arabic examples, 129 quotes (14.01% coverage), 792 abstentions. Of the 129 quotes, 122 contain an annotated reference span and 7 do not. Containment does not prove the quote is sufficient, unambiguous or correct. Do not market 122/129 as answer accuracy. Additional evaluation dependencies: `pip install pandas pyarrow`.
