# Evaluating the fine-tuned model

Use the same intended base model and authorized adapter in the model checks and Flask deployment. Keep any private token in the environment. The scripts read `ADAPTER_PATH` and `HUGGINGFACE_TOKEN` from the process environment.

- `python test_model.py` checks loading, basic responses and reported hardware usage.
- `python test_tasks.py` exercises summarization, classification, metadata, keywords and relationships. Inspect output format and relevance.
- `python evaluate_model.py --runs 10 --duration 30` evaluates observed latency and throughput. Where using `--data-dir`, supply permitted fixtures and document the sample size.
- `python compare_models.py` prints comparable responses for the base and adapter variants. Keep the prompt and context the same and inspect content quality against known paper passages.
- Run the live backend integration checks after deploying the same adapter locally. Record the exact adapter and base revisions, hardware, warm-up and observed outcomes.

If weights fail to load, verify private access, path, base compatibility and device. On out-of-memory errors, reduce competing workloads and check the available RAM or VRAM. [Backend testing](../../TESTING.md)
