;(() => {
  'use strict'
  const $ = id => document.getElementById(id)
  const status = message => {
    $('rs-status').textContent = message
  }
  if (!window.L) {
    status('Map library failed to load.')
    return
  }
  const routes = JSON.parse($('rs-data').textContent)
  const map = L.map('rs-map').setView([10.3157, 123.8854], 12)
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    referrerPolicy: 'strict-origin-when-cross-origin',
    attribution:
      '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  })
    .on('tileerror', () =>
      status(
        'Background map unavailable. Do not edit without a reliable visual reference.'
      )
    )
    .addTo(map)
  const lines = L.layerGroup().addTo(map)
  const handles = L.layerGroup().addTo(map)
  let route = null,
    legs = [],
    legIndex = 0,
    selected = null,
    dirty = false,
    saving = false
  const clone = value => JSON.parse(JSON.stringify(value))
  function markDirty () {
    dirty = true
    $('rs-confirm').checked = false
    status('Unsaved changes.')
  }
  function options () {
    const q = $('rs-search').value.toLowerCase()
    $('rs-route').replaceChildren()
    routes
      .filter(
        r => `${r.code} ${r.name}`.toLowerCase().includes(q) || r === route
      )
      .forEach(r => {
        const option = new Option(`${r.code} · ${r.name}`, r.id)
        $('rs-route').append(option)
      })
    if (route) $('rs-route').value = route.id
  }
  function fit () {
    if (legs.length)
      map.fitBounds(L.latLngBounds(legs.flat()), {
        padding: [25, 25],
        maxZoom: 17
      })
  }
  function render () {
    lines.clearLayers()
    handles.clearLayers()
    if (!route) return
    legs.forEach((leg, i) =>
      L.polyline(leg, {
        color: i === legIndex ? '#087f70' : '#94a3b8',
        weight: i === legIndex ? 5 : 3
      }).addTo(lines)
    )
    route.points.forEach((p, i) => {
      const label = document.createElement('span')
      label.textContent = `${i + 1}. ${route.stops[i]}`
      L.circleMarker(p, {
        radius: 6,
        color: '#087f70',
        fillColor: '#fff',
        fillOpacity: 1
      })
        .bindTooltip(label)
        .addTo(lines)
    })
    const leg = legs[legIndex]
    leg.slice(1, -1).forEach((p, i) => {
      const index = i + 1
      const marker = L.marker(p, {
        draggable: true,
        bubblingMouseEvents: false,
        icon: L.divIcon({
          className: `rs-handle${selected === index ? ' active' : ''}`,
          iconSize: [12, 12]
        })
      }).addTo(handles)
      marker.on('click', () => {
        selected = index
        render()
      })
      marker.on('dragend', () => {
        const pos = marker.getLatLng()
        leg[index] = [pos.lat, pos.lng]
        selected = index
        markDirty()
        render()
      })
    })
    $('rs-selected').textContent = `${leg.length - 2} editable points · ${
      selected === null ? 'No point selected' : `Point ${selected} selected`
    }`
    $('rs-remove').disabled = selected === null || saving
  }
  function choose (next) {
    if (!next || next === route) return
    if (dirty && !confirm('Discard unsaved route changes?')) {
      $('rs-route').value = route.id
      return
    }
    route = next
    dirty = false
    legIndex = 0
    selected = null
    legs = route.shape
      ? route.shape.legs.map((leg, i) => [
          clone(route.points[i]),
          ...clone(leg.points.slice(1, -1)),
          clone(route.points[i + 1])
        ])
      : route.points.slice(1).map((p, i) => [clone(route.points[i]), clone(p)])
    $('rs-leg').replaceChildren(
      ...legs.map(
        (_, i) =>
          new Option(`${i + 1}. ${route.stops[i]} → ${route.stops[i + 1]}`, i)
      )
    )
    $('rs-source').textContent = route.shape
      ? route.shape.manual
        ? 'Saved manual estimate'
        : 'Existing cached geometry'
      : 'Straight-line starting draft — not road geometry'
    $('rs-confirm').checked = false
    status('')
    render()
    fit()
    options()
  }
  $('rs-search').addEventListener('input', options)
  $('rs-route').addEventListener('change', () =>
    choose(routes.find(r => String(r.id) === $('rs-route').value))
  )
  $('rs-leg').addEventListener('change', () => {
    legIndex = Number($('rs-leg').value)
    selected = null
    render()
  })
  map.on('click', e => {
    if (!route || saving) return
    const leg = legs[legIndex]
    const index = selected === null ? leg.length - 1 : selected + 1
    leg.splice(index, 0, [e.latlng.lat, e.latlng.lng])
    selected = index
    markDirty()
    render()
  })
  $('rs-remove').addEventListener('click', () => {
    if (selected === null || saving) return
    legs[legIndex].splice(selected, 1)
    selected = null
    markDirty()
    render()
  })
  $('rs-reset').addEventListener('click', () => {
    if (!route || saving || !confirm('Reset this segment?')) return
    legs[legIndex] = [
      clone(route.points[legIndex]),
      clone(route.points[legIndex + 1])
    ]
    selected = null
    markDirty()
    render()
  })
  $('rs-fit').addEventListener('click', fit)
  $('rs-save').addEventListener('click', async () => {
    if (!route || saving) return
    if (!$('rs-confirm').checked) {
      status('Review all segments and check the acknowledgement first.')
      return
    }
    saving = true
    const controls = [
      'rs-route',
      'rs-leg',
      'rs-save',
      'rs-reset',
      'rs-remove',
      'rs-search'
    ]
    controls.forEach(id => ($(id).disabled = true))
    handles.clearLayers()
    try {
      const response = await fetch(location.pathname, {
        method: 'POST',
        credentials: 'same-origin',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': document.querySelector('#rs-csrf input').value
        },
        body: JSON.stringify({
          route: route.id,
          fingerprint: route.fingerprint,
          revision: route.revision,
          legs
        })
      })
      const data = await response.json()
      if (!response.ok) throw new Error(data.error || 'Save failed')
      route.revision = data.revision
      route.shape = {
        source: 'estimated',
        manual: true,
        legs: legs.map(points => ({ points: clone(points) }))
      }
      dirty = false
      $('rs-source').textContent = 'Saved manual estimate'
      status(data.message)
    } catch (error) {
      status(error.message || 'Save failed.')
    } finally {
      saving = false
      controls.forEach(id => ($(id).disabled = false))
      render()
    }
  })
  window.addEventListener('beforeunload', e => {
    if (dirty) {
      e.preventDefault()
      e.returnValue = ''
    }
  })
  options()
  if (routes.length) choose(routes[0])
  else status('No routes with at least two stops.')
})()
