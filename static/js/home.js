    document.addEventListener('DOMContentLoaded', function () {
        const welcome = document.getElementById('welcome-modal');
        if (welcome && typeof welcome.showModal === 'function') {
            welcome.querySelector('.ukweli-welcome-close').addEventListener('click', () => welcome.close());
            welcome.addEventListener('click', (event) => {
                if (event.target !== welcome) return;
                const bounds = welcome.getBoundingClientRect();
                if (event.clientX < bounds.left || event.clientX > bounds.right ||
                    event.clientY < bounds.top || event.clientY > bounds.bottom) {
                    welcome.close();
                }
            });
            welcome.addEventListener('close', () => {
                try { localStorage.setItem('ukweli_visited', 'true'); } catch {}
            });
            let visited = false;
            try { visited = localStorage.getItem('ukweli_visited') === 'true'; } catch {}
            if (!visited) welcome.showModal();
        }

        // Logo shake on click
        const logo = document.getElementById('brand-logo');
        if (logo) {
            logo.addEventListener('click', function () {
                // Remove the class if it exists to restart the animation
                logo.classList.remove('shake-active');

                // Trigger reflow to restart css animation
                void logo.offsetWidth;

                // Add the class back
                logo.classList.add('shake-active');
            });
        }

        // Carousel functionality
        const carouselRoot = document.getElementById('belief-carousel');
        const progressBar = document.getElementById('carousel-progress-bar');
        const toggleBtn = document.getElementById('carousel-toggle-btn');
        const pauseIcon = document.getElementById('carousel-icon-pause');
        const playIcon = document.getElementById('carousel-icon-play');

        let currentSlide = 0;
        let slides = [];
        let dots = [];
        let autoRotateTimer = null;
        let leaveCleanupTimer = null;
        let isUserPaused = false;
        let isTouchPaused = false;

        // Get carousel duration from site settings (default to 5500ms, minimum 2000ms)
        const carouselDuration = Number(document.getElementById('home-script').dataset.duration) || 5500;
        const duration = Math.max(Number(carouselDuration) || 5500, 2000);
        const TRANSITION_MS = 850;

        document.documentElement.style.setProperty('--carousel-duration', duration + 'ms');

        function clearAutoRotate() {
            if (autoRotateTimer) {
                clearTimeout(autoRotateTimer);
                autoRotateTimer = null;
            }
        }

        function resetProgressBar() {
            if (!progressBar) return;
            progressBar.classList.remove('is-running');
            void progressBar.offsetWidth;
            if (!isUserPaused && !isTouchPaused && !document.hidden && slides.length > 1) {
                progressBar.classList.add('is-running');
            }
        }

        function scheduleNext() {
            clearAutoRotate();
            if (slides.length <= 1 || isUserPaused || isTouchPaused || document.hidden) {
                return;
            }
            autoRotateTimer = setTimeout(() => {
                showSlide(currentSlide + 1);
            }, duration);
        }

        function updatePauseUI() {
            if (!carouselRoot) return;
            const paused = isUserPaused || isTouchPaused || document.hidden;
            carouselRoot.classList.toggle('is-paused', paused);
            if (pauseIcon && playIcon && toggleBtn) {
                pauseIcon.classList.toggle('hidden', isUserPaused);
                playIcon.classList.toggle('hidden', !isUserPaused);
                toggleBtn.setAttribute('aria-label', isUserPaused ? 'Play slideshow' : 'Pause slideshow');
                toggleBtn.setAttribute('title', isUserPaused ? 'Play slideshow' : 'Pause slideshow');
            }
        }

        function preloadSlideImages() {
            slides.forEach(slide => {
                const img = slide.querySelector('img');
                if (!img || img.dataset.preloaded === 'true') return;
                if (img.decode) {
                    img.decode().catch(() => {});
                }
                img.dataset.preloaded = 'true';
            });
        }

        function showSlide(index, isInit = false) {
            if (slides.length === 0) return;

            const safeIndex = ((index % slides.length) + slides.length) % slides.length;
            const prevSlide = slides[currentSlide];
            const nextSlide = slides[safeIndex];
            if (!nextSlide) return;

            if (leaveCleanupTimer) {
                clearTimeout(leaveCleanupTimer);
                leaveCleanupTimer = null;
            }

            slides.forEach(s => {
                if (s !== nextSlide && s !== prevSlide) {
                    s.classList.remove('is-active', 'is-leaving');
                    s.setAttribute('aria-hidden', 'true');
                }
            });

            if (!isInit && prevSlide && prevSlide !== nextSlide) {
                prevSlide.classList.remove('is-active');
                prevSlide.classList.add('is-leaving');
                prevSlide.setAttribute('aria-hidden', 'true');
                leaveCleanupTimer = setTimeout(() => {
                    prevSlide.classList.remove('is-leaving');
                }, TRANSITION_MS + 50);
            }

            // Restart Ken Burns cleanly on the incoming slide
            nextSlide.classList.remove('is-leaving', 'is-active');
            void nextSlide.offsetWidth;
            nextSlide.classList.add('is-active');
            nextSlide.setAttribute('aria-hidden', 'false');

            dots.forEach((dot, i) => {
                const active = i === safeIndex;
                dot.classList.toggle('is-active', active);
                dot.setAttribute('aria-current', active ? 'true' : 'false');
            });

            currentSlide = safeIndex;
            resetProgressBar();
            scheduleNext();
        }

        function initCarousel() {
            if (!carouselRoot) return;
            slides = Array.from(carouselRoot.querySelectorAll('.carousel-slide')).filter(
                slide => slide.querySelector('img') !== null
            );
            dots = Array.from(carouselRoot.querySelectorAll('.carousel-dot'));

            if (slides.length === 0) return;

            preloadSlideImages();
            updatePauseUI();
            showSlide(0, true);

            if (slides.length <= 1) return;

            // Pause when browser tab is hidden; resume reliably when visible again
            document.addEventListener('visibilitychange', () => {
                updatePauseUI();
                if (document.hidden) {
                    clearAutoRotate();
                } else if (!isUserPaused) {
                    resetProgressBar();
                    scheduleNext();
                }
            });

            // Touch swipe support (mobile/tablet)
            let touchStartX = 0;
            let touchStartY = 0;
            carouselRoot.addEventListener('touchstart', (e) => {
                if (!e.touches || e.touches.length !== 1) return;
                touchStartX = e.touches[0].clientX;
                touchStartY = e.touches[0].clientY;
                isTouchPaused = true;
                clearAutoRotate();
                updatePauseUI();
            }, { passive: true });

            carouselRoot.addEventListener('touchend', (e) => {
                isTouchPaused = false;
                updatePauseUI();
                if (!e.changedTouches || e.changedTouches.length === 0) {
                    scheduleNext();
                    return;
                }
                const dx = e.changedTouches[0].clientX - touchStartX;
                const dy = e.changedTouches[0].clientY - touchStartY;
                if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) {
                    showSlide(currentSlide + (dx < 0 ? 1 : -1));
                } else {
                    resetProgressBar();
                    scheduleNext();
                }
            }, { passive: true });

            // Keyboard Left/Right navigation when carousel is focused
            carouselRoot.addEventListener('keydown', (e) => {
                if (e.key === 'ArrowLeft') {
                    e.preventDefault();
                    showSlide(currentSlide - 1);
                } else if (e.key === 'ArrowRight') {
                    e.preventDefault();
                    showSlide(currentSlide + 1);
                }
            });
        }

        initCarousel();

        // Scroll-triggered entrance + Wind-blown Fabric Physics for the Kenya Flag Ribbon
        const kenyaRibbon = document.getElementById('ukweli-kenya-ribbon');
        if (kenyaRibbon) {
            const bannerEl = kenyaRibbon.closest('.ukweli-believe-banner') || kenyaRibbon;
            const prefersReduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
            let isBannerInView = false;

            if ('IntersectionObserver' in window) {
                const entranceObserver = new IntersectionObserver((entries) => {
                    entries.forEach((entry) => {
                        if (entry.isIntersecting) {
                            kenyaRibbon.classList.add('is-visible');
                            entranceObserver.unobserve(entry.target);
                        }
                    });
                }, { threshold: 0.2 });
                entranceObserver.observe(bannerEl);

                const visibilityObserver = new IntersectionObserver((entries) => {
                    entries.forEach((entry) => {
                        isBannerInView = entry.isIntersecting;
                        if (isBannerInView && !prefersReduced) {
                            startRibbonWind();
                        }
                    });
                }, { rootMargin: '160px 0px' });
                visibilityObserver.observe(bannerEl);
            } else {
                kenyaRibbon.classList.add('is-visible');
                isBannerInView = true;
            }

            // Real-time cloth wave + scroll-driven wind gust physics
            const pBlack = document.getElementById('ukweli-ribbon-black');
            const pWhite1 = document.getElementById('ukweli-ribbon-white1');
            const pRed = document.getElementById('ukweli-ribbon-red');
            const pWhite2 = document.getElementById('ukweli-ribbon-white2');
            const pGreen = document.getElementById('ukweli-ribbon-green');
            const pClip = document.getElementById('ukweli-ribbon-clip-path');
            const pTopEdge = document.getElementById('ukweli-ribbon-top-edge');
            const foldsRect = document.getElementById('ukweli-ribbon-folds');
            const ribbonSvg = document.getElementById('ukweli-kenya-ribbon-svg');

            let rafId = null;
            let phase = 0;
            let lastScrollY = window.scrollY || 0;
            let windGust = 0;       // smoothed gust intensity from scrolling
            let windTarget = 0;     // instantaneous scroll-driven wind impulse
            let windDir = 1;        // +1 scrolling down, -1 scrolling up
            let lastFrameTime = performance.now();

            window.addEventListener('scroll', () => {
                const nowY = window.scrollY || 0;
                const dy = nowY - lastScrollY;
                lastScrollY = nowY;
                if (Math.abs(dy) > 0.5) {
                    windDir = dy >= 0 ? 1 : -1;
                    // Gentle, velvety wind swell when scrolling
                    const impulse = Math.min(Math.abs(dy) * 0.035, 1.25);
                    windTarget = Math.max(windTarget, impulse);
                }
            }, { passive: true });

            // Build smooth cubic-like polyline along N cloth segments
            const SEGMENTS = 12;
            // Cumulative stripe thickness ratios (total width ~142px at right edge, tapering gently toward left)
            const BANDS = [0, 0.255, 0.325, 0.655, 0.725, 1.0];

            function buildBandPath(topPts, botPts) {
                let d = `M${topPts[0][0].toFixed(1)} ${topPts[0][1].toFixed(1)}`;
                for (let i = 1; i < topPts.length; i++) {
                    const prev = topPts[i - 1];
                    const curr = topPts[i];
                    const mx = (prev[0] + curr[0]) * 0.5;
                    const my = (prev[1] + curr[1]) * 0.5;
                    d += ` Q${prev[0].toFixed(1)} ${prev[1].toFixed(1)} ${mx.toFixed(1)} ${my.toFixed(1)}`;
                }
                const lastTop = topPts[topPts.length - 1];
                d += ` L${lastTop[0].toFixed(1)} ${lastTop[1].toFixed(1)}`;
                const lastBot = botPts[botPts.length - 1];
                d += ` L${lastBot[0].toFixed(1)} ${lastBot[1].toFixed(1)}`;
                for (let i = botPts.length - 2; i >= 0; i--) {
                    const next = botPts[i + 1];
                    const curr = botPts[i];
                    const mx = (next[0] + curr[0]) * 0.5;
                    const my = (next[1] + curr[1]) * 0.5;
                    d += ` Q${next[0].toFixed(1)} ${next[1].toFixed(1)} ${mx.toFixed(1)} ${my.toFixed(1)}`;
                }
                d += ` L${botPts[0][0].toFixed(1)} ${botPts[0][1].toFixed(1)} Z`;
                return d;
            }

            function buildStrokePath(pts) {
                let d = `M${pts[0][0].toFixed(1)} ${pts[0][1].toFixed(1)}`;
                for (let i = 1; i < pts.length; i++) {
                    const prev = pts[i - 1];
                    const curr = pts[i];
                    const mx = (prev[0] + curr[0]) * 0.5;
                    const my = (prev[1] + curr[1]) * 0.5;
                    d += ` Q${prev[0].toFixed(1)} ${prev[1].toFixed(1)} ${mx.toFixed(1)} ${my.toFixed(1)}`;
                }
                const last = pts[pts.length - 1];
                d += ` L${last[0].toFixed(1)} ${last[1].toFixed(1)}`;
                return d;
            }

            function renderRibbonFrame(now) {
                if (!isBannerInView || prefersReduced) {
                    rafId = null;
                    return;
                }

                const dt = Math.min((now - lastFrameTime) / 1000, 0.05);
                lastFrameTime = now;

                // Smooth, slow wind swell on scroll & gradual decay back to calm breeze
                windGust += (windTarget - windGust) * Math.min(1, dt * 2.4);
                windTarget *= Math.pow(0.42, dt);

                // Slow, steady, consistent wave tempo (~8.7s per calm cycle)
                const speed = 0.72 + windGust * 0.9;
                phase += dt * speed;

                // Compute 6 edge curves (top of black -> bottom of green)
                const curves = [[], [], [], [], [], []];

                for (let i = 0; i <= SEGMENTS; i++) {
                    // u = 0 at left tail, u = 1 at right anchor edge
                    const u = i / SEGMENTS;
                    // Tail flows more freely than the anchored right edge
                    const flutterWeight = Math.pow(1 - u, 1.25) * 0.85 + 0.15;

                    // Base diagonal S-drape of the ribbon
                    const baseX = 24 + u * 522;
                    const sCurve = Math.sin(u * Math.PI * 1.15 - 0.35) * 18;
                    const baseTopY = 236 * Math.pow(1 - u, 1.38) + 12 + sCurve * (1 - u * 0.45);

                    // Slow, consistent primary silk billow + subtle secondary ripple
                    const primaryWave = Math.sin(u * 4.2 + phase) * (5.2 + windGust * 4.8) * flutterWeight;
                    const secondaryRipple = Math.sin(u * 6.4 + phase * 1.1) * (1.1 + windGust * 1.4) * flutterWeight;
                    // Gentle wind lift when scrolling down
                    const gustLiftY = -windGust * windDir * 4.2 * flutterWeight;
                    const gustSweepX = -windGust * 3.5 * flutterWeight;

                    const topX = baseX + gustSweepX;
                    const topY = baseTopY + primaryWave + secondaryRipple + gustLiftY;

                    // Cloth width breathes smoothly with the silk fold
                    const foldBreath = Math.cos(u * 4.2 + phase) * (2.2 + windGust * 2.0) * flutterWeight;
                    const bandThickness = (108 + u * 36) + foldBreath;
                    const diagSkewX = (1 - u) * 96;

                    for (let b = 0; b < BANDS.length; b++) {
                        const r = BANDS[b];
                        const widthLag = Math.sin(u * 4.2 + phase - r * 0.45) * (1.8 + windGust * 1.6) * flutterWeight * r;
                        curves[b].push([
                            topX + diagSkewX * r,
                            topY + bandThickness * r + widthLag
                        ]);
                    }
                }

                if (pBlack) pBlack.setAttribute('d', buildBandPath(curves[0], curves[1]));
                if (pWhite1) pWhite1.setAttribute('d', buildBandPath(curves[1], curves[2]));
                if (pRed) pRed.setAttribute('d', buildBandPath(curves[2], curves[3]));
                if (pWhite2) pWhite2.setAttribute('d', buildBandPath(curves[3], curves[4]));
                if (pGreen) pGreen.setAttribute('d', buildBandPath(curves[4], curves[5]));
                if (pClip) pClip.setAttribute('d', buildBandPath(curves[0], curves[5]));
                if (pTopEdge) pTopEdge.setAttribute('d', buildStrokePath(curves[0]));

                // Seamless endless fold lighting roll (exact 260px repeat period = zero jump)
                if (foldsRect) {
                    const foldShift = -((phase * 41.38) % 260);
                    foldsRect.setAttribute('transform', `translate(${foldShift.toFixed(1)}, 0)`);
                }

                // Gentle whole-fabric billow tilt on scroll
                if (ribbonSvg) {
                    const skew = (-windGust * windDir * 1.0).toFixed(2);
                    const lift = (-windGust * 1.8).toFixed(1);
                    ribbonSvg.style.transform = `translate3d(0, ${lift}px, 0) skewY(${skew}deg)`;
                }

                rafId = requestAnimationFrame(renderRibbonFrame);
            }

            function startRibbonWind() {
                if (!rafId && !prefersReduced) {
                    lastFrameTime = performance.now();
                    rafId = requestAnimationFrame(renderRibbonFrame);
                }
            }
        }

        // Global controls
        window.changeSlide = function (direction) {
            if (slides.length === 0) return;
            showSlide(currentSlide + direction);
        };

        window.goToSlide = function (index) {
            if (slides.length === 0) return;
            showSlide(index);
        };

        window.toggleCarouselAutoplay = function () {
            isUserPaused = !isUserPaused;
            updatePauseUI();
            if (isUserPaused) {
                clearAutoRotate();
            } else {
                resetProgressBar();
                scheduleNext();
            }
        };
    });

    function playHomeVideo() {
        const overlay = document.getElementById('video-overlay');
        const player = document.getElementById('video-player');

        if (overlay && player) {
            overlay.classList.add('hidden');
            player.classList.remove('hidden');

            // Handle Iframe Autoplay
            const iframe = player.querySelector('iframe');
            if (iframe && iframe.dataset.src) {
                // Check if url already has params
                const char = iframe.dataset.src.includes('?') ? '&' : '?';
                iframe.src = iframe.dataset.src + char + "autoplay=1";
            }

            // Handle Native Video Play
            const vid = player.querySelector('video');
            if (vid) vid.play();
        }
    }



window.addEventListener("storage", event => {
    const home = document.querySelector("[data-home-order]");
    if (event.key === "ukweli.homeOrder" && event.newValue && home && home.dataset.homeOrder !== event.newValue) {
        location.reload();
    }
});
