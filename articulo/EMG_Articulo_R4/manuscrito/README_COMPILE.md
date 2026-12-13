# Compiling the R4 institutional edition

Open a terminal in this directory. Use a current TeX installation with pdfLaTeX, BibTeX, IEEEtran.cls and IEEEtran.bst, amsmath, amssymb, graphicx, booktabs, tabularx, siunitx, cite, url, stfloats, placeins, hyperref, geometry and eso-pic. The tested local distribution is MiKTeX. The following commands build the article and the separate illustrated supplement.

```bash
pdflatex -interaction=nonstopmode -halt-on-error institutional.tex
bibtex institutional
pdflatex -interaction=nonstopmode -halt-on-error institutional.tex
pdflatex -interaction=nonstopmode -halt-on-error institutional.tex
pdflatex -interaction=nonstopmode -halt-on-error supplement.tex
pdflatex -interaction=nonstopmode -halt-on-error supplement.tex
```

Use **institutional.tex** as the main document in Overleaf with pdfLaTeX. The wrapper selects the Yachay Tech background, header, footer and A4 margins before loading main.tex. Running main.tex alone selects the alternate IEEE-only edition. For the supplement, choose supplement.tex. All paths are relative. IEEEtran and standard packages come from the TeX distribution.

The compiled outputs are institutional.pdf and supplement.pdf. The release includes copies under the descriptive delivery filenames. Edit the prose in sections, the references in references.bib and the generated numbers in tables only through a reviewed update to the corresponding results. The bibliography uses BibTeX. All graphics are local to figures. No private log, remote font, shell escape or Python package is needed to typeset either document.
