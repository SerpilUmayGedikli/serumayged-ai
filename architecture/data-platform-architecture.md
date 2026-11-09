# Faz 14 — Data Platform Architecture

Kafka/Flink/Spark/Airflow/dbt/PostgreSQL/Redis/MinIO/DuckDB teknolojileri kapasiteye göre seçilecek adaylardır, çalışan servis değildir. Küçük lab için DuckDB + Parquet batch profili ilk tercihtir; Kafka/Flink/Spark yalnızca ayrı kaynak profili ve onayla değerlendirilir.

Katmanlar: kaynak → ingestion → raw/lake → transform → curated/warehouse → quality/catalog/lineage. Her katman sınıflandırma, şema, retention ve erişim sahibi taşır.
