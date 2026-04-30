# tradeshow-enricher

Trade-show / conference attendee list enricher. Take a CSV of attendees,
return a CSV of fit-scored leads with company size, industry, recent
news, and a one-line fit reasoning.

## Pricing

- **$1-3 per enriched lead** at volume
- **$499 per event** flat-rate (up to 1000 attendees)
- **Subscription** $1,499/mo for an outbound team that hits 4+ events/yr

## Why this works

After a trade show, sales teams have a cluttered list. Apollo/ZoomInfo
auto-enrich gives raw fields but not fit-score. This product gives
sortable, ICP-aware ranking — the difference between "follow up with
1000" and "follow up with the 50 most likely to buy."

## Run

```powershell
cd C:\openclaw-products\tradeshow-enricher
python -m venv .venv
.\.venv\Scripts\activate
pip install -e .

# CSV columns: full_name, company, company_url, title (optional)
tradeshow enrich \
  --csv-file ces2026-attendees.csv \
  --icp-file icp.md \
  --min-fit 0.6 \
  --out ces2026-enriched.csv
```

## Roadmap
- [ ] LinkedIn enrichment (via Apollo / Clay API)
- [ ] Email-finder (Hunter / RocketReach)
- [ ] Recent news pull (Google News API)
- [ ] Direct CRM push (HubSpot / Salesforce)
