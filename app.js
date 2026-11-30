document.addEventListener('DOMContentLoaded', async () => {
  // Elements
  const mapElement = document.getElementById('map');
  const resortsListElement = document.getElementById('resorts-list');
  const searchInput = document.getElementById('search-input');
  const prefectureFilter = document.getElementById('prefecture-filter');
  const filterStatus = document.getElementById('filter-status');
  const resortCountBadge = document.getElementById('resort-count-badge');
  const resetViewBtn = document.getElementById('reset-view-btn');

  let allResorts = [];
  let filteredResorts = [];
  const markersMap = new Map(); // id -> leaflet marker

  // Initialize Leaflet Map (centered on Central Japan)
  const map = L.map(mapElement, {
    zoomControl: false
  }).setView([37.5, 138.8], 6.5);

  // Custom Zoom Control (bottom-right)
  L.control.zoom({ position: 'bottomright' }).addTo(map);

  // OpenStreetMap Tile Layer
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  }).addTo(map);

  // Marker Cluster Group
  const markerClusterGroup = L.markerClusterGroup({
    showCoverageOnHover: false,
    maxClusterRadius: 40
  });
  map.addLayer(markerClusterGroup);

  // Custom Marker Icon
  const customMarkerIcon = L.divIcon({
    className: 'custom-map-pin',
    html: `<div style="
      background: linear-gradient(135deg, #0284c7 0%, #0369a1 100%);
      color: white;
      width: 36px;
      height: 36px;
      border-radius: 50% 50% 50% 0;
      transform: rotate(-45deg);
      display: flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 4px 10px rgba(0,0,0,0.3);
      border: 2px solid #ffffff;
    ">
      <i class="fa-solid fa-child" style="transform: rotate(45deg); font-size: 17px;"></i>
    </div>`,
    iconSize: [36, 36],
    iconAnchor: [18, 36],
    popupAnchor: [0, -36]
  });

  // Load Data
  try {
    const res = await fetch('ski_nurseries.json');
    allResorts = await res.json();
  } catch (err) {
    console.error('Failed to load ski_nurseries.json:', err);
    resortsListElement.innerHTML = `<li class="resort-card" style="color:red; text-align:center;">データの読み込みに失敗しました。</li>`;
    return;
  }

  // Populate Prefecture Filter Dropdown
  const prefectures = [...new Set(allResorts.map(r => r.prefecture).filter(Boolean))].sort();
  prefectures.forEach(pref => {
    const opt = document.createElement('option');
    opt.value = pref;
    opt.textContent = pref;
    prefectureFilter.appendChild(opt);
  });

  // Render Markers on Map
  function renderMarkers(resorts) {
    markerClusterGroup.clearLayers();
    markersMap.clear();

    resorts.forEach(resort => {
      if (!resort.lat || !resort.lng) return;

      const marker = L.marker([resort.lat, resort.lng], { icon: customMarkerIcon });

      // Determine primary action button (Nursery direct URL or Surf&Snow)
      const primaryUrl = resort.nursery_url || resort.official_url || resort.surfsnow_url;
      const primaryLabel = resort.nursery_url ? '託児所 公式サイトを開く' : (resort.official_url ? 'スキー場公式サイト' : 'SURF&SNOWで詳細');

      // Create popup content
      const popupHtml = `
        <div class="popup-card">
          <div class="popup-header">
            <span class="popup-badge">${resort.prefecture || 'スキー場'}</span>
            <h3 class="popup-title">${resort.name}</h3>
            ${resort.nursery_name ? `<p style="font-size:0.85rem; font-weight:700; color:#0284c7; margin-top:2px;"><i class="fa-solid fa-house-chimney-window"></i> ${resort.nursery_name}</p>` : ''}
            <p class="popup-address"><i class="fa-solid fa-location-dot"></i> ${resort.address || ''}</p>
          </div>
          <div class="popup-nursery">
            <strong><i class="fa-solid fa-baby"></i> 託児所・託児室案内:</strong><br>
            ${resort.nursery_info || '託児サービスあり（要事前確認）'}
          </div>
          <div class="popup-actions">
            ${resort.nursery_url ? `
              <a href="${resort.nursery_url}" target="_blank" rel="noopener noreferrer" class="btn-popup btn-accent">
                <i class="fa-solid fa-arrow-up-right-from-square"></i> 託児所公式ページを開く
              </a>
            ` : ''}
            ${resort.surfsnow_url ? `
              <a href="${resort.surfsnow_url}" target="_blank" rel="noopener noreferrer" class="btn-popup btn-primary">
                <i class="fa-solid fa-snowflake"></i> SURF&SNOW で詳細を見る
              </a>
            ` : ''}
            ${resort.official_url && resort.official_url !== resort.nursery_url ? `
              <a href="${resort.official_url}" target="_blank" rel="noopener noreferrer" class="btn-popup btn-secondary">
                <i class="fa-solid fa-globe"></i> スキー場公式サイト
              </a>
            ` : ''}
          </div>
        </div>
      `;

      marker.bindPopup(popupHtml);
      markerClusterGroup.addLayer(marker);
      markersMap.set(resort.id, marker);

      marker.on('click', () => {
        highlightListItem(resort.id);
      });
    });
  }

  // Render Sidebar List
  function renderList(resorts) {
    resortsListElement.innerHTML = '';

    if (resorts.length === 0) {
      resortsListElement.innerHTML = `<li class="resort-card" style="text-align:center; color:#64748b; padding:30px;">該当するスキー場が見つかりませんでした。</li>`;
      filterStatus.textContent = '0件表示中';
      return;
    }

    filterStatus.textContent = `${resorts.length}件表示中`;

    resorts.forEach(resort => {
      const li = document.createElement('li');
      li.className = 'resort-card';
      li.id = `card-${resort.id}`;

      li.innerHTML = `
        <div class="card-top">
          <h4 class="card-title">${resort.name}</h4>
          <span class="pref-badge">${resort.prefecture}</span>
        </div>
        ${resort.nursery_name ? `<p style="font-size:0.8rem; font-weight:700; color:#0284c7; margin-bottom:4px;"><i class="fa-solid fa-house-chimney-window"></i> ${resort.nursery_name}</p>` : ''}
        <p class="card-address"><i class="fa-solid fa-location-dot"></i> ${resort.address || '住所情報'}</p>
        <p class="card-nursery-info"><i class="fa-solid fa-baby"></i> ${resort.nursery_info.replace(/\\n/g, ' ')}</p>
      `;

      li.addEventListener('click', () => {
        focusResort(resort);
      });

      resortsListElement.appendChild(li);
    });
  }

  // Highlight List Item
  function highlightListItem(id) {
    document.querySelectorAll('.resort-card').forEach(c => c.classList.remove('active'));
    const targetCard = document.getElementById(`card-${id}`);
    if (targetCard) {
      targetCard.classList.add('active');
      targetCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  }

  // Focus on Resort (Fly to marker & open popup)
  function focusResort(resort) {
    highlightListItem(resort.id);

    if (resort.lat && resort.lng) {
      map.flyTo([resort.lat, resort.lng], 13, {
        duration: 1.2
      });

      setTimeout(() => {
        const marker = markersMap.get(resort.id);
        if (marker) {
          markerClusterGroup.zoomToShowLayer(marker, () => {
            marker.openPopup();
          });
        }
      }, 500);
    }
  }

  // Filter Logic
  function applyFilters() {
    const searchText = searchInput.value.trim().toLowerCase();
    const selectedPref = prefectureFilter.value;

    filteredResorts = allResorts.filter(r => {
      const matchSearch = !searchText || 
        r.name.toLowerCase().includes(searchText) || 
        (r.nursery_name && r.nursery_name.toLowerCase().includes(searchText)) ||
        r.address.toLowerCase().includes(searchText) ||
        r.nursery_info.toLowerCase().includes(searchText);

      const matchPref = !selectedPref || r.prefecture === selectedPref;

      return matchSearch && matchPref;
    });

    renderList(filteredResorts);
    renderMarkers(filteredResorts);
  }

  // Event Listeners
  searchInput.addEventListener('input', applyFilters);
  prefectureFilter.addEventListener('change', applyFilters);

  // Reset View Button
  resetViewBtn.addEventListener('click', () => {
    map.flyTo([37.5, 138.8], 6.5, { duration: 1.0 });
  });

  // Initial Render
  resortCountBadge.textContent = `掲載: ${allResorts.length} 箇所`;
  filteredResorts = [...allResorts];
  renderList(filteredResorts);
  renderMarkers(filteredResorts);
});
