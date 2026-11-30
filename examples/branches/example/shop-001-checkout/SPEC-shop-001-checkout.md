---
type: Spec
id: SPEC-shop-001
title: "Checkout"
description: "A buyer pays for a cart and gets an order, for the example shop."
spec_status: Unproven
depends_on: [SPEC-shop-000]
branch: example/shop-001-checkout
---

<!-- An example spec, root-only in this repository: it shows the stats page a project at several
     stages. It never ships in the scaffold. -->

## Overview

A buyer pays for what is in their cart and gets an order back.

## Scope

### In Scope

- NEW FEATURE: A buyer pays for a cart, and the shop records an order.

### Out of Scope

- Everything else; this spec is an example.

## Functional Requirements

### FR-001: Checkout

#### Description:

**What happens.** A buyer pays for a cart, and the shop records an order.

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

- **Command:** `make checkout-smoke`
- **Rebased onto:** SHOWCASE_MAIN
- **Code:** SHOWCASE_MAIN
- **Started:** 2026-11-28 09:30 UTC
- **Finished:** not yet
- **Result:** not yet
