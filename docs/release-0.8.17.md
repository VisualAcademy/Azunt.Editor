# 0.8.17 — Sanitized HTML size limit

## Fixed

Both `EditorHtmlSanitizer.Sanitize` overloads now apply the existing
12,000,000-character limit to the normalized HTML they return. Encoding can
expand text into longer HTML entities. Previously a host could store that
result and encounter an input-size error when reopening the document.

If the output exceeds the limit, `Sanitize` throws `ArgumentException` for
`html`. Keep the previous version and let the author shorten the document.
The sanitizer does not truncate content or modify existing records.

## Compatibility

The package pair and sample references move to 0.8.17. Public signatures,
dependencies, .NET 10 targets and the editor's 16 MiB transfer limit are
unchanged. Only the export package's sanitizer behavior changes.

## Verification

Run `python tests/verify-release-contracts.py` and the two .NET smoke-test
projects. The export tests cover Unicode expansion in both overloads and
a round trip at the exact character limit.
