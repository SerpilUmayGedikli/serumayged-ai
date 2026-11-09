# ADR-007: Hybrid AI Compute

**Status:** Accepted  
**Decision:** Run small ML/DL workloads and inference locally under WSL2 with isolated environments. Use temporary free notebook GPUs only when current quotas permit, retaining reproducibility metadata in the repository.  
**Consequences:** Larger training and LoRA are best-effort; no all-in-one environment, committed model weights or unverified GPU capability is permitted. Enterprise services and AI workloads run sequentially on this hardware.
