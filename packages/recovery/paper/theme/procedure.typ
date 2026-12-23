// A procedure as one conductor that runs down the page. Every step hangs on
// it with its command, and it ends at the card to go on with.
#import "common.typ": *

#let node(n) = {
  let k = 4mm
  let d = 14mm
  place(polygon(fill: white, stroke: 2.2pt + ink, (k, 0mm), (d - k, 0mm), (d, k), (d, d - k), (d - k, d), (k, d), (0mm, d - k), (0mm, k)))
  box(width: d, height: d, align(center + horizon, mono(size: 22pt, str(n))))
}

#let track-x = (8mm, 19mm)
#let text-x = 32mm
#let text-w = width - text-x
// The conductor changes sides below a node, at 45 degrees.
#let bend = track-x.at(1) - track-x.at(0)
#let bend-start = 12mm
#let node-pitch = bend-start + bend + 9mm
// Room at the foot of a page for the pointer to the next one.
#let foot = 12mm

#let conductor(points) = place(curve(
  stroke: (paint: ink, thickness: 3.4mm, join: "miter"),
  curve.move(points.first()),
  ..points.slice(1).map(p => curve.line(p)),
))

// The part of a step right of the conductor, and how far down its text starts.
#let step-row(number, step, sprite, checkbox) = {
  let warning = if step.warning != none { striped(text-w, label-of("warning"), step.warning) }
  let aside = if sprite != none { 27mm } else if checkbox { 10mm } else { 0mm }
  let body = {
    if warning != none { block(below: 5mm, warning) }
    grid(
      columns: (1fr, aside),
      align: (left, right),
      block(width: text-w - aside, {
        block(below: 2.6mm, text(size: 11.5pt, step.text))
        if step.command != none { command(text-w - aside, step.command) }
      }),
      {
        if checkbox { box(width: 7mm, height: 7mm, stroke: 1.6pt + ink) }
        if sprite != none { block(above: if checkbox { 1mm } else { 0mm }, art(sprite, 24mm)) }
      },
    )
  }
  (kind: "step", number: number, body: body, offset: if warning == none { 0mm } else { measure(warning).height + 5mm })
}

#let exit-row(exit) = (kind: "exit", offset: 0mm, body: grid(
  columns: (1fr, auto),
  column-gutter: 4mm,
  align: (left + horizon, right + horizon),
  text(size: 11pt, exit.label),
  tag(label-of("go_on", card: exit.card)),
))

// `sprite-of(i)` names the drawing beside step i.
#let procedure(head, needs, steps, exits, helper: none, checkbox: false, sprite-of) = context {
  let rows = steps.enumerate().map(((i, step)) => step-row(i + 1, step, if sprites and step.sprite != none { sprite-of(i + 1) }, checkbox))
  if exits.len() > 1 { rows += exits.map(exit-row) } else {
    rows.push((kind: "end", offset: 0mm, body: if exits.len() == 1 { exits.first() }))
  }
  if helper != none {
    rows.push((kind: "note", offset: 0mm, body: text(size: 10.5pt)[*#label-of("helper")* #helper]))
  }

  let start = block(width: width - 25mm, text(size: 10.5pt, if needs != () { label-of("needs", needs: needs.join(", ")) }))
  let head = block(width: width, head)
  let y = measure(head, width: width).height + 8mm
  let start-y = y
  y += calc.max(measure(start).height, 8mm) + 9mm

  // Spread the rows over pages.
  let pages = ()
  let current = ()
  let side = 0
  let below = none // distance from the last node down to `y`
  for (i, row) in rows.enumerate() {
    let h = if row.kind == "end" { 12mm } else { calc.max(measure(block(width: text-w, row.body)).height, if row.kind == "step" { 12mm } else { 0mm }) }
    if h > height - foot { panic("a step is taller than a page: " + repr(row.body)) }
    if below != none and row.kind == "step" { y += calc.max(0mm, node-pitch - below - row.offset) }
    let last = i + 1 == rows.len()
    if y + h > height - if last { 0mm } else { foot } {
      pages.push(current)
      current = ()
      y = 8mm
      below = none
    }
    current.push((..row, y: y, h: h, side: side))
    let gap = if row.kind == "exit" { 5mm } else { 9mm }
    below = h - row.offset + gap
    y += h + gap
    if row.kind == "step" and i + 1 < rows.len() and rows.at(i + 1).kind == "step" { side = 1 - side }
  }
  pages.push(current)

  for (p, rows) in pages.enumerate() {
    if p > 0 { pagebreak() }
    let on-track = rows.filter(row => row.kind != "note")
    let next = pages.at(p + 1, default: ()).filter(row => row.kind != "note")
    if on-track != () {
      let points = ((track-x.at(on-track.first().side), if p == 0 { start-y + 4mm } else { 0mm }),)
      for row in on-track {
        let x = track-x.at(row.side)
        let (px, py) = points.last()
        if x != px { points += ((px, py + bend-start), (x, py + bend-start + bend)) }
        points.push((x, row.y + row.offset + if row.kind == "step" { 5mm } else { row.h / 2 }))
      }
      if next != () { points.push((points.last().at(0), height - foot / 2)) }
      conductor(points)
    }
    if p == 0 {
      place(head)
      place(dx: 0mm, dy: start-y, tag(label-of("start")))
      place(dx: 25mm, dy: start-y + .4mm, start)
    }
    for row in rows {
      let x = track-x.at(row.side)
      if row.kind == "step" {
        place(dx: x - 7mm, dy: row.y + row.offset - 2mm, node(row.number))
      }
      if row.kind == "end" {
        place(dx: x - 7mm, dy: row.y, tag(size: 16.5pt, inset: 3mm, label-of("done") + if row.body != none { " → " + row.body.card }))
        if row.body != none {
          place(dx: x + 52mm, dy: row.y, box(width: width - x - 52mm, height: row.h, align(horizon, text(size: 11pt, row.body.label))))
        }
      } else {
        place(dx: text-x, dy: row.y, block(width: text-w, row.body))
      }
      if row.kind == "exit" {
        let middle = row.y + row.h / 2
        place(curve(stroke: (paint: ink, thickness: 1.6pt, dash: "dashed"), curve.move((x + 2mm, middle)), curve.line((text-x - 5mm, middle))))
        place(polygon(fill: ink, (text-x - 5mm, middle - 2.2mm), (text-x - 1mm, middle), (text-x - 5mm, middle + 2.2mm)))
      }
    }
    if next != () {
      place(dx: track-x.at(on-track.last().side) - 7mm, dy: height - foot + 3mm, tag(label-of("next_page")))
    }
  }
}
