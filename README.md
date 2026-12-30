# Multi-City Travel Optimizer (MVP)

A Streamlit prototype that:
- Takes a starting/return city and a fixed destination list.
- Enumerates destination orders.
- Compares flight/train/bus options for each leg.
- Returns cheapest, best-value and fastest itineraries (multi-select).
- Shows leg-level fares and durations.

## Run locally

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

Open the local URL Streamlit prints (usually http://localhost:8501).

## Important data disclaimer

The included Vietnam prices and durations are **illustrative mock data**. They are not live quotes, confirmed schedules, or availability. Do not use them to book travel.

## Architecture

`TransportProvider.search(origin, destination, travel_date, passengers)` is the adapter contract.
Replace `MockTransportProvider` with separate live adapters for:
- Flights (e.g. SerpApi Google Flights, subject to API terms and response validation).
- Trains (official/authorized rail provider or partner).
- Buses (authorized operator/aggregator API or partner).

Keep provider-specific response parsing inside each adapter. Return the normalized fields used by the optimizer:
`mode, origin, destination, departure_date, price, currency, duration_hours, details, provider, availability`.

## Current MVP simplifications

- Origin is also the return city.
- It tests all destination permutations (up to 8 destinations).
- It selects a transport mode per leg using a simple fare/time heuristic.
- It does not yet enforce exact departure/arrival schedules, connection feasibility,
  destination stay durations, date-dependent fares, airport/station transfers, or real-time inventory.
- `Best value` is an equal-weight normalized fare/time heuristic, not a learned preference model.
- The date range is collected but not yet used to schedule each leg.

## Next engineering milestones

1. Add provider adapters and cache results to reduce API usage.
2. Model each transport option with actual departure/arrival timestamps.
3. Add stay-duration constraints and time-dependent route optimization.
4. Add door-to-door time and transfer costs (airport/station to accommodation).
5. Add Pareto-front output and user-adjustable cost/time weights.
6. Add tests for route feasibility, currency conversion, missing routes and ranking.
