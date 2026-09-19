/* Aurora map widget: same look as the dashboard's RegionalAuroraMap (dark OSM tiles, purple-outlined
 * score markers, popups). Data is inlined by the server in #map-data, so the page makes no API
 * calls. Everything user-visible is written with textContent, never innerHTML. */
(function () {
  var TILE_URL = 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';
  var ATTRIBUTION = '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a>';
  var MARKER_STROKE = '#c084fc'; // purple-400
  var TOO_BRIGHT = '#38bdf8'; // sky-400: not dark enough yet (matches the dashboard map)

  function scoreColor(score) {
    if (score >= 70) return '#34d399';
    if (score >= 45) return '#facc15';
    if (score >= 20) return '#fb923c';
    return '#94a3b8';
  }

  function scoreLabel(score) {
    if (score >= 70) return 'Excellent';
    if (score >= 45) return 'Good';
    if (score >= 20) return 'Low';
    return 'Very Low';
  }

  function line(parent, text, cls) {
    var div = document.createElement('div');
    if (cls) div.className = cls;
    div.textContent = text;
    parent.appendChild(div);
    return div;
  }

  function pct(value) {
    return value === null || value === undefined ? '--' : value + '%';
  }

  function popup(p) {
    var box = document.createElement('div');
    box.className = 'pop';
    line(box, p.city, 'pop-title');
    if (p.is_dark === false) {
      line(box, 'Sky not dark enough to see aurora yet', 'pop-bright');
    } else {
      line(box, 'Score: ' + p.score + ' (' + scoreLabel(p.score) + ')');
    }
    var detail = document.createElement('div');
    detail.className = 'pop-detail';
    line(detail, 'Aurora probability: ' + pct(p.aurora_probability));
    line(detail, 'Cloud cover: ' + pct(p.cloud_cover_pct));
    line(detail, 'Light pollution: ' + (p.light_pollution === null || p.light_pollution === undefined ? 'unknown' : Math.round(p.light_pollution * 100) + '%'));
    box.appendChild(detail);
    return box;
  }

  var slots = JSON.parse(document.getElementById('map-data').textContent).slots;
  var map = L.map('map', { scrollWheelZoom: false, attributionControl: true });
  L.tileLayer(TILE_URL, { attribution: ATTRIBUTION, maxZoom: 19 }).addTo(map);

  function markerStyle(p) {
    return {
      radius: 12,
      color: MARKER_STROKE,
      weight: 2,
      fillColor: p.is_dark === false ? TOO_BRIGHT : scoreColor(p.score),
      fillOpacity: 0.85
    };
  }

  // One marker per place, created once from the live slot and restyled on slot change, so the
  // map doesn't jump or flicker. Forecast slots cover the same places (looked up by city).
  var markers = {};
  var latlngs = [];
  slots[0].points.forEach(function (p) {
    var ll = [p.lat, p.lon];
    latlngs.push(ll);
    markers[p.city] = L.circleMarker(ll, markerStyle(p)).bindPopup(popup(p)).addTo(map);
  });
  // The dashboard map uses a fixed centre/zoom; a narrow iframe needs to fit the points instead.
  map.fitBounds(latlngs, { padding: [16, 16], maxZoom: 7 });

  var bestEl = document.getElementById('best');
  var hintEl = document.getElementById('hint');
  var slotsEl = document.getElementById('slots');
  var buttons = [];

  function renderBest(slot) {
    var best = slot.points.reduce(function (b, p) { return p.score > b.score ? p : b; }, slot.points[0]);
    var name = document.createElement('b');
    name.textContent = best.city.split(',')[0];
    bestEl.textContent = '';
    bestEl.appendChild(document.createTextNode('\u2605 Best ' + (slot.hours === 0 ? 'right now' : 'at ' + slot.label) + ': '));
    bestEl.appendChild(name);
    bestEl.appendChild(document.createTextNode(' \u2014 score ' + best.score));
  }

  function select(index) {
    var slot = slots[index];
    slot.points.forEach(function (p) {
      var m = markers[p.city];
      if (!m) return;
      m.setStyle(markerStyle(p));
      m.setPopupContent(popup(p));
    });
    buttons.forEach(function (b, i) { b.className = i === index ? 'on' : ''; });
    hintEl.hidden = !slot.approx;
    renderBest(slot);
  }

  // Same time-slot bar as the dashboard. With no forecast data there is only the live slot, so
  // there is nothing to pick and the bar is left out.
  if (slots.length > 1) {
    slots.forEach(function (slot, i) {
      var b = document.createElement('button');
      b.type = 'button';
      b.textContent = slot.label;
      b.title = slot.hours === 0 ? 'Live now' : '+' + slot.hours + 'h forecast \u00b7 approximate';
      b.addEventListener('click', function () { select(i); });
      slotsEl.appendChild(b);
      buttons.push(b);
    });
    select(0);
  }
})();
