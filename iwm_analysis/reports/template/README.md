# IWM report template

Open [main.tex](main.tex) in VS Code. With the DROP workspace open, saving a
TeX file builds the report. For a manual build, use **LaTeX Workshop: Build
LaTeX project** in the Command Palette. Choose **LaTeX Workshop: View LaTeX PDF
file** to open the preview beside the source. If the extension was just installed,
reload the VS Code window.

## Start a report

1. Copy `main.tex`, `packages.tex`, `references.bib`, `Chapters/`, `Figures/`,
   `latexmkrc` and `.gitignore`
   into a new folder. Leave the generated files behind.
2. Set the PDF filename in `latexmkrc` and update the output name in `.gitignore`.
   Keep the source named `main.tex`. Edit the title, author, date and running
   header there. Replace the sample text
   in `Chapters/01_Example.tex`. If you rename it, update the corresponding
   `\input` in `main.tex`. Keep the root comment in each chapter.
3. Add figures to `Figures/` and references to `references.bib`.
   Use `\textcite{key}` for a narrative citation or `\parencite{key}` in parentheses.
   Layout and package settings are in `packages.tex`.
4. Add a full entry for each external dataset to `references.bib` and cite it
   where used. In figure captions, use `\parencite{key}` for data sources,
   including map backgrounds and boundaries. Keep any required source credits.

## Build from the report folder

```sh
latexmk -pdf -synctex=1 -interaction=nonstopmode -halt-on-error -auxdir=.build main.tex
```

TeX Live supplies pdfLaTeX, latexmk and Biber. The PDF and SyncTeX file appear
in `.build/` for the editor preview. A successful build also places the named
PDF beside `main.tex`. The example uses invented
daily means and a real bibliography entry to check the APA citation style.
