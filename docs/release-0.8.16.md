# 0.8.16 — Empty HTML streaming fix

## Fixed

- Blazor `GetHtmlAsync()` no longer returns a zero-length JS stream reference
  for an empty editor. A three-byte UTF-8 BOM is sent only for empty HTML
  and consumed by the .NET reader, yielding `string.Empty`.
- Regression tests cover empty saves, cleared content, Unicode, large HTML,
  the 16 MiB limit and unchanged HTML callbacks.

## Compatibility

Public API signatures, dependencies, target framework (.NET 10), persisted
HTML and the general MVC/Razor Pages editor behavior are unchanged. Both
Azunt.Editor and Azunt.Editor.Export are versioned 0.8.16 to keep the solution
and sample package references aligned. Export runtime code is unchanged.
The current package smoke-test mode uses the pinned-toolbar API already present
in the source. The prior 0.8.15 release notes remain available.

## Verification

Run `node tests/verify-interop-routing.cjs`,
`python tests/verify-release-contracts.py`, `dotnet build Azunt.Editor.sln -c Release`,
and both .NET smoke-test projects. In the Blazor sample, clear the editor
and save; repeat with text, Unicode and images. Verify actual SignalR behavior
and package contents before publishing.
