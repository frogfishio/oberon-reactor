# Reactor · predictable turns under load

Phase 4 · @oberon/reactor · pure Oberon-07z. No OS calls or clock reads. Supply monotonic nonnegative INTEGER ticks from the outer driver, using one unit per loop. A server adapter should standardize on nanoseconds since a local epoch.

## Current client

`src/Reactor.ob` implements the ready FIFO, deadline heap, stable tickets, injected time, bounded turns and shutdown. `src/Reactor/Channels.ob` implements an INTEGER ring with atomic SendAndPost. Both use fixed arrays. MaxCapacity is 128. Ready events and timers share the admission limit.

```oberon
IMPORT R := Reactor;
VAR loop: R.Loop; batch: ARRAY 8 OF INTEGER; ticket, n: INTEGER;
BEGIN
  ASSERT(R.Open(loop, 16) = R.Ok);
  ASSERT(R.Schedule(loop, 42, 100, ticket) = R.Ok);
  ASSERT(R.Turn(loop, 100, LEN(batch), batch, n) = R.Ok);
  ASSERT((n = 1) & (batch[0] = 42))
```

## Work in order

- [ ] Preserve Open and Turn. Add the following inspection calls in the same module. Report the earliest eligible timer delay, zero for immediately runnable work and Empty for no work. Never subtract before testing deadline ordering. Reject time reversal. The driver recomputes after every host wake.
- [ ] Add a caller-supplied storage variant for larger deployments. Keep tickets unique across reopen, cap admitted work by available entries, and index tickets to avoid the current linear Cancel search and FIFO compaction. Benchmark before changing the 128-entry profile.
- [ ] Add bounded integer topic subscriptions. Publish once per subscriber in registration order, preflight every affected queue and wake slot before committing any message. Seal prevents new sends and permits queued receives. Drain before reuse.

```oberon
PROCEDURE Delay*(VAR loop: Loop; now: INTEGER; VAR ticks: INTEGER): INTEGER;
PROCEDURE Snapshot*(VAR loop: Loop; VAR stats: Stats);
```

Stats contains ready, scheduled, peakPending, rejected and maxLateness. Saturate counters. Keep one authoritative Loop per owner. Do not copy live queues. Caller owns token payloads and may reclaim them at delivery or successful cancellation. Full permits retry after progress, Invalid preserves outputs, Exhausted is terminal for ticket creation. Shutdown keeps posted and already-due events and discards later timers at the last advanced time.

## Acceptance

- [ ] Extend `tests/check.py`. Queue tokens 1, 2 and timers 3, 4 at tick 10. Two turns of budget 2 at tick 10 must yield 1, 3 then 2, 4. At tick 9 after that, reject the turn and preserve sentinels.
- [ ] Fill a loop, call SendAndPost, observe Full and unchanged channel size. Cancel one ticket and retry once. Cancel the old ticket after reopen and observe Invalid.
- [ ] Replay 10k, 100k and 1M admissions in bounded batches. Report throughput, maximum ready wait in turns and timer lateness for the same input schedule. Separate simultaneous capacity from cumulative admissions.

## Residiuum · P11

- [ ] Drive four sessions with a simulated monotonic clock. Keep one deadline ticket per call and one renewal per session. On simultaneous readiness, expiry and cancellation deliver one result, release losing tickets and prove no stale wake after slot reuse. Bound each turn even if one producer stays readable.

See the [dependency gates](../oberon-ecosystem/specifications/RESIDIUUM.md).

Pattern disposition: Reuses preflight and commit for atomic channel send and wake admission; the bounded ring and timer scheduling are library-specific.
