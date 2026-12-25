"""Modern Locket-themed UI templates for User Portal and Admin Dashboard."""
from __future__ import annotations

PORTAL_HTML = r"""<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>Locket DNS · Cổng Tải Hồ Sơ</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Fredoka:wght@600;700&family=Plus+Jakarta+Sans:wght@500;600;700;800&family=JetBrains+Mono:wght@600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-top: #ffd966;
            --bg-mid: #fff6d9;
            --bg-bot: #fffdf7;
            --card: rgba(255, 255, 255, 0.9);
            --border: rgba(180, 128, 24, 0.16);
            --gold: #ffb300;
            --gold-deep: #b86b00;
            --coral: #ff6b8b;
            --orange: #ff9838;
            --ok: #16a34a;
            --err: #e11d48;
            --text: #241908;
            --muted: #786956;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
        body {
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
            background: linear-gradient(180deg, var(--bg-top) 0%, var(--bg-mid) 36%, var(--bg-bot) 100%);
            color: var(--text);
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            padding: 22px 16px 40px;
            position: relative;
            overflow-x: hidden;
        }

        /* ===== SPLASH LOADING SCREEN ===== */
        #splash {
            position: fixed;
            inset: 0;
            z-index: 9999;
            background: radial-gradient(circle at 50% 42%, #fffdf5 0%, #fff4cc 52%, #ffd75e 100%);
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            transition: opacity 0.55s ease, visibility 0.55s ease;
        }
        #splash.done {
            opacity: 0;
            visibility: hidden;
            pointer-events: none;
        }
        .splash-logo-wrap {
            display: flex;
            flex-direction: column;
            align-items: center;
            animation: splashPop 0.7s cubic-bezier(.22, 1, .36, 1) both;
        }
        @keyframes splashPop {
            from { opacity: 0; transform: scale(0.82) translateY(14px); }
            to { opacity: 1; transform: scale(1) translateY(0); }
        }
        .splash-icon {
            width: 96px;
            height: 96px;
            border-radius: 26px;
            background: linear-gradient(145deg, #ffc82c, #ffa600);
            border: 5px solid #ffffff;
            box-shadow: 0 18px 40px rgba(217, 138, 0, 0.28), 0 4px 12px rgba(0, 0, 0, 0.06);
            display: grid;
            place-items: center;
            transform: rotate(-6deg);
            animation: floatIcon 2.4s ease-in-out infinite;
            margin-bottom: 18px;
        }
        @keyframes floatIcon {
            0%, 100% { transform: rotate(-6deg) translateY(0); }
            50% { transform: rotate(-3deg) translateY(-7px); }
        }
        .splash-wordmark {
            font-family: 'Fredoka', 'Plus Jakarta Sans', sans-serif;
            font-size: 44px;
            font-weight: 700;
            color: #241908;
            letter-spacing: -0.02em;
            line-height: 1;
        }
        .splash-progress-wrap {
            position: absolute;
            bottom: 110px;
            width: min(240px, 72vw);
            text-align: center;
        }
        .splash-bar {
            width: 100%;
            height: 6px;
            border-radius: 999px;
            background: rgba(180, 128, 24, 0.16);
            overflow: hidden;
            margin-bottom: 10px;
        }
        .splash-fill {
            height: 100%;
            width: 0%;
            border-radius: 999px;
            background: linear-gradient(90deg, #ff9900, #ffd04d);
            transition: width 0.08s linear;
        }
        .splash-pct {
            font-size: 13px;
            font-weight: 700;
            color: #7c6b53;
        }

        /* ===== FALLING LOCKET ICONS BACKGROUND ===== */
        #fallingBg {
            position: fixed;
            inset: 0;
            z-index: 0;
            overflow: hidden;
            pointer-events: none;
        }
        .fall-icon {
            position: absolute;
            top: -90px;
            border-radius: 24%;
            display: grid;
            place-items: center;
            box-shadow: 0 10px 24px rgba(130, 86, 12, 0.15);
            will-change: transform, opacity;
            animation-name: fallDown;
            animation-timing-function: linear;
            animation-iteration-count: infinite;
        }
        @keyframes fallDown {
            0% {
                transform: translate3d(0, -100px, 0) rotate(var(--rot-start));
                opacity: 0;
            }
            8% { opacity: var(--op); }
            88% { opacity: var(--op); }
            100% {
                transform: translate3d(var(--drift), 115vh, 0) rotate(var(--rot-end));
                opacity: 0;
            }
        }

        /* ===== MAIN LIGHT PORTAL ===== */
        .shell {
            position: relative;
            z-index: 2;
            width: 100%;
            max-width: 430px;
        }
        .top-nav {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 16px;
            padding: 0 4px;
        }
        .brand {
            display: flex;
            align-items: center;
            gap: 10px;
            font-family: 'Fredoka', 'Plus Jakarta Sans', sans-serif;
            font-weight: 700;
            font-size: 20px;
            color: #241908;
        }
        .brand-icon {
            width: 38px;
            height: 38px;
            border-radius: 12px;
            background: linear-gradient(145deg, #ffc933, #ff9d00);
            border: 2.5px solid #fff;
            display: grid;
            place-items: center;
            box-shadow: 0 6px 16px rgba(230, 145, 0, 0.28);
            transform: rotate(-5deg);
        }
        .status-pill {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 6px 12px;
            border-radius: 999px;
            background: rgba(255, 255, 255, 0.82);
            border: 1px solid rgba(22, 163, 74, 0.28);
            color: #15803d;
            font-size: 11.5px;
            font-weight: 800;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.04);
        }
        .dot {
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: #22c55e;
            box-shadow: 0 0 8px rgba(34, 197, 94, 0.7);
            animation: pulse 2s infinite;
        }
        @keyframes pulse {
            0%, 100% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.45; transform: scale(0.85); }
        }
        .card {
            background: var(--card);
            backdrop-filter: blur(18px);
            -webkit-backdrop-filter: blur(18px);
            border: 1.5px solid rgba(255, 255, 255, 0.9);
            border-radius: 28px;
            padding: 26px 22px 24px;
            box-shadow: 0 22px 50px rgba(168, 118, 22, 0.14), 0 4px 14px rgba(0, 0, 0, 0.04);
        }
        .hero {
            text-align: center;
            margin-bottom: 22px;
        }
        .gold-chip {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 6px 13px;
            border-radius: 999px;
            background: #fff5d6;
            border: 1px solid rgba(245, 158, 11, 0.35);
            color: #a16207;
            font-size: 12px;
            font-weight: 800;
            margin-bottom: 12px;
        }
        h1 {
            font-family: 'Fredoka', 'Plus Jakarta Sans', sans-serif;
            font-size: 25px;
            font-weight: 700;
            letter-spacing: -0.02em;
            line-height: 1.2;
            margin-bottom: 8px;
            color: #241908;
        }
        .sub {
            font-size: 13.5px;
            color: var(--muted);
            line-height: 1.55;
        }
        .field-label {
            display: block;
            font-size: 13px;
            font-weight: 800;
            color: #3a2a14;
            margin-bottom: 8px;
        }
        .input-box {
            display: flex;
            align-items: center;
            background: #ffffff;
            border: 1.5px solid rgba(180, 128, 24, 0.24);
            border-radius: 16px;
            padding: 0 14px;
            transition: border-color 0.2s, box-shadow 0.2s;
        }
        .input-box:focus-within {
            border-color: #ff9838;
            box-shadow: 0 0 0 4px rgba(255, 166, 0, 0.16);
        }
        .prefix {
            color: #e08600;
            font-family: 'JetBrains Mono', monospace;
            font-weight: 700;
            font-size: 16px;
            margin-right: 6px;
        }
        input[type="text"] {
            flex: 1;
            background: transparent;
            border: none;
            outline: none;
            color: #241908;
            font-size: 15px;
            font-weight: 700;
            padding: 14px 4px;
            font-family: inherit;
        }
        input::placeholder { color: #b4a796; font-weight: 500; }
        .btn-gold {
            width: 100%;
            margin-top: 14px;
            padding: 15px 18px;
            border: none;
            border-radius: 16px;
            background: linear-gradient(135deg, #ff6b8b 0%, #ff9a44 100%);
            color: #ffffff;
            font-size: 15.5px;
            font-weight: 800;
            font-family: inherit;
            cursor: pointer;
            box-shadow: 0 12px 24px rgba(255, 107, 139, 0.3);
            transition: transform 0.12s, box-shadow 0.2s, opacity 0.2s;
        }
        .btn-gold:hover { box-shadow: 0 14px 28px rgba(255, 107, 139, 0.4); }
        .btn-gold:active { transform: scale(0.985); }
        .btn-gold:disabled { opacity: 0.65; cursor: wait; }

        .result {
            margin-top: 18px;
            border-radius: 20px;
            padding: 16px;
            display: none;
            animation: slideUp 0.25s ease-out;
        }
        @keyframes slideUp {
            from { opacity: 0; transform: translateY(8px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .result.ok {
            display: block;
            background: #fff8f8;
            border: 1.5px solid rgba(22, 163, 74, 0.28);
        }
        .result.warn {
            display: block;
            background: #fffbeb;
            border: 1.5px solid rgba(245, 158, 11, 0.38);
            color: #92400e;
            font-size: 13.5px;
            line-height: 1.55;
        }
        .result.err {
            display: block;
            background: #fff1f2;
            border: 1.5px solid rgba(225, 29, 72, 0.28);
            color: #9f1239;
            font-size: 13.5px;
            line-height: 1.55;
        }
        .profile-row {
            display: flex;
            align-items: center;
            gap: 13px;
            margin-bottom: 14px;
            padding-bottom: 14px;
            border-bottom: 1px solid rgba(180, 128, 24, 0.12);
        }
        .avatar-ring {
            width: 58px;
            height: 58px;
            border-radius: 18px;
            padding: 2.5px;
            background: linear-gradient(135deg, #ffd04d, #ff7a59);
            flex-shrink: 0;
        }
        .avatar-img {
            width: 100%;
            height: 100%;
            border-radius: 15px;
            object-fit: cover;
            display: block;
            background: #fff5d6;
        }
        .avatar-fallback {
            width: 100%;
            height: 100%;
            border-radius: 15px;
            background: #fff5d6;
            color: #b86b00;
            font-weight: 800;
            font-size: 20px;
            display: grid;
            place-items: center;
        }
        .profile-meta { flex: 1; min-width: 0; }
        .profile-name {
            font-size: 16px;
            font-weight: 800;
            color: #241908;
            display: flex;
            align-items: center;
            gap: 7px;
            flex-wrap: wrap;
        }
        .profile-handle {
            font-size: 12.5px;
            color: var(--muted);
            font-family: 'JetBrains Mono', monospace;
            margin-top: 2px;
        }
        .mini-badge {
            font-size: 10px;
            font-weight: 800;
            padding: 3px 8px;
            border-radius: 999px;
            letter-spacing: 0.04em;
            text-transform: uppercase;
        }
        .mini-ok { background: #dcfce7; color: #15803d; }
        .mini-warn { background: #fef3c7; color: #b45309; }
        .mini-err { background: #ffe4e6; color: #be123c; }

        .stats-row {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 8px;
            margin-bottom: 14px;
        }
        .stat-pill {
            background: #ffffff;
            border: 1px solid rgba(180, 128, 24, 0.14);
            border-radius: 12px;
            padding: 9px 11px;
        }
        .stat-pill span { display: block; font-size: 11px; color: var(--muted); margin-bottom: 2px; }
        .stat-pill strong { font-size: 13px; color: #241908; font-family: 'JetBrains Mono', monospace; }

        .btn-dl {
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
            width: 100%;
            text-decoration: none;
            padding: 14px 16px;
            border-radius: 14px;
            background: linear-gradient(135deg, #22c55e, #16a34a);
            color: #fff;
            font-weight: 800;
            font-size: 14.5px;
            box-shadow: 0 10px 22px rgba(22, 163, 74, 0.25);
        }
        .btn-tg {
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
            width: 100%;
            margin-top: 12px;
            text-decoration: none;
            padding: 13px 16px;
            border-radius: 13px;
            background: linear-gradient(135deg, #38bdf8, #2563eb);
            color: #fff;
            font-weight: 800;
            font-size: 14px;
            box-shadow: 0 10px 20px rgba(37, 99, 235, 0.24);
        }

        .guide {
            margin-top: 20px;
            padding-top: 16px;
            border-top: 1px solid var(--border);
        }
        .guide-title {
            font-size: 12.5px;
            font-weight: 800;
            color: #3a2a14;
            margin-bottom: 10px;
        }
        .step {
            display: flex;
            align-items: flex-start;
            gap: 10px;
            margin-bottom: 8px;
            font-size: 12.5px;
            color: var(--muted);
            line-height: 1.5;
        }
        .step-num {
            flex-shrink: 0;
            width: 20px;
            height: 20px;
            border-radius: 50%;
            background: #fff1c2;
            color: #b86b00;
            font-weight: 800;
            font-size: 11px;
            display: grid;
            place-items: center;
            margin-top: 1px;
        }
        .step b { color: #241908; }

        .footer {
            margin-top: 16px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0 6px;
            font-size: 12px;
            color: #8a7962;
        }
        .footer a {
            color: #786956;
            text-decoration: none;
            font-weight: 700;
        }
        .footer a:hover { color: #d97706; }

        .float-tg {
            position: fixed;
            right: 16px;
            bottom: 18px;
            z-index: 20;
            width: 52px;
            height: 52px;
            border-radius: 50%;
            background: linear-gradient(135deg, #38bdf8, #2563eb);
            color: #fff;
            text-decoration: none;
            display: grid;
            place-items: center;
            font-size: 22px;
            box-shadow: 0 10px 24px rgba(37, 99, 235, 0.35);
            border: 3px solid #fff;
        }
    </style>
</head>
<body>
    <!-- Splash Screen lúc mới vào web -->
    <div id="splash">
        <div class="splash-logo-wrap">
            <div class="splash-icon">
                <svg width="46" height="46" viewBox="0 0 24 24" fill="#a85a00">
                    <path d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z"/>
                </svg>
            </div>
            <div class="splash-wordmark">Locket</div>
        </div>
        <div class="splash-progress-wrap">
            <div class="splash-bar"><div id="splashFill" class="splash-fill"></div></div>
            <div id="splashPct" class="splash-pct">Đang tải 0%</div>
        </div>
    </div>

    <!-- Nền động với các logo Locket rơi xuống -->
    <div id="fallingBg" aria-hidden="true"></div>

    <div class="shell">
        <div class="top-nav">
            <div class="brand">
                <div class="brand-icon">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="#9a5000">
                        <path d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z"/>
                    </svg>
                </div>
                <span>Locket DNS</span>
            </div>
            <div class="status-pill"><span class="dot"></span> Online</div>
        </div>

        <div class="card">
            <div class="hero">
                <div class="gold-chip">💛 Locket DNS · 1 Thiết Bị</div>
                <h1>Kiểm Tra &amp; Tải DNS</h1>
                <p class="sub">Nhập tài khoản hoặc link Locket của bạn để kiểm tra và tải hồ sơ cấu hình <b>.mobileconfig</b>.</p>
            </div>

            <form id="checkForm" autocomplete="off">
                <label class="field-label" for="usernameInput">Nhập tài khoản Locket của bạn:</label>
                <div class="input-box">
                    <span class="prefix">@</span>
                    <input type="text" id="usernameInput" name="username" placeholder="Nhập username hoặc link..." required>
                </div>
                <button type="submit" id="checkBtn" class="btn-gold">Kiểm tra tài khoản</button>
            </form>

            <div id="resultBox" class="result" aria-live="polite"></div>

            <div class="guide">
                <div class="guide-title">Hướng dẫn cài nhanh trên iPhone (dùng Safari):</div>
                <div class="step"><span class="step-num">1</span><div>Nhập username hoặc dán link Locket rồi bấm <b>Kiểm tra tài khoản</b>.</div></div>
                <div class="step"><span class="step-num">2</span><div>Bấm <b>Tải Hồ Sơ DNS</b> → chọn <b>Cho phép (Allow)</b>.</div></div>
                <div class="step"><span class="step-num">3</span><div>Mở <b>Cài đặt → Đã tải về hồ sơ → Cài đặt</b> để hoàn tất.</div></div>
            </div>
        </div>

        <div class="footer">
            <span>Locket DNS Gateway</span>
            <a href="/admin">Admin Panel →</a>
        </div>
    </div>

    <a class="float-tg" href="https://t.me/iloveyouabcxyz" target="_blank" rel="noopener" title="Liên hệ Admin Telegram @iloveyouabcxyz">✈️</a>

    <script>
        // 1. Splash screen loading animation (0% -> 100%)
        (function initSplash() {
            const splash = document.getElementById('splash');
            const fill = document.getElementById('splashFill');
            const pctEl = document.getElementById('splashPct');
            let p = 0;
            const timer = setInterval(() => {
                p += Math.floor(Math.random() * 14) + 8;
                if (p >= 100) {
                    p = 100;
                    clearInterval(timer);
                    fill.style.width = '100%';
                    pctEl.textContent = 'Đang tải 100%';
                    setTimeout(() => splash.classList.add('done'), 260);
                } else {
                    fill.style.width = p + '%';
                    pctEl.textContent = 'Đang tải ' + p + '%';
                }
            }, 95);
        })();

        // 2. Nền động với nhiều kiểu logo Locket rơi xuống
        (function initFallingIcons() {
            const container = document.getElementById('fallingBg');
            const styles = [
                { bg: 'linear-gradient(145deg,#ffd54f,#ffb300)', heart: '#9a5400', border: '#fff' },
                { bg: 'linear-gradient(145deg,#7dd3fc,#38bdf8)', heart: '#0c4a6e', border: '#e0f2fe' },
                { bg: 'linear-gradient(145deg,#c084fc,#6366f1)', heart: '#f5f3ff', border: '#ede9fe' },
                { bg: 'linear-gradient(145deg,#18181b,#09090b)', heart: '#fbbf24', border: '#fbbf24' },
                { bg: 'linear-gradient(145deg,#f472b6,#ec4899)', heart: '#fff1f2', border: '#fce7f3' },
                { bg: 'linear-gradient(145deg,#ef4444,#dc2626)', heart: '#fef08a', border: '#fee2e2' },
                { bg: 'linear-gradient(145deg,#86efac,#22c55e)', heart: '#14532d', border: '#dcfce7' },
                { bg: 'linear-gradient(145deg,#ffffff,#f3f4f6)', heart: '#111827', border: '#e5e7eb' },
                { bg: 'linear-gradient(145deg,#a855f7,#7e22ce)', heart: '#f0abfc', border: '#f3e8ff' },
                { bg: 'linear-gradient(145deg,#fde047,#f97316)', heart: '#ffffff', border: '#fffbeb' }
            ];
            const heartSvg = (color) =>
                '<svg width="54%" height="54%" viewBox="0 0 24 24" fill="' + color + '">' +
                '<path d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z"/></svg>';

            const count = window.innerWidth < 500 ? 16 : 24;
            for (let i = 0; i < count; i++) {
                const st = styles[i % styles.length];
                const el = document.createElement('div');
                el.className = 'fall-icon';
                const size = 40 + Math.floor(Math.random() * 22);
                const left = Math.random() * 94;
                const dur = 9 + Math.random() * 10;
                const delay = -Math.random() * dur;
                const rotStart = Math.floor(Math.random() * 40 - 20) + 'deg';
                const rotEnd = Math.floor(Math.random() * 90 - 45) + 'deg';
                const drift = Math.floor(Math.random() * 60 - 30) + 'px';
                const op = (0.38 + Math.random() * 0.28).toFixed(2);

                el.style.width = size + 'px';
                el.style.height = size + 'px';
                el.style.left = left + '%';
                el.style.background = st.bg;
                el.style.border = '2.5px solid ' + st.border;
                el.style.animationDuration = dur + 's';
                el.style.animationDelay = delay + 's';
                el.style.setProperty('--rot-start', rotStart);
                el.style.setProperty('--rot-end', rotEnd);
                el.style.setProperty('--drift', drift);
                el.style.setProperty('--op', op);
                el.innerHTML = heartSvg(st.heart);
                container.appendChild(el);
            }
        })();

        // 3. Kiểm tra tài khoản & tải DNS
        const form = document.getElementById('checkForm');
        const input = document.getElementById('usernameInput');
        const btn = document.getElementById('checkBtn');
        const box = document.getElementById('resultBox');

        function esc(s) {
            return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
        }

        function renderProfileHeader(data, badgeHtml) {
            const lk = data.locket || {};
            const name = lk.display_name || data.label || data.username || '';
            const handle = data.username || '';
            const fallbackTxt = (lk.initials || handle.replace(/^@/, '').slice(0, 2) || 'LK').toUpperCase();
            const avatarHtml = lk.avatar
                ? '<img class="avatar-img" src="' + esc(lk.avatar) + '" alt="Avatar" referrerpolicy="no-referrer">'
                : '<div class="avatar-fallback">' + esc(fallbackTxt) + '</div>';
            return (
                '<div class="profile-row">' +
                    '<div class="avatar-ring">' + avatarHtml + '</div>' +
                    '<div class="profile-meta">' +
                        '<div class="profile-name">' + esc(name) + ' ' + badgeHtml + '</div>' +
                        '<div class="profile-handle">' + esc(handle) + (lk.exists ? ' · Đã đăng ký Locket ✓' : '') + '</div>' +
                    '</div>' +
                '</div>'
            );
        }

        function extractUsername(raw) {
            let val = String(raw || '').trim();
            const m = val.match(/(?:https?:\/\/)?(?:www\.)?locket\.(?:cam|camera)\/([^/?#\s]+)/i);
            if (m && m[1]) val = m[1];
            return val.replace(/^@+/, '').trim();
        }

        form.addEventListener('submit', async function (e) {
            e.preventDefault();
            const username = extractUsername(input.value);
            if (!username) return;
            input.value = username;

            btn.disabled = true;
            btn.textContent = 'Đang kiểm tra tài khoản...';
            box.className = 'result';
            box.innerHTML = '';

            try {
                const res = await fetch('/api/check-user?username=' + encodeURIComponent(username), { cache: 'no-store' });
                const data = await res.json();

                if (data.ok) {
                    const limitText = data.max_devices === 0
                        ? (data.used + ' / ∞')
                        : (data.used + ' / ' + data.max_devices + ' máy');
                    const expText = data.expires_at ? data.expires_at.slice(0, 10) : 'Vĩnh viễn';

                    box.className = 'result ok';
                    box.innerHTML =
                        renderProfileHeader(data, '<span class="mini-badge mini-ok">DNS ACTIVE</span>') +
                        '<div class="stats-row">' +
                            '<div class="stat-pill"><span>Lượt thiết bị</span><strong>' + esc(limitText) + '</strong></div>' +
                            '<div class="stat-pill"><span>Chế độ DNS</span><strong>' + esc(data.mode.toUpperCase()) + '</strong></div>' +
                            '<div class="stat-pill"><span>Thời hạn</span><strong>' + esc(expText) + '</strong></div>' +
                            '<div class="stat-pill"><span>Trạng thái</span><strong>Sẵn sàng (1 máy)</strong></div>' +
                        '</div>' +
                        '<a class="btn-dl" href="' + esc(data.download_url) + '">⬇️ Tải Hồ Sơ DNS (.mobileconfig)</a>' +
                        '<div style="font-size:11.5px;color:#786956;text-align:center;margin-top:9px;">⚠️ Lưu ý: Mỗi tài khoản chỉ tải được 1 lần duy nhất cho 1 thiết bị.</div>';
                } else if (data.code === 'limit_reached') {
                    const tgUrl = data.admin_telegram || 'https://t.me/iloveyouabcxyz';
                    const tgHandle = data.admin_handle || '@iloveyouabcxyz';
                    box.className = 'result err';
                    box.innerHTML =
                        (data.username ? renderProfileHeader(data, '<span class="mini-badge mini-err">ĐÃ CÀI 1 THIẾT BỊ</span>') : '') +
                        '<div>🔒 ' + esc(data.message || 'DNS này chỉ cho duy nhất trên 1 thiết bị. Nếu cần hỗ trợ hãy liên hệ Admin Telegram: @iloveyouabcxyz') + '</div>' +
                        '<a class="btn-tg" href="' + esc(tgUrl) + '" target="_blank" rel="noopener">✈️ Liên hệ Admin Telegram (' + esc(tgHandle) + ')</a>';
                } else if (data.locket && data.locket.exists) {
                    box.className = 'result warn';
                    box.innerHTML =
                        renderProfileHeader(data, '<span class="mini-badge mini-warn">CHƯA CẤP DNS</span>') +
                        '<div>⚠️ ' + esc(data.message || 'Tài khoản Locket hợp lệ nhưng chưa được cấp quyền DNS trên máy chủ.') + '</div>' +
                        '<a class="btn-tg" href="https://t.me/iloveyouabcxyz" target="_blank" rel="noopener">✈️ Liên hệ Admin Telegram (@iloveyouabcxyz)</a>';
                } else {
                    box.className = 'result err';
                    box.innerHTML = '⚠️ ' + esc(data.message || 'Không tìm thấy tài khoản trên Locket.');
                }
            } catch (err) {
                box.className = 'result err';
                box.innerHTML = '⚠️ Lỗi kết nối tới máy chủ. Vui lòng thử lại sau.';
            } finally {
                btn.disabled = false;
                btn.textContent = 'Kiểm tra tài khoản';
            }
        });
    </script>
</body>
</html>
"""

ADMIN_HTML = """<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>Admin · Locket DNS</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg: #070709;
            --card: #12131a;
            --card-2: #191b25;
            --border: rgba(255, 255, 255, 0.09);
            --gold: #ffb800;
            --ok: #22c55e;
            --err: #fb7185;
            --text: #f8fafc;
            --muted: #9ca3af;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
        body {
            font-family: 'Plus Jakarta Sans', -apple-system, sans-serif;
            background: var(--bg);
            color: var(--text);
            min-height: 100vh;
            padding: 18px 14px 64px;
        }
        .wrap { max-width: 760px; margin: 0 auto; }
        .topbar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 10px;
            margin-bottom: 18px;
        }
        .brand {
            display: flex;
            align-items: center;
            gap: 10px;
            font-size: 17px;
            font-weight: 800;
        }
        .brand-dot {
            width: 34px; height: 34px; border-radius: 11px;
            background: linear-gradient(145deg, #ffd04d, #ff9500);
            color: #09090b; display: grid; place-items: center; font-size: 17px;
        }
        .nav-actions { display: flex; gap: 8px; }
        .nav-btn {
            text-decoration: none;
            color: #e5e7eb;
            background: var(--card);
            border: 1px solid var(--border);
            padding: 8px 12px;
            border-radius: 11px;
            font-size: 12.5px;
            font-weight: 700;
            cursor: pointer;
            font-family: inherit;
        }
        .nav-btn:hover { border-color: var(--gold); }
        .card {
            background: var(--card);
            border: 1px solid var(--border);
            border-radius: 22px;
            padding: 20px 18px;
            margin-bottom: 16px;
        }
        .login-box { max-width: 390px; margin: 72px auto; text-align: center; }
        .login-box h1 { font-size: 22px; margin-bottom: 8px; }
        .muted { color: var(--muted); font-size: 12.5px; line-height: 1.5; }

        .stats-bar {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 10px;
            margin-bottom: 16px;
        }
        .stat-pill {
            background: var(--card);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 13px 12px;
            text-align: center;
        }
        .stat-pill .num { font-size: 22px; font-weight: 800; color: #fff; }
        .stat-pill .lbl { font-size: 11px; color: var(--muted); font-weight: 600; margin-top: 2px; }

        .section-title { font-size: 16px; font-weight: 800; margin-bottom: 4px; }
        .field { margin-top: 12px; }
        .field-row {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 10px;
            margin-top: 12px;
        }
        label {
            display: block;
            font-size: 12px;
            font-weight: 700;
            color: #d1d5db;
            margin-bottom: 6px;
        }
        input, select {
            width: 100%;
            background: #090a0f;
            color: #fff;
            border: 1.5px solid rgba(255, 255, 255, 0.11);
            border-radius: 13px;
            padding: 12px 13px;
            font-size: 14px;
            font-family: inherit;
            outline: none;
        }
        input:focus, select:focus { border-color: var(--gold); }
        input::placeholder { color: #52525b; }
        .hint { font-size: 11.5px; color: var(--muted); margin-top: 5px; }

        .btn-gold {
            width: 100%;
            margin-top: 16px;
            background: linear-gradient(135deg, #ffd04d, #ff9500);
            color: #09090b;
            border: none;
            border-radius: 14px;
            padding: 13px 18px;
            font-weight: 800;
            font-size: 14.5px;
            cursor: pointer;
            font-family: inherit;
        }
        .btn-gold:active { transform: scale(0.99); }

        .tabs {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 8px;
            margin-bottom: 14px;
        }
        .tab-btn {
            background: var(--card);
            color: var(--muted);
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 12px 10px;
            font-size: 13.5px;
            font-weight: 700;
            cursor: pointer;
            font-family: inherit;
        }
        .tab-btn.active {
            background: rgba(255, 184, 0, 0.14);
            border-color: rgba(255, 184, 0, 0.5);
            color: #ffd56b;
        }

        .search-row {
            display: flex;
            gap: 8px;
            margin-bottom: 14px;
        }
        .user-item {
            background: var(--card-2);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 14px;
            margin-bottom: 10px;
        }
        .user-head {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 8px;
            margin-bottom: 8px;
        }
        .user-name { font-size: 15.5px; font-weight: 800; color: #fff; }
        .pill {
            display: inline-block;
            padding: 3px 9px;
            border-radius: 999px;
            font-size: 11px;
            font-weight: 800;
        }
        .pill-ok { background: rgba(34, 197, 94, 0.16); color: #86efac; }
        .pill-err { background: rgba(251, 113, 133, 0.16); color: #fda4af; }
        .pill-gold { background: rgba(255, 184, 0, 0.16); color: #ffd56b; }

        .user-meta {
            font-size: 12px;
            color: var(--muted);
            line-height: 1.6;
            margin-bottom: 11px;
            word-break: break-all;
        }
        .user-meta code {
            font-family: 'JetBrains Mono', monospace;
            font-size: 11.5px;
            color: #fcd34d;
            background: #0b0c12;
            padding: 2px 6px;
            border-radius: 6px;
        }
        .btn-row {
            display: flex;
            flex-wrap: wrap;
            gap: 7px;
        }
        .btn-sm {
            background: #10121a;
            color: #e5e7eb;
            border: 1px solid rgba(255, 255, 255, 0.11);
            border-radius: 10px;
            padding: 8px 11px;
            font-size: 12px;
            font-weight: 700;
            cursor: pointer;
            font-family: inherit;
        }
        .btn-sm:hover { border-color: var(--gold); }
        .btn-reset { background: rgba(56, 189, 248, 0.12); color: #7dd3fc; border-color: rgba(56, 189, 248, 0.35); }
        .btn-danger { background: rgba(251, 113, 133, 0.12); color: #fda4af; border-color: rgba(251, 113, 133, 0.35); }

        .log-item {
            background: var(--card-2);
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 12px 14px;
            margin-bottom: 9px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 10px;
            flex-wrap: wrap;
        }
        .banner {
            background: rgba(255, 184, 0, 0.08);
            border: 1px solid rgba(255, 184, 0, 0.28);
            color: #fde68a;
            border-radius: 14px;
            padding: 11px 14px;
            font-size: 12px;
            line-height: 1.5;
            margin-bottom: 14px;
            display: none;
        }
        .toast {
            position: fixed;
            bottom: 20px;
            left: 50%;
            transform: translateX(-50%);
            background: #181a24;
            border: 1px solid rgba(255, 184, 0, 0.45);
            color: #fff;
            padding: 11px 18px;
            border-radius: 14px;
            font-size: 13px;
            font-weight: 700;
            box-shadow: 0 16px 36px rgba(0, 0, 0, 0.6);
            display: none;
            z-index: 99;
            white-space: nowrap;
        }
        .hidden { display: none !important; }
    </style>
</head>
<body>
<div class="wrap">
    <div id="loginView" class="card login-box">
        <div style="font-size:38px;margin-bottom:10px;">💛</div>
        <h1>Locket DNS Admin</h1>
        <p class="muted" style="margin-bottom:18px;">Đăng nhập để thêm username, gắn link DNS và xem ai đã tải.</p>
        <form id="loginForm">
            <input type="password" id="loginPassword" placeholder="Nhập mật khẩu quản trị..." required autofocus style="margin-bottom:12px;">
            <button type="submit" class="btn-gold" style="margin-top:0;">Đăng nhập</button>
        </form>
        <p id="loginErr" class="muted" style="color:#fda4af;margin-top:12px;"></p>
    </div>

    <div id="dashboardView" class="hidden">
        <div class="topbar">
            <div class="brand">
                <div class="brand-dot">💛</div>
                <span>Admin DNS</span>
            </div>
            <div class="nav-actions">
                <a class="nav-btn" href="/">← Trang Tải</a>
                <button class="nav-btn" onclick="exportJson()">📋 Copy JSON</button>
                <button class="nav-btn" onclick="logout()">Thoát</button>
            </div>
        </div>

        <div id="kvBanner" class="banner">
            ⚠️ Đang lưu tạm (<code>/tmp</code>). Để lưu vĩnh viễn trên Vercel, gắn <b>Upstash Redis</b> miễn phí ở mục Storage hoặc bấm <b>Copy JSON</b> lưu vào <code>USERS_JSON</code>.
        </div>

        <div class="stats-bar">
            <div class="stat-pill">
                <div class="num" id="statUsers">0</div>
                <div class="lbl">Người dùng</div>
            </div>
            <div class="stat-pill">
                <div class="num" id="statDownloads">0</div>
                <div class="lbl">Lượt đã tải</div>
            </div>
            <div class="stat-pill">
                <div class="num" id="statStorage" style="font-size:15px;padding-top:5px;">—</div>
                <div class="lbl">Lưu trữ</div>
            </div>
            <div class="stat-pill">
                <div class="num" id="statSigned" style="font-size:15px;padding-top:5px;">—</div>
                <div class="lbl">Ký số Verified</div>
            </div>
        </div>

        <div class="card">
            <div class="section-title">➕ Thêm Người Dùng &amp; Link DNS</div>
            <p class="muted">Nhập username hoặc dán link Locket, kèm link DNS riêng nếu muốn.</p>
            <form id="createForm">
                <div class="field">
                    <label for="newUsername">Username hoặc Link Locket *</label>
                    <input type="text" id="newUsername" placeholder="vd: tnguyen hoặc https://locket.cam/tnguyen" required>
                </div>
                <div class="field">
                    <label for="newCustomUrl">Link tải DNS riêng (tùy chọn)</label>
                    <input type="url" id="newCustomUrl" placeholder="https://... (để trống = tự tạo DNS của web)">
                    <div class="hint">Nếu dán link DNS riêng vào đây, khi người dùng tải sẽ chuyển tới link này và vẫn khóa 1 lượt tải.</div>
                </div>
                <div class="field-row">
                    <div>
                        <label for="newMax">Giới hạn thiết bị</label>
                        <input type="number" id="newMax" min="0" value="1">
                    </div>
                    <div>
                        <label for="newExpire">Hạn dùng (ngày, 0 = ∞)</label>
                        <input type="number" id="newExpire" min="0" value="0">
                    </div>
                </div>
                <div class="field">
                    <label for="newLabel">Ghi chú (tùy chọn)</label>
                    <input type="text" id="newLabel" placeholder="vd: Khách VIP / Nhóm A">
                </div>
                <button type="submit" class="btn-gold">➕ Thêm &amp; Cấp Quyền Tải DNS</button>
            </form>
        </div>

        <div class="tabs">
            <button class="tab-btn active" id="tabUsersBtn" onclick="switchTab('users')">👥 Người dùng (<span id="tabUsersCount">0</span>)</button>
            <button class="tab-btn" id="tabLogsBtn" onclick="switchTab('logs')">📥 Đã tải DNS (<span id="tabLogsCount">0</span>)</button>
        </div>

        <div id="tabUsers" class="card">
            <div class="search-row">
                <input type="text" id="searchInput" placeholder="🔍 Tìm @username hoặc ghi chú..." oninput="renderUsers()">
                <button class="nav-btn" onclick="loadDashboard()" style="white-space:nowrap;">🔄 Tải lại</button>
            </div>
            <div id="usersList"></div>
        </div>

        <div id="tabLogs" class="card hidden">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
                <span class="muted">Lịch sử tải DNS mới nhất (giờ VN)</span>
                <button class="nav-btn" onclick="loadDashboard()">🔄 Tải lại</button>
            </div>
            <div id="logsList"></div>
        </div>
    </div>
</div>
<div id="toast" class="toast"></div>

<script>
let STATE = { tokens: {}, downloads: [], persistent: false };

function esc(s) {
    return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}
function showToast(msg) {
    const t = document.getElementById('toast');
    t.textContent = msg;
    t.style.display = 'block';
    clearTimeout(window._tt);
    window._tt = setTimeout(() => { t.style.display = 'none'; }, 2400);
}
function fmtTime(iso) {
    if (!iso) return '—';
    try { return new Date(iso).toLocaleString('vi-VN', { timeZone: 'Asia/Ho_Chi_Minh' }); }
    catch { return iso; }
}
function switchTab(name) {
    document.getElementById('tabUsers').classList.toggle('hidden', name !== 'users');
    document.getElementById('tabLogs').classList.toggle('hidden', name !== 'logs');
    document.getElementById('tabUsersBtn').classList.toggle('active', name === 'users');
    document.getElementById('tabLogsBtn').classList.toggle('active', name === 'logs');
}

async function api(path, body) {
    try {
        const opts = body ? {
            method: 'POST',
            credentials: 'same-origin',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body)
        } : { cache: 'no-store', credentials: 'same-origin' };
        const res = await fetch(path, opts);
        const data = await res.json().catch(() => ({}));
        return { status: res.status, data };
    } catch (err) {
        return { status: 0, data: { ok: false, message: 'Lỗi mạng, thử lại nhé.' } };
    }
}

async function loadDashboard() {
    const { status, data } = await api('/api/admin/state');
    if (status === 401) {
        document.getElementById('loginView').classList.remove('hidden');
        document.getElementById('dashboardView').classList.add('hidden');
        return;
    }
    STATE = data;
    document.getElementById('loginView').classList.add('hidden');
    document.getElementById('dashboardView').classList.remove('hidden');

    const list = Object.values(STATE.tokens || {});
    let totalDownloads = 0;
    list.forEach(u => { totalDownloads += Number(u.download_count || 0); });

    document.getElementById('statUsers').textContent = list.length;
    document.getElementById('statDownloads').textContent = totalDownloads;
    document.getElementById('statStorage').textContent = STATE.persistent ? 'Redis ✓' : 'Tạm (/tmp)';
    document.getElementById('statSigned').textContent = STATE.signed ? 'Đã ký ✓' : 'Chưa ký';
    document.getElementById('kvBanner').style.display = STATE.persistent ? 'none' : 'block';
    document.getElementById('tabUsersCount').textContent = list.length;
    document.getElementById('tabLogsCount').textContent = (STATE.downloads || []).length;

    renderUsers();
    renderLogs();
}

function renderUsers() {
    const q = (document.getElementById('searchInput').value || '').trim().toLowerCase().replace(/^@+/, '');
    const wrap = document.getElementById('usersList');
    const items = Object.values(STATE.tokens || {}).reverse().filter(u => {
        if (!q) return true;
        return String(u.username || '').toLowerCase().includes(q)
            || String(u.label || '').toLowerCase().includes(q)
            || String(u.custom_url || '').toLowerCase().includes(q);
    });

    if (!items.length) {
        wrap.innerHTML = '<div class="muted" style="text-align:center;padding:24px;">Chưa có người dùng nào.</div>';
        return;
    }

    wrap.innerHTML = items.map(u => {
        const used = Math.max((u.devices || []).length, Number(u.download_count || 0) > 0 && Number(u.max_devices || 1) === 1 ? 1 : 0);
        const maxD = Number(u.max_devices ?? 1);
        const locked = !u.active || (maxD > 0 && used >= maxD);
        const badge = !u.active
            ? '<span class="pill pill-err">Đang khóa</span>'
            : (maxD > 0 && used >= maxD
                ? '<span class="pill pill-err">Đã tải (' + used + '/' + maxD + ')</span>'
                : '<span class="pill pill-ok">Sẵn sàng (' + used + '/' + (maxD === 0 ? '∞' : maxD) + ')</span>');
        const dlUrl = location.origin + '/download?token=' + encodeURIComponent(u.token) + '&server=' + (u.server || 1);
        const linkInfo = u.custom_url
            ? '🔗 Link riêng: <code>' + esc(u.custom_url) + '</code>'
            : '🛡️ DNS mặc định của server';
        return `
            <div class="user-item">
                <div class="user-head">
                    <div class="user-name">@${esc(u.username || '—')}</div>
                    ${badge}
                </div>
                <div class="user-meta">
                    ${u.label && u.label !== ('@' + u.username) ? '📝 ' + esc(u.label) + '<br>' : ''}
                    ${linkInfo}<br>
                    ⏱️ Hạn: ${u.expires_at ? esc(u.expires_at.slice(0, 10)) : 'Vĩnh viễn'} · Lượt tải: <b>${Number(u.download_count || 0)}</b>
                </div>
                <div class="btn-row">
                    <button type="button" class="btn-sm" data-act="copy" data-token="${esc(u.token)}">📋 Copy Link</button>
                    <button type="button" class="btn-sm" data-act="link" data-token="${esc(u.token)}">🔗 Sửa Link</button>
                    <button type="button" class="btn-sm" data-act="limit" data-token="${esc(u.token)}">✏️ Giới hạn</button>
                    <button type="button" class="btn-sm btn-reset" data-act="reset" data-token="${esc(u.token)}">↺ Reset lượt</button>
                    <button type="button" class="btn-sm" data-act="toggle" data-token="${esc(u.token)}">${u.active ? '🔒 Khóa' : '🔓 Mở'}</button>
                    <button type="button" class="btn-sm btn-danger" data-act="delete" data-token="${esc(u.token)}">🗑️ Xóa</button>
                </div>
            </div>`;
    }).join('');
}

document.getElementById('usersList').addEventListener('click', function (e) {
    const btn = e.target.closest('button[data-act]');
    if (!btn) return;
    const act = btn.getAttribute('data-act');
    const tk = btn.getAttribute('data-token') || '';
    const u = (STATE.tokens || {})[tk];
    if (!u) return;

    if (act === 'copy') {
        const dlUrl = location.origin + '/download?token=' + encodeURIComponent(u.token) + '&server=' + (u.server || 1);
        copyText(dlUrl);
    } else if (act === 'link') {
        editLink(tk, u.custom_url || '');
    } else if (act === 'limit') {
        changeLimit(tk, Number(u.max_devices ?? 1));
    } else if (act === 'reset') {
        userAction('reset', tk);
    } else if (act === 'toggle') {
        userAction('toggle', tk);
    } else if (act === 'delete') {
        if (confirm('Xóa tài khoản @' + (u.username || tk) + '?')) {
            userAction('delete', tk);
        }
    }
});

function renderLogs() {
    const wrap = document.getElementById('logsList');
    const logs = STATE.downloads || [];
    if (!logs.length) {
        wrap.innerHTML = '<div class="muted" style="text-align:center;padding:24px;">Chưa có ai tải hồ sơ DNS.</div>';
        return;
    }
    const statusMap = {
        success: '<span class="pill pill-ok">Tải thành công</span>',
        re_download: '<span class="pill pill-gold">Tải lại</span>',
        limit_reached: '<span class="pill pill-err">Chặn (đã tải 1 máy)</span>',
        disabled: '<span class="pill pill-err">Chặn (đang khóa)</span>',
        expired: '<span class="pill pill-err">Chặn (hết hạn)</span>',
    };
    wrap.innerHTML = logs.map(l => `
        <div class="log-item">
            <div>
                <div style="font-weight:800;font-size:14px;">${esc(l.username)} <span class="muted">· ${esc(l.device)}</span></div>
                <div class="muted" style="margin-top:2px;">${esc(fmtTime(l.time))} · IP: ${esc(l.ip)}</div>
            </div>
            <div>${statusMap[l.status] || esc(l.status)}</div>
        </div>
    `).join('');
}

document.getElementById('loginForm').addEventListener('submit', async e => {
    e.preventDefault();
    const password = document.getElementById('loginPassword').value;
    const { status, data } = await api('/api/admin/login', { password });
    if (status === 200 && data.ok) {
        document.getElementById('loginErr').textContent = '';
        await loadDashboard();
    } else {
        document.getElementById('loginErr').textContent = data.message || 'Sai mật khẩu.';
    }
});

document.getElementById('createForm').addEventListener('submit', async e => {
    e.preventDefault();
    const { status, data } = await api('/api/admin/users', {
        action: 'create',
        username: document.getElementById('newUsername').value,
        custom_url: document.getElementById('newCustomUrl').value,
        label: document.getElementById('newLabel').value,
        max_devices: Number(document.getElementById('newMax').value || 1),
        mode: 'split',
        expire_days: Number(document.getElementById('newExpire').value || 0),
    });
    if (status === 200 && data.ok) {
        document.getElementById('newUsername').value = '';
        document.getElementById('newCustomUrl').value = '';
        document.getElementById('newLabel').value = '';
        showToast('✅ Đã thêm @' + data.record.username);
        await loadDashboard();
    } else {
        showToast('⚠️ ' + (data.message || 'Lỗi tạo tài khoản'));
    }
});

async function userAction(action, token, extra = {}) {
    const { status, data } = await api('/api/admin/users', Object.assign({ action, token }, extra));
    if (status === 200 && data.ok) {
        showToast('✅ Đã cập nhật');
        await loadDashboard();
    } else {
        showToast('⚠️ ' + (data.message || 'Thao tác thất bại'));
    }
}

function editLink(token, current) {
    const val = prompt('Nhập Link tải DNS riêng (để trống để dùng DNS mặc định của web):', current);
    if (val === null) return;
    userAction('update_link', token, { custom_url: val.trim() });
}

function changeLimit(token, current) {
    const val = prompt('Nhập số thiết bị tối đa (1 = khóa 1 máy, 0 = không giới hạn):', String(current));
    if (val === null) return;
    const num = Math.max(0, parseInt(val, 10) || 0);
    userAction('update_limit', token, { max_devices: num });
}

function copyText(txt) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(txt).then(() => showToast('📋 Đã copy!')).catch(() => {
            window.prompt('Sao chép nội dung bên dưới:', txt);
        });
    } else {
        window.prompt('Sao chép nội dung bên dưới:', txt);
    }
}

function exportJson() {
    const out = JSON.stringify({ tokens: STATE.tokens || {} }, null, 2);
    copyText(out);
}

async function logout() {
    await api('/api/admin/logout', {});
    location.reload();
}

loadDashboard();
</script>
</body>
</html>
"""
