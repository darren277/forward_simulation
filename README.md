# Forward simulation

A standalone SimPy model with HTTP and optional stdio MCP entry points.
No database, Kafka, optimizer or LLM is required.

## HTTP

Run in this directory with Docker Desktop using Linux containers.

~~~powershell
docker build -t forward-simulation:local .
docker run --rm --mount "type=bind,source=$PWD/example.json,target=/app/example.json,readonly" forward-simulation:local python -m unittest -v
docker run --rm -p 127.0.0.1:18081:8000 forward-simulation:local
~~~

Skip the last command if ModularAI already runs the simulation profile.
From another terminal in this directory try the [sample input](example.json).

~~~powershell
Invoke-RestMethod -Uri http://localhost:18081/simulate -Method Post -InFile example.json -ContentType application/json | ConvertTo-Json -Depth 6
~~~

GET /capabilities lists models. GET /docs exposes the request schema.
For Python use install requirements.txt and call
simulate(Scenario.model_validate(payload)) from simulation.py.

## MCP

~~~powershell
docker build -t forward-simulation-mcp:local -f Dockerfile.mcp .
docker run --rm --network none --mount "type=bind,source=$PWD/example.json,target=/app/example.json,readonly" --mount "type=bind,source=$PWD/check_mcp.py,target=/app/check_mcp.py,readonly" forward-simulation-mcp:local python check_mcp.py
~~~

Use this command and argument list in a stdio client. The tool
simulate_interventions accepts a scenario argument containing the same
object as the HTTP body.

~~~json
{
  "command": "docker",
  "args": ["run", "--rm", "-i", "--network", "none", "forward-simulation-mcp:local"]
}
~~~

## intervention.v1

Each alternative is evaluated against doing nothing over one horizon.
Use consistent time and value units. Each trial compares two conditional
worlds. Supply the model assumptions yourself.

* Cause present. The time until one loss is exponentially distributed with
  mean mean_time_to_loss. Work begins after delay and takes a uniform
  duration between the specified bounds. If completion precedes both the
  loss and horizon, an independent Bernoulli draw with probability
  effectiveness determines whether the loss is prevented. Avoided value
  is loss only if it would have occurred strictly before the horizon.
  Disruption accrues during work until completion, loss or horizon.
* Cause absent. No loss is possible. Work incurs disruption until completion
  or horizon. The same sampled duration is used in both worlds.

if_present and if_absent are sample means relative to deferring, including
disruption and excluding fixed cost. Weight these by the probability of
the cause and its complement, then subtract cost once. se_present and
se_absent measure Monte Carlo standard error of the respective means.
They do not quantify uncertainty in the supplied model. prevented_given_present
is the fraction of present trials that avoided a loss within the horizon.

The same seed resets the random stream for each alternative for paired
comparisons. This model compares mutually exclusive actions, each targeting
one cause. It does not simulate concurrent schedules, shared resources or
repeated losses. Limits are 32 actions, 2 to 5000 trials and 40000 total
action trials per call. A fixed seed makes a run reproducible within the
same environment.
