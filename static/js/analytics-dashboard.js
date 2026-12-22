(function () {
    const dataEl = document.getElementById('analytics-chart-data');
    if (!dataEl) return;

    let payload;
    try {
        payload = JSON.parse(dataEl.textContent);
    } catch (err) {
        return;
    }

    const SVG_NS = 'http://www.w3.org/2000/svg';

    function createSvgEl(tag, attrs) {
        const el = document.createElementNS(SVG_NS, tag);
        if (attrs) {
            Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, String(v)));
        }
        return el;
    }

    // =========================================================================
    // 1. MULTI-SERIES GROWTH & MOMENTUM SVG LINE/AREA CHART
    // =========================================================================
    const tsSvg = document.getElementById('analytics-timeseries-svg');
    const tsTooltip = document.getElementById('analytics-timeseries-tooltip');
    const seriesState = {
        members: true,
        coordinators: true,
        aspirants: true,
        donations: false,
    };

    const SERIES_META = {
        members: { label: 'Comrades', color: '#085C2E', isCurrency: false },
        coordinators: { label: 'Coordinators', color: '#0284C7', isCurrency: false },
        aspirants: { label: 'Aspirants', color: '#C81E25', isCurrency: false },
        donations: { label: 'Donations (KES)', color: '#D97706', isCurrency: true },
    };

    function renderTimeSeries() {
        if (!tsSvg || !payload.timeseries) return;
        const ts = payload.timeseries;
        const labels = ts.labels || [];
        const n = labels.length;
        if (!n) return;

        tsSvg.innerHTML = '';

        const W = 760;
        const H = 245;
        const padL = 44;
        const padR = 16;
        const padT = 18;
        const padB = 30;
        const plotW = W - padL - padR;
        const plotH = H - padT - padB;

        const activeKeys = Object.keys(seriesState).filter((k) => seriesState[k]);
        const keysToScale = activeKeys.length ? activeKeys : ['members'];

        let maxVal = 0;
        keysToScale.forEach((k) => {
            (ts[k] || []).forEach((v) => {
                if (v > maxVal) maxVal = v;
            });
        });
        if (maxVal <= 0) maxVal = 4;

        // Nice ceiling for grid ticks
        const stepPower = Math.pow(10, Math.floor(Math.log10(maxVal)));
        const niceMax = Math.ceil(maxVal / stepPower) * stepPower;

        const defs = createSvgEl('defs');
        keysToScale.forEach((k) => {
            const grad = createSvgEl('linearGradient', {
                id: 'grad-' + k,
                x1: '0', y1: '0', x2: '0', y2: '1',
            });
            grad.appendChild(createSvgEl('stop', {
                offset: '0%',
                'stop-color': SERIES_META[k].color,
                'stop-opacity': '0.22',
            }));
            grad.appendChild(createSvgEl('stop', {
                offset: '100%',
                'stop-color': SERIES_META[k].color,
                'stop-opacity': '0.0',
            }));
            defs.appendChild(grad);
        });
        tsSvg.appendChild(defs);

        // Horizontal gridlines + Y labels
        const ticks = 4;
        for (let i = 0; i <= ticks; i++) {
            const frac = i / ticks;
            const y = padT + plotH - frac * plotH;
            const val = Math.round(niceMax * frac);
            tsSvg.appendChild(createSvgEl('line', {
                x1: padL, y1: y, x2: W - padR, y2: y,
                stroke: 'rgba(148, 163, 184, 0.28)',
                'stroke-dasharray': i === 0 ? 'none' : '3 3',
                'stroke-width': 1,
            }));
            const label = createSvgEl('text', {
                x: padL - 8, y: y + 4,
                'text-anchor': 'end',
                fill: '#64748B',
                'font-size': '10.5',
                'font-weight': '600',
            });
            label.textContent = val >= 1000 ? (val / 1000).toFixed(1).replace(/\.0$/, '') + 'k' : String(val);
            tsSvg.appendChild(label);
        }

        const xAt = (idx) => (n === 1 ? padL + plotW / 2 : padL + (idx / (n - 1)) * plotW);
        const yAt = (val) => padT + plotH - (val / niceMax) * plotH;

        // X-axis labels (max ~7 labels)
        const labelStep = Math.max(1, Math.ceil(n / 7));
        for (let i = 0; i < n; i += labelStep) {
            const tx = createSvgEl('text', {
                x: xAt(i), y: H - 8,
                'text-anchor': 'middle',
                fill: '#64748B',
                'font-size': '10.5',
                'font-weight': '600',
            });
            tx.textContent = labels[i];
            tsSvg.appendChild(tx);
        }

        // Draw series areas + lines
        activeKeys.forEach((k) => {
            const vals = ts[k] || [];
            if (!vals.length) return;
            const pts = vals.map((v, idx) => [xAt(idx), yAt(v)]);
            const lineD = pts.map((p, idx) => `${idx === 0 ? 'M' : 'L'} ${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(' ');
            const areaD = `${lineD} L ${pts[pts.length - 1][0].toFixed(1)} ${(padT + plotH).toFixed(1)} L ${pts[0][0].toFixed(1)} ${(padT + plotH).toFixed(1)} Z`;

            tsSvg.appendChild(createSvgEl('path', {
                d: areaD,
                fill: `url(#grad-${k})`,
            }));
            tsSvg.appendChild(createSvgEl('path', {
                d: lineD,
                fill: 'none',
                stroke: SERIES_META[k].color,
                'stroke-width': 2.5,
                'stroke-linejoin': 'round',
                'stroke-linecap': 'round',
            }));

            // Data dots when series is short or values > 0
            pts.forEach((p, idx) => {
                if (n <= 14 || vals[idx] > 0) {
                    tsSvg.appendChild(createSvgEl('circle', {
                        cx: p[0].toFixed(1),
                        cy: p[1].toFixed(1),
                        r: n <= 14 ? 3.5 : 2.8,
                        fill: SERIES_META[k].color,
                        stroke: '#FFFFFF',
                        'stroke-width': 1.5,
                    }));
                }
            });
        });

        // Crosshair line + interactive hover capture
        const crosshair = createSvgEl('line', {
            x1: padL, y1: padT, x2: padL, y2: padT + plotH,
            stroke: '#085C2E',
            'stroke-width': 1.25,
            'stroke-dasharray': '3 3',
            opacity: '0',
        });
        tsSvg.appendChild(crosshair);

        const hitRect = createSvgEl('rect', {
            x: padL, y: padT, width: plotW, height: plotH,
            fill: 'transparent',
            style: 'cursor: crosshair;',
        });

        hitRect.addEventListener('mousemove', (e) => {
            if (!activeKeys.length) return;
            const rect = tsSvg.getBoundingClientRect();
            const relX = ((e.clientX - rect.left) / rect.width) * W;
            const clamped = Math.max(padL, Math.min(W - padR, relX));
            const idx = n === 1 ? 0 : Math.round(((clamped - padL) / plotW) * (n - 1));
            const cx = xAt(idx);

            crosshair.setAttribute('x1', cx.toFixed(1));
            crosshair.setAttribute('x2', cx.toFixed(1));
            crosshair.setAttribute('opacity', '0.75');

            if (tsTooltip) {
                const lines = [`<strong>${labels[idx]}</strong>`];
                activeKeys.forEach((k) => {
                    const raw = (ts[k] && ts[k][idx]) || 0;
                    const formatted = SERIES_META[k].isCurrency
                        ? 'KES ' + Number(raw).toLocaleString()
                        : Number(raw).toLocaleString();
                    lines.push(
                        `<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;">` +
                        `<span><span style="display:inline-block;width:7px;height:7px;border-radius:99px;background:${SERIES_META[k].color};margin-right:5px;"></span>${SERIES_META[k].label}</span>` +
                        `<strong>${formatted}</strong></div>`
                    );
                });
                tsTooltip.innerHTML = lines.join('');
                tsTooltip.classList.remove('is-hidden');
                const leftPct = (cx / W) * 100;
                tsTooltip.style.left = Math.max(14, Math.min(86, leftPct)) + '%';
                tsTooltip.style.top = '18px';
            }
        });

        hitRect.addEventListener('mouseleave', () => {
            crosshair.setAttribute('opacity', '0');
            if (tsTooltip) tsTooltip.classList.add('is-hidden');
        });

        tsSvg.appendChild(hitRect);
    }

    document.querySelectorAll('.analytics-toggle-btn[data-series]').forEach((btn) => {
        btn.addEventListener('click', () => {
            const key = btn.dataset.series;
            if (!(key in seriesState)) return;
            // Switching between donations (KES) and count metrics keeps Y-axis scale meaningful
            if (key === 'donations') {
                const next = !seriesState.donations;
                seriesState.donations = next;
                if (next) {
                    seriesState.members = false;
                    seriesState.coordinators = false;
                    seriesState.aspirants = false;
                } else {
                    seriesState.members = true;
                }
            } else {
                seriesState.donations = false;
                seriesState[key] = !seriesState[key];
                if (!seriesState.members && !seriesState.coordinators && !seriesState.aspirants) {
                    seriesState[key] = true;
                }
            }
            document.querySelectorAll('.analytics-toggle-btn[data-series]').forEach((b) => {
                b.classList.toggle('is-active', Boolean(seriesState[b.dataset.series]));
            });
            renderTimeSeries();
        });
    });

    renderTimeSeries();

    // =========================================================================
    // 2. SVG DONUT CHARTS (COUNTIES + GENDER)
    // =========================================================================
    function renderDonut(svgId, items, fallbackColor) {
        const svg = document.getElementById(svgId);
        if (!svg || !Array.isArray(items)) return;
        svg.innerHTML = '';

        const total = items.reduce((acc, it) => acc + (it.count || 0), 0);
        const radius = 58;
        const circumference = 2 * Math.PI * radius;

        // Track ring
        svg.appendChild(createSvgEl('circle', {
            cx: 78, cy: 78, r: radius,
            fill: 'none',
            stroke: 'rgba(148, 163, 184, 0.2)',
            'stroke-width': 18,
        }));

        if (!total) {
            svg.appendChild(createSvgEl('circle', {
                cx: 78, cy: 78, r: radius,
                fill: 'none',
                stroke: fallbackColor || '#CBD5E1',
                'stroke-width': 18,
            }));
            return;
        }

        let offset = 0;
        items.forEach((it) => {
            const val = it.count || 0;
            if (!val) return;
            const segLen = (val / total) * circumference;
            const seg = createSvgEl('circle', {
                cx: 78, cy: 78, r: radius,
                fill: 'none',
                stroke: it.color || '#085C2E',
                'stroke-width': 18,
                'stroke-dasharray': `${segLen.toFixed(2)} ${circumference.toFixed(2)}`,
                'stroke-dashoffset': (-offset).toFixed(2),
            });
            const title = createSvgEl('title');
            title.textContent = `${it.label}: ${val} (${it.pct}%)`;
            seg.appendChild(title);
            svg.appendChild(seg);
            offset += segLen;
        });
    }

    renderDonut('analytics-county-donut', payload.county_presence, '#CBD5E1');
    renderDonut('analytics-gender-donut', payload.gender, '#CBD5E1');

    // =========================================================================
    // 3. CARD INTERNAL TABS (DEMOGRAPHICS / WAR CHEST HEALTH)
    // =========================================================================
    document.querySelectorAll('.analytics-tab-btn[data-tab-target]').forEach((btn) => {
        btn.addEventListener('click', () => {
            const group = btn.closest('.analytics-card');
            if (!group) return;
            const targetId = btn.dataset.tabTarget;
            group.querySelectorAll('.analytics-tab-btn').forEach((b) => {
                const active = b === btn;
                b.classList.toggle('is-active', active);
                b.setAttribute('aria-selected', active ? 'true' : 'false');
            });
            group.querySelectorAll('.analytics-tab-panel').forEach((panel) => {
                panel.classList.toggle('is-active', panel.id === targetId);
            });
        });
    });

    // =========================================================================
    // 4. COUNTY INTELLIGENCE TABLE (SEARCH, FILTER, SORT, SHOW ALL)
    // =========================================================================
    const tableBody = document.getElementById('analytics-county-tbody');
    const searchInput = document.getElementById('analytics-county-search');
    const statusFilter = document.getElementById('analytics-county-status-filter');
    const toggleAllBtn = document.getElementById('analytics-county-toggle-all');
    const countLabel = document.getElementById('analytics-county-showing');

    if (tableBody) {
        const allRows = Array.from(tableBody.querySelectorAll('tr'));
        let showAll = false;
        let sortKey = 'members';
        let sortDir = 'desc';

        function rowVal(tr, key) {
            if (key === 'name' || key === 'status' || key === 'code') {
                return (tr.dataset[key] || '').toLowerCase();
            }
            return Number(tr.dataset[key] || 0);
        }

        function refreshTable() {
            const q = (searchInput ? searchInput.value : '').trim().toLowerCase();
            const status = statusFilter ? statusFilter.value : 'all';

            const filtered = allRows.filter((tr) => {
                const matchName = !q || (tr.dataset.name || '').toLowerCase().includes(q) || (tr.dataset.code || '').toLowerCase().includes(q);
                const matchStatus = status === 'all' || tr.dataset.status === status;
                return matchName && matchStatus;
            });

            filtered.sort((a, b) => {
                const va = rowVal(a, sortKey);
                const vb = rowVal(b, sortKey);
                if (va < vb) return sortDir === 'asc' ? -1 : 1;
                if (va > vb) return sortDir === 'asc' ? 1 : -1;
                return 0;
            });

            const limit = showAll || q || status !== 'all' ? filtered.length : 12;
            const visibleSet = new Set(filtered.slice(0, limit));

            allRows.forEach((tr) => {
                tr.style.display = 'none';
            });
            filtered.slice(0, limit).forEach((tr) => {
                tr.style.display = '';
                tableBody.appendChild(tr);
            });

            if (countLabel) {
                countLabel.textContent = `Showing ${visibleSet.size} of ${filtered.length} matching counties`;
            }
            if (toggleAllBtn) {
                toggleAllBtn.style.display = filtered.length <= 12 || q || status !== 'all' ? 'none' : '';
                toggleAllBtn.textContent = showAll ? 'Show top 12' : `Show all ${filtered.length}`;
            }
        }

        if (searchInput) searchInput.addEventListener('input', refreshTable);
        if (statusFilter) statusFilter.addEventListener('change', refreshTable);
        if (toggleAllBtn) {
            toggleAllBtn.addEventListener('click', () => {
                showAll = !showAll;
                refreshTable();
            });
        }

        document.querySelectorAll('.analytics-sort-btn[data-sort]').forEach((btn) => {
            btn.addEventListener('click', () => {
                const key = btn.dataset.sort;
                if (sortKey === key) {
                    sortDir = sortDir === 'asc' ? 'desc' : 'asc';
                } else {
                    sortKey = key;
                    sortDir = key === 'name' || key === 'code' || key === 'status' ? 'asc' : 'desc';
                }
                refreshTable();
            });
        });

        refreshTable();
    }
})();
