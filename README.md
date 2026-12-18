# SENG 363 — Online Store Order Module (Variant B)

Discrete-event simulation of a shared checkout queue with identical servers.
The flash sale doubles arrivals from 20 to 40 orders/minute for 15 minutes
(minutes 20–35). Service rate is 6 orders/minute per server.

## Setup and run (Windows, macOS or Linux)

Install Python 3.10+ and open a terminal in this folder.

```bash
python -m venv .venv
```

Activate on Windows PowerShell: `.venv\Scripts\Activate.ps1`
or on macOS/Linux: `source .venv/bin/activate`.

```bash
python -m pip install -r requirements.txt
python simulation.py
python -m unittest -v
```

If Windows uses the Python launcher, replace `python` with `py` when creating the environment.
The program is command-line based and requires no external data or credentials.

Optional: `python simulation.py --replications 40 --output results_40`.

## Project structure

- `simulation.py`: SimPy DES, input generation, metrics, replication and confidence intervals.
- `visualize.py`: Matplotlib figures.
- `test_simulation.py`: five automated tests; internal assertions also check every run.
- `results/replications.csv`: 270 actual run-level records (30 per configuration).
- `results/summary.csv`: means, 95% t confidence intervals for mean wait, and worst queue.
- `results/queue_trace.csv`: event-based queue history for the first replication of every configuration.
- `results/*.png`: two figures and conceptual diagram.
- `results/tests.txt`: recorded test output.
- `team/`: blank meeting and peer-rating templates to complete honestly.

## Measurement rules

Minutes are the internal unit; waiting is reported in seconds. The FIFO queue is unlimited.
Arrivals are independent Poisson within each rate interval; exponential service times have
mean 1/6 minute. Every run starts empty. New arrivals stop at minute 60; the queue is then
drained solely to observe the full waiting time of all admitted orders. Utilization,
maximum queue and backlog are restricted to the first 60 minutes. Queue excludes orders
in service. Each replication's mean wait is weighted equally in the summary; maximum queue
is summarized both as the mean of replications' maxima and the worst single maximum.
The 95% CI describes the mean across independent replications, not individual orders.
Seeds 363000–363029 are shared across capacities for paired comparisons and use separate
arrival and service random streams; no replication is reused as an independent observation.

## Results and recommendation

Baseline 5-server utilization: 66.74% simulated vs 66.67% theoretical.
Flash-sale mean wait: 763.80, 278.54, 90.21, 26.47, 6.11 and 1.49 seconds for
3–8 servers, respectively. Six is the least tested capacity meeting the overall mean
target, but its 95% CI crosses 30 seconds and flash-window arrivals average 56.43 seconds.
Seven is the recommended robust fixed capacity: 6.11 s overall, 14.49 s for flash arrivals,
and 30/30 runs with overall mean below 30 s. Eight costs another instance without being
necessary for this target. No monetary cost assumptions were supplied.

## GitHub submission — team action required

1. Create a new GitHub repository, then clone it (or initialize this folder with Git).
2. Add and commit the project files. Push to the team's repository.
3. Each member must make real, meaningful commits for their own contribution.
4. Record actual meetings, decisions and commit hashes in the supplied template.
5. Add the real repository URL to the report and submit the peer forms individually.

No repository was created and no team participation has been fabricated. Do not submit
the placeholders as evidence of completed teamwork. Use the report as a draft and review
the simulation and results together before submission.
