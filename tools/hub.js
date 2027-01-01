const $ = (s) => document.querySelector(s),
  laps = data.laps,
  all = laps.flatMap((l) => l.records),
  sources = new Map(
    laps.flatMap((l) =>
      l.sources.map((s) => [s.id, { ...s, lap: l.number, date: l.date }]),
    ),
  ),
  live = all.filter((r) => !r.replacedBy),
  byID = new Map(all.map((r) => [r.id, r]))
function add(parent, tag, value) {
  const el = document.createElement(tag)
  if (value !== undefined) el.textContent = value
  parent.append(el)
  return el
}
function source(el, s) {
  const a = add(el, 'a', s.title)
  a.href = s.url
  a.target = '_blank'
  a.rel = 'noopener noreferrer'
  add(
    el,
    'p',
    [
      s.publisher,
      s.published,
      s.type,
      s.family,
      'Inspected ' + s.date,
      'Lap ' + s.lap,
      'Search ' + s.search,
    ].join(' · '),
  )
}
function finding(el, r) {
  el.id = r.id
  el.className = r.status
  add(
    el,
    'small',
    [r.date, r.kind, r.status, r.replacedBy ? 'superseded' : r.id]
      .join('  /  ')
      .toUpperCase(),
  )
  add(el, 'h3', r.title)
  add(el, 'p', r.detail)
  if (r.lon !== undefined)
    add(
      el,
      'p',
      'X (longitude) ' +
        r.lon +
        ' · Y (latitude) ' +
        r.lat +
        ' · ±' +
        r.accuracy_m +
        ' m · ' +
        r.method,
    )
  if (r.kind === 'reading')
    add(
      el,
      'p',
      [r.value + ' ' + r.unit, r.instrument, r.uncertainty, r.context].join(
        ' · ',
      ),
    )
  if (r.kind === 'photo') {
    if (r.image) {
      const img = add(el, 'img')
      img.src = r.image
      img.alt = r.title
      img.loading = 'lazy'
    }
    add(el, 'p', r.credit + ' · ' + r.rights)
  }
  if (r.supersedes) jump(el, r.supersedes, 'Corrects')
  if (r.replacedBy) jump(el, r.replacedBy, 'Updated')
  for (const k of r.links || []) jump(el, k.target, k.relation)
  const d = add(el, 'details')
  add(d, 'summary', 'Evidence & assessment (' + r.evidence.length + ')')
  add(d, 'p', r.rationale)
  for (const c of r.evidence) {
    add(d, 'b', c.stance + ' · ' + c.locator + ' ')
    source(d, sources.get(c.source))
    add(d, 'p', c.note)
  }
}
const views = {
  Timeline: ['event'],
  'Evidence map': null,
  Findings: [...new Set(all.map((r) => r.kind))],
  Places: ['place'],
  Readings: ['reading'],
  Photos: ['photo'],
  'People & artifacts': ['person', 'organization', 'artifact'],
  Sources: null,
  Questions: null,
  Log: null,
}
const slugs = [
  'timeline',
  'map',
  'findings',
  'places',
  'readings',
  'photos',
  'people',
  'sources',
  'questions',
  'log',
]
const search = $('input'),
  statusFilter = $('select'),
  box = $('#content')
let current = '',
  focusId = '',
  limit = 25
function anchor(el, label, url) {
  const a = add(el, 'a', label)
  a.href = url
  return a
}
function button(el, label, fn) {
  const b = add(el, 'button', label)
  b.onclick = fn
  return b
}
function jump(el, id, label) {
  button(el, label + ' → ' + byID.get(id).title, () => go('record/' + id))
}
function go(hash) {
  if (location.hash === '#' + hash) route()
  else location.hash = hash
}
function mapButton(el, id) {
  button(el, 'Explore connections →', () => go('map/' + id))
}
function match(r, q) {
  return (
    !q ||
    JSON.stringify([r, ...(r.evidence || []).map((c) => sources.get(c.source))])
      .toLowerCase()
      .includes(q)
  )
}
for (const [n, name, slug] of [
  [live.length, 'Current findings', 'findings'],
  [sources.size, 'Sources', 'sources'],
  [laps.length, 'Research logs', 'log'],
  [data.queue.length, 'Open leads', 'questions'],
]) {
  const a = anchor($('#stats'), '', '#' + slug)
  add(a, 'strong', n)
  add(a, 'span', name)
}
Object.keys(views).forEach((v, i) => anchor($('#views'), v, '#' + slugs[i]))
const chronology = data.timeline.map((item) => ({
  ...byID.get(item.record),
  ...item,
}))
let category = ''
function timeline(box, q, status) {
  const rows = chronology.filter(
    (r) =>
      (!status || r.status === status) &&
      (!category || category === r.category) &&
      (match(r, q) || match(byID.get(r.id), q)),
  )
  const controls = add(box, 'div')
  controls.className = 'timeline-controls'
  for (const name of ['', ...new Set(chronology.map((r) => r.category))]) {
    const b = button(controls, name || 'All entries', () => {
      category = name
      render()
    })
    b.setAttribute('aria-pressed', String(category === name))
  }
  const dated = rows.filter((r) => r.date !== 'unknown')
  const range = dated.length
    ? dated[0].date.slice(0, 4) + '–' + dated.at(-1).date.slice(0, 4)
    : ''
  add(controls, 'small', rows.length + ' entries · ' + range)
  if (!rows.length) {
    add(
      box,
      'p',
      'No entries match these filters. Try another category, search or evidence level.',
    )
    return
  }
  add(
    box,
    'p',
    'Jump to a year or open a title for its source. Dates reflect the precision of the evidence. A document date marks the record, not necessarily the activity it describes.',
  )
  const years = add(box, 'div')
  years.className = 'years'
  const ol = add(box, 'ol')
  ol.className = 'timeline'
  const groups = new Map()
  for (const r of rows) {
    const year = r.date === 'unknown' ? 'Undated' : r.date.slice(0, 4)
    const li = add(ol, 'li')
    li.id = 'entry-' + r.id + '-' + r.date
    li.dataset.date = r.date
    li.className = r.status
    if (!groups.has(year)) groups.set(year, li)
    add(li, 'span', year).className = 'year'
    add(
      li,
      'small',
      r.category +
        ' · ' +
        r.status +
        (r.date.length > 4 && r.date !== 'unknown' ? ' · ' + r.date : ''),
    )
    const cite = r.evidence.find((c) => c.stance === 'supports'),
      s = sources.get(cite.source)
    const link = anchor(add(li, 'h3'), r.title, s.url)
    link.target = '_blank'
    link.rel = 'noopener noreferrer'
    link.title = s.title + ' — ' + cite.locator
    add(li, 'p', r.detail)
    mapButton(li, r.id)
    button(li, 'Read assessment', () => go('record/' + r.id))
    if (r.kind === 'photo') button(li, 'Browse photographs', () => go('photos'))
    if (r.id === 'evt-1967-hot-cell-accident')
      button(li, 'View the building in 2015', () => go('photos'))
    const d = add(li, 'details')
    add(d, 'summary', 'View citations (' + r.evidence.length + ')')
    const ul = add(d, 'ul')
    ul.className = 'timeline-sources'
    for (const c of r.evidence) {
      const src = sources.get(c.source),
        item = add(ul, 'li')
      add(item, 'small', c.stance + ' · ')
      anchor(item, src.title, src.url)
      add(item, 'span', ' — ' + c.locator)
    }
  }
  for (const [year, item] of groups) {
    const b = button(years, year, () => {
      for (const x of years.children) x.className = ''
      b.className = 'active'
      item.scrollIntoView({ block: 'start' })
      item.tabIndex = -1
      item.focus({ preventScroll: true })
    })
    b.title = 'Jump to ' + year
  }
}
const nodes = new Map([...byID, ...sources]),
  edges = new Map([...nodes.keys()].map((k) => [k, new Map()]))
function tie(a, b, rel, reverse) {
  for (const [u, v, label] of [
    [a, b, rel],
    [b, a, reverse],
  ]) {
    const row = edges.get(u)
    if (!row.has(v)) row.set(v, new Set())
    row.get(v).add(label)
  }
}
for (const r of all) {
  for (const c of r.evidence)
    tie(
      r.id,
      c.source,
      c.stance === 'supports' ? 'Supported by' : 'Contradicted by',
      c.stance === 'supports' ? 'Supports' : 'Contradicts',
    )
  for (const k of r.links || [])
    tie(r.id, k.target, k.relation, 'Incoming · ' + k.relation)
  if (r.supersedes) tie(r.id, r.supersedes, 'Corrects', 'Corrected by')
}
// Keep contextual links separate from actual evidence and explicit relations.
function neighborhood(selected) {
  const links = new Map(
    [...edges.get(selected.id)].map(([key, rel]) => [
      key,
      { n: nodes.get(key), rel: [...rel].join(' / ') },
    ]),
  )
  function context(key, label) {
    if (key !== selected.id && !links.has(key) && !nodes.get(key).replacedBy)
      links.set(key, { n: nodes.get(key), rel: label, context: true })
  }
  if (selected.kind) {
    for (const cite of selected.evidence)
      for (const key of edges.get(cite.source).keys())
        context(key, 'Shares a source')
    const lap = laps.find((l) => l.records.some((r) => r.id === selected.id))
    for (const r of lap.records) context(r.id, 'Same research log')
  }
  return [...links.values()]
}
function graph(id, q) {
  const selected =
    nodes.get(id) ||
    byID.get('evt-1967-hot-cell-accident') ||
    live[0] ||
    nodes.values().next().value
  if (!selected) {
    add(box, 'p', 'No records available yet.')
    return
  }
  if (q) {
    const results = [...nodes.values()].filter((n) => match(n, q))
    add(
      box,
      'p',
      results.length +
        ' matching records and sources. Choose one to center the map.',
    )
    for (const n of results.slice(0, limit)) {
      const item = add(box, 'article')
      add(
        item,
        'small',
        (n.kind || 'source') + ' · ' + (n.status || n.publisher),
      )
      button(item, n.title, () => go('map/' + n.id))
    }
    more(results.length)
    return
  }
  const related = neighborhood(selected)
  add(
    box,
    'p',
    'Follow a source or finding to center it. Solid lines show citations or recorded links. Red dashes mark contradictions. Dots show a shared source or research log, which alone does not establish agreement.',
  )
  const tools = add(box, 'div')
  tools.className = 'tools'
  button(tools, 'Reset map', () => go('map'))
  const picker = add(tools, 'select')
  picker.setAttribute('aria-label', 'Explore a timeline event')
  add(picker, 'option', 'Jump to an event…').value = ''
  for (const ev of chronology) {
    const opt = add(picker, 'option', ev.date + ' · ' + ev.title)
    opt.value = ev.id
    opt.selected = ev.id === selected.id
  }
  picker.onchange = () => {
    if (picker.value) go('map/' + picker.value)
  }

  button(tools, 'Pick another record', () => {
    search.focus()
    search.placeholder = 'Type a title or subject…'
  })
  const atlas = add(box, 'div')
  atlas.className = 'atlas'
  const stage = add(atlas, 'div')
  stage.className = 'graph'
  stage.setAttribute('aria-label', 'Evidence connections')
  const panel = add(atlas, 'div')
  panel.className = 'panel'
  add(
    panel,
    'small',
    selected.kind
      ? [
          selected.kind,
          selected.date,
          selected.replacedBy ? 'superseded' : selected.status,
        ].join(' · ')
      : 'Source · ' + selected.published,
  )
  add(panel, 'h3', selected.title)
  if (selected.kind) {
    add(panel, 'p', selected.detail)
    button(panel, 'Full record and evidence →', () =>
      go('record/' + selected.id),
    )
  } else {
    add(panel, 'p', selected.publisher + ' · ' + selected.type)
    anchor(panel, 'Open original document ↗', selected.url)
  }
  const counter = add(tools, 'small')
  const coords = [
    [50, 16],
    [83, 32],
    [83, 68],
    [50, 84],
    [17, 68],
    [17, 32],
  ]
  let page = 0
  const pageCount = Math.max(1, Math.ceil(related.length / 6))
  if (pageCount > 1)
    for (const [label, step] of [
      ['← Previous links', -1],
      ['Next links →', 1],
    ])
      button(tools, label, () => {
        page = (page + step + pageCount) % pageCount
        draw()
      })
  const list = add(panel, 'div')
  function draw() {
    stage.replaceChildren()
    list.replaceChildren()
    counter.textContent =
      related.length +
      (related.length === 1 ? ' connection' : ' connections') +
      (pageCount > 1 ? ' · Page ' + (page + 1) + ' of ' + pageCount : '')
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
    stage.append(svg)
    svg.setAttribute('aria-hidden', 'true')
    function node(n, x, y, center = false) {
      const b = button(stage, '', () => {
        if (center) {
          panel.scrollIntoView({ block: 'nearest' })
          panel.tabIndex = -1
          panel.focus({ preventScroll: true })
        } else go('map/' + n.id)
      })
      b.title = n.title
      b.style.left = x + '%'
      b.style.top = y + '%'
      b.className = center ? 'center' : n.kind ? '' : 'doc'
      add(b, 'small', n.kind || 'Source')
      add(b, 'span', n.title)
    }
    node(selected, 50, 50, true)
    const slice = related.slice(page * 6, page * 6 + 6)
    const positions = slice.map(
      (_, i) => coords[Math.floor((i * 6) / slice.length)],
    )
    // Show citations between visible neighbors as well as edges to the center.
    function connect(a, b, kind) {
      const line = document.createElementNS(svg.namespaceURI, 'line')
      for (const [key, v] of Object.entries({
        x1: a[0],
        y1: a[1],
        x2: b[0],
        y2: b[1],
      }))
        line.setAttribute(key, v + '%')
      if (kind) line.setAttribute('class', kind)
      svg.append(line)
    }
    slice.forEach(({ n }, i) => {
      for (let j = 0; j < i; j++) {
        const link = edges.get(n.id).get(slice[j].n.id)
        if (link)
          connect(
            positions[i],
            positions[j],
            [...link].some((t) => t.includes('Contradict'))
              ? 'negative'
              : 'secondary',
          )
      }
    })
    slice.forEach(({ n, rel, context }, i) => {
      const [x, y] = positions[i]
      connect(
        [50, 50],
        [x, y],
        context ? 'context' : rel.includes('Contradict') ? 'negative' : '',
      )
      node(n, x, y)
      add(list, 'small', rel)
      button(list, n.title, () => go('map/' + n.id))
    })
    if (!slice.length) add(list, 'p', 'No linked findings yet.')
  }
  draw()
}
function photos() {
  const wrap = add(box, 'div')
  wrap.className = 'split photos'
  const fig = add(wrap, 'figure'),
    img = add(fig, 'img')
  img.src = 'images/hot-cell-2015.webp'
  img.alt =
    'Concrete building behind trees and a chain-link fence in Dawson Forest'
  const caption = add(
    fig,
    'figcaption',
    'Former hot-cell building, April 27, 2015. ',
  )
  anchor(
    caption,
    'Thomson200 · Wikimedia Commons · CC0',
    'https://commons.wikimedia.org/wiki/File:Abandoned_GNAL_bulding,_Dawson_Forest.JPG',
  )
  const side = add(wrap, 'div')
  add(side, 'small', 'Photographic record · 1960–2015')
  add(side, 'h3', 'The laboratory through the trees')
  add(
    side,
    'p',
    'This photograph shows the building decades after the 1967 accident. For a look at the laboratory during its operating years, explore these photographs held by Georgia State University and Emory University.',
  )
  for (const [url, label] of [
    ['gsu_ajc_5398', 'Scientists entering the wildlife area · June 23, 1960'],
    ['gsu_ajc_5404', 'Laboratory grounds · June 23, 1960'],
    ['geusc_170msbcck2-cor_542n5tb3fb-cor', 'Train garage · Emory University'],
  ])
    anchor(side, label + ' ↗', 'https://dlg.usg.edu/record/' + url)
  if (byID.has('evt-1967-hot-cell-accident'))
    mapButton(side, 'evt-1967-hot-cell-accident')
}
function more(total) {
  if (total > limit)
    button(box, 'Show more (' + (total - limit) + ' remaining)', () => {
      limit += 25
      render()
    })
}
function render() {
  const kinds = views[current],
    q = search.value.trim().toLowerCase(),
    status = statusFilter.value
  statusFilter.hidden = !kinds
  box.replaceChildren()
  $('#heading').textContent = current
  for (const b of $('#views').children) {
    b.className = b.textContent === current ? 'active' : ''
    if (b.className) b.setAttribute('aria-current', 'page')
    else b.removeAttribute('aria-current')
  }
  if (current === 'Timeline') return timeline(box, q, status)
  if (current === 'Evidence map') return graph(focusId, q)
  if (current === 'Photos' && !status && !q) photos()
  if (focusId && byID.has(focusId) && !q && !status) {
    const r = byID.get(focusId),
      a = add(box, 'article')
    finding(a, r)
    a.querySelector('details').open = true
    mapButton(a, r.id)
    anchor(a, 'Suggest a correction', '#contribute')
    button(box, 'All findings', () => go('findings'))
    return
  }
  const rows = (
    kinds
      ? (current === 'Findings' ? all : live)
          .filter(
            (r) => kinds.includes(r.kind) && (!status || r.status === status),
          )
          .sort((a, b) => a.date.localeCompare(b.date))
      : current === 'Questions'
        ? data.queue
        : current === 'Sources'
          ? [...sources.values()]
          : [...laps].reverse()
  ).filter((r) => match(r, q))
  for (const r of rows.slice(0, limit)) {
    const el = add(box, 'article')
    if (kinds) {
      finding(el, r)
      mapButton(el, r.id)
    } else if (current === 'Questions') {
      add(el, 'small', 'OPEN  /  ' + r.topic + '  /  ' + r.id)
      add(el, 'h3', r.question)
      add(el, 'p', r.test)
      const d = add(el, 'details')
      add(d, 'summary', 'Next search')
      add(d, 'code', r.query)
      if (r.basis) add(d, 'p', 'Based on ' + r.basis)
    } else if (current === 'Sources') {
      add(el, 'small', r.id + ' · ')
      source(el, r)
      mapButton(el, r.id)
      for (const key of edges.get(r.id).keys()) jump(el, key, 'Cited in')
    } else {
      add(el, 'small', r.date + ' · Lap ' + r.number + ' · ' + r.lead)
      add(el, 'h3', r.question)
      add(el, 'p', r.summary)
      r.searches.forEach((s, i) => {
        add(el, 'b', i + 1 + '. ' + s.query)
        add(el, 'p', s.outcome)
      })
      for (const f of r.records) jump(el, f.id, 'Record')
      for (const n of r.next)
        add(el, 'p', 'Follow-up · ' + n.question + ' (' + n.basis + ')')
    }
  }
  more(rows.length)
  if (!box.children.length)
    add(
      box,
      'p',
      q || status
        ? 'No matching entries.'
        : 'No entries yet. See Questions for the current research queue.',
    )
}
function route() {
  const [view, id] = location.hash.slice(1).split('/')
  if ((view === 'home' || view === 'contribute') && current) {
    if (view === 'home') window.scrollTo(0, 0)
    else $('#contribute').scrollIntoView()
    return
  }
  current =
    view === 'record' || byID.has(view)
      ? 'Findings'
      : Object.keys(views)[slugs.indexOf(view)] ||
        (chronology.length ? 'Timeline' : 'Findings')
  category = ''
  focusId = id || (byID.has(view) ? view : '')
  limit = 25
  search.value = ''
  statusFilter.value = ''
  search.placeholder =
    current === 'Evidence map'
      ? 'Find a record or source…'
      : 'Search this collection…'
  render()
  if (view === 'contribute') $('#contribute').scrollIntoView()
  else if (view && view !== 'home') $('#explore').scrollIntoView()
  const active = $('#views .active')
  if (active) $('#views').scrollLeft = Math.max(0, active.offsetLeft - 100)
}
search.oninput = statusFilter.onchange = () => {
  limit = 25
  render()
}
document.addEventListener('click', (event) => {
  const link = event.target.closest('a[href^="#"]')
  if (link && link.hash === location.hash && !event.ctrlKey && !event.metaKey) {
    event.preventDefault()
    route()
  }
})
window.addEventListener('hashchange', route)
route()
