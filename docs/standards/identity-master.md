---
document_id: DOC-0012
document: IO Identity Master
version: 2.4
status: Approved and published locally
owner: Darren Fill
domain: Brand · Identity · Design
sensitivity: Internal; reference images contain operational context
created: 2026-08-31
updated: 2026-11-03
source_intake: INT-0046
base_source: io-architecture-drive/00-intake/source/Identity-and-Brand/Brand-Guidelines/IO_Identity_Master_2026-09-02_v2.3.md
base_sha256: 31dc6ae03f3318471f031df0a765a572de5c6e25de6e0410036c7b495b30ae5b
approval: Darren Fill direct approval in chat, 2026-11-03
publication: Published locally in docs/30-design; external distribution separate
---

# IO Identity Master

The shared visual identity for Impossible Objects: positioning, typography, color and logo. It gives designers a coherent foundation for documents, applications and future explorations. Different media can express that foundation differently; new versions retain the decisions and evidence behind earlier editions.

This edition incorporates Darren and the team's November 3 discussion. It retains the four-document split. Detailed control behavior and Tkinter recipes live in the linked Software Design Standards; material facts and business workflows retain their own homes.

## Revision history

| Version | Date | Change |
|---|---|---|
| 1.0 | April 2026 | Original IO Identity Master. Single document covering brand, typography, color, logo, UI components, materials, workflow, voice and technology stack. |
| 1.1 | July 2026 | Markdown export published for retrieval. Diverged from the HTML over time. |
| 2.0 | 31 August 2026 | Split into four documents by audience and rate of change. This document keeps brand identity only. UI, interaction and stack moved to IO Software Design Standards. CBAM technical data moved to IO Materials and Specifications. Commercial process moved to IO Sales and Production Workflow. Placeholder logo replaced with the real mark. Vendor contact detail removed. Em dash usage reduced. |
| 2.1 | 31 August 2026 | Positioning rebuilt from the leadership positioning, supporting messaging and core offering material. Logo construction corrected to the letterform reading. DfAM language samples removed, to live as a separate language asset. |
| 2.2 | 31 August 2026 | Voice and Tone removed in full. This document is the visual identity: type, colour and logo. Voice, terminology and communication samples belong in a separate language asset. Colour and typography now render as swatch cards, status bars and type specimens rather than plain tables. |
| 2.3 | 2 September 2026 | Typography contradiction fixed: the document demanded a mandatory pairing while also providing fallback stacks, which blocked a real implementation. Constrained-environment path now explicit. Colour vision deficiency behaviour of the semantic palette recorded, with the rule that colour is never the sole carrier of state. |
| 2.4 | 3 November 2026 | Team review: restrained display typography, numeric roles and CBAM 25 exception, common app lockup, light/dark direction, sparse accents, operational colors and scoped Tkinter examples. Source evidence retained under INT-0046. |

## Related documents

| Document | Responsibility |
|---|---|
| [IO Software Design Standards](software-design-standards.html) | Components, interaction, states, accessibility, themes, native/Tkinter implementation and platform exceptions |
| [IO Materials and Specifications](file://../related-source-references/IO_Materials_and_Specifications_2026-08-31_v1.1.md) | Material data, process and technical classifications; unchanged in this visual review |
| [IO Sales and Production Workflow](file://../related-source-references/IO_Sales_and_Production_Workflow_2026-08-31_v1.1.md) | Commercial and production process, systems of record and priority policies; unchanged in this visual review |
| [IO Typography Standard](typography.md) | Existing approved font authority. Aligned with the approved November 3 typography revision |

## 1. Brand Overview

### Mission and technology

Impossible Objects® is the creator of CBAM, Composite Based Additive Manufacturing, the world's fastest 3D printer for long-fiber composite parts. Founded on the belief that materials science innovations would revolutionize manufacturing, IO has developed a patented process that combines long-fiber carbon or fiberglass fabrics with high-performance thermoplastic powders like PEEK to produce structural composite parts at production speeds.

The company operates from Northbrook, IL with a secondary facility in Rochester, serving aerospace, defense, industrial, robotics and electronics markets globally.

### Brand personality

| Dimension | Value |
|---|---|
| Tone | Industrial |
| Tone | Precise |
| Tone | Bold |
| Heritage | MIT-rooted |

**Brand heritage.** IO grew from MIT Media Lab research. The brand identity reflects technical precision, engineering confidence and a manufacturing-first worldview. It does not sell possibility. It delivers certainty at speed.

### Core positioning statement

Internal positioning. External wording is use-case specific, and every tagline should trace back to this.

> The fundamental differentiation is a demonstration, not a sentence. "We can print this in x seconds," then show the part.

That one moment carries the whole argument at once: the speed, the material quality and the part quality. In person, dropping the part on the floor adds robustness to the same demonstration.

Its job is to earn attention so the rest of the conversation can happen. It is an opener, not the whole case.

### Supporting messaging

Speed alone is not the value proposition. The machine has to be reliable and the process of producing finished parts has to scale. Parts must carry the material properties and tolerances that end-use applications require.

Four things must be communicated to deliver the whole proposition:

- Reliable high-speed printing
- Scalable finished part production
- A range of material combinations
- Material properties and part tolerances that end-use applications require

Some customers arrive for the unique material properties alone. That is a legitimate entry point, not a lesser one.

### Core offering

The core business is helping manufacturers achieve scale, by selling production work cells they use for high volume manufacturing, and supporting those cells by selling consumable materials at scale.

IO also produces parts in house, for two reasons: to build customer and application knowledge, and to deliver directly to OEMs.

### Key distinction

Many additive companies sell possibility. IO sells certainty at speed. Repeat this framing with disciplined consistency across all channels and audiences.

These inherited positioning and performance statements are carried forward for continuity. This visual identity review does not validate comparative claims, technical values or external-use wording. Use current owner-reviewed evidence for any release.

### Existing supporting claims

World's fastest composite 3D printing platform · 15x faster than nearest competitor · Real long-fiber carbon reinforcement · Production-capable systems, not lab prototypes · Aerospace and defense ready

### Existing performance statements

| Claim | Value | Detail |
|---|---|---|
| Speed advantage | 15x | Faster than nearest competitor |
| Layer speed | Under 4s | Per layer, CBAM 25 |
| Dimensional accuracy | 97.7% | Within 0.5mm, against 31.9% for SLS |
| Tensile strength | 140 MPa | CF/PEEK, ASTM D638 |
| Thermal performance | 343°C | CF/PEEK melting point |
| Certification | UL 94 | V-0 flame retardant available |

---

## 2. Typography

### Font families and their roles

Rockwell Nova Bold 700 remains the preferred licensed display face. Roboto Slab Bold 700 remains the approved open-source display fallback under DOC-0002 and ADR-0001. Montserrat is the primary family for body copy, everyday UI and numbers.

Use the display voice for a main title, major header or short impact statement. Its strength comes from restraint. Navigation, controls, repeated card labels and dense data do not need a serif heading to feel like IO. A Montserrat-led operational screen is a valid expression of the identity.

```io:type-specimen
```

| Use | Family and weight | Direction |
|---|---|---|
| Main title, major header, short impact statement | Licensed Rockwell Nova Bold 700, otherwise Roboto Slab Bold 700 | Use sparingly; not every section or card |
| App company name beside the circle | Montserrat Bold 700 | IMPOSSIBLE OBJECTS, uppercase |
| Body, UI, labels and navigation | Montserrat 400–700 as appropriate | Hierarchy through weight, scale, spacing and case |
| Metrics, dates, dimensions, identifiers and other numeric content | Montserrat preferred | Avoid Rockwell numerals; Roboto Slab numerals are acceptable |
| CBAM 25 | Rockwell or Roboto Slab permitted for the complete name, including 25 | Explicit brand exception; does not extend automatically to other numeric content |

Georgia is retired from the identity, including fallback stacks and all numeric use. Avoid substituting unrelated primary families. Segoe UI and the documented system-sans fallbacks remain a constrained-environment path for body and native controls.

### Hierarchy, case and density

Preserve the earlier body and UI roles: readable sentence-case body text; bold all-caps navigation, button and compact field labels where helpful. Uppercase is a role, not a requirement for every sentence. Exact sizes depend on the medium, viewport, viewing distance and display scaling. The Software Standards show the operational roles separately from brochure and report treatments.

### Font supply and constrained machines

Bundle or load open-source fonts only with the applicable license and exact version recorded. Do not force a global font installation on production computers for appearance. Process-private loading of a reviewed Montserrat package is a possible application implementation; confirm it with the software owner and the target-PC constraints before release. Native OS surfaces may keep their system face.

The submitted Source family is Montserrat 8.000. The earlier guide candidate bundled 9.000. An organization-wide package-version selection remains open; this edition records the exact supplied document assets. Source Rockwell.ttc contains Rockwell, not Rockwell Nova; its presence is not evidence of permission to redistribute it. This HTML edition embeds Montserrat 8.000 and Roboto Slab 2.002, with licenses and exact checksums. The companion font ZIP supplies the same open-source faces for document/design use; a production-machine installation or package-version migration requires its own implementation review.

### Selected typography reference

![Darren-selected Log a build example: retain a strong main title and quieter supporting interface. Repeated serif card titles and numerals are revision opportunities.](../references/selected/Screenshot 2026-11-03 at 1.37.59 PM.png)

## 3. Color Palette

### Primary, secondary and neutral colors

Retain the existing IO palette. Digital interfaces use the specified sRGB/hex values; print needs an appropriate color-managed export and proof rather than treating screen hex values as a CMYK print specification.

```io:swatch-grid
```

| Group | Name | Hex |
|---|---|---|
| Primary | IO Yellow | #ffc843 |
| Primary | IO Black | #141413 |
| Secondary | CF-Black | #343333 |
| Secondary | CF-Grey | #545759 |
| Secondary | Magenta | #9e3867 |
| Secondary | Teal | #61b4b7 |
| Neutral | Light Grey | #c1bfbb |
| Neutral | Silver | #d2d0cc |
| Neutral | Off-White | #f7f6f4 |

Yellow is a deliberate accent and may emphasize the main action. It is not the default divider for every component. Use neutral rules for structure, particularly tables. A section-heading underline may be yellow while the table-header rule below it is dark gray.

### Machine CMF colors

| RAL | Name | Existing application | Approximate screen hex |
|---|---|---|---|
| RAL 7047 | Telegray 4 | Main body, satin | #d8d6cf |
| RAL 7043 | Traffic Grey | Accent panels | #4a4f52 |
| RAL 1003 | Signal Yellow | Handles, gloss | #c9a227 |

These inherited hardware references do not authorize recoloring the logo or replacing the digital brand tokens.

### General semantic and status colors

Darren retains these general color sets. Soft backgrounds and stronger text communicate status without replacing the primary brand palette. The five meanings below are the general reference; checker experiments are described separately.

```io:semantic-bars
```

| State | Example meaning | Background | Text |
|---|---|---|---|
| OK / Success | Build passed, file ready | #EAF3DE | #2d6b0a |
| Warning / Review | Review needed | #FAEEDA | #7a4a0a |
| Flag | Anomaly or naming issue | #FAECE7 | #7a2e10 |
| Critical / Error | Missing data or invalid file | #fdf5f4 | #c0392b |
| Information | External or projected context | #e8f7f7 | #1a6668 |

"Wabash" and "CBAM 25 projected recipes" in earlier specimens are application examples, not universal names for a status or a newly validated machine capability.

Color never carries meaning alone. Give the state a readable label, and an icon or other visible cue where useful. Prior sources report color-vision simulations and an error-text concern; those are historical findings, not a new accessibility certification. Review actual foreground/background pairs and controls in both modes. The retained colors are shown faithfully here; exact error-pair changes remain a review item.

### Trello and production-process color references

Restore these visible swatches from the original Master's Trello Part Color Codes. The September Software Standards carry the same four values as IO Production Part Color Codes. Preserve those source names and process meanings. Darren also associates these codes with AMFG; verify its actual mapping before declaring every system equivalent.

```io:process-swatches
```

| Process label | Hex | RGB |
|---|---|---|
| Hand blast with traveler | #1e449b | 30, 68, 155 |
| Can tumble blast with traveler | #78a0ca | 120, 160, 202 |
| Tumble blast samples, no traveler | #ffffff | 255, 255, 255 |
| Throw away supports | #a29a85 | 162, 154, 133 |

These are process/category identifiers. A blue process swatch does not mean an inspection passed. Keep its label visible. They may inform UI color choices where the established meaning helps the task; a new interpretation needs its own labeled example and review. Trello priority tiers and service expectations remain workflow policy, not inferred from this table.

### Checker-specific color exploration

Print Check explored teal as a blue-like good signal instead of green, and magenta as a red-like bad signal. Neutral supports information; yellow draws attention. Darren likes this as a possible application example. It does not replace the general semantic sets above or impose one mapping on every IO surface.

Selected, good, complete, cancel and error are different meanings. Context, labels and shape must keep them distinct even where colors are reused. The Software Standards explain the checker recipe and its limits.

## 4. Logo Usage

### Logo construction

Retain the original circular IO mark and its proportions. The gray bottom arc and dot read as I; the gray and yellow ring reads as O. The Möbius circle represents the printing fiber roll; the dot at the end of the roll stands for the finished part. Preserve the existing explanation as brand construction.

Never recolor the yellow arc, stretch the mark or place it on a busy background without sufficient contrast. Use the supplied light/dark artwork as images. The source SVGs share gradient IDs; embedding both as inline markup can cause collisions.

### Shared application header

Use the circle without embedded lettering, then IMPOSSIBLE OBJECTS in Montserrat Bold uppercase, a vertical divider and a quieter app-name subtitle alongside. Discovery Drive is the team-selected reference. Apply this to the top-left branded application header; native OS title bars keep their platform constraints.

```io:app-header
```

![Selected Discovery Drive lockup, supplied November 3: circle, uppercase Montserrat company name, divider and quieter app name.](../references/selected/Screenshot 2026-11-03 at 1.22.38 PM.png)

Exact sizing, clear space, small-window behavior and light-mode contrast remain to be reviewed in the returned implementation. This application rule does not automatically replace every print, hardware or historical logo asset.


### Identity assets

Use the governed asset reference and preserve original artwork. The historical identity-assets Drive link remains a locator, not a verified current release: [Identity assets folder](https://drive.google.com/drive/folders/1HMNnASukU4f_QTuvKuhr8FIg_LGFlZC-).

## 5. Application and document expression

### One identity across different tasks

Preserve common type roles, logo, palette, hierarchy and image quality. An inspection screen, a brochure, a report and a web search can have different density and composition. Record deliberate exceptions by use case and version. The strongest example in one medium does not become a universal layout requirement.

### Light and dark

Every UI should support light and dark appearances. Start from the user's system preference, allow a manual override and remember that choice. Keep state meaning, controls and reading order recognizable in both modes. Validate content, charts, photos and focus treatment in each. The companion includes candidate light treatments for dense checker screens and ordinary forms; they are review concepts, not shipped application screenshots.

### Lines, panels and emphasis

Use the selected report's flat-ended, straight color-line treatment where a panel carries a color bar. Avoid combining an attached bar with rounded container corners that bend or clip it. Rounded buttons, inputs and other elements remain available where appropriate. Keep horizontal yellow rules sparse; neutral lines carry ordinary structure.

![Selected positive reference: November 1 production report FINAL_v2, section 02. Darren/team retain the typography hierarchy and crisp color bars.](../references/selected/Screenshot 2026-11-03 at 1.46.34 PM.png)

### Reports and collateral

A report can use denser Montserrat information, neutral section rules and a restrained brand accent. A brochure can use a stronger impact title and larger imagery. Preserve front/back relationships, source image quality and readable evidence. Actual print size and small-screen viewing require their own review.

## 6. Design reference library

References retain the exact file, version/page, person selecting it, feature, reason and intended use. Keep negative examples and rejected versions with their context. Presence in Source is not a favorite vote, formal brand approval or technical validation.

The selected November 3 examples support the specific choices described here. Favorite brochures and layout guides are still to be supplied or selected with exact pages and reasons. CBAM 25/material brochures and the APIAR concepts in the earlier catalogue remain candidates, not inferred favorites.

```io:references
```

## Future refinements and implementation checks

- Select the favorite brochures and layout guides, with the pages and features to carry forward.
- Select the exact Montserrat package version and deployment contexts; reconcile the submitted 8.000 family with the earlier 9.000 package.
- Review general-status error contrast, dark-mode pairs and both theme concepts before assigning tested status.
- Confirm header dimensions and compact behavior, then review the Tkinter implementation with its owner.

Owner: Darren Fill. Approved as a source-linked edition from the November 3 team discussion. Original editions remain preserved.
