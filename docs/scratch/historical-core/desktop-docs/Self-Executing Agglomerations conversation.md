# Self-Executing Agglomerations
*Design Discussion*

Status: Research
Stability: Experimental
Depends On:
- Graph Execution
- Stepper
- Pointer
- Frame Context
- Filesystem
- Particle Model

---

# Introduction

During discussion of the VOL execution model, a significant ideological shift became apparent.

Previous thinking still inherited the traditional operating system model:

```
Persist
    ↓
Load
    ↓
Execute
    ↓
Output
```

Although VOL replaces filesystems and execution graphs, this sequence itself remained largely unchanged.

The discussion explored replacing this model entirely with continuous graph activation.

The operating system no longer "loads and executes."

Instead, it influences an already existing graph of self-organising particles.

---

# Data Is Not Passive

Traditional operating systems treat storage as passive.

Files exist.

Applications read them.

Applications interpret them.

Applications produce output.

VOL instead proposes that data carries behavioural identity.

Data is not merely bytes.

It knows what it represents.

A video is not simply a byte stream.

A document is not simply text.

Each aggregate contains sufficient metadata and behaviour for the graph machinery to understand how it wishes to participate inside an execution graph.

---

# Self-Executing Sources

SES previously represented executable graph nodes.

This discussion extends the concept.

Entire aggregates may become self-executing once activated by graph context.

The operating layer does not execute a video.

The video begins constructing itself.

Likewise:

- Images prepare image structures.
- Audio prepares stream structures.
- Documents prepare navigation structures.
- Interactive assets prepare graph interfaces.

The behaviour belongs to the content.

Not to an application.

---

# Applications Become Static Graphs

An important observation emerged.

Applications still exist.

However they become static graphs.

An application is simply a graph whose structure has already been authored.

User-created graphs are dynamic.

Applications are curated.

Both execute identically.

The distinction disappears.

Instead of:

Application
    reads
        File

the architecture becomes

Graph
    absorbs
        Graph

Every interaction is graph composition.

---

# Agglomeration

Particles naturally organise into larger structures.

```
Particle
    ↓
Aggregate
    ↓
Cloud
    ↓
Execution Graph
```

These structures were described conceptually as clouds or vortices.

This is intentionally descriptive rather than physical.

The important concept is that neighbouring particles form temporary execution neighbourhoods.

---

# Floating Particles

Initially the question arose:

Why should particles "float"?

Why not remain static?

The conclusion reached was:

The movement is not visual.

The movement represents changing locality.

As graph execution evolves:

- particles become more relevant
- particles become less relevant
- neighbouring particles change
- cached particles migrate
- execution locality changes

Therefore there is no permanent location.

There is only current relevance.

---

# Location Is Not Identity

Traditional operating systems bind identity to location.

```
disk
    folder
        file
```

VOL instead separates these completely.

Identity belongs to the graph.

Location is merely where copies currently exist.

The operating layer may freely relocate particles:

- memory
- persistent storage
- remote systems
- cache

without changing identity.

---

# Zero Pointer Activation

The discussion introduced the concept of a "zero pointer."

This represents the user's first interaction with an aggregate.

For example:

User selects video.

↓

Pointer 0 activates.

↓

Frame Context updated.

↓

Event generated.

↓

Video graph begins preparing itself.

No application launch occurs.

Only graph activation.

---

# Context-Driven Activation

Activation is not automatic.

It depends upon graph context.

Frame Context becomes responsible for intention.

Example:

Current Frame

- user
- permissions
- graph
- viewport
- current pointer
- active SES
- available services

When Pointer 0 executes, the Frame Context emits an activation event.

Only particles matching that context participate.

Everything else remains dormant.

---

# Event Propagation

Rather than loading an object directly:

```
Read File

↓

Execute Player

↓

Decode
```

VOL becomes

```
Activate Pointer 0

↓

Frame emits event

↓

Interested particles observe event

↓

Particles prepare themselves

↓

Graph naturally forms
```

Execution becomes event propagation rather than process creation.

---

# Passive Observation

An important security implication appeared.

Merely seeing an aggregate should not activate it.

Looking at a graph must not execute behaviour.

Therefore graph interaction has levels.

Examples:

Observe

Inspect

Reference

Activate

Execute

Different graph events may trigger different behaviours.

This avoids accidental execution.

---

# Behaviour Belongs To Content

One of the biggest conceptual shifts was recognising that behaviour belongs to the aggregate itself.

Instead of

Video Player

↓

plays

↓

Video

the architecture becomes

Video Aggregate

↓

constructs

↓

Video Stream

Likewise:

Audio Aggregate

↓

constructs

↓

Audio Stream

Applications become optional.

---

# Distributed Agglomeration

Because particles are location independent, a single graph may contain:

- local particles
- cached particles
- remote particles
- internet particles

When activated, they naturally assemble into one execution graph.

No distinction is made between local and remote storage.

Only latency differs.

---

# Graph Steppers

Steppers remain responsible for graph traversal.

However they no longer simply walk pointers.

They also observe activation state.

Pseudo concept:

Stepper

↓

Pointer

↓

Is active?

↓

No
    Ignore

Yes
    Activate SES
    Notify neighbours
    Continue

The graph therefore grows organically during traversal.

---

# Design Implications

This discussion introduces several significant changes.

## Files become behavioural.

## Applications become authored graphs.

## Loading becomes activation.

## Execution becomes propagation.

## Storage becomes location independent.

## Graphs become continuously alive.

## Context controls activation.

## Behaviour belongs to aggregates.

---

# Open Questions

The discussion intentionally leaves several unresolved topics.

- How should particles advertise capabilities?

- Can particles negotiate with neighbouring particles?

- How are conflicting behaviours resolved?

- Can multiple aggregates compete for activation?

- How does activation terminate?

- What lifecycle states exist between dormant and active?

- Should activation propagate breadth-first or depth-first?

- Can graph activation be rolled back?

- Can particles migrate while active?

These remain research topics.