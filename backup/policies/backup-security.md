# Backup Security

Use encryption at rest/in transit, separate backup and restore operators, least privilege, audit records, protected key rotation/recovery process and offline/immutable-copy design. Encryption key loss can make data permanently unrecoverable. Daily service identity is not a Domain Admin/root identity. Never commit passwords, repository keys, dumps, `.env` values or certificates.
