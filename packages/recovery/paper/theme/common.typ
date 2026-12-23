// Data, shapes and the page frame every printed part shares.
//
// The directory of this file also holds `binder.json` (labels and fonts, and
// for handbooks and envelopes the cards, scenarios and identifiers) and
// `sprites/`. The caller passes `date` as an input.
#let binder = json("binder.json")
#let sprites = binder.at("sprites", default: false)
// A label of the binder, with values for the words in braces.
#let label-of(key, ..values) = {
  let label = binder.texts.at("paper_" + key)
  for (name, value) in values.named() { label = label.replace("{" + name + "}", str(value)) }
  label
}
#let ink = black
#let mono(body, size: 9pt, fill: ink) = text(font: binder.fonts.display, size: size, fill: fill, body)
#let tag(size: 11pt, inset: 2mm, body) = box(fill: ink, inset: inset, mono(size: size, fill: white, body))
#let art(name, width) = image("sprites/" + name + ".svg", width: width)

// What tells a printed part from an older one.
#let facts(identifier, date: sys.inputs.at("date", default: "")) = (
  (label-of("identifier"), identifier),
  ..if binder.revision != none { ((label-of("revision"), binder.revision),) },
  (label-of("printed"), date),
)

#let stripes(w, h) = box(width: w, height: h, clip: true, {
  for i in range(-2, int(w / 4mm) + 2) {
    place(polygon(fill: ink, (i * 4mm, h), (i * 4mm + h, 0mm), (i * 4mm + h + 2mm, 0mm), (i * 4mm + 2mm, h)))
  }
})
#let striped(w, title, body) = block(width: w, stroke: 2pt + ink, {
  block(spacing: 0mm, stripes(w, 4mm))
  block(spacing: 0mm, inset: (x: 4mm, top: 2.4mm, bottom: 3.4mm))[#mono(size: 11pt, title) \ #strong(body)]
})
// The tail of a speech bubble with an outline of thickness `line`. It points
// right and covers the outline it starts from.
#let tail-size = (length: 6mm, width: 5mm)
#let tail(line) = box(width: tail-size.length, height: tail-size.width, {
  let points = ((0mm, 0mm), (tail-size.length, tail-size.width / 2), (0mm, tail-size.width))
  place(polygon(fill: white, (-line, 0mm), ..points, (-line, tail-size.width)))
  place(curve(stroke: line + ink, curve.move(points.at(0)), curve.line(points.at(1)), curve.line(points.at(2))))
})

// Splits one command into lines, the first of at most `first` characters and
// the others of at most `rest`. It breaks at spaces, and inside a word only if
// the word is longer than a line, then after a slash where possible.
#let wrap(line, first, rest) = {
  let lines = ()
  let cut = false
  let current = none
  for word in line.split(" ") {
    let joined = if current == none { word } else { current + " " + word }
    if joined.clusters().len() <= if lines == () { first } else { rest } { current = joined; continue }
    if current != none { lines.push(current) }
    let left = word.clusters()
    while left.len() > rest {
      let slash = left.slice(0, rest).enumerate().filter(((_, c)) => c == "/").map(((i, _)) => i + 1).at(-1, default: 0)
      let end = if slash > rest / 2 { slash } else { rest }
      lines.push(left.slice(0, end).join())
      left = left.slice(end)
      cut = true
    }
    current = left.join()
  }
  if current != none { lines.push(current) }
  (lines: lines, cut: cut)
}
// One command per line. The rest of a line that does not fit is indented.
#let command(w, body) = {
  let inset = 2.4mm
  let indent = 8mm
  let fitting(space) = calc.floor(space / measure(text(weight: "bold", raw("0"))).width)
  let room = w - 2 * inset
  let commands = body.trim("\n").split("\n").map(line => wrap(line, fitting(room), fitting(room - indent)))
  block(width: w, inset: (x: inset, y: 2mm), stroke: (left: 2.4pt + ink, rest: .6pt + ink), {
    set text(weight: "bold")
    stack(spacing: 1.9mm, ..commands.map(c => c.lines.enumerate().map(((i, line)) => pad(left: if i > 0 { indent } else { 0mm }, raw(line)))).flatten())
  })
  if commands.any(c => c.cut) {
    block(above: 1.6mm, text(size: 9pt, label-of("word_split")))
  }
}

#let paragraphs(body) = for part in body.trim().split("\n\n") { par(part) }

#let base(doc) = {
  set page(paper: "a4", margin: 12mm)
  set text(font: binder.fonts.text, size: 11pt, lang: binder.language, fill: ink, hyphenate: false, ligatures: false)
  show raw: set text(font: binder.fonts.text, size: 10pt)
  set smartquote(enabled: false)
  set par(leading: .55em, spacing: 1em)
  doc
}

// Size of the area right of the black bar.
#let width = 153mm
#let height = 265mm

// Pages with the black bar: `name` in large letters, then the facts of the
// part. Pages are counted per call, so `name` has to be unique in a document.
#let sheet(name, facts, footer, body) = {
  let end = label("end-" + name)
  page(
    margin: (left: 45mm, right: 12mm, top: 12mm, bottom: 20mm),
    background: place(dx: 12mm, dy: 12mm, box(fill: ink, width: 26mm, height: 273mm, {
      place(top + center, dy: 5mm, rotate(-90deg, reflow: true, mono(size: 55pt, fill: white, name)))
      place(bottom + center, dy: -5mm, rotate(-90deg, reflow: true, {
        set align(left)
        grid(
          columns: facts.len(), column-gutter: 7mm, row-gutter: 1.6mm,
          ..facts.map(f => mono(size: 8.25pt, fill: white, f.at(0))),
          ..facts.map(f => mono(size: 11pt, fill: white, f.at(1))),
        )
      }))
    })),
    footer-descent: 0mm,
    footer: context align(bottom, pad(bottom: 12mm, {
      mono(size: 8.25pt, upper((binder.title, footer).filter(x => x != none).join(" · ")))
      h(1fr)
      mono(size: 8.25pt, label-of("page", page: counter(page).get().first(), pages: counter(page).at(end).first()))
    })),
    {
      counter(page).update(1)
      body
      [#metadata(none)#end]
    },
  )
}

// The title of a page with its sprite. What the sprite says stands beside it,
// at the height of its face.
#let heading-with(title, sprite, speech: none) = {
  let title = text(size: 25pt, weight: "bold", par(leading: .35em, title))
  let inset = 3mm
  let bubble = if speech != none {
    block(inset: inset, stroke: .8pt + ink, radius: 2.5mm, {
      if sprite != none { place(right + horizon, dx: inset + tail-size.length, tail(.8pt)) }
      align(left, text(size: 10.5pt, style: "italic", speech))
    })
  }
  if sprite == none {
    title
    bubble
  } else if speech == none {
    grid(columns: (1fr, 39mm), column-gutter: 4mm, title, { v(-6mm); art(sprite, 39mm) })
  } else {
    block(below: 0mm, title)
    grid(columns: (1fr, 39mm), column-gutter: tail-size.length, align: right + horizon, bubble, art(sprite, 39mm))
  }
}
