# Faz 12 — Kubernetes Architecture

SGAI-K8S01, tek Docker Engine ve 16 GB host sınırına uygun **PLANNED** küçük lab kimliğidir. k3s, kind, k3d, Minikube ve kubeadm seçenekleri karşılaştırılır; bu repoda cluster oluşturulmaz. Control-plane/worker ayrımı, Helm/Kustomize paketleme ve Argo CD/Flux GitOps yalnızca tasarımdır.

Namespace modeli: `platform`, `apps`, `data`, `ml`, `monitoring`, `security`; her namespace quota, limit range, RBAC ve NetworkPolicy ile sınırlandırılmalıdır. Secret manifestleri gerçek değer taşımaz; dış secret sağlayıcısı referansı uygulama öncesi seçilir.
