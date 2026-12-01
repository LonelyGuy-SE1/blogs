---
title: Parallel environments made my trading sim 27% slower
date: 2026-12-01
summary: Eight RL vectorization backends across eight environments, two of them trading sims. On the financial one, every parallel backend lost to a single process.
image: /assets/rl-throughput/cover.png
tags: reinforcement learning, benchmarking, vectorization, pufferlib, envpool, brax
repo: https://github.com/LonelyGuy-SE1/rl-throughput
---

I measured eight environment vectorization backends across eight environments, expecting to confirm the standard advice: more worker processes, more throughput. On a stock trading environment, the advice was wrong by a wide margin.

One process did 113,368 environment steps per second. Sixteen worker processes doing the same work managed 83,221. Gymnasium's async vectorization, the default choice in half the RL codebases I have read, managed 21,592.

That is a 5.2x spread on identical hardware, on an environment that takes roughly nine microseconds to step. The overhead of handing work to another process is larger than the work being handed off.

![Stock trading environment throughput, single process against every parallel backend](/assets/rl-throughput/bars-stocks.png)

## What I actually measured

Eight backends from five projects: Gymnasium's sync and async vectorizers, Stable-Baselines3's dummy and subprocess pools, PufferLib's serial and multiprocessing backends, EnvPool's C++ batch environment, and Brax running on the GPU through JAX.

Each one steps a vectorized environment with a fixed random action vector. Three timed windows of three seconds per backend, after a one second warmup. No policy network, no optimizer, no reward shaping. This isolates the thing these projects actually compete on.

Everything runs inside one Modal container on one resolved dependency set, so no backend gets a newer NumPy or Gymnasium than another. NumPy 2.5.5, Gymnasium 1.3.0, PufferLib 3.0.0, EnvPool 1.2.8, Brax 0.14.2, JAX 0.11.2.

## The financial environments

Two of the eight environments are trading simulations, because that is where the money is and where almost nobody benchmarks this layer.

`finance/Stocks-v0` wraps gym-anytrading's `StocksEnv`: a 30 bar observation window over OHLCV data, two actions, buy or sell.

`finance/TradingEnv-v0` wraps gym-trading-env's `TradingEnv`: three positions, per-step fees and borrow interest, a richer observation.

Both run on synthetic OHLCV generated from a seeded geometric random walk. That keeps the run reproducible offline and changes nothing about the cost of a step, which is what is being measured.

| backend | Stocks-v0 | TradingEnv-v0 |
| --- | --- | --- |
| pufferlib-serial | 113,368 | 18,423 |
| sb3-dummy | 101,539 | 13,756 |
| gymnasium-sync | 95,843 | 14,543 |
| pufferlib-multiproc | 83,221 | 24,907 |
| gymnasium-async | 21,592 | 11,187 |
| sb3-subproc | 17,935 | 12,558 |

On the simpler trading environment, all three process based backends finish behind a single process. On the richer one, PufferLib's multiprocessing does win, but only by 35 percent over its own serial backend, and Gymnasium's async vectorizer is still the slowest thing on the board.

![Portfolio trading environment throughput](/assets/rl-throughput/bars-tradingenv.png)

## The same eight backends on games and physics

![Relative throughput across all eight environments](/assets/rl-throughput/matrix.png)

The single process backends from all three CPU families land within a few percent of each other everywhere. That is the sanity check that the harness measures the same thing regardless of which library built it. Any large gap there would mean I broke something.

The spread lives entirely in the parallel backends, and it does not follow one rule.

On CartPole, PufferLib's process pool beats its own serial backend by 8x. On Stocks it loses to it. Both environments step in under fifteen microseconds. So "cheap environment, therefore parallelize" is not a rule you can apply without measuring, because the cost of moving work across a process boundary depends on what that particular environment sends back per step, not just on how fast it computes.

I did not chase the exact mechanism in the trading environment. That is the honest part of the finding: the crossover is not predictable from the environment's shape or its step latency, so anyone quoting a single "fastest backend" is quoting their own environment.

## The GPU result that flips everything

Every number above is at 32 parallel environments, which is a normal training configuration and also a terrible one for a GPU.

![Throughput scaling from 32 to 2048 environments](/assets/rl-throughput/scaling.png)

Brax starts dead last, at a quarter of EnvPool, and finishes 2.3x ahead of it. It does not use cores at all. It batches the entire environment into one XLA computation and runs it on the L4, so throughput grows with batch size until the device saturates. EnvPool and PufferLib flatten out once they have filled 24 cores.

If you benchmark a GPU native backend at 32 environments and conclude it is slow, you have benchmarked your batch size.

## What I would actually do

If your environment is expensive per step (rigid body physics, rendering, long horizon simulation), use a batching backend. EnvPool beat everything on BipedalWalker by 2.3x, and MuJoCo Humanoid by 1.4x.

If your environment is cheap and you need a lot of them, and you are willing to push the batch into the thousands, a GPU native backend wins by a factor of two or more.

If you are building RL for trading, portfolio allocation, or anything else that steps through a pandas frame, test the single process path first. In my measurements the parallel backends were between 27 percent and 5x slower than doing the work inline. You are not compute bound, you are plumbing bound, and adding workers adds plumbing.

And whatever you build, measure it. The rankings in this post are real, reproducible, and specific to these eight environments. Yours will differ.

## Reproduce it

Everything is public: [github.com/LonelyGuy-SE1/rl-throughput](https://github.com/LonelyGuy-SE1/rl-throughput).

```
pip install -e ".[cloud,dev]"
modal run modal_app.py
```

Nineteen unit tests, a CI job, and the committed output of the run in `results/`. Adding a backend is one function and one registry line. A backend that raises gets recorded with its error instead of killing the run, which is how I found most of what is in this post.
