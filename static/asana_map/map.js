(() => {
    'use strict';

    // ==========================================
    // 1. CONFIGURATION
    // ==========================================

    const CONFIG = {
        center: [10.3157, 123.8854],
        zoom: 12,
        maxZoom: 19,
        travelMinutes: 8,
        updateInterval: 1000,
        nearbyLimit: 5,

        tileUrl: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',

        colors: {
            Jeepney: '#087F70',
            Bus: '#2563EB',
            BRT: '#A16207',
            Other: '#64748B'
        }
    };

    // ==========================================
    // 2. DOM REFERENCES AND DATA
    // ==========================================

    const $ = id => document.getElementById(id);

    const routes = JSON.parse(
        $('asana-map-data').textContent
    );

    const start = Number(JSON.parse(
        $('asana-map-time').textContent
    ));

    const tick = performance.now();

    if (!window.L) {
        $('am-message').textContent =
            'Map library could not load. Check your internet connection.';
        return;
    }

    // ==========================================
    // 3. MAP INITIALIZATION
    // ==========================================

    const map = L.map('asana-map').setView(
        CONFIG.center,
        CONFIG.zoom
    );

    const tileLayer = L.tileLayer(CONFIG.tileUrl, {
        maxZoom: CONFIG.maxZoom,

        referrerPolicy: 'strict-origin-when-cross-origin',

        attribution:
            '&copy; <a href="https://www.openstreetmap.org/copyright">' +
            'OpenStreetMap</a> contributors'
    });

    tileLayer.addTo(map);

    // Handle map tile loading errors
    tileLayer.on('tileerror', () => {
        $('am-message').textContent =
            'Some map tiles could not load. Check your connection or map provider.';
    });

    // ==========================================
    // 4. MAP LAYERS
    // ==========================================

    const geometry = L.layerGroup().addTo(map);
    const vehicles = L.layerGroup().addTo(map);
    const nearby = L.layerGroup().addTo(map);

    let selected = null;
    let line = null;

    const markers = new Map();

    // ==========================================
    // 5. VEHICLE ICON
    // ==========================================

    const vehicleIcon = L.divIcon({
        className: 'am-vehicle',

        html: `
            <i class="bi bi-bus-front-fill"
               aria-hidden="true"></i>
        `,

        iconSize: [30, 28],
        iconAnchor: [15, 14]
    });

    // ==========================================
    // 6. HELPER FUNCTIONS
    // ==========================================

    function createText(tag, value) {
        const element = document.createElement(tag);

        element.textContent = value;

        return element;
    }

    function showMessage(message) {
        $('am-message').textContent = message;
    }

    function getRouteColor(route) {
        return CONFIG.colors[route.kind]
            || CONFIG.colors.Other;
    }

    function fitRoute() {
        if (line && line.getBounds().isValid()) {
            map.fitBounds(line.getBounds(), {
                padding: [35, 35],
                maxZoom: 16
            });
        }
    }

    // ==========================================
    // 7. ROUTE SELECTION
    // ==========================================

    function chooseRoute(route) {

        selected = route;

        // Clear previous route information
        geometry.clearLayers();
        vehicles.clearLayers();
        markers.clear();

        line = null;

        $('am-selected').textContent =
            `${route.code} · ${route.name}`;

        $('am-detail-title').textContent =
            `${route.code} · Route stops`;

        $('am-detail-note').textContent =
            'Stored demonstration waypoints in sequence.';

        $('am-detail-link').href = route.url;
        $('am-detail-link').hidden = false;

        $('am-stops').replaceChildren();

        const coordinates = route.stops.map(stop => [
            Number(stop.lat),
            Number(stop.lng)
        ]);

        if (coordinates.length > 0) {

            drawRoute(route, coordinates);
            drawStops(route);

            fitRoute();

        } else {

            $('am-detail-note').textContent =
                'No stops have been entered for this route.';
        }

        renderRouteList();
        updateSimulation();
    }

    // ==========================================
    // 8. DRAW ROUTE POLYLINE
    // ==========================================

    function drawRoute(route, coordinates) {

        line = L.polyline(coordinates, {
            color: getRouteColor(route),
            weight: 5,
            opacity: 0.9,
            dashArray: '8 5',
            lineJoin: 'round'
        });

        line.addTo(geometry);
    }

    // ==========================================
    // 9. DRAW TRANSPORTATION STOPS
    // ==========================================

    function drawStops(route) {

        route.stops.forEach((stop, index) => {

            const popup = createText(
                'div',
                `${index + 1}. ${stop.name}`
            );

            if (stop.address) {
                popup.append(
                    createText('p', stop.address)
                );
            }

            L.circleMarker(
                [Number(stop.lat), Number(stop.lng)],
                {
                    radius: 6,
                    color: getRouteColor(route),
                    weight: 2,
                    fillColor: '#FFFFFF',
                    fillOpacity: 1
                }
            )
            .bindPopup(popup)
            .addTo(geometry);

            $('am-stops').append(
                createText('li', stop.name)
            );

        });
    }

    // ==========================================
    // 10. SEARCH AND TRANSPORTATION FILTERS
    // ==========================================

    function renderRouteList() {

        const query = $('am-search')
            .value
            .trim()
            .toLowerCase();

        const kind = $('am-kind').value;

        const filteredRoutes = routes.filter(route => {

            const matchesKind =
                !kind || route.kind === kind;

            const searchableText = [
                route.code,
                route.name,

                ...route.stops.map(stop => stop.name)

            ].join(' ').toLowerCase();

            const matchesQuery =
                searchableText.includes(query);

            return matchesKind && matchesQuery;
        });

        $('am-list').replaceChildren();

        $('am-count').textContent =
            `${filteredRoutes.length} routes`;

        if (filteredRoutes.length === 0) {

            $('am-list').append(
                createText('p', 'No matching routes found.')
            );

            return filteredRoutes;
        }

        filteredRoutes.forEach(route => {

            const button = createText('button', '');

            button.type = 'button';
            button.className = 'am-route';

            button.setAttribute(
                'aria-pressed',
                String(selected === route)
            );

            const code = createText('span', route.code);

            code.className = 'am-code';

            const body = createText('span', route.name);

            body.append(
                createText(
                    'small',
                    `${route.kind} · ${route.stops.length} stops`
                )
            );

            button.append(code, body);

            button.addEventListener('click', () => {
                chooseRoute(route);
            });

            $('am-list').append(button);

        });

        return filteredRoutes;
    }

    // ==========================================
    // 11. SIMULATION CLOCK
    // ==========================================

    function getSimulationMinutes() {

        const elapsedSeconds =
            (performance.now() - tick) / 1000;

        const seconds =
            (start + elapsedSeconds) % 86400;

        return seconds / 60;
    }

    function updateClock(minute) {

        const hours = String(
            Math.floor(minute / 60)
        ).padStart(2, '0');

        const minutes = String(
            Math.floor(minute % 60)
        ).padStart(2, '0');

        $('am-clock').textContent =
            `Cebu time · ${hours}:${minutes}`;
    }

    // ==========================================
    // 12. VEHICLE POSITION SIMULATION
    // ==========================================

    function updateSimulation() {

        const minute = getSimulationMinutes();

        updateClock(minute);

        const activeVehicles = new Set();

        if (selected && selected.stops.length > 1) {

            const duration =
                (selected.stops.length - 1)
                * CONFIG.travelMinutes;

            selected.departures.forEach(
                (departure, index) => {

                    const elapsed =
                        minute - Number(departure);

                    if (
                        elapsed < 0 ||
                        elapsed >= duration
                    ) {
                        return;
                    }

                    const segment = Math.floor(
                        elapsed / CONFIG.travelMinutes
                    );

                    const progress = (
                        elapsed -
                        segment * CONFIG.travelMinutes
                    ) / CONFIG.travelMinutes;

                    const currentStop =
                        selected.stops[segment];

                    const nextStop =
                        selected.stops[segment + 1];

                    const currentLat = Number(currentStop.lat);
                    const currentLng = Number(currentStop.lng);

                    const nextLat = Number(nextStop.lat);
                    const nextLng = Number(nextStop.lng);

                    const position = [
                        currentLat +
                            (nextLat - currentLat) * progress,

                        currentLng +
                            (nextLng - currentLng) * progress
                    ];

                    activeVehicles.add(index);

                    updateVehicleMarker(index, position);
                }
            );
        }

        // Remove vehicles that completed their trips
        for (const [index, marker] of markers) {

            if (!activeVehicles.has(index)) {

                vehicles.removeLayer(marker);

                markers.delete(index);
            }
        }

        $('am-vehicles').textContent =
            `${activeVehicles.size} virtual vehicles on selected route`;
    }

    function updateVehicleMarker(index, position) {

        if (!markers.has(index)) {

            const marker = L.marker(position, {
                icon: vehicleIcon,
                title: `Simulated ${selected.code}`
            });

            marker.bindPopup(
                createText(
                    'div',
                    `Simulated vehicle · ${selected.code}`
                )
            );

            marker.addTo(vehicles);

            markers.set(index, marker);

        } else {

            markers.get(index).setLatLng(position);
        }
    }

    // ==========================================
    // 13. FULLSCREEN MAP
    // ==========================================

    async function toggleFullscreen() {

        try {

            if (document.fullscreenElement) {

                await document.exitFullscreen();

            } else {

                const panel = document.querySelector(
                    '.am-map-panel'
                );

                await panel.requestFullscreen();
            }

        } catch (error) {

            showMessage(
                'Fullscreen is unavailable in this browser.'
            );
        }
    }

    document.addEventListener(
        'fullscreenchange',
        () => {

            map.invalidateSize();

            $('am-full').textContent =
                document.fullscreenElement
                    ? 'Exit full screen'
                    : 'Expand';
        }
    );

    // ==========================================
    // 14. NEARBY STOP DISCOVERY
    // ==========================================

    function findNearbyStops() {

        if (!navigator.geolocation) {

            showMessage('Location is unavailable.');

            return;
        }

        showMessage('Finding nearby transportation stops...');

        navigator.geolocation.getCurrentPosition(

            handleLocationSuccess,

            handleLocationError,

            {
                timeout: 10000,
                enableHighAccuracy: false
            }
        );
    }

    function handleLocationSuccess({ coords }) {

        nearby.clearLayers();

        const position = [
            coords.latitude,
            coords.longitude
        ];

        // Display commuter location
        L.circleMarker(position, {
            radius: 8,
            color: '#2563EB',
            fillOpacity: 0.8
        })
        .bindPopup('Your device location')
        .addTo(nearby);

        // Remove duplicate stops
        const uniqueStops = new Map();

        routes.forEach(route => {

            route.stops.forEach(stop => {

                const key =
                    `${stop.name}|${stop.lat}|${stop.lng}`;

                uniqueStops.set(key, stop);
            });
        });

        // Rank stops by distance
        const rankedStops = [...uniqueStops.values()]

            .map(stop => ({
                ...stop,

                distance: map.distance(
                    position,
                    [Number(stop.lat), Number(stop.lng)]
                )
            }))

            .sort((a, b) => a.distance - b.distance)

            .slice(0, CONFIG.nearbyLimit);

        rankedStops.forEach(stop => {

            const popup = createText(
                'div',
                `${stop.name} · ${Math.round(stop.distance)} m`
            );

            L.circleMarker(
                [Number(stop.lat), Number(stop.lng)],
                {
                    color: '#2563EB',
                    radius: 7
                }
            )
            .bindPopup(popup)
            .addTo(nearby);
        });

        map.fitBounds(
            L.latLngBounds([
                position,

                ...rankedStops.map(stop => [
                    Number(stop.lat),
                    Number(stop.lng)
                ])
            ]),
            {
                padding: [30, 30],
                maxZoom: 16
            }
        );

        showMessage(
            rankedStops.length
                ? 'Closest stored waypoints by straight-line distance, not verified boarding points.'
                : 'No stored stops available.'
        );
    }

    function handleLocationError() {

        showMessage(
            'Location permission denied or unavailable. You can still browse routes.'
        );
    }

    // ==========================================
    // 15. EVENT LISTENERS
    // ==========================================

    function initializeEvents() {

        $('am-search').addEventListener(
            'input',
            renderRouteList
        );

        $('am-kind').addEventListener(
            'change',
            renderRouteList
        );

        $('am-fit').addEventListener(
            'click',
            fitRoute
        );

        $('am-full').addEventListener(
            'click',
            toggleFullscreen
        );

        $('am-near').addEventListener(
            'click',
            findNearbyStops
        );
    }

    // ==========================================
    // 16. APPLICATION INITIALIZATION
    // ==========================================

    function initialize() {

        initializeEvents();

        renderRouteList();

        const requestedRoute =
            new URLSearchParams(location.search)
                .get('route');

        const initialRoute =
            routes.find(route =>
                route.code === requestedRoute
            )
            ||
            routes.find(route =>
                route.code === 'CIBUS'
            )
            ||
            routes[0];

        if (initialRoute) {

            chooseRoute(initialRoute);

        } else {

            showMessage(
                'No active routes. Seed your database first.'
            );
        }

        updateSimulation();

        setInterval(
            updateSimulation,
            CONFIG.updateInterval
        );

        requestAnimationFrame(() => {
            map.invalidateSize();
        });
    }

    initialize();

})();