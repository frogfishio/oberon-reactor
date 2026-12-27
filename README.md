# @oberon/reactor

An event loop for one thread: a queue of events that are ready now, and timers. It is the base of
[@oberon/async](https://github.com/frogfishio/oberon-async). If you want tasks that wait for each other and have results, take that one.

An event is a number of yours, the token. The loop never waits and has no clock. You give it the time, and it says what is due.

```oberon
(* A greeting now, one later, and one that is cancelled. *)
MODULE Main;
IMPORT Reactor, Con := IO.Console;

(* Tokens are numbers that the program chooses. The loop gives each one back when its turn comes. *)
CONST Hello = 1; Late = 2; Never = 3;

VAR loop: Reactor.Loop;

PROCEDURE main(): INTEGER;
VAR now, token, ticket, status: INTEGER;
BEGIN
  ASSERT(Reactor.Open(loop, 16) = Reactor.Ok);
  ASSERT(Reactor.Schedule(loop, Late, 5000, ticket) = Reactor.Ok);
  ASSERT(Reactor.Schedule(loop, Never, 3000, ticket) = Reactor.Ok);
  ASSERT(Reactor.Cancel(loop, ticket) = Reactor.Ok);
  ASSERT(Reactor.Post(loop, Hello) = Reactor.Ok);
  now := 0;
  WHILE now >= 0 DO
    IF Reactor.Next(loop, now, token) = Reactor.Ok THEN
      CASE token OF
        Hello: status := Con.PrintLine("hello")
      | Late: status := Con.PrintLine("five microseconds later")
      | Never: status := Con.PrintLine("this was cancelled")
      END
    ELSE
      (* Nothing to do now. A real program would wait here; this one moves its clock. *)
      now := Reactor.NextDeadline(loop)
    END
  END;
  ASSERT(Reactor.Shutdown(loop) = Reactor.Ok)
RETURN 0
END main;
END Main.
```

It prints `hello` and `five microseconds later`.

## Getting started

Gritpack shows you the [Oberon](https://oberonlang.org) compiler licence and asks you to accept it.

```sh
curl -fsSL https://get.gritpack.org/install/gritpack | sh
export PATH="$HOME/.frogfish/gritpack/bin:$PATH"
gritpack install oberon
oberon new turns
cd turns
gritpack add @oberon/reactor 1.0.0
gritpack add @oberon/stdlib 1.0.0
```

Put the program above in `src/main.ob` and start it with `oberon run`. It needs Oberon 1.2.0 or later. It was tested on Linux x86-64 and
on a Mac with Apple silicon.

## How it works

| Call | What it does |
|---|---|
| `Open`, `Shutdown` | Start a loop for a number of events, and end it. |
| `Post`, `PostTicket` | Add an event that is ready now. |
| `Schedule` | Add an event that becomes ready at a time. |
| `Cancel` | Take an event back, with the ticket from `PostTicket` or `Schedule`. |
| `Next`, `Turn` | Take the next event, or several. |
| `NextDeadline`, `Advance`, `Pending` | See when the next timer is due, move the time on, count what waits. |

- Times are numbers of your choice, 0 or more, that never go back. `Host.Monotonic()` gives nanoseconds.
- A deadline is a time, not a delay: for "in one second" give `now + 1000000000`.
- Ready events come in the order in which they were added, timers by their deadline. When both are ready they take turns.
  Among timers that are due, the earlier deadline always comes first, so one that is set in the past again and again holds up the others.
- When `Next` says `Empty`, [wait](#waiting) until `NextDeadline`, or until something else happens.
- `Schedule(loop, token, deadline, ticket)`: nothing notices if you exchange token and deadline.
- After `Shutdown`, what is ready still comes, and so do timers that were due at the last time you gave. Later timers are dropped. If a timer may
  have become due since then, give the time first: `Advance(loop, now)`.

## What the calls return

| Status | Means |
|---|---|
| `Ok` | Done. With any other status, nothing was changed, except that `Next` and `Turn` move the time on. |
| `Empty` | Nothing is ready or due. |
| `Full` | The loop holds as many events as `Open` allowed. |
| `Invalid` | The loop was never opened. The time went back. A deadline is below 0. A capacity is outside 1 to 65536, or a budget outside 1 to the length of the array. `Open`: the loop is open, or not empty yet. `Cancel`: no event with this ticket waits; perhaps it came already. |
| `Closed` | The loop was shut down. From `Next`: and nothing is left in it. |
| `Exhausted` | All tickets are used up. [LIMITS.md](LIMITS.md) says after how many events. |

## Waiting

The system can wait for you, until a time or until something happens at a socket:

```oberon
MODULE Main;
IMPORT Reactor, Host, Events := Host.Events, Console := IO.Console;

CONST Late = 1; Millisecond = 1000000;

VAR loop: Reactor.Loop; events: Events.Handle;

(* Wait until the next timer is due, or until something happens at a socket in `events`. *)
PROCEDURE Wait;
VAR deadline, left, key, flags, status: INTEGER;
BEGIN
  deadline := Reactor.NextDeadline(loop); left := -1;   (* without a limit *)
  IF deadline >= 0 THEN
    left := (deadline - Host.Monotonic() + Millisecond - 1) DIV Millisecond;
    IF left < 0 THEN left := 0 ELSIF left > 2147483647 THEN left := 2147483647 END
  END;
  status := Events.Wait(events, left, key, flags)   (* 0: `key` says which socket. 3: the time is over. *)
END Wait;

PROCEDURE main(): INTEGER;
VAR token, ticket: INTEGER;
BEGIN
  ASSERT(Events.Create(events) = 0); ASSERT(Reactor.Open(loop, 16) = Reactor.Ok);
  ASSERT(Reactor.Schedule(loop, Late, Host.Monotonic() + 500 * Millisecond, ticket) = Reactor.Ok);
  WHILE Reactor.Pending(loop) > 0 DO
    IF Reactor.Next(loop, Host.Monotonic(), token) = Reactor.Ok THEN ASSERT(Console.PrintLine("half a second later") = 0)
    ELSE Wait
    END
  END;
  ASSERT(Events.Close(events) = 0)
RETURN 0
END main;
END Main.
```

It prints `half a second later`. Sockets that you add to `events` end the wait too. [@oberon/async-io](https://github.com/frogfishio/oberon-async-io)
does all of this for tasks.

## Speed and size

Nanoseconds for a pair of calls, on an Apple M1, optimized. The computer had much else to do, so the smaller number says more:

| Events in the loop | `Next` and `Post` | `Next` and `Schedule` | `Cancel` and `Schedule` |
|---|---|---|---|
| 1 | 50 to 94 | 50 to 94 | 42 to 81 |
| 128 | 51 to 95 | 218 to 324 | 107 to 134 |
| 4096 | 57 to 99 | 338 to 591 | 114 to 244 |
| 65536 | 50 to 106 | 484 to 1109 | 136 to 362 |

`oberon run --member benchmarks -O` prints this table for your computer.

A loop holds up to 65536 events. Declare it at module level, as above: then it takes memory only for as many as you open it with, 48 bytes each.
In a procedure Oberon would take 3.1 MB from the heap at every call. See [LIMITS.md](LIMITS.md).

## Running the tests

```sh
git clone https://github.com/frogfishio/oberon-reactor.git
cd oberon-reactor
gritpack sync
oberon run --member tests
oberon run --member tests/model
```

Exit status 0 means that every test passed. A failure names the line that failed. `tests/model` makes random calls, right and wrong ones, and
compares every answer with a simple model. `tests/exhausted` needs a changed library, in which the last number comes soon; it says which.

## Licence

MIT, see [LICENSE](LICENSE).
