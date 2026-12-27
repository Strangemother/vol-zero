---
title: Glossary
tag: h2
---

# Glossary

Terms used within the VOL kernel and the source

## VOL

> Virtual Object Layer

The name of this _operating system_. It is defined as an _operating layer_ as it exists on-top of existing operating systems. 

When running VOL with its own kernel, sure - it technically becomes a full OS and should be called _something_ OS.

But currently the name isn't defined. 

## Bootloader

> Initial program loader for the OS

A Bootloader loads the OS initially. It runs before the kernel is started and expects no pre-defined environment.


## HHDM

> Higher Half Direct Map (HHDM)

Limine's Higher Half Direct Map (HHDM) maps kernel memory in the higher half.

## ABI

> Application Binary Interface

Defines how programs interact at the binary level.

## template

> Nim language compile-time construct

A template (rather than a runtime procedure) in Nim substitutes the expression at the call site with a defined body. A template allows easier to read definitions, whilst preserving the same low-level behavior. 

For example:

    for index in 0 ..< int(size):
        destination[index] = source[index]

becomes:

    copy_bytes_forward(source, destination: ptr UncheckedArray[uint8], size: csize_t)
    