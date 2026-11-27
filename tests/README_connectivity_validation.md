# Edge connectivity validation (anc-main)

After deploying Phase 1 connectivity fix:

```bash
docker stats ANC-RQ-Worker ANC-FastAPI ANC-Redis
docker compose logs -f rq-worker
```

| Test | Mapped nodes | Expected |
|------|----------------|----------|
| Smoke | ~100 | Full pipeline OK |
| Medium | ~5,000 | Connectivity < 1 min, worker RAM < 2 GB |
| Production replay | ~18,000 | Connectivity < 5 min, worker RAM < 5 GB, VM stays SSH-able |

Log markers: `Edge search complete`, `pairs not found` as a count (not millions).

Run unit tests locally:

```bash
python -m unittest tests.test_get_nodes_connectivity -v
```
