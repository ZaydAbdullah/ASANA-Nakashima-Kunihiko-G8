;(() => {
  'use strict'
  const $ = id => document.getElementById(id)
  const routes = JSON.parse($('asana-map-data').textContent)
  const start = Number(JSON.parse($('asana-map-time').textContent))
  const started = performance.now()
  const message = value => {
    $('am-message').textContent = value
  }
  if (!window.L) {
    message('Map library failed to load.')
    return
  }
  const map = L.map('asana-map').setView([10.3157, 123.8854], 12)
  const tiles = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    referrerPolicy: 'strict-origin-when-cross-origin',
    attribution:
      '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  })
  tiles.on('tileerror', () =>
    message('Background tiles unavailable. Check map provider access.')
  )
  tiles.addTo(map)
  const geometry = L.layerGroup().addTo(map)
  const vehicles = L.layerGroup().addTo(map)
  const nearby = L.layerGroup().addTo(map)
  const colors = {
    Jeepney: '#087f70',
    Bus: '#2563eb',
    BRT: '#a16207',
    Other: '#64748b'
  }
  const icon = L.divIcon({
    className: 'am-vehicle',
    html: '<i class="bi bi-bus-front-fill" aria-hidden="true"></i>',
    iconSize: [30, 28],
    iconAnchor: [15, 14]
  })
  const markers = new Map()
  let selected = null,
    line = null,
    legs = []
  let demo = false,
    paused = false,
    speed = 1,
    clock = start,
    last = performance.now()
  function text (tag, value) {
    const el = document.createElement(tag)
    el.textContent = value
    return el
  }
  function fit () {
    if (line && line.getBounds().isValid())
      map.fitBounds(line.getBounds(), { padding: [35, 35], maxZoom: 16 })
  }
  // Cache cumulative distances for smooth interpolation along each road leg.
  function prepare (points) {
    const cumulative = [0]
    for (let i = 1; i < points.length; i++)
      cumulative.push(
        cumulative[i - 1] + map.distance(points[i - 1], points[i])
      )
    return { points, cumulative, total: cumulative[cumulative.length - 1] }
  }
  function positionAt (leg, fraction) {
    const { points, cumulative, total } = leg
    if (!total) return points[0]
    const target = Math.max(0, Math.min(1, fraction)) * total
    let i = 1
    while (i < cumulative.length - 1 && cumulative[i] < target) i++
    const span = cumulative[i] - cumulative[i - 1]
    const f = span ? (target - cumulative[i - 1]) / span : 0
    return points[i - 1].map((v, j) => v + (points[i][j] - v) * f)
  }
  function choose (route) {
    selected = route
    geometry.clearLayers()
    vehicles.clearLayers()
    markers.clear()
    line = null
    const coords = route.stops.map(s => [s.lat, s.lng])
    const color = colors[route.kind] || colors.Other
    const shape = route.shape
    legs = shape
      ? shape.legs.map(l => prepare(l.points))
      : coords.slice(1).map((p, i) => prepare([coords[i], p]))
    $('am-selected').textContent = `${route.code} · ${route.name}`
    $('am-detail-title').textContent = `${route.code} · Route stops`
    $('am-detail-note').textContent = coords.length
      ? 'Stored demonstration waypoints in sequence.'
      : 'No stops entered.'
    $('am-detail-link').href = route.url
    $('am-detail-link').hidden = false
    $('am-stops').replaceChildren()
    if (coords.length) {
      line = L.polyline(legs.length ? legs.map(l => l.points) : coords, {
        color,
        weight: 5,
        dashArray: shape ? null : '8 5'
      }).addTo(geometry)
      route.stops.forEach((s, i) => {
        const popup = text('div', `${i + 1}. ${s.name}`)
        if (s.address) popup.append(text('p', s.address))
        L.circleMarker([s.lat, s.lng], {
          radius: 6,
          color,
          weight: 2,
          fillColor: '#fff',
          fillOpacity: 1
        })
          .bindPopup(popup)
          .addTo(geometry)
        $('am-stops').append(text('li', s.name))
      })
      fit()
    }
    $('am-shape').textContent = shape
      ? `${
          shape.source === 'verified'
            ? 'Manually verified geometry'
            : shape.manual
            ? 'Manually edited path — unverified'
            : 'Estimated road path — transit alignment unverified'
        } · ${(legs.reduce((sum, l) => sum + l.total, 0) / 1000).toFixed(2)} km`
      : 'No cached road geometry. Dashed waypoint connections only; not a driving route.'
    renderList()
    update()
  }
  function renderList () {
    const q = $('am-search').value.trim().toLowerCase(),
      kind = $('am-kind').value
    const filtered = routes.filter(
      r =>
        (!kind || r.kind === kind) &&
        [r.code, r.name, ...r.stops.map(s => s.name)]
          .join(' ')
          .toLowerCase()
          .includes(q)
    )
    $('am-list').replaceChildren()
    $('am-count').textContent = `${filtered.length} routes`
    filtered.forEach(r => {
      const b = text('button', '')
      b.type = 'button'
      b.className = 'am-route'
      b.setAttribute('aria-pressed', String(selected === r))
      const c = text('span', r.code)
      c.className = 'am-code'
      const body = text('span', r.name)
      body.append(text('small', `${r.kind} · ${r.stops.length} stops`))
      b.append(c, body)
      b.addEventListener('click', () => choose(r))
      $('am-list').append(b)
    })
    if (!filtered.length) $('am-list').append(text('p', 'No matching routes.'))
  }
  function update () {
    const now = performance.now()
    if (demo) {
      if (!paused) clock += ((now - last) / 1000) * speed
    } else clock = start + (now - started) / 1000
    last = now
    clock = ((clock % 86400) + 86400) % 86400
    const minute = clock / 60
    const hh = String(Math.floor(minute / 60)).padStart(2, '0'),
      mm = String(Math.floor(minute % 60)).padStart(2, '0')
    $('am-clock').textContent = `${demo ? 'Demo' : 'Cebu'} time · ${hh}:${mm}`
    const active = new Set()
    // Never animate misleading straight-line vehicles if road geometry is absent.
    if (selected && selected.shape && legs.length)
      selected.departures.forEach((d, i) => {
        const elapsed = minute - d
        if (elapsed < 0 || elapsed >= legs.length * 8) return
        const segment = Math.floor(elapsed / 8),
          p = positionAt(legs[segment], (elapsed - segment * 8) / 8)
        active.add(i)
        if (!markers.has(i)) {
          const marker = L.marker(p, {
            icon,
            title: `Simulated ${selected.code}`
          }).addTo(vehicles)
          marker.bindPopup(
            text(
              'div',
              `Simulated ${selected.code} · Next stop: ${
                selected.stops[segment + 1].name
              }`
            )
          )
          markers.set(i, marker)
        } else {
          markers.get(i).setLatLng(p)
          markers
            .get(i)
            .setPopupContent(
              text(
                'div',
                `Simulated ${selected.code} · Next stop: ${
                  selected.stops[segment + 1].name
                }`
              )
            )
        }
      })
    for (const [i, m] of markers)
      if (!active.has(i)) {
        vehicles.removeLayer(m)
        markers.delete(i)
      }
    $('am-vehicles').textContent =
      selected && !selected.shape
        ? 'Vehicle simulation requires road geometry'
        : `${active.size} virtual vehicles`
  }
  $('am-search').addEventListener('input', renderList)
  $('am-kind').addEventListener('change', renderList)
  $('am-fit').addEventListener('click', fit)
  $('am-full').addEventListener('click', async () => {
    try {
      if (document.fullscreenElement) await document.exitFullscreen()
      else await document.querySelector('.am-map-panel').requestFullscreen()
    } catch (e) {
      message('Fullscreen unavailable.')
    }
  })
  document.addEventListener('fullscreenchange', () => {
    map.invalidateSize()
    $('am-full').textContent = document.fullscreenElement
      ? 'Exit full screen'
      : 'Expand'
  })
  $('am-near').addEventListener('click', () => {
    if (!navigator.geolocation) {
      message('Location unavailable.')
      return
    }
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        nearby.clearLayers()
        const p = [coords.latitude, coords.longitude]
        L.circleMarker(p, { radius: 8, color: '#2563eb', fillOpacity: 0.8 })
          .bindPopup('Your device location')
          .addTo(nearby)
        const unique = new Map()
        routes.forEach(r =>
          r.stops.forEach(s => unique.set(`${s.name}|${s.lat}|${s.lng}`, s))
        )
        const ranked = [...unique.values()]
          .map(s => ({ ...s, d: map.distance(p, [s.lat, s.lng]) }))
          .sort((a, b) => a.d - b.d)
          .slice(0, 5)
        ranked.forEach(s =>
          L.circleMarker([s.lat, s.lng], { color: '#2563eb', radius: 7 })
            .bindPopup(
              text(
                'div',
                `${s.name} · ${Math.round(s.d)} m straight-line distance`
              )
            )
            .addTo(nearby)
        )
        map.fitBounds(L.latLngBounds([p, ...ranked.map(s => [s.lat, s.lng])]), {
          padding: [30, 30],
          maxZoom: 16
        })
        message('Closest stored waypoints, not verified boarding points.')
      },
      () => message('Location permission denied or unavailable.'),
      { timeout: 10000 }
    )
  })
  function syncControls () {
    $('am-play').textContent = paused ? 'Play' : 'Pause'
    $('am-play').disabled = !demo
    $('am-speed').disabled = !demo
  }
  $('am-demo').addEventListener('click', () => {
    const v = $('am-time').value
    if (!v) return
    const [h, m] = v.split(':').map(Number)
    clock = h * 3600 + m * 60
    demo = true
    paused = false
    last = performance.now()
    syncControls()
    update()
  })
  $('am-play').addEventListener('click', () => {
    update()
    paused = !paused
    syncControls()
  })
  $('am-speed').addEventListener('change', () => {
    update()
    speed = Number($('am-speed').value)
  })
  $('am-live').addEventListener('click', () => {
    demo = false
    paused = false
    syncControls()
    update()
  })
  syncControls()
  renderList()
  const requested = new URLSearchParams(location.search).get('route')
  const initial =
    routes.find(r => r.code === requested) ||
    routes.find(r => r.code === 'CIBUS') ||
    routes[0]
  if (initial) choose(initial)
  else message('No active routes.')
  update()
  setInterval(update, 250)
  requestAnimationFrame(() => map.invalidateSize())
})()
