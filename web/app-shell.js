/* Study Spire Universal App Shell (PWA Auto-Update + Android Back Button + Native Update Checker) */
(function () {
  if (window.__studySpireShellLoaded) return;
  window.__studySpireShellLoaded = true;

  const isCapacitor = !!(window.Capacitor && window.Capacitor.isNativePlatform && window.Capacitor.isNativePlatform());
  const isTauri = !!(window.__TAURI__ || window.__TAURI_INTERNALS__);
  const isNative = isCapacitor || isTauri;

  // Inject minimal obsidian-gold toast styles
  const st = document.createElement('style');
  st.textContent = `
    .ss-shell-toast{
      position:fixed;left:50%;bottom:max(18px,env(safe-area-inset-bottom));transform:translateX(-50%);
      z-index:9999;display:flex;align-items:center;gap:10px;
      padding:9px 14px;border-radius:12px;max-width:min(420px,calc(100vw - 24px));
      background:linear-gradient(135deg,rgba(24,20,34,.96),rgba(12,14,24,.97));
      border:1.5px solid rgba(240,204,122,.72);color:#fff5dc;
      font:700 12.5px/1.4 system-ui,-apple-system,sans-serif;
      box-shadow:0 12px 32px rgba(0,0,0,.78),0 0 22px rgba(232,188,92,.25);
      backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);
      animation:ss-toast-in .22s ease-out both;
    }
    .ss-shell-toast button{
      flex:none;padding:5px 11px;border-radius:8px;border:1px solid #ffe49c;
      background:linear-gradient(120deg,#9c6b20,#d49c3d);color:#fffdf5;
      font:800 12px/1 system-ui,sans-serif;cursor:pointer;white-space:nowrap;
    }
    .ss-shell-toast .ss-x{
      background:transparent;border:none;color:#b8c4d6;padding:2px 6px;font-size:14px;
    }
    @keyframes ss-toast-in{from{opacity:0;transform:translate(-50%,14px)}to{opacity:1;transform:translate(-50%,0)}}
  `;
  document.head.appendChild(st);

  let activeToast = null;
  function showShellToast(text, actionLabel, onAction, autoMs) {
    if (activeToast) { activeToast.remove(); activeToast = null; }
    const el = document.createElement('div');
    el.className = 'ss-shell-toast';
    const span = document.createElement('span');
    span.textContent = text;
    el.appendChild(span);
    if (actionLabel && onAction) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.textContent = actionLabel;
      btn.onclick = () => { el.remove(); activeToast = null; onAction(); };
      el.appendChild(btn);
    }
    const cls = document.createElement('button');
    cls.type = 'button';
    cls.className = 'ss-x';
    cls.textContent = '✕';
    cls.setAttribute('aria-label', '关闭提示');
    cls.onclick = () => { el.remove(); activeToast = null; };
    el.appendChild(cls);
    document.body.appendChild(el);
    activeToast = el;
    if (autoMs > 0) {
      setTimeout(() => { if (activeToast === el) { el.remove(); activeToast = null; } }, autoMs);
    }
  }

  // ==================== 1. PWA SERVICE WORKER & SILENT UPDATE ====================
  let swReg = null;
  let reloading = false;
  if (!isNative && 'serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1')) {
    window.addEventListener('load', () => {
      navigator.serviceWorker.register('./sw.js', { scope: './' }).then((reg) => {
        swReg = reg;
        const promptUpdate = (worker) => {
          if (!worker) return;
          showShellToast('✦ 发现学习尖塔新版本（存档与题库完好保留）', '立即更新', () => {
            worker.postMessage({ type: 'SKIP_WAITING' });
          }, 0);
        };
        if (reg.waiting) promptUpdate(reg.waiting);
        reg.addEventListener('updatefound', () => {
          const nw = reg.installing;
          if (!nw) return;
          nw.addEventListener('statechange', () => {
            if (nw.state === 'installed' && navigator.serviceWorker.controller) {
              promptUpdate(nw);
            }
          });
        });
        // Periodically check for updates every 15 minutes when online
        setInterval(() => { try { reg.update(); } catch (_) {} }, 15 * 60 * 1000);
      }).catch(() => {});

      navigator.serviceWorker.addEventListener('controllerchange', () => {
        if (reloading) return;
        reloading = true;
        window.location.reload();
      });
    });
  }

  // ==================== 2. ANDROID HARDWARE / GESTURE BACK BUTTON ====================
  let lastBackTap = 0;
  function setupAndroidBack() {
    const capApp = window.Capacitor && window.Capacitor.Plugins && window.Capacitor.Plugins.App;
    if (!capApp || typeof capApp.addListener !== 'function') return;
    capApp.addListener('backButton', () => {
      // 1) Close any open modal / drawer / scratchpad first
      const closeSelectors = [
        '#scratchLayer:not([hidden]) #scCloseBtn',
        '#spireConfirm:not([hidden]) .s2-confirm-cancel',
        '.rg-inspect-backdrop .rg-inspect-close',
        '#lightbox:not([hidden]) button',
        '#packModal:not([hidden]) #closePack',
        '#cheatModal:not([hidden]) #closeCheat',
        '#calcModal:not([hidden]) #closeCalc',
        '#blindCalcModal:not([hidden]) #closeBlindCalc',
        '#bondModal:not([hidden]) #closeBond',
        '#resetModal:not([hidden]) #closeReset',
        '#soundpanel:not([hidden]) #closeSound'
      ];
      for (const sel of closeSelectors) {
        const btn = document.querySelector(sel);
        if (btn && btn.offsetParent !== null) { btn.click(); return; }
      }
      // 2) Navigate back inside screens (Character Hall / Mode / Battle / Map)
      const backBtn = document.querySelector('.s2-back, .rg-hud-back, #quit');
      if (backBtn && backBtn.offsetParent !== null) { backBtn.click(); return; }
      // 3) Double-tap to exit on Lobby
      const now = Date.now();
      if (now - lastBackTap < 2000) {
        capApp.exitApp();
      } else {
        lastBackTap = now;
        showShellToast('再按一次返回键退出学习尖塔', null, null, 2000);
      }
    });
  }
  if (isCapacitor) {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', setupAndroidBack, { once: true });
    else setupAndroidBack();
  }

  // ==================== 3. MANUAL & REMOTE UPDATE CHECKER ====================
  async function checkUpdatesManual() {
    if (!isNative && swReg) {
      showShellToast('正在检查云端新版本…', null, null, 2500);
      try {
        await swReg.update();
        if (swReg.waiting) {
          showShellToast('✦ 发现新版本，已下载完成！', '立即刷新', () => {
            swReg.waiting.postMessage({ type: 'SKIP_WAITING' });
          }, 0);
        } else {
          showShellToast('✅ 当前已是最新版本！', null, null, 2400);
        }
      } catch (_) {
        showShellToast('当前离线，本地缓存可正常离线游玩。', null, null, 2600);
      }
      return;
    }

    // Native APK / EXE update check via app-config.json -> GitHub Releases
    try {
      const [localVer, cfg] = await Promise.all([
        fetch('./version.json', { cache: 'no-store' }).then((r) => r.json()).catch(() => ({ version: '0.0.0', tag: '' })),
        fetch('./app-config.json', { cache: 'no-store' }).then((r) => r.json()).catch(() => ({}))
      ]);
      const repo = (cfg && cfg.githubRepo || '').trim();
      if (!repo) {
        showShellToast(`当前版本 ${localVer.tag || localVer.version}（在 app-config.json 填仓库名可开启云端检测）`, null, null, 3500);
        return;
      }
      showShellToast('正在连接 GitHub Releases 检查更新…', null, null, 2500);
      const res = await fetch(`https://api.github.com/repos/${repo}/releases/latest`, { cache: 'no-store' });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const rel = await res.json();
      const latestTag = (rel.tag_name || '').replace(/^v/i, '');
      if (latestTag && latestTag !== localVer.version) {
        const dlUrl = rel.html_url || `https://github.com/${repo}/releases/latest`;
        showShellToast(`✦ 发现新版本 v${latestTag}（当前 v${localVer.version}）`, '去下载覆盖安装', () => {
          window.open(dlUrl, '_blank', 'noopener');
        }, 0);
      } else {
        showShellToast(`✅ 当前已是最新版（v${localVer.version}）`, null, null, 2600);
      }
    } catch (_) {
      showShellToast('暂时无法连接更新服务器，本地离线版不受影响。', null, null, 2800);
    }
  }

  // Inject a clean "检查软件更新" button inside Settings -> 导航 pane
  function mountUpdateButton() {
    const navPane = document.querySelector('.set-pane[data-sp="nav"] .set-grid-2');
    if (!navPane || navPane.querySelector('#ssCheckUpdateBtn')) return;
    const btn = document.createElement('button');
    btn.id = 'ssCheckUpdateBtn';
    btn.className = 'span2';
    btn.type = 'button';
    btn.textContent = isNative ? '🔄 检查软件新版本（GitHub Releases）' : '🔄 检查离线版更新（保留全部存档）';
    btn.onclick = () => checkUpdatesManual();
    navPane.appendChild(btn);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mountUpdateButton, { once: true });
  else mountUpdateButton();
})();
