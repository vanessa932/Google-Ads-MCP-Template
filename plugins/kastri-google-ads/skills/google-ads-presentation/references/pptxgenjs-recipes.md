# Rendering the Outline to .pptx with PptxGenJS

Reference only. This skill produces the deck outline JSON; a separate renderer
turns it into a .pptx with PptxGenJS. These are the recipes and the gotchas that
matter when mapping the outline's slide types to slides. Do not build the
renderer inside this skill.

## Setup, layout, save

```javascript
const pptxgen = require("pptxgenjs");
let pres = new pptxgen();            // fresh instance per deck
pres.layout = "LAYOUT_16x9";         // 10 x 5.625 in (also LAYOUT_WIDE = 13.3 x 7.5)
pres.author = "Agency"; pres.title = `${client} QBR`;
let slide = pres.addSlide();
// ...add content...
pres.writeFile({ fileName: `${client}-deck.pptx` });
```

All x/y/w/h are in inches. Keep >= 0.5 in edge margins and a consistent
0.3-0.5 in gap between blocks.

## Mapping outline slide types to layouts

| Outline slide_type | Render as |
|---|---|
| `title` | Full-bleed or dark background, large title, subtitle. |
| `statement` | One large headline + a short supporting line or two. |
| `kpi_dashboard` | `addTable` with header row + status column. |
| `two_column` | Two text/icon columns (winners vs losers, gaps). |
| `numbered_steps` | Bulleted list with `bullet:{type:"number"}`. |
| `chart_bar` | `addChart(pres.charts.BAR, ...)` before vs after. |
| `timeline` | Row of shapes or numbered steps left to right. |

## Text

```javascript
slide.addText("Where We Are", { x:0.5, y:0.4, w:9, h:0.8, fontSize:40,
  fontFace:"Arial", bold:true, color:"1E293B", align:"left", margin:0 });
// Numbered plan steps - use bullet objects, never a literal "1." or unicode dot:
slide.addText(
  plan.map(t => ({ text:t, options:{ bullet:{type:"number"}, breakLine:true } })),
  { x:0.6, y:1.4, w:8.5, h:3, fontSize:16, color:"334155" });
```

`margin:0` kills internal text-box padding when aligning to shapes. Use
`breakLine:true` between runs and `bullet:true` (not a unicode bullet).

## KPI dashboard table

```javascript
const rows = [
  [{text:"Metric",options:{bold:true}}, {text:"This",options:{bold:true}},
   {text:"Prior",options:{bold:true}}, {text:"Target",options:{bold:true}},
   {text:"Status",options:{bold:true}}],
  ["ROAS","3.1x","3.2x","4.0x",{text:"Off track",options:{color:"DC2626"}}],
];
slide.addTable(rows, { x:0.5, y:1.4, w:9, colW:[3,1.5,1.5,1.5,1.5],
  border:{pt:0.5,color:"E2E8F0"}, fill:{color:"F8FAFC"}, fontSize:13 });
```

Color the status cell green/amber/red by On track / At risk / Off track.

## Before-vs-after chart

```javascript
slide.addChart(pres.charts.BAR,
  [{ name:"Current", labels:["ROAS","CPA","Conv"], values:[3.1, 38, 621] },
   { name:"Target",  labels:["ROAS","CPA","Conv"], values:[4.0, 45, 600] }],
  { x:0.5, y:1.3, w:9, h:3.6, barDir:"col",
    chartColors:["0D9488","94A3B8"],          // palette, not default colors
    showValue:true, dataLabelPosition:"outEnd", dataLabelColor:"1E293B",
    catAxisLabelColor:"64748B", valAxisLabelColor:"64748B",
    valGridLine:{color:"E2E8F0",size:0.5}, showLegend:true, legendPos:"b" });
```

Other charts: `pres.charts.LINE` (use `lineSize:3, lineSmooth:true` for trends),
`pres.charts.PIE` (use `showPercent:true` for channel/budget split).

## Design system notes

- Pick ONE content-informed palette: one dominant color (60-70% of weight), one
  accent. Do not default to generic blue.
- Use a dark title and conclusion slide, light content slides (the "sandwich").
- Title sizes 36-44pt bold; body 14-16pt; captions 10-12pt. Left-align body;
  center only titles.
- Never put an accent line under a title - it is a tell of AI-generated slides;
  use whitespace or a background-color block instead.

## Critical pitfalls (cause file corruption)

- Never prefix hex with `#` (use `"1E293B"`, not `"#1E293B"`).
- Never use 8-char hex for opacity; use the `transparency` / `opacity` property.
- Use `bullet:true` / `bullet:{type:"number"}`, never a unicode bullet character.
- Use a fresh `new pptxgen()` per deck.
- Never reuse the same options object across calls - PptxGenJS mutates options
  (especially `shadow`) in place; build a fresh object each time.

## Visual-QA loop (required)

Assume the first render is wrong. Convert slides to images
(`soffice --convert-to pdf` then `pdftoppm -jpeg -r 150`), inspect with fresh
eyes for overflow, overlaps, sub-0.3 in gaps, sub-0.5 in margins, low-contrast
text, and leftover placeholders, fix, then re-verify the affected slides. Do not
declare done until one full clean pass.
