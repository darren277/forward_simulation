from fastapi import FastAPI
from simulation import Scenario, simulate

app = FastAPI(title="Forward simulation")


@app.get("/capabilities")
def capabilities():
    return {"models": ["intervention.v1"], "max_trials": 5000, "max_actions": 32}


@app.post("/simulate")
def run(scenario: Scenario):
    return simulate(scenario)
