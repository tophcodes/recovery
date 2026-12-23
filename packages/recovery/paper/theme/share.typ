// One share card on a page. `split` passes its content through a pipe, so no
// share is an argument or an input.
#import "common.typ": *

#let card(data) = {
  show: base
  sheet(label-of("share", number: data.number), facts(data.id, date: data.date), data.title, {
    heading-with(data.title, none)
    text(size: 11.5pt, data.scheme)
    // The lines and groups look the same in the box of the program.
    block(above: 8mm, below: 8mm, width: 100%, stroke: 2pt + ink, inset: 5mm, {
      set text(size: 13pt, weight: "bold")
      show raw: set text(size: 13pt)
      stack(spacing: 3.2mm, ..data.share.map(line => raw(line)))
    })
    if data.note != "" { par(data.note) }
    for line in data.text { block(above: 4mm, line) }
  })
}
