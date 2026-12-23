// All cards of the handbook whose letter is the input `part`.
#import "common.typ": *
#import "procedure.typ": procedure
#show: base

#let letter = sys.inputs.part
#let handbook = binder.handbooks.at(letter)
#let facts = facts(binder.identifiers.at("handbook-" + letter))

#let duty(maintenance) = {
  tag(label-of("duty", days: maintenance.intervalDays))
  if maintenance.dueEarly != () {
    block(above: 3mm, text(size: 10.5pt)[#label-of("due_early") #list(marker: "-", ..maintenance.dueEarly)])
  }
}

#for (number, card) in binder.cards {
  if number.split("-").first() != letter { continue }
  let drawn(kind) = if sprites and card.at(kind) != none and card.at(kind).sprite != none { number + "-" + kind }
  let head(sprite) = {
    heading-with(card.title, sprite, speech: if card.greeting != none { card.greeting.text })
    if card.text != "" { block(above: 6mm, text(size: 11.5pt, paragraphs(card.text))) }
    if card.warning != none { block(above: 6mm, striped(width, label-of("warning"), card.warning)) }
    if card.maintenance != none { duty(card.maintenance) }
  }
  sheet(number, facts, label-of("handbook", letter: letter, title: handbook.title), if card.answer != none {
    head(if drawn("greeting") != none { drawn("greeting") } else { drawn("answer") })
    block(width: 100%, above: 8mm, inset: 5mm, stroke: 1.2pt + ink, radius: 4mm, {
      // The sprite of the answer sits above the right end of the box.
      if card.greeting == none and drawn("answer") != none {
        place(top + right, dx: 5mm - 39mm / 2 + tail-size.width / 2, dy: -5mm - tail-size.length, rotate(-90deg, reflow: true, tail(1.2pt)))
      }
      text(size: 12pt, paragraphs(card.answer.text))
    })
    if card.exits != () {
      v(4mm)
      for exit in card.exits { grid(columns: (1fr, auto), align: horizon, exit.label, tag(label-of("see", card: exit.card))) }
    }
  } else {
    procedure(
      head(drawn("greeting")),
      card.needs,
      card.steps,
      card.exits,
      helper: card.helper,
      checkbox: card.checklist,
      i => number + "-" + str(i),
    )
  })
}
