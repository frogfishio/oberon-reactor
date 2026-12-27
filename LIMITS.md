# Limits

## most-events
- Value: 65536 events (`MaxCapacity`)
- Why: one thread cannot do much for more than that. A server that needs more also needs more processor cores, so it runs several processes, and
  each has a loop of its own. The number can grow later without a change to your program.
- At the limit: `Full`, and nothing is changed. `Open` sets your own limit, and says `Invalid` for a number above this one.
- What it costs: a `Loop` takes 48 bytes for each event, 3.1 MB in all. The system gives memory only for the places that were used, so a loop
  that you open for 100 events uses about 5 KB. That is true at module level. Declared in a procedure, all of it is taken from the heap and cleared
  at every call; with `--heap none` Oberon refuses to build a procedure whose variables exceed 1 MB.
- Why it is a number at all: a loop needs no heap, so its space is part of the variable.

## last-number
- Value: 9223372036854775807
- Why: it is the largest `INTEGER`. Each event gets a ticket with a new number, and a number never comes again, so an old ticket cannot cancel a
  new event. To name its place in the loop too, a ticket can skip as many numbers as
  the loop has places. Even then a loop with 65536 places gets there only after 140 million million events: four years at a million a second.
- At the limit: `Exhausted`, and nothing is added. What is in the loop still comes out.
