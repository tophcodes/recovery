// The outside of the envelope for the scenario that the input `part` names.
#import "common.typ": *
#show: base

#let name = sys.inputs.part
#let scenario = binder.scenarios.at(name)
#let facts = facts(binder.identifiers.at("envelope-" + name))

#box(fill: ink, width: 100%, inset: 6mm, {
  mono(size: 16.5pt, fill: white, label-of("in_case"))
  v(1mm)
  text(size: 40pt, weight: "bold", fill: white, par(leading: .3em, scenario.title))
})
#v(4mm)
#text(size: 16pt)[#label-of("for") *#scenario.reader*]
#if scenario.openWhen != none {
  v(2mm)
  block(width: 100%, stroke: 2pt + ink, inset: 5mm)[
    #mono(size: 16.5pt, label-of("open_when")) \
    #v(1mm)
    #text(size: 16pt, scenario.openWhen)
  ]
}
#place(bottom, {
  if sprites { align(center, art(name + "-swarm", 172mm)) }
  v(4mm)
  box(fill: ink, width: 100%, inset: 5mm, grid(
    columns: (..(1fr,) * (facts.len() - 1), auto), row-gutter: 2mm,
    ..facts.map(f => mono(size: 11pt, fill: white, f.at(0))),
    ..facts.map(f => mono(size: 22pt, fill: white, f.at(1))),
  ))
})
