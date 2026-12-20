# @oberon/reactor

A bounded cooperative event loop in heap-free Oberon. Supply nonnegative,
nondecreasing monotonic nanoseconds directly. There is no internal clock,
OS adapter, background thread, callback or blocking wait.

## Reactor

Use `IMPORT R := Reactor`. All procedures take a caller-owned `VAR loop:
R.Loop` first and return INTEGER. Additional arguments below are INTEGER
unless noted. Status names are R.Ok, Empty, Full, Invalid, Closed and
Exhausted. An unsuccessful call preserves scalar outputs except the
explicit Turn count rule below. Payload tokens may be any INTEGER.

| Call after loop | Contract |
|---|---|
| Open(capacity) | Start at time zero, with a shared admission budget of 1 through MaxCapacity (128). Reopen only after a complete shutdown and drain. |
| Post(token) | Copy a token to the ready FIFO. Full leaves ownership with the caller. |
| PostTicket(token, VAR ticket) | As Post with a positive cancellation ticket. |
| Schedule(token, deadline, VAR ticket) | Schedule once at an absolute nonnegative time. Ties use admission order. |
| Cancel(ticket) | Withdraw one undelivered post or timer. Stale or foreign tickets return Invalid. |
| Advance(now) | Advance simulated time without delivering. A regression returns Invalid. |
| Next(now, VAR token) | Advance time. Deliver one event on Ok. Alternate ready posts and due timers when both are present. Empty means idle and Closed means fully drained. |
| Turn(now, budget, VAR tokens: ARRAY OF INTEGER, VAR delivered) | Deliver at most budget items at one timestamp. Require 1 through LEN(tokens). Write just the delivered prefix. Ok means at least one item. Empty and Closed set delivered to zero. Invalid preserves outputs. |
| Pending() | Count queued posts and scheduled timers together. |
| NextDeadline() | Return the earliest timer deadline or -1 when none is scheduled. |
| Shutdown() | Refuse new work, discard timers beyond the last observed time and allow queued posts and due timers to drain. |

A fixed ring gives constant-time ready admission and delivery. A binary
min-heap gives logarithmic timer insertion and delivery. Ticket lookup
and ready cancellation are linear in the configured bound. Shutdown
rebuilds the surviving heap. Capacity limits admission; each Loop contains
fixed space for both 128-entry arrays irrespective of the configured limit.

Tickets advance process-wide on this single-threaded target. At exhaustion
admission returns Exhausted. Reopening a loop cannot revive a ticket. Loop
assignment snapshots queued data and existing tickets, which remain valid
in both snapshots. Keep one active owner when tokens refer to real work.
Use distinct writable outputs. No pointers or borrowed payloads are kept.
Fairness is between classes; producers sharing one FIFO must apply their
own admission limits. No subscriptions or multi-threaded mutation yet.

## Reactor.Channels

Use `C := Reactor.Channels` and pass `VAR ch: C.Channel` as the first
argument. Open(ch, capacity) starts an independent integer FIFO. Send(ch,
value) copies on success. Receive(ch, VAR value) delivers one item or
preserves the output. Pending(ch) counts queued items. Seal(ch) forbids
new sends and allows pending values to drain, after which Receive returns
R.Closed. Reopen only when sealed and empty. SendAndPost(ch, value, loop,
wake) admits a value only if its ready notification can also be queued.
A notification is a hint; the value remains in the channel until received.
Channels copy by value and use Reactor statuses.

## Verification

Run `python3 tests/check.py` with Python 3.9+
and Gritpack. The independent client runs with heap none at both optimization
levels. Cases cover 10,000 alternating pairs, bounded turns, a full heap,
timer ordering and cancellation, stale tickets, signed clock boundaries,
draining and backpressure across channel and event capacity.
