# AI Startup Salaries Live (2026-12-22)

Daily auto-updating open dataset of **3,513 live jobs** and **2,324 published salaries** across **34 top AI and tech startups** (OpenAI, Harvey, Ramp, Sierra, Perplexity, Baseten, Cohere, Fireworks AI, LangChain, and more) fetched from official public AshbyHQ JSON APIs (`includeCompensation=true`).

- **Live Searchable Page:** https://rcarloc.github.io/ai-startup-salaries-live/
- **Download CSV:** https://raw.githubusercontent.com/rcarloc/ai-startup-salaries-live/main/data/salaries-latest.csv
- **Download JSON:** https://raw.githubusercontent.com/rcarloc/ai-startup-salaries-live/main/data/salaries-latest.json
- **Daily Changes:** `+3513` new / `-0` closed ([`data/daily-changes.json`](data/daily-changes.json))
- **Automate Custom Watchlists / Slack Alerts:** [`accommodating_fuel/ashby-jobs-delta-scraper`](https://apify.com/accommodating_fuel/ashby-jobs-delta-scraper) (`$0.40/1K` jobs, `$0` add-ons) · [`ats-jobs-delta-scraper`](https://apify.com/accommodating_fuel/ats-jobs-delta-scraper) (6 ATS platforms)

## Top 20 Highest-Paying Live Roles

| Company | Role | Location | Published Salary | Equity |
|---|---|---|---|---|
| Mercor | [Mercor AI Safety Fund Grants](https://jobs.ashbyhq.com/mercor/1d59ce50-4207-4d95-b7fd-5a01e90b0897) | San Francisco | $5,000,000 | — |
| OpenAI | [Software Engineer, Workload Validation](https://jobs.ashbyhq.com/openai/e9cf36bb-7663-4dd7-a3a4-f18628bb4703) | San Francisco | $850,000 – $1,100,000 | — |
| OpenAI | [Research Scientist / Research Engineer - Foundations, Search](https://jobs.ashbyhq.com/openai/020b2aae-8be0-408c-ab49-20eefa8541af) | San Francisco | $380,000 – $850,000 | Yes |
| OpenAI | [Research Scientist / Research Engineer - Web Understanding and Structured Retrieval, Search](https://jobs.ashbyhq.com/openai/1441816f-6429-426e-8f6d-8e5930a818f9) | San Francisco | $380,000 – $850,000 | Yes |
| OpenAI | [Research Scientist / Research Engineer, Safety + Alignment, Search](https://jobs.ashbyhq.com/openai/5ef10e09-2b3f-41de-b77c-829787302101) | San Francisco | $380,000 – $850,000 | Yes |
| Cohere | [VP of Sales - Public Sector](https://jobs.ashbyhq.com/cohere/49a6485c-c449-4e07-8001-cafc97a39a13) | Toronto | $560,000 – $675,000 | Yes |
| Cohere | [VP of Services, Customer Success & Support](https://jobs.ashbyhq.com/cohere/068e9b49-e22b-493c-824f-0cc52840c80c) | Toronto | $570,000 – $675,000 | Yes |
| Ramp | [Manager, Account Executive, Strategic](https://jobs.ashbyhq.com/ramp/f9d015d7-d5cb-450b-9936-afd8d1c4f4cc) | Remote (US) | $520,000 – $620,000 | Yes |
| OpenAI | [Researcher, Training](https://jobs.ashbyhq.com/openai/97d3670c-e75a-4bb2-a235-171765f5f10e) | San Francisco | $300,000 – $600,000 | Yes |
| OpenAI | [Engineering Manager, MLE](https://jobs.ashbyhq.com/openai/8caa3654-aa0e-48f3-a231-5e9dc276253d) | San Francisco | $500,000 – $555,000 | Yes |
| OpenAI | [Machine Learning Engineer, Monetization AI/ML](https://jobs.ashbyhq.com/openai/80f9f564-d789-47bc-91c3-3babf5a1a33d) | San Francisco | $381,000 – $555,000 | Yes |
| Perplexity | [Member of Technical Staff (Perplexity Frontier Research)](https://jobs.ashbyhq.com/Perplexity/849874fd-ccb4-4d7e-8551-29c5a418e2c7) | New York City | $250,000 – $550,000 | Yes |
| OpenAI | [Engineering Manager, Core Experimentation](https://jobs.ashbyhq.com/openai/eda0d516-94bd-4257-9679-aded0d709fba) | Seattle | $510,000 – $536,000 | Yes |
| OpenAI | [Principal Software Engineer, ChatGPT Education and Learning](https://jobs.ashbyhq.com/openai/40de0618-fb19-443d-85fd-ba690d3721a8) | San Francisco | $459,000 – $536,000 | — |
| OpenAI | [Principal Software Engineer, Productivity](https://jobs.ashbyhq.com/openai/dd9c7c04-7181-4c65-9c6a-0e04313e3707) | New York City | $459,000 – $536,000 | — |
| OpenAI | [Software Engineer - Data Aquisition (systems)](https://jobs.ashbyhq.com/openai/70aaaafa-fe2f-4409-9a72-c0faf50d7d01) | San Francisco | $295,000 – $536,000 | Yes |
| Mercor | [Member of Technical Staff, Enterprise Evals Platform](https://jobs.ashbyhq.com/mercor/35e1923b-3c1c-4bb4-94d6-ef3a529ef871) | San Francisco | $220,000 – $525,000 | Yes |
| Mercor | [Member of Technical Staff, Enterprise Evals Platform](https://jobs.ashbyhq.com/mercor/505df33d-4051-41b7-baa1-82723f3c1229) | New York City | $220,000 – $525,000 | Yes |
| Mercor | [Head of Fraud Engineering](https://jobs.ashbyhq.com/mercor/f455b12b-7982-46d4-a46a-df018203b559) | San Francisco | $250,000 – $520,000 | Yes |
| Mercor | [Head of Fraud Engineering](https://jobs.ashbyhq.com/mercor/76a155d1-bd69-49a0-9928-c42dc8764f2d) | New York City | $250,000 – $520,000 | Yes |

## Methodology

A daily GitHub Action (`08:00 UTC`) executes [`scripts/build_dataset.py`](scripts/build_dataset.py) (stdlib-only Python) against public `api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true` feeds, diffs against the prior snapshot, and publishes static pre-rendered HTML, CSV, and JSON. Data belongs to the respective employers; verify terms directly on each posting.
