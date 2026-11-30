---
type: Spec
id: SPEC-shop-000
title: "What the shop holds"
description: "The products, carts and orders the example shop keeps, for every shop spec after it."
spec_status: Completed
depends_on: []
---

<!-- An example spec, root-only in this repository: it shows the stats page a project at several
     stages. It never ships in the scaffold. -->

## Overview

The example shop keeps products, carts and orders. This spec says what each one holds.

## Scope

### In Scope

- NEW FEATURE: The shop keeps products, carts and orders, each with the fields later specs read.

### Out of Scope

- Everything else; this spec is an example.

## Functional Requirements

### FR-001: What the shop holds

#### Description:

**What happens.** The shop keeps products, carts and orders, each with the fields later specs read.

**Why.** It is what the example system needs next.

**Rules.**

- One rule decides each case.

#### Acceptance Criteria:

- [ ] The behaviour works on the happy path, the error path and the edges.

## Implementation Phases

### Phase 1: Build it

- Write the tests, then the code.

### Phase 2: The real run

- Run it the way it is run for real, and record the run in the Evidence section.

## Evidence

- **Command:** `make test`
- **Rebased onto:** 2348df4 (an example value)
- **Code:** 2348df4 (an example value)
- **Started:** 2026-11-02 14:00 UTC
- **Finished:** 2026-11-02 14:06 UTC
- **Result:** passed: 42 tests, 0 failed (an example result)
