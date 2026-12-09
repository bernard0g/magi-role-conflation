#import "@preview/cmarker:0.1.6"
#set document(title: "When the Fact-Checker Holds the Veto", author: "Bernardo Gomes")
#set page(paper: "a4", margin: (x: 2.2cm, y: 2.4cm), numbering: "1")
#set text(font: ("Libertinus Serif", "New Computer Modern", "Times New Roman"), size: 10.5pt, lang: "en")
#set par(justify: true, leading: 0.62em)
#show heading.where(level: 1): it => align(center, text(size: 16pt, weight: "bold", it.body))
#show heading.where(level: 2): set text(size: 12pt)
#show heading.where(level: 3): set text(size: 10.5pt)
#show heading: set block(above: 1.3em, below: 0.7em)
#show table: set text(size: 9pt)
#set table(stroke: 0.4pt + luma(160), inset: 5pt)
#show raw: set text(size: 9pt)
#show image: it => align(center, it)

#let src = read("paper.md")
// drop the private writing notes (the "> Writing notes" blockquote) before rendering
#let src = src.replace(regex("(?m)^> Writing notes[^\n]*\n(> [^\n]*\n)*"), "")
#cmarker.render(src, scope: (image: (path, alt: none) => figure(image(path, width: 100%), caption: alt)))
