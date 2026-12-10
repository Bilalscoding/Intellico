# QLoRA training

From this directory create a separate Python environment, then install `requirements.txt`. Use CUDA and compatible PyTorch and bitsandbytes for the default 4-bit training configuration. Put only approved instruction datasets in `../../training_data/training_datasets` relative to this directory. The optional processed-paper path and LoRA hyperparameters are defined in `config.py`.

```sh
python train_qlora.py --model Qwen/Qwen2.5-1.5B-Instruct --output-dir ./models/adapters/qwen-1.5b --epochs 3
```

Evaluate the adapter before use. Select a specific authorized Hugging Face repository if publishing through `push_to_hub.py --repo-id OWNER/REPOSITORY --adapter-dir ./models/adapters/qwen-1.5b`. Use a private write token or authenticated Hugging Face session. The script uploads the adapter and tokenizer artifacts. Review the repository's visibility and license before distribution. [Evaluation](TESTING_GUIDE.md)
