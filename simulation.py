"""SENG 363: discrete-event model of the online-store checkout module."""
import argparse
import csv
import math
import random
import statistics
from pathlib import Path
import simpy

HORIZON = 60.0
SERVICE_RATE = 6.0
FLASH_START, FLASH_END = 20.0, 35.0
BASE_RATE, FLASH_RATE = 20.0, 40.0


def run(c, scenario, seed, trace=False, horizon=HORIZON):
    """Measure resource use on [0,60]; follow all admitted orders until completion."""
    if c < 1 or scenario not in ('baseline', 'flash'):
        raise ValueError('Invalid configuration')
    env = simpy.Environment()
    resource = simpy.Resource(env, capacity=c)
    arrivals_rng = random.Random(seed)
    service_rng = random.Random(seed + 10_000_000)
    waits, flash_waits, intervals = [], [], []
    counts = {'arrived': 0, 'completed_by_60': 0, 'finished': 0}
    state = {'last': 0.0, 'busy': 0, 'q': 0, 'busy_area': 0.0,
             'q_area': 0.0, 'peak': 0}
    timeline = [(0.0, 0)]

    def observe():
        now = min(env.now, horizon)
        dt = now - state['last']
        state['busy_area'] += dt * state['busy']
        state['q_area'] += dt * state['q']
        state['last'] = now
        if env.now >= horizon:
            return
        busy, q = resource.count, len(resource.queue)
        state['busy'], state['q'] = busy, q
        state['peak'] = max(state['peak'], q)
        if trace and q != timeline[-1][1]:
            timeline.append((env.now, q))

    def order(arrival, duration):
        with resource.request() as req:
            observe()
            yield req
            observe()
            start = env.now
            wait = start - arrival
            waits.append(wait)
            if FLASH_START <= arrival < FLASH_END:
                flash_waits.append(wait)
            yield env.timeout(duration)
            intervals.append((start, env.now))
            counts['finished'] += 1
            if env.now <= horizon:
                counts['completed_by_60'] += 1
        observe()

    def generator():
        phases = [(0., horizon, BASE_RATE)] if scenario == 'baseline' else [
            (0., FLASH_START, BASE_RATE), (FLASH_START, FLASH_END, FLASH_RATE),
            (FLASH_END, horizon, BASE_RATE)]
        for start, end, rate in phases:
            start, end = min(start, horizon), min(end, horizon)
            if env.now < start:
                yield env.timeout(start - env.now)
            while env.now < end:
                gap = arrivals_rng.expovariate(rate)
                if env.now + gap >= end:
                    yield env.timeout(end - env.now)
                    break
                yield env.timeout(gap)
                counts['arrived'] += 1
                env.process(order(env.now, service_rng.expovariate(SERVICE_RATE)))

    env.process(generator())
    env.run(until=horizon)
    observe()
    backlog = resource.count + len(resource.queue)
    if trace:
        timeline.append((horizon, state['q']))
    env.run()  # no new arrivals after horizon; drain to avoid censoring waits
    assert counts['arrived'] == counts['finished'] == len(waits)
    assert backlog == counts['arrived'] - counts['completed_by_60']
    assert all(w >= 0 for w in waits)
    exact_busy = sum(max(0., min(finish, horizon) - start)
                     for start, finish in intervals if start < horizon)
    assert math.isclose(exact_busy, state['busy_area'], abs_tol=1e-7)
    util = 100 * state['busy_area'] / (c * horizon)
    assert 0 <= util <= 100.000001
    result = dict(scenario=scenario, servers=c, seed=seed,
                  arrivals=counts['arrived'], completed_by_60=counts['completed_by_60'],
                  backlog_at_60=backlog, mean_wait_s=60*statistics.mean(waits) if waits else 0,
                  flash_window_wait_s=60*statistics.mean(flash_waits) if flash_waits else 0,
                  max_queue=state['peak'], utilization_pct=util,
                  mean_queue=state['q_area']/horizon)
    return result, timeline


def write_csv(path, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def summarize(rows):
    output = []
    metrics = ('mean_wait_s', 'flash_window_wait_s', 'max_queue',
               'utilization_pct', 'backlog_at_60', 'arrivals')
    for scenario, c in sorted({(r['scenario'], r['servers']) for r in rows}):
        group = [r for r in rows if r['scenario'] == scenario and r['servers'] == c]
        row = dict(scenario=scenario, servers=c, replications=len(group))
        for metric in metrics:
            values = [r[metric] for r in group]
            row[metric] = statistics.mean(values)
            if metric == 'mean_wait_s':
                # Two-sided approximate 95% CI; t critical for 29 df at default n=30.
                # scipy is used for other replication counts.
                from scipy.stats import t
                margin = t.ppf(.975, len(values)-1)*statistics.stdev(values)/math.sqrt(len(values))
                row['wait_ci_low_s'] = row[metric]-margin
                row['wait_ci_high_s'] = row[metric]+margin
        row['worst_queue'] = max(r['max_queue'] for r in group)
        row['runs_below_30s'] = sum(r['mean_wait_s'] < 30 for r in group)
        output.append(row)
    return output


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--replications', type=int, default=30)
    p.add_argument('--output', type=Path, default=Path(__file__).parent/'results')
    args = p.parse_args()
    if args.replications < 20:
        p.error('Use at least 20 replications')
    args.output.mkdir(parents=True, exist_ok=True)
    rows, traces = [], []
    for scenario, capacities in [('baseline', [3,4,5]), ('flash', [3,4,5,6,7,8])]:
        for c in capacities:
            for rep in range(args.replications):
                # Same seed across configurations for paired comparisons.
                result, timeline = run(c, scenario, 363000 + rep, trace=(rep == 0))
                rows.append(dict(replication=rep+1, **result))
                if rep == 0:
                    traces.extend(dict(scenario=scenario, servers=c, minute=t, queue=q)
                                  for t,q in timeline)
    summary = summarize(rows)
    write_csv(args.output/'replications.csv', rows)
    write_csv(args.output/'summary.csv', summary)
    write_csv(args.output/'queue_trace.csv', traces)
    from visualize import plot_results
    plot_results(summary, traces, args.output)
    for row in summary:
        print(f"{row['scenario']:8} c={row['servers']}: wait={row['mean_wait_s']:.2f}s, "
              f"max queue={row['max_queue']:.1f}, utilization={row['utilization_pct']:.2f}%")
    print(f'Completed {len(rows)} replications. Results saved to {args.output}')


if __name__ == '__main__':
    main()
