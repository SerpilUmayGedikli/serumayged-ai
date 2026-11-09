# AI Infrastructure

## Separation

Training, evaluation, registry, inference and monitoring are distinct environments or containers. Never install all AI dependencies globally. Use a project-specific virtual environment or image, pinned dependency file, explicit seed, hardware record and small licensed demonstration data.

## Planned practical projects

| Project | Default data / approach | Compute and artifact |
| --- | --- | --- |
| Tabular classification | small open licensed tabular dataset; sklearn pipeline | CPU; config, metrics, serialized model outside Git |
| Tabular regression | small open licensed dataset; baseline/regressor | CPU; metrics and model card |
| Image classification | small licensed image subset; small CNN | GPU optional; checkpoints outside Git |
| Transfer learning | pretrained CNN, small data subset | GPU sequential; record base model license |
| NLP classification | compact pretrained model or classical baseline | CPU/GPU depending size; fixed split |
| Semantic search | licensed text samples, embeddings + Qdrant | CPU/small GPU; collection recreation script |
| Small LLM inference | quantized compatible model | target <3 GB VRAM or CPU fallback; no weights in Git |
| LoRA fine-tuning | only if small model/data fit or temporary free notebook permits | ephemeral GPU; persist configs/metrics |
| FastAPI serving | one selected tested model | local-only endpoint; health/latency metrics |
| MLflow tracking | local tracking server | metadata/config backed up; artifacts external to Git |

Every implementation requires a dataset card (source, license, acquisition), preprocessing description, architecture, hyperparameters, training environment, CPU/GPU requirement, metrics, evaluation, reproducibility instructions, limitations and artifact location. No training claim is valid without logs and evaluation output.
