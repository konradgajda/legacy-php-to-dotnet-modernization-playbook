# Non-Goals

The initial migration phase is not intended to:

- redesign the public contract without explicit approval
- optimize every internal design decision before parity is reached
- replace all legacy behavior with new conventions immediately
- solve unrelated platform modernization work in the same stream
- copy client source code into this repository
- treat AI-generated output as authoritative evidence
- defer documentation until after implementation

## Deferred improvement examples

These may be valuable later, but should not block compatibility-first migration:

- broad domain model redesign
- sweeping naming cleanup across all layers
- large-scale framework substitutions unrelated to migration risk
- aggressive performance tuning before correctness is demonstrated
- non-essential schema redesign during the first parity phase
