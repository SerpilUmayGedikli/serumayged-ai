# Faz 13 — AI/ML Platform Architecture

SGAI-AI01 deney/çıkarım, SGAI-MLO01 metadata/registry kimliğidir. Python, PyTorch, scikit-learn, Transformers, MLflow, FastAPI, ONNX Runtime, Qdrant, vLLM, Ollama ve TensorBoard yalnızca teknoloji değerlendirmesidir. 4 GB VRAM nedeniyle büyük model eğitimi ve yerel büyük model servis varsayımı yasaktır.

Akış: sentetik/veri manifesti → doğrulama → deney → değerlendirme → onaylı registry → sınırlı serving tasarımı → izleme. Model/dataset indirilmez, eğitim başlatılmaz.
