# Next Steps

## Priority 1
- Add asynchronous ingestion pipeline (job queue + retries + dead-letter behavior).
- Add source-level and chunk-level ACL model and enforce during retrieval.
- Expand integration tests against real Postgres+pgvector (ingestion + auth + citation paths).

## Priority 2
- Implement Slack API ingestion (OAuth + app token flow + incremental sync).
- Add Jira incremental sync using `updated` checkpoints and deletion handling.
- Add citation permalink enrichment for Slack messages when workspace context is available.

## Priority 3
- Add streaming chat responses and token/cost telemetry.
- Improve metrics exposure to Prometheus format with latency histograms.
- Add frontend shell for chat + artifact review/edit workflow.

## Priority 4
- Add multi-project/org admin flows and bootstrap management APIs.
- Introduce rate limiting and API key/session auth.
- Evaluate reranker support for higher-precision retrieval.
