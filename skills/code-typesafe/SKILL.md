---
name: code-typesafe
description: "Enforces strict static type safety across any typed language: zero untyped escape hatches or compiler suppressions, runtime boundary parsing, discriminated unions that make illegal states unrepresentable, explicit nullability and exhaustiveness, and typecheck verification. Use whenever designing types, writing, fixing, or refactoring statically typed code."
---

# Strict Static Type Safety

Treat the type system as executable proof of invariants—never silence or bypass the type checker to force unverified assumptions through compilation.

## 1. Zero Escape Hatches or Suppressions

- **No untyped wildcards**: Never introduce `any`, `typing.Any`, or untyped empty interfaces/maps where concrete types, unions, or generics express the contract. Use `unknown` (or language equivalent) when an input's shape is genuinely unknown.
- **No blind casts or non-null assertions**: Never force types via unchecked assertions (`as T`, `as unknown as T`, `cast()`, unsafe pointer/interface assertions) or non-null postfix operators (`!`). Prove the type through runtime type guards, structural checks, or pattern matching.
- **No checker suppressions**: Never paper over type errors with `@ts-ignore`, `@ts-expect-error`, `# type: ignore`, or weakened compiler flags—fix the underlying type mismatch.

## 2. Parse, Don't Validate, at External Boundaries

Treat all external data—HTTP requests/responses, JSON payloads, environment variables, CLI flags, storage/DB rows, and untyped third-party SDK outputs—as untrusted `unknown` at entry. Decode and validate external data **once** at the boundary (via schema validators, typed decoders, or validating constructors) into narrow domain types so internal functions never inspect raw dictionaries or re-check shape invariants.

## 3. Make Illegal States Unrepresentable

- **Discriminated unions over loose flag bags**: Model mutually exclusive states and async/fallible outcomes with tagged unions, sum types, or explicit `Result` types—never combinations of optional booleans and nullable fields that permit impossible states (such as simultaneous `data` and `error`).
- **Narrow domain types over primitive obsession**: Use literal unions, enums, or distinct/branded types for finite states, identifiers, units, and roles rather than bare `string` or `number` parameters that can be transposed silently.

## 4. Explicit Nullability, Exhaustiveness & Public Contracts

- **Explicit absence**: Represent missing values explicitly in the type signature and handle every `null` / `None` / `nil` / `Option` / error branch before dereferencing.
- **Compile-time exhaustiveness**: Handle every variant of a union or enum with exhaustive narrowing (e.g. `never` / `assert_never` / exhaustive `match`) so adding a new variant fails compilation at every unhandled site.
- **Explicit boundary signatures**: Declare parameter and return types explicitly on exported functions, methods, and public module contracts so inferred internal shapes cannot accidentally widen or leak.

## 5. Verify With the Static Type Checker

Run the project's configured type checker or compiler (`tsc --noEmit`, `pyright`, `mypy`, `go build ./...`, `cargo check`, etc.) whenever available and resolve every reported type error at its root cause.
