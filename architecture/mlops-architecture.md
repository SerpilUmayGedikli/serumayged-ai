# MLOps Architecture

```text
Dataset card + acquisition script → versioned experiment config → isolated training
    → evaluation report + metrics → reviewed model artifact store → FastAPI inference
                                     ↘ MLflow tracking / local registry metadata
Inference telemetry → Prometheus-compatible metrics → Grafana; application logs → Loki
```

Dataset versioning uses immutable source URLs/checksums and small metadata manifests; large data stays outside Git. Model versions use a semantic name, source commit, dataset manifest hash, environment lockfile, metric summary and artifact path. MLflow is planned as local tracking, not a managed paid service. Evaluation must occur before promotion; inference monitoring covers health, latency, error rate and, where safe, basic input/output distribution summaries without retaining private payloads.
