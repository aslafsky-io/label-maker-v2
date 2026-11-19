---
document_id: DOC-0002
title: IO Typography Standard
status: Approved
authority: Darren Fill direct owner approval, 2026-11-03
decision_id: ADR-0001
version: 1.1
effective_date: 2026-11-03
updated: 2026-11-03
owner: Darren Fill
domain: Brand · Identity · Design
sensitivity: General
---

# IO Typography Standard

## Governing rule

IO uses Rockwell Nova with Montserrat as the preferred licensed typography pair.
Roboto Slab is the approved open-source display fallback across every channel.
Montserrat remains the body and UI family.

The open-source fallback is not a new primary brand face. It is the governed
implementation path when Rockwell Nova is unavailable, unlicensed for the intended
use, unsupported by the platform, or unsuitable for an editable shared artifact.

## Font hierarchy

| Role | Preferred | Open-source fallback | System fallback |
|---|---|---|---|
| Main titles, major headings, impact statements | Rockwell Nova Bold 700 | Roboto Slab Bold 700 | Rockwell Bold where already licensed, then Montserrat with preserved hierarchy; no Georgia |
| Body and UI | Montserrat 400 to 700 | Montserrat 400 to 700 | Segoe UI, Apple system font, Helvetica, Arial, sans-serif |

For implementations that support a font stack, use:

```css
font-family: "Rockwell Nova", "Roboto Slab", Rockwell, Montserrat, sans-serif;
```

Roboto Slab must be loaded or packaged before it can function as the open-source
fallback. A family name in a CSS stack does not make the font available by itself.

## Channel rules

| Channel | Display rule | Body rule |
|---|---|---|
| Web application or site | Use licensed Rockwell Nova only when the deployment license permits it; otherwise load Roboto Slab | Load Montserrat |
| Standalone or offline HTML | Package Roboto Slab with its license unless licensed Rockwell Nova embedding is explicitly approved | Package Montserrat with its license |
| Microsoft Office and local design tools | Use Rockwell Nova when installed under a valid license; otherwise install and use Roboto Slab | Use Montserrat; use the documented system stack only when unavailable |
| Google Docs or Google Slides | Use Roboto Slab when the platform offers it | Use Montserrat when the platform offers it |
| Editable shared files | Prefer Roboto Slab so recipients can preserve layout and editability | Prefer Montserrat |
| Locked PDF or other publication export | Rockwell Nova is permitted only when the license and embedding settings allow the intended release; otherwise use Roboto Slab | Use Montserrat or its documented fallback |
| Markdown and machine-readable knowledge | Store semantic structure, not presentation fonts; the approved renderer applies this standard | Store semantic structure, not presentation fonts |

## November 3 role refinements

- Reserve Rockwell for main titles, major headers and short impact statements; avoid repeated everyday UI serif roles.
- Prefer Montserrat for all numeric content. Avoid Rockwell numerals, with the explicit CBAM 25 exception. Roboto Slab numerals remain acceptable.
- Use Montserrat Bold uppercase beside the circle for the shared app company name.
- Retire Georgia from every identity fallback and numeric role.
- Keep organization-wide font-package/version selection separate from family approval. The document kit supplies Montserrat 8.000 and Roboto Slab 2.002 for this edition; it does not mandate a production-machine font migration.

## Usage rules

- Rockwell Nova Bold 700 remains the preferred display face.
- Roboto Slab Bold 700 is the first fallback and the cross-platform default when
  Rockwell Nova cannot be used.
- Standard Rockwell is a legacy or system fallback only. Its presence on a computer
  does not authorize redistribution.
- Montserrat remains the body and UI face. This decision does not replace it.
- Inter, Roboto Sans, Arial, and system-ui must not be deliberately selected as
  primary identity fonts. Arial and system-ui may appear only down the documented
  body fallback stack.
- Templates and releases must not silently substitute an unapproved family.
- When a release uses the open-source fallback, its production or release record
  should state `display_font_mode: open-source-fallback`.
- Relative hierarchy must survive constrained environments even when exact size,
  weight, or letter spacing cannot.

## Required assets and provenance

Every distributable font package must include:

- the font family and approved weights;
- the exact version and SHA-256 checksums;
- the official source URL;
- the applicable license file;
- permitted deployment contexts;
- a record of who submitted and approved the package.

Roboto Slab is available from Google Fonts under the Apache License 2.0. Montserrat
is available under the SIL Open Font License 1.1. Their license files must travel
with redistributed font packages.

Rockwell and Rockwell Nova are proprietary. Do not place either font binary in a
published repository, shared Drive distribution package, website, or application
without evidence that the applicable license permits that use.

## Source reconciliation

This standard is an approved derivative. It does not rewrite the preserved source
documents.

- `IO_Identity_Master_2026-09-02_v2.3.md` establishes Rockwell Nova and Montserrat
  as the preferred pairing. Its apparent Google Fonts-style Rockwell Nova reference
  is not an implementable Google Fonts source.
- `IO_Architecture_Working_Register_v0.3.md` identifies Roboto Slab Bold 700 for
  HTML, web, and Google Slides. This decision generalizes that choice into the
  approved open-source fallback for every channel.
- The prohibition on Roboto as a primary font is preserved for Roboto Sans. Roboto
  Slab is explicitly approved here as a fallback, not as a silent primary redesign.

## Amendment provenance

Darren/team identity review, 3 November 2026; Source intake INT-0046. Base DOC-0002 SHA-256 00bc483e9f06675919d827cf0712ba95b701bee90027903d49191d5dfcc2a21c. Approved by Darren Fill on 3 November 2026 with the aligned Identity Master 2.4 and Software Design Standards 1.4. The preceding approved Typography 1.0 edition is retained in archive; ADR-0001 remains in force.
