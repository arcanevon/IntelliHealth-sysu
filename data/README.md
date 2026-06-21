# Sample Data

This directory contains synthetic health records for local development and testing.

- `demo_health_data.csv`: multi-day demo dataset used by `scripts/seed_demo.py`.
- `sample_health_data.csv`: additional import sample.
- `csv_template.csv`: empty template showing the accepted columns.

The data does not represent real individuals. Before running the seed script, set a local-only password if desired:

```bash
# PowerShell
$env:DEMO_PASSWORD="your-local-password"

# macOS/Linux
export DEMO_PASSWORD="your-local-password"
```

Never reuse a seeded local account or password in a shared deployment.
