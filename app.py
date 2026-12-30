import itertools
from datetime import date
from typing import List, Dict, Any

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Multi-City Travel Optimizer", page_icon="✈️", layout="wide")

# -------------------------------------------------------------------
# Transport provider contract. Replace MockTransportProvider with live
# flight/train/bus providers as API/partner access becomes available.
# -------------------------------------------------------------------
class TransportProvider:
    def search(self, origin: str, destination: str, travel_date: date,
               passengers: int = 1) -> List[Dict[str, Any]]:
        raise NotImplementedError


class MockTransportProvider(TransportProvider):
    """Illustrative Vietnam data only. Not live fares or availability."""

    def __init__(self):
        self.routes = {
            ("Bangalore", "Ho Chi Minh City"): [
                ("flight", 9000, 5.5, "Direct/connecting example", "Mock Flights"),
            ],
            ("Bangalore", "Da Nang"): [
                ("flight", 12000, 7.0, "Connecting example", "Mock Flights"),
            ],
            ("Bangalore", "Hanoi"): [
                ("flight", 14000, 5.0, "Direct/connecting example", "Mock Flights"),
            ],
            ("Ho Chi Minh City", "Da Nang"): [
                ("flight", 4000, 1.5, "Domestic flight example", "Mock Flights"),
                ("train", 2000, 19.0, "Sleeper/seat example", "Mock Rail"),
                ("bus", 1500, 21.0, "Sleeper bus example", "Mock Bus"),
            ],
            ("Da Nang", "Hanoi"): [
                ("flight", 3000, 1.5, "Domestic flight example", "Mock Flights"),
                ("train", 1500, 16.0, "Overnight train example", "Mock Rail"),
                ("bus", 1000, 15.0, "Sleeper bus example", "Mock Bus"),
            ],
            ("Ho Chi Minh City", "Hanoi"): [
                ("flight", 4500, 2.1, "Domestic flight example", "Mock Flights"),
                ("train", 2500, 33.0, "Long-distance train example", "Mock Rail"),
                ("bus", 1800, 36.0, "Long-distance bus example", "Mock Bus"),
            ],
            ("Ho Chi Minh City", "Bangalore"): [
                ("flight", 9000, 5.5, "Direct/connecting example", "Mock Flights"),
            ],
            ("Da Nang", "Bangalore"): [
                ("flight", 12000, 7.0, "Connecting example", "Mock Flights"),
            ],
            ("Hanoi", "Bangalore"): [
                ("flight", 15000, 5.5, "Direct/connecting example", "Mock Flights"),
            ],
        }
        # Add reverse internal routes with illustrative equivalent options.
        for (a, b), options in list(self.routes.items()):
            if a != "Bangalore" and b != "Bangalore" and (b, a) not in self.routes:
                self.routes[(b, a)] = list(options)

    def search(self, origin, destination, travel_date, passengers=1):
        options = self.routes.get((origin, destination), [])
        return [
            {
                "mode": mode,
                "origin": origin,
                "destination": destination,
                "departure_date": travel_date.isoformat(),
                "price": int(price) * passengers,
                "currency": "INR",
                "duration_hours": float(duration),
                "details": details,
                "provider": provider,
                "availability": "illustrative",
            }
            for mode, price, duration, details, provider in options
        ]


def route_options(provider, route, start_date, passengers):
    """Get all available transport choices for every leg in a route."""
    legs = []
    for i, (origin, destination) in enumerate(zip(route[:-1], route[1:])):
        # MVP approximation: one calendar day per transfer leg.
        # Live version must use actual arrival/departure times and stay lengths.
        travel_date = start_date
        choices = provider.search(origin, destination, travel_date, passengers)
        if not choices:
            return None
        legs.append(choices)
    return legs


def evaluate_route(route, provider, start_date, passengers, preference):
    legs = route_options(provider, route, start_date, passengers)
    if legs is None:
        return None

    selected = []
    for choices in legs:
        if preference == "Cheapest":
            choice = min(choices, key=lambda x: x["price"])
        elif preference == "Fastest":
            choice = min(choices, key=lambda x: x["duration_hours"])
        else:
            # Balanced: normalize each leg's price and duration, then give
            # them equal weight. This is an MVP heuristic, not a global schedule solver.
            min_price = min(x["price"] for x in choices)
            max_price = max(x["price"] for x in choices)
            min_time = min(x["duration_hours"] for x in choices)
            max_time = max(x["duration_hours"] for x in choices)
            def score(x):
                p = 0 if max_price == min_price else (x["price"] - min_price) / (max_price - min_price)
                t = 0 if max_time == min_time else (x["duration_hours"] - min_time) / (max_time - min_time)
                return 0.5 * p + 0.5 * t
            choice = min(choices, key=score)
        selected.append(choice)

    return {
        "route": route,
        "preference": preference,
        "legs": selected,
        "total_cost": sum(x["price"] for x in selected),
        "total_hours": sum(x["duration_hours"] for x in selected),
        "modes": " → ".join(x["mode"].title() for x in selected),
    }


def optimize(origin, destinations, provider, start_date, passengers, preferences):
    results = {p: [] for p in preferences}
    # Keep the origin fixed and the final return to origin fixed.
    for ordering in itertools.permutations(destinations):
        route = [origin, *ordering, origin]
        for pref in preferences:
            result = evaluate_route(route, provider, start_date, passengers, pref)
            if result:
                results[pref].append(result)
    for pref in results:
        if pref == "Cheapest":
            results[pref].sort(key=lambda x: (x["total_cost"], x["total_hours"]))
        elif pref == "Fastest":
            results[pref].sort(key=lambda x: (x["total_hours"], x["total_cost"]))
        else:
            # Rank balanced routes on normalized total cost/time across candidate routes.
            items = results[pref]
            if items:
                costs = [x["total_cost"] for x in items]
                times = [x["total_hours"] for x in items]
                cmin, cmax = min(costs), max(costs)
                tmin, tmax = min(times), max(times)
                for x in items:
                    cn = 0 if cmax == cmin else (x["total_cost"] - cmin) / (cmax - cmin)
                    tn = 0 if tmax == tmin else (x["total_hours"] - tmin) / (tmax - tmin)
                    x["_score"] = 0.5 * cn + 0.5 * tn
                items.sort(key=lambda x: (x["_score"], x["total_cost"], x["total_hours"]))
    return results


def money(v):
    return f"₹{v:,.0f}"


st.title("✈️ Multi-City Travel Optimizer")
st.caption("Prototype: route ordering + flight/train/bus trade-offs. Transport data below is illustrative mock data, not live quotes.")

with st.sidebar:
    st.header("Trip details")
    origin = st.text_input("Starting and return city", "Bangalore").strip()
    destinations_text = st.text_area(
        "Fixed destinations (comma-separated)",
        "Ho Chi Minh City, Da Nang, Hanoi",
        height=90,
    )
    start_date = st.date_input("Trip start date", value=date(2027, 2, 10))
    end_date = st.date_input("Trip end date", value=date(2027, 2, 18), min_value=start_date)
    passengers = st.number_input("Passengers", min_value=1, max_value=9, value=1)
    budget = st.number_input("Total transport budget (INR)", min_value=0, value=40000, step=1000)
    preferences = st.multiselect(
        "Optimization preferences",
        ["Cheapest", "Best value", "Fastest"],
        default=["Cheapest", "Best value", "Fastest"],
        help="Select one or more itinerary rankings. Each selected preference returns its own best route.",
    )
    top_n = st.slider("Alternative routes to show", 1, 5, 3)

destinations = [x.strip() for x in destinations_text.split(",") if x.strip()]
destinations = list(dict.fromkeys(destinations))

if st.button("Find best itineraries", type="primary", use_container_width=True):
    if not origin:
        st.error("Enter a starting city.")
    elif len(destinations) < 1:
        st.error("Add at least one destination.")
    elif origin in destinations:
        st.error("The starting city should not also appear in the destination list.")
    elif len(destinations) > 8:
        st.error("This MVP supports up to 8 destinations. Larger lists need a bounded search strategy.")
    elif not preferences:
        st.error("Select at least one optimization preference.")
    elif end_date <= start_date:
        st.error("End date must be after start date.")
    else:
        provider = MockTransportProvider()
        with st.spinner("Evaluating destination orders and transport modes..."):
            results = optimize(origin, destinations, provider, start_date, int(passengers), preferences)

        st.subheader("Recommended itineraries")
        st.info(
            f"Evaluated {len(list(itertools.permutations(destinations)))} destination orders. "
            "The prototype chooses a transport mode independently for each leg; it does not yet validate live schedules, "
            "connection feasibility, or exact stay durations."
        )
        for pref in preferences:
            st.markdown(f"### {pref}")
            ranked = results.get(pref, [])
            if not ranked:
                st.warning(f"No mock transport data found for all legs under {pref}. Add route data or connect a provider.")
                continue
            for rank, item in enumerate(ranked[:top_n], start=1):
                route_text = " → ".join(item["route"])
                with st.expander(f"#{rank} · {route_text} · {money(item['total_cost'])} · {item['total_hours']:.1f} travel hrs", expanded=(rank == 1)):
                    c1, c2, c3 = st.columns(3)
                    c1.metric("Total transport cost", money(item["total_cost"]))
                    c2.metric("In-vehicle / flight time", f"{item['total_hours']:.1f} hrs")
                    c3.metric("Budget status", "Within budget" if item["total_cost"] <= budget else "Over budget")
                    leg_df = pd.DataFrame([
                        {
                            "Leg": f"{leg['origin']} → {leg['destination']}",
                            "Mode": leg["mode"].title(),
                            "Fare": money(leg["price"]),
                            "Duration (hrs)": leg["duration_hours"],
                            "Provider": leg["provider"],
                            "Data status": "Mock estimate",
                        }
                        for leg in item["legs"]
                    ])
                    st.dataframe(leg_df, hide_index=True, use_container_width=True)
                    st.caption(
                        "Trade-off: " +
                        ", ".join(f"{x['mode']} {money(x['price'])} / {x['duration_hours']}h" for x in item["legs"])
                    )
                    st.warning("These are sample values for testing the optimizer, not bookable prices or verified schedules.")

        st.subheader("How to interpret this prototype")
        st.write(
            "- Cheapest selects the lowest-fare transport option on each leg and ranks complete destination orders by total fare.\n"
            "- Fastest selects the shortest-duration option on each leg and ranks complete destination orders by total travel time.\n"
            "- Best value uses an equal-weight normalized cost/time heuristic. These weights should become user-configurable.\n"
            "- Budget is a flag, not a hard filter, so you can still see the trade-offs when every route exceeds budget."
        )
else:
    st.subheader("What this MVP does")
    st.markdown(
        """
        - Tests every order of your fixed destinations.
        - Compares flights, trains and buses for each transfer.
        - Produces separate cheapest, best-value and fastest recommendations.
        - Shows each leg's fare, mode and travel time.
        """
    )
    st.subheader("Current limitations")
    st.markdown(
        """
        - Uses mock Vietnam transport data only.
        - Does not yet use live SerpApi, railway or bus-provider data.
        - Does not yet model exact departure times, check-in, airport transfers, waiting time,
          overnight accommodation savings, or day-by-day stay allocation.
        - It assumes the same trip start date for every transfer in this first version.
        """
    )

st.divider()
st.caption("Next integration step: implement live provider adapters behind TransportProvider.search(), preserving the same normalized result schema.")
