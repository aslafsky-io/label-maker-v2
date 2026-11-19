---
document_id: DOC-0013
document: IO Software Design Standards
version: 1.4
status: Approved and published locally
owner: Darren Fill
domain: Software · UI · UX · Interaction
sensitivity: Internal; reference images contain operational context
created: 2026-08-31
updated: 2026-11-03
source_intake: INT-0046
base_source: io-architecture-drive/00-intake/source/Systems-and-Software/Design-Standards/IO_Software_Design_Standards_2026-09-02_v1.3.md
base_sha256: 55651a011fcc3b281f7177da5b8c11a8d7732b8d1f9f4a3c9dfac9dac849c295
approval: Darren Fill direct approval in chat, 2026-11-03
publication: Published locally in docs/30-design; external distribution separate
---

# IO Software Design Standards

How Impossible Objects software applies the shared identity and behaves. This edition extends the existing foundation with web, native/Tkinter and light/dark recipes. The linked Identity Master defines the shared visual language; project-specific behavior and safety decisions stay with the named software owner.

Use this as a foundation, not a complete specification for every application. A dense checker and a search app need different layouts. Preserve essential identity and accessibility while documenting deliberate platform exceptions.

## Revision history

| Version | Date | Change |
|---|---|---|
| 1.0 | 31 August 2026 | Created from IO Identity Master v1.0 sections 05 and 09. Added interaction logic, component states, input and output limits, dismissal and reversibility, and open standards, drawn from decisions made building IO Discovery Drive. Printer and press routing rules removed as operations content. Business systems moved to IO Sales and Production Workflow. |
| 1.1 | 31 August 2026 | Buttons, cards, status pills and form fields now render as live demos rather than descriptions. Production part colour codes gained hex equivalents so they render as swatches. |
| 1.2 | 31 August 2026 | Agent session startup checklist removed as premature: it described a document set that is still moving. Open standards removed from the published document and held as a working note. Framing added: this is a foundation, not a specification, and per-app custom treatment is expected. |
| 1.3 | 2 September 2026 | Essential and refinement table added, so constrained platforms can implement correctly rather than ignoring the standard. Two accessibility rules settled: colour is never the sole carrier of state, and text meets 4.5:1. Production part colours confirmed safe under colour vision deficiency. |
| 1.4 | 3 November 2026 | Align with Identity Master 2.4 review; add scoped Tkinter patterns, themes, restrained accents, numeric roles, shared header, accessibility and evidence. Existing interaction foundations retained. |

## Related documents

| Document | Responsibility |
|---|---|
| [IO Identity Master](identity-master.html) | Shared typography roles, colors, operational swatches and logo treatment |
| [IO Typography Standard](typography.md) | Approved font authority, aligned with this edition |
| [IO Materials and Specifications](file://../related-source-references/IO_Materials_and_Specifications_2026-08-31_v1.1.md) | Technical properties and material/process classifications |
| [IO Sales and Production Workflow](file://../related-source-references/IO_Sales_and_Production_Workflow_2026-08-31_v1.1.md) | Business systems, workflow and production-priority policy |

## Essential and refinement

| Area | Essential | Adapt to platform and task |
|---|---|---|
| Identity | Shared mark, named colors, type roles and hierarchy | Composition and density |
| Typography | Montserrat for everyday UI/numbers; limited display voice; CBAM 25 exception; no Georgia | Exact size, spacing and supported fallback |
| Components | Clear action labels, distinguishable states, keyboard operation and readable contrast | Native control appearance and corner radius |
| Panels | Deliberate hierarchy; crisp flat-ended accent bar when used | Neutral surface, border and selected accent placement |
| Themes | System preference initially, manual override and remembered choice | Platform detection, storage and OS-owned surfaces |
| Layout | Critical actions remain reachable; clear reading order | Resizing, density, pane arrangement and view-specific tools |

## Accessibility and validation

Color never carries state, action or selection alone. Use visible text, icons, outlines, checkmarks or patterns as appropriate. Keep neutral/unscored separate from passed and failed assessments. Avoid relying on red versus green, teal versus magenta or any hue pair without redundant cues.

Use WCAG 2.2 as the review benchmark: ordinary text at least 4.5:1; large text at least 3:1; visual information required to identify an active control or state at least 3:1 against adjacent colors, with the criterion's applicable exceptions. Decorative lines and logos have different treatment from controls that users must identify. Test actual rendered roles, keyboard focus, color-vision simulations, display scaling and both modes; a palette alone cannot establish conformance.

Reference guidance: [Use of color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html), [text contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html), [non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html).

Calculated from supplied tokens, IO Black on Teal is about 7.65:1, white on Teal 2.41:1, Off-White on Teal Quiet 5.27:1, and white on Magenta 6.53:1. These checks concern specific text/fill pairs, not whole-screen validation. CF-Grey against IO Black is about 2.53:1 and against CF-Black 1.73:1: review any essential control boundary or focus indicator using those pairs.

## 1. UI Component Patterns

### Application header and navigation

Use the circle mark, Montserrat Bold uppercase company name, divider and secondary app name at the top left. Preserve clear space and readable scale. Keep job/build context distinct from company identity and safety/guard controls. Allow compact layouts to reflow without hiding critical actions. Keep native Windows title bars and taskbar labels subject to platform behavior; an application header is not the OS title bar.

```io:app-header
```

Navigation uses Montserrat, visible active-state cues and keyboard focus. A single selected-state underline may be appropriate. Avoid adding horizontal yellow decoration to every row or component.

### Buttons and fields

Use IO Yellow with IO Black text for a deliberately emphasized primary action. A yellow action is not automatically a warning. Secondary and ordinary Cancel actions may be neutral. Do not inherit the checker's use of magenta for pause/cancel into every application.

Use Montserrat for field values and labels where supported, with documented sans fallbacks for constrained/native surfaces. A font named in a style does not prove the field actually renders it; inspect values, menus, dropdown lists and tooltips. Disabled, selected, pressed, hover, focus, read-only and invalid states must be intentional and distinguishable. Replace blanket opacity rules with readable, tested inactive treatment and a reason when useful.

```io:forms
```

These paired concepts show light and dark form expression. They are visual review specimens, not production controls or a validated implementation.

### Cards, panels and structural rules

Do not require a yellow top accent on every card. Use spacing, surface and neutral rules for routine grouping. When a panel has an attached color bar, give the bar flat ends and a crisp container edge. Avoid the rounded-box/attached-bar combination selected as undesirable in this session. Other rounded controls remain possible.

A section heading may have a yellow underline. A nearby table uses a dark gray structural header rule, avoiding a second competing yellow line. In dark mode, choose a neutral lightness that remains visible in its actual role.

```io:line-example
```

### Status, process and selection

Use the general semantic sets in the Master by default where appropriate, retaining their labels. Keep process/category colors, assessment status and action priority in distinct labeled contexts. A selected view needs a selected-state cue; it is not equivalent to passed data. Preserve the Trello/production-process swatches in the Master rather than invent a different process palette here.

```io:semantic-bars
```

### Charts and dense reports

Retain brand palette relationships and use direct labels, line styles, markers or patterns to distinguish series. Color used for a chart series is contextual; label the series rather than implying a universal verdict. Axis values and metrics use Montserrat. Use neutral grids and structural rules; avoid decorative yellow borders around every chart.

The Log Parser page in the gap review is a useful dense-report example: compact aligned information, a restrained header accent, neutral section rules and explicit numeric labels. Its reported 6.6–7.8 pt roles are a particular dense print recipe, not a universal text-size standard. Review an actual printed page and small-screen reading before adopting its density elsewhere.

## 2. Interaction Logic

The following inherited interaction patterns remain the foundation. Search limits and answer caps describe the existing application recipe; a different application documents its own reviewed limits.


### Filters and facets

| Rule | Why |
|---|---|
| Every active filter shows as a removable chip. | The user can see what is narrowing the result, and undo one part without starting over. |
| A "Clear all" control appears only once more than one filter is active. | With a single filter its own chip already does the job. Showing both is noise. |
| Clearing filters never clears the search term. | The term is what the user typed. The filters are what they clicked. Typed input costs more to recreate, so it survives. |
| Facet counts reflect the current result set, not the whole corpus. | A count that ignores the active query tells the user nothing about what clicking will do. |
| Multi-select where the mental model is additive. Single-select where it is a location. | Tags are additive, so several may be true at once. A folder is a place, so one at a time reads correctly. |

**Display label and stored value are separate concerns.** A label may be shortened, reordered or tidied for reading. The value behind it never changes, so filtering and any external mapping stay intact.

### Ordering

Where a set of items has a real world sequence, order by that sequence rather than alphabetically. A production workflow reads in process order. Access levels read from least to most. Anything with no inherent order falls back to alphabetical, and an unrecognised item still appears rather than vanishing.

---

## 3. Component States

### Every result surface declares four states

| State | Standard |
|---|---|
| Resting | Leads with the most visual content available. A first visit shows real material, never an empty frame or a bare prompt. |
| Results | Counts are live and scoped to the query. Every result carries enough context to be chosen without opening it. |
| Zero result | Offers the next useful action with the query carried forward, so nothing is retyped. |
| Error | Names what failed in the user's terms. Never reports success on a swallowed failure. |

**Hard rule.** A dead end never escalates itself. Where the next action costs money, time, or a request against a paid service, the user must click. Offering the action is helpful. Firing it automatically spends their budget on a query that already failed.

### Empty groups

A grouping with no members produces no entry at all, rather than an entry reading zero. An empty row invites a click that cannot do anything. This applies to access levels, categories, and any grouped navigation.

### Silent failure

**Never let a failure render as an empty success.** An error that resolves to an empty list is indistinguishable from a genuine empty result, and it can hide a broken surface for weeks. Distinguish "nothing here" from "could not load".

---

## 4. Input and Output Limits

### Input

| Rule | Detail |
|---|---|
| Every free text input declares a maximum. | Search 200 characters. Assisted question 300 characters. |
| The limit is enforced on the server as well as in the browser. | A browser limit is a courtesy. Only the server limit is a control. |
| A limit declared in markup does not apply to a value set by script. | Any path that fills a field programmatically must re-apply the limit itself. Carrying text from one field into another is the usual way an unbounded value gets through. |

### Output

Generated answers cap at 1800 characters and cut on a paragraph boundary, never mid sentence. A truncated answer must still read as finished prose.

**Relevance is measured by coverage, not by total score.** An absolute threshold can always be beaten by volume: enough irrelevant text accumulates enough score to pass. Gate on the share of the question that actually matched. Below the floor, answer honestly that there is no answer.

---

## 5. Dismissal and Reversibility

### Dismissal

Every panel, drawer and overlay carries a visible close control in the top right, and also closes on Escape. Two routes out, one visible and one habitual. A surface that can only be closed by completing it is a trap.

### Reversibility

| Rule | Why |
|---|---|
| Removing access is a status change, never a record deletion. | The history of who had access, and when, is the part worth keeping. |
| Superseding replaces. Archiving retires. Neither deletes. | A superseded document still explains a decision that was made while it was current. |
| Destructive controls are the last resort, disabled by default. | Where a reversible path exists, the irreversible one should not be reachable by accident. |
| A user cannot remove their own access. | Self lockout is unrecoverable without another administrator. |

---

## 6. Technology Stack and packaging

Retain the earlier separation between application layers and commercial systems. Each project's reviewed manifests determine its actual runtime versions, hosting, authentication and dependencies; the historical Next.js 14 table is not a requirement to freeze every future app to that release.

| Layer | Guidance |
|---|---|
| Web UI | Existing React/Next.js or scoped plain HTML implementation; use shared role tokens |
| Styling | CSS variables or equivalent shared tokens; keep semantic roles separate from raw palette |
| Charts | Existing Chart.js/Recharts or the project's renderer; preserve labeling and role rules |
| Native/Tkinter | Shared branding roles and ttk theme implementation, with explicit native constraints |
| Reports | Fixed-page renderer with packaged fonts, print/readability checks and source lineage |
| Fonts | Licensed Rockwell Nova where permitted; packaged Montserrat and approved Roboto Slab fallback where suitable |
| Prototype | Standalone, offline-capable HTML with all required fonts/assets embedded or explicitly documented dependencies |
| Data/auth/hosting | Project-owned, reviewed implementations; no access or deployment change follows from a design specimen |

## 7. Light and dark appearance

Start from the system setting. Offer an explicit appearance control, allow override and retain the user's selection. Provide a route back to system behavior. OS detection and preference persistence are platform-specific; test them in the actual application.

| Role | Dark starting treatment | Light starting treatment |
|---|---|---|
| Window | IO Black | Off-White |
| Panel | CF-Black | White |
| Primary text | Off-White | IO Black |
| Supporting text | Light Grey | CF-Grey |
| Field | IO Black or CF-Black, role tested | White, visible neutral boundary |
| Key identity accents | Existing palette | Existing palette with tested text/boundary pairing |

Light-mode surface choices are proposed equivalents, not a global color inversion. Keep camera images, plotted data and diagnostic overlays meaningful; retest overlay labels on the image itself. General semantic fills may remain light in either mode if they are deliberate contained components with readable text.

## 8. Native and Tkinter recipe

### Shared foundation

Darren reports branding.py is shared across three applications. The supplied snapshot demonstrates centralized palette constants, named font roles and DPI helpers. Retain that shared-module approach. Extend it with semantic theme roles rather than scatter new hex values or duplicate styles across apps. Reconcile the module header's slicer-only description with its actual shared use when the implementation owner updates it.

The supplied TK_INTERFACE_RULES is a reference implementation recipe, not an instruction to execute code or copy every checker behavior into every new app. It cites repo main 98fde71; the gap PDF describes specific October captures and November review observations. Verify actual implementation versions before making changes.

### Selected good references

![Selected by Darren/team: Print Check dark layout, page 0164. Retain image priority, numeric hierarchy and restrained operational accents.](../references/selected/20261103-135727_CBAM-PC-158_checker_692c.png)
![Selected by Darren/team: expanded history and exception highlighting, page 0174. Retain task-oriented density and review context.](../references/selected/20261103-135834_CBAM-PC-158_checker_097b.png)

### Candidate light-mode checker

```io:checker
```

The schematic demonstrates a light surrounding workspace beside a dark equivalent. It is not a recolored screenshot, product-geometry illustration or operational test. Preserve the inspected imagery, scoring thresholds and underlying machine behavior during any theme implementation. Make historical page selection and live progress distinguishable.

### Scoped checker color experiment

Neutral/info, teal/good, yellow/review and magenta/bad is the checker's explored assessment family. Teal plays a blue-like good role instead of green; magenta plays a red-like bad role. Keep that rationale and scope with the example. It is not a replacement for the general status palette or a command that any magenta item must stop a machine.

Many routine good items can use a quieter tested treatment so exceptions stand out. Teal Quiet #486d6e is present in the supplied code. MAGENTA_QUIET is named by the rules but absent from that snapshot; treat it as a version-reconciliation item rather than an available shared token.

### Native controls, fonts and scale

Prefer reliable native/ttk controls where they meet the task. Keep system-owned dialogs and chrome recognizable. Brand daily application dialogs where appropriate, without custom drawing solely to force web-style corners or letter spacing.

Keep Montserrat roles, with explicit documented fallbacks. A process-private font loader is different from a system installation; review its package/version, licensing, startup behavior and target-PC constraints. Inspect TkTextFont, entry/combobox/spinbox values, dropdowns and tooltips rather than assume a ttk style font reaches them. The gap review reports these issues on Tk 9.0.4; this review did not run the target Windows apps.

Use one scale factor consistently for fonts and geometry. Test 100%, 150% and the actual smallest working area. The attached code permits a different minimum scale than the rules describe, and the field-color descriptions differ too; reconcile these snapshots before implementing a new theme.

### Keyboard, scanner and attention

Preserve intentional scanner focus in scanner-driven views. Document shortcuts and a complete keyboard route to necessary actions, with visible focus where users interact. The rules' blanket takefocus=0 convention is checker-specific evidence, not a universal keyboard-accessibility policy. Test scans, typed entry, dialogs, Escape and focus restoration together.

Keep critical controls reachable when windows shrink. Do not let an image pane, popup or notification hide the way out of a pause. Distinguish a tool/camera fault from a failed print assessment in words, and keep the assessment policy separate from rendering.

### Optional contrast references

```io:contrast-examples
```


### Verification before release

- Review the same task in both themes, including hover, press, selection, focus, read-only, disabled, warning and error.
- Verify actual installed/bundled font resolution and runtime version; preserve license/provenance.
- Check scaling, clipping, minimum window size, long labels and image/overlay legibility.
- Check scanner and keyboard routes, focus visibility and modal return behavior.
- Confirm general semantic colors and checker-specific assessment colors remain scoped and labeled.
- Test operator workflows with the software owner. A selected screenshot is design evidence, not product acceptance.

## 9. Evidence, versions and review boundaries

```io:references
```

The original log-parser-branding attachment is Git branch history. Obtain the actual weekly output for a complete report review. The gap PDF arrived truncated; its ten pages were recovered for review in memory, while the original was preserved unchanged. Additional favorite brochures/layout guides remain open selections.

This edition establishes design guidance and examples. Application changes, printer behavior and deployment still require their normal implementation and acceptance process. The aligned Typography Standard is part of this local document release.

Owner: Darren Fill. Approved from the retained v1.3 foundation and November 3 team direction.
