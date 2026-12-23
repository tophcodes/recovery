// The letter nested in the envelope of the scenario `part`. The first page is
// its outside and says when to open it.
#import "common.typ": *
#import "procedure.typ": procedure
#show: base

#let name = sys.inputs.part
#let scenario = binder.scenarios.at(name)
#let letter = scenario.letter
#let facts = facts(binder.identifiers.at("envelope-" + name))

#if letter != none {
  sheet(label-of("letter_outside"), facts, scenario.title, align(horizon, block(width: 100%, stroke: 3pt + ink, inset: 8mm)[
    #mono(size: 22pt, label-of("letter_open_when"))
    #v(3mm)
    #text(size: 18pt, paragraphs(letter.openWhen))
  ]))
}
#sheet(label-of("letter"), facts, scenario.title, {
  let greeting = if letter != none { letter.greeting }
  procedure(
    heading-with(
      scenario.title,
      if sprites and greeting != none and greeting.sprite != none { name + "-greeting" },
      speech: if greeting != none { greeting.text },
    ),
    scenario.needs,
    scenario.steps,
    ((label: label-of("cards_in", letter: scenario.first.split("-").first()), card: scenario.first),),
    i => name + "-" + str(i),
  )
})
