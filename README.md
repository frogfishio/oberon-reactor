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
| Reschedule(ticket, deadline) | Move a pending timer on a running loop, preserving its ticket and tie order even at capacity. Invalid leaves the schedule unchanged. |
| NextTimerTicket() | Read the earliest timer's ticket, or zero when empty. Pair with NextDeadline to merge independent loops. |
| Cancel(ticket) | Withdraw one undelivered post or timer. Stale or foreign tickets return Invalid. |
| Advance(now) | Advance simulated time without delivering. A regression returns Invalid. |
| Next(now, VAR token) | Advance time. Deliver one event on Ok. Alternate ready posts and due timers when both are present. Empty means idle and Closed means fully drained. |
| Turn(now, budget, VAR tokens: ARRAY OF INTEGER, VAR delivered) | Deliver at most budget items at one timestamp. Require 1 through LEN(tokens). Write just the delivered prefix. Ok means at least one item. Empty and Closed set delivered to zero. Invalid preserves outputs. |
| Pending() | Count queued posts and scheduled timers together. |
| NextDeadline() | Return the earliest timer deadline or -1 when none is scheduled. |
| Shutdown() | Refuse new work, discard timers beyond the last observed time and allow queued posts and due timers to drain. |

A fixed ring gives constant-time ready admission and delivery. A binary
min-heap gives logarithmic timer insertion and delivery. Each timer
delivery repairs one path, reading each child once per level. Even when
every deadline is equal, the next timer remains cancellable between
turns. Rescheduling repairs the existing slot in place and preserves its
original ticket. Ticket lookup and ready cancellation are linear in the configured bound. Shutdown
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

## Getting started

Install [Oberon](https://oberonlang.org) with Gritpack and add the package:

```sh
curl -fsSL https://get.gritpack.org/install/gritpack | sh
export PATH="$HOME/.frogfish/gritpack/bin:$PATH"
gritpack install oberon
oberon new demo
cd demo
gritpack add @oberon/reactor '=0.1.0'
gritpack add @oberon/stdlib '=1.0.0'
```

## Example

This client posts a channel wakeup and delivers a timer using a caller-supplied clock. The same source is in `examples/src/Main.ob`.

```oberon
MODULE Main;
IMPORT IO, Console := IO.Console, R := Reactor, C := Reactor.Channels;
VAR loop: R.Loop; ch: C.Channel; ticket, token, value: INTEGER;
PROCEDURE main(): INTEGER;
BEGIN
  ASSERT(R.Open(loop, 4) = R.Ok);
  ASSERT(C.Open(ch, 2) = R.Ok);
  ASSERT(C.SendAndPost(ch, 42, loop, 1) = R.Ok);
  ASSERT(R.Schedule(loop, 2, 100, ticket) = R.Ok);
  ASSERT(R.Next(loop, 0, token) = R.Ok); ASSERT(token = 1);
  ASSERT(C.Receive(ch, value) = R.Ok); ASSERT(value = 42);
  ASSERT(R.Next(loop, 100, token) = R.Ok); ASSERT(token = 2);
  ASSERT(C.Seal(ch) = R.Ok); ASSERT(R.Shutdown(loop) = R.Ok);
  ASSERT(Console.PrintLine("channel 42, timer 2") = IO.Ok)
RETURN 0 END main;
END Main.
```

## Running the tests

```sh
git clone https://github.com/frogfishio/oberon-reactor
cd oberon-reactor
gritpack sync
oberon run --member tests
```

The example prints `channel 42, timer 2`. It uses the standard library console and the optimized profile. The library and the separate behavior fixture support heap-free builds.

## License

MIT, copyright Alexander R. Croft, published by Frogfish LLC; see [LICENSE](LICENSE).
