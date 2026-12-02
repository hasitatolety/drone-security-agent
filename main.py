from drone_agent.sim import default_scenario
from drone_agent.agent import DroneAnalyst

a = DroneAnalyst()
for f in default_scenario():
    dets, alerts = a.ingest(f)
    for d in dets: print(f"LOG   {d.label} {d.activity} at {f.location}, {f.ts}.")
    for al in alerts: print(f"ALERT [{al.severity}] {al.message}")
print("\nSUMMARY:", a.summary())
for q in ["show all truck events", "what objects were seen?", "person at night", "list alerts"]:
    print(f"\nQ: {q}\n{a.ask(q)}")
