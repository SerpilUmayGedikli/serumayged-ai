# Planned ERD

```mermaid
erDiagram
  APPLICATION ||--o{ AI_EXPERIMENT : records
  AI_EXPERIMENT }o--|| MODEL_REGISTRY : produces
  AI_EXPERIMENT }o--|| DATASET_REGISTRY : uses
  APPLICATION { uuid id PK }
  AI_EXPERIMENT { uuid id PK uuid application_id FK text status }
  MODEL_REGISTRY { uuid id PK text version text artifact_reference }
  DATASET_REGISTRY { uuid id PK text source_url text license }
  SYSTEM_AUDIT { uuid id PK text event_type timestamptz occurred_at }
```

Primary keys are UUIDs. Foreign keys enforce experiment relationships; unique `(model_id, version)` and source checksum constraints are planned. Data retention and exact columns require future privacy review.
