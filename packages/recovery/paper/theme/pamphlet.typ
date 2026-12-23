// The pamphlet that lies on top in the envelope of the scenario `part`.
#import "common.typ": *
#show: base

#let name = sys.inputs.part
#let scenario = binder.scenarios.at(name)
#let pamphlet = scenario.pamphlet

#sheet(label-of("pamphlet"), facts(binder.identifiers.at("envelope-" + name)), scenario.title, {
  heading-with(label-of("pamphlet_title"), if sprites and pamphlet.sprite != none { name + "-pamphlet" })
  text(size: 14pt, label-of("pamphlet_reader", title: scenario.title, reader: scenario.reader))
  block(above: 8mm, text(size: 12pt, paragraphs(pamphlet.text)))
  block(above: 8mm, width: 100%, stroke: 2pt + ink, inset: 4mm)[
    #mono(size: 16.5pt, label-of("proceed"))
    #text(size: 12pt, paragraphs(pamphlet.proceed))
  ]
  block(above: 8mm, striped(width, label-of("stop"), text(size: 12pt, paragraphs(pamphlet.stop))))
})
