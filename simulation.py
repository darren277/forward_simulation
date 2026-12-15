"""Finite-horizon intervention model. One independent alternative per run."""
from math import sqrt
from random import Random
from statistics import fmean, stdev
from typing import Annotated, Literal

import simpy
from pydantic import BaseModel, Field, model_validator

Label = Annotated[str, Field(min_length=1, max_length=200, pattern=r"\S")]
Time = Annotated[float, Field(strict=True, ge=0, le=1e6)]
PositiveTime = Annotated[float, Field(strict=True, gt=0, le=1e6)]
Value = Annotated[float, Field(strict=True, ge=0, le=1e8)]


class Intervention(BaseModel, extra="forbid"):
    name: Label
    cause: Label
    cost: int = Field(strict=True, ge=0, le=10**8)
    mean_time_to_loss: PositiveTime
    loss: Value
    delay: Time
    duration: tuple[Time, Time]
    effectiveness: float = Field(strict=True, ge=0, le=1)
    disruption_per_time: Value = 0

    @model_validator(mode="after")
    def check_duration(self):
        lo, hi = self.duration
        if lo > hi or hi * self.disruption_per_time > 1e8:
            raise ValueError("Invalid duration bounds or excessive disruption cost")
        return self


class Scenario(BaseModel, extra="forbid"):
    model: Literal["intervention.v1"] = "intervention.v1"
    horizon: PositiveTime
    trials: int = Field(strict=True, ge=2, le=5000)
    seed: int = Field(strict=True, ge=0, le=2**32-1)
    actions: list[Intervention] = Field(min_length=1, max_length=32)

    @model_validator(mode="after")
    def check_actions(self):
        if len({a.name for a in self.actions}) != len(self.actions):
            raise ValueError("Action names must be unique")
        if self.trials * len(self.actions) > 40000:
            raise ValueError("At most 40000 action trials per request")
        return self


def trial(action, horizon, lifetime, duration, effective):
    """Compare acting and deferring on the same sampled incident timeline."""
    env = simpy.Environment()
    loss = env.timeout(lifetime)
    deadline = env.timeout(horizon)

    def intervene():
        yield env.timeout(action.delay)
        yield env.timeout(duration)

    completion = env.process(intervene())
    env.run(until=completion | loss | deadline)
    # Strict deadline. When loss occurs first, work stops in the present world.
    finished = action.delay + duration < min(lifetime, horizon)
    avoided = finished and effective and lifetime < horizon
    worked = min(duration, max(0, env.now - action.delay))
    present = action.loss * avoided - worked * action.disruption_per_time
    absent = -min(duration, max(0, horizon - action.delay)) * action.disruption_per_time
    return present, absent, avoided


def simulate(scenario: Scenario):
    estimates = []
    for action in scenario.actions:
        # Common random numbers make comparisons independent of action ordering.
        rng = Random(scenario.seed)
        present, absent, prevented = [], [], 0
        for _ in range(scenario.trials):
            lifetime = rng.expovariate(1 / action.mean_time_to_loss)
            duration = rng.uniform(*action.duration)
            effective = rng.random() < action.effectiveness
            benefit, disruption, avoided = trial(action, scenario.horizon, lifetime, duration, effective)
            present.append(benefit)
            absent.append(disruption)
            prevented += avoided
        estimates.append({
            "name": action.name, "cause": action.cause, "cost": action.cost,
            "if_present": fmean(present), "if_absent": fmean(absent),
            "se_present": stdev(present) / sqrt(scenario.trials),
            "se_absent": stdev(absent) / sqrt(scenario.trials),
            "prevented_given_present": prevented / scenario.trials,
        })
    return {"model": scenario.model, "horizon": scenario.horizon, "seed": scenario.seed,
            "trials": scenario.trials, "estimates": estimates}
