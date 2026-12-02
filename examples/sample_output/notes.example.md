# Reading Order and Table Structure in Multi-Column Scientific PDFs

- **Case**: `sample-001`
- **Authors**: A. Researcher, B. Coauthor and C. Writer
- **Year**: not reported
- **Venue**: unspecified
- **DOI**: not reported
- **Keywords**: reading, order, structure, multi-column, scientific, pdfs, parser, reconstructs

## Paper card

**Research question** — We describe a parser that reconstructs reading order in two-column papers.

**Data** — On a test set of 120 articles it recovered 97.4% of paragraphs in the correct order.

**Methods** — The pipeline has three stages. First, text lines and their bounding boxes are extracted. Second, gutters are found by projecting narrow lines onto the x axis.

**Findings** — Across the 120 articles, 97.4% of paragraphs were placed in the correct order. The remaining errors were concentrated in pages with a spanning figure and a short heading in the gutter.

**Limitations** — No explicit limitation statement was found in the parsed sections.

## Section notes

### Abstract

We describe a parser that reconstructs reading order in two-column papers. The method detects column gutters from line geometry, keeps full-width elements as band boundaries, and rebuilds tables with merged header cells. On a test set of 120 articles it recovered 97.4% of paragraphs in the correct order. Keywords: reading order; table extraction; PDF; layout analysis

Evidence: p.1 bbox=[60.0,184.31,511.23,233.33] S006

### 1 Introduction

Scientific articles are usually typeset in two columns. A naive text extractor reads the content stream, which interleaves the columns line by line, so the resulting sentences are scrambled. The problem is not typographic but structural: the order of the words on the page differs from the order in the file.

Evidence: p.1 bbox=[60.0,260.3,276.34,332.97] S008

### 1.1 Why geometry matters

A line belongs to a column because of where it sits, not because of when it was written. Once every line has a box, a gutter is a vertical strip that no narrow line crosses. Full-width titles and spanning figures interrupt the columns and therefore delimit reading bands.

Evidence: p.1 bbox=[60.0,350.8,286.15,411.47] S010

### 2 Method

The pipeline has three stages. First, text lines and their bounding boxes are extracted. Second, gutters are found by projecting narrow lines onto the x axis. Third, paragraphs are assembled inside each column and ordered band by band.

Evidence: p.1 bbox=[308.64,377.39,533.95,438.06] S014

### 2.1 Table reconstruction

Ruling lines give the grid. The parser stores the span explicitly rather than duplicating the text, so the Markdown and HTML views agree with the page. Header rows are detected from ruling geometry and from the absence of numeric values in the first row. The control group mean is 12.4.

Evidence: p.2 bbox=[60.0,75.5,286.39,124.17] S021; p.2 bbox=[60.0,129.5,279.23,178.17] S022; p.2 bbox=[60.0,441.89,279.52,478.56] S024

### 2.2 Formula handling

Display formulas are recognised by their isolation, their centring and their equation number. Superscripts and subscripts are rebuilt from span offsets. Here sigma is the stress, F the applied force and A the cross-sectional area. The equation number is kept as a field, not as part of the formula text.

Evidence: p.2 bbox=[60.0,496.39,272.14,533.06] S026; p.2 bbox=[308.64,574.39,513.9,611.06] S027

### 3 Results

Across the 120 articles, 97.4% of paragraphs were placed in the correct order. The remaining errors were concentrated in pages with a spanning figure and a short heading in the gutter.

Evidence: p.2 bbox=[308.64,629.89,527.07,678.56] S029

### References

Reference list: 6 entries; bibliographic details are preserved in the parsed document.

Evidence: p.3 bbox=[60.0,76.65,482.5,98.06] S031

## Knowledge points

- **KP01 · concept · Scientific articles are usually typeset in two columns.** — Scientific articles are usually typeset in two columns.  
  Evidence: p.1 bbox=[60.0,260.3,276.34,332.97] S008
- **KP02 · concept · A naive text extractor reads the content stream, which interleaves the columns l** — A naive text extractor reads the content stream, which interleaves the columns line by line, so the resulting sentences are scrambled.  
  Evidence: p.1 bbox=[60.0,260.3,276.34,332.97] S008
- **KP03 · concept · The problem** — The problem is not typographic but structural: the order of the words on the page differs from the order in the file.  
  Evidence: p.1 bbox=[60.0,260.3,276.34,332.97] S008
- **KP04 · concept · Once every line has a box, a gutter** — Once every line has a box, a gutter is a vertical strip that no narrow line crosses.  
  Evidence: p.1 bbox=[60.0,350.8,286.15,411.47] S010
- **KP05 · concept · First, text lines and their bounding boxes are extracted.** — First, text lines and their bounding boxes are extracted.  
  Evidence: p.1 bbox=[308.64,377.39,533.95,438.06] S014
- **KP06 · concept · Second, gutters are found by projecting narrow lines onto the x axis.** — Second, gutters are found by projecting narrow lines onto the x axis.  
  Evidence: p.1 bbox=[308.64,377.39,533.95,438.06] S014
- **KP07 · concept · Third, paragraphs are assembled inside each column and ordered band by band.** — Third, paragraphs are assembled inside each column and ordered band by band.  
  Evidence: p.1 bbox=[308.64,377.39,533.95,438.06] S014
- **KP08 · concept · The fixture used in this paper** — The fixture used in this paper is generated by tests/make_fixtures.py.  
  Evidence: p.1 bbox=[60.0,766.52,390.9,775.86] S019
- **KP09 · concept · Header rows are detected from ruling geometry and from the absence of numeric va** — Header rows are detected from ruling geometry and from the absence of numeric values in the first row.  
  Evidence: p.2 bbox=[60.0,129.5,279.23,178.17] S022
- **KP10 · concept · A repeated header at the top of the next page** — A repeated header at the top of the next page is dropped when a table continues.  
  Evidence: p.2 bbox=[60.0,129.5,279.23,178.17] S022
- **KP11 · concept · The control group mean** — The control group mean is 12.4.  
  Evidence: p.2 bbox=[60.0,441.89,279.52,478.56] S024
- **KP12 · concept · Display formulas are recognised by their isolation, their centring and their equ** — Display formulas are recognised by their isolation, their centring and their equation number.  
  Evidence: p.2 bbox=[60.0,496.39,272.14,533.06] S026
- **KP13 · concept · Superscripts and subscripts are rebuilt from span offsets.** — Superscripts and subscripts are rebuilt from span offsets.  
  Evidence: p.2 bbox=[60.0,496.39,272.14,533.06] S026
- **KP14 · concept · Here sigma** — Here sigma is the stress, F the applied force and A the cross-sectional area.  
  Evidence: p.2 bbox=[308.64,574.39,513.9,611.06] S027
- **KP15 · concept · The equation number** — The equation number is kept as a field, not as part of the formula text.  
  Evidence: p.2 bbox=[308.64,574.39,513.9,611.06] S027

## Figures and tables

- Figure `p1-fig1` (p.1) — Figure 1. Signal versus time for the test run.
- Table `p1-t1` (p.1) — Table 1. Recovery by layout type.
- Table `p2-t2` (p.2) — Table 2. Measurement results by treatment group.

## Self-check

- Status: `8` sections; `8` with evidence; `15` knowledge points.
- Missing key fields: none.
- Warnings: limitations were not explicitly stated
