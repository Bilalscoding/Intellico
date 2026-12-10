# Adapter evaluation quick start

Set the authorized adapter ID in the shell variable `ADAPTER_PATH` and supply `HUGGINGFACE_TOKEN` privately if required. From this directory run `python test_model.py`, `python test_tasks.py`, `python evaluate_model.py --runs 10 --duration 30` and `python compare_models.py`. These scripts can also take a model ID through `--repo-id`. For Flask with the same Hub adapter, set `USE_HUGGINGFACE_REPO=true` in the backend environment. [Evaluation details](TESTING_GUIDE.md)
