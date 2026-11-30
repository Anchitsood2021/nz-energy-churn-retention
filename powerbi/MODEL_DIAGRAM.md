# Model and filter paths

```mermaid
flowchart LR
    dim_region -->|region_key| dim_customer
    dim_customer -->|customer_key| fact_snapshot
    dim_customer -->|customer_key| fact_score
    dim_customer -->|customer_key| fact_evaluation
    dim_customer -->|customer_key| fact_reason
    dim_customer -->|customer_key| fact_event
    dim_date -->|date_key| fact_snapshot
    dim_date -->|date_key| fact_score
    dim_date -->|date_key| fact_evaluation
    dim_date -->|date_key| fact_market
    dim_date -->|date_key| fact_event
    dim_model -->|model| fact_evaluation
    dim_model -->|model| fact_metric
    dim_model -->|model| fact_calibration
```

All links filter one way from the unique dimension key. Region -> Customer -> customer facts enforces regional RLS without ambiguous alternate paths. Disconnected global diagnostics are denied under the role. National EA context is public and intentionally remains visible. RiskMetric is a disconnected field parameter.
