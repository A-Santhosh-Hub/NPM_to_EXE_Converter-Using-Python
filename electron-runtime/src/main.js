'use strict';
/**
 * Electron Main Process — Full Feature Runtime
 * NPM -> EXE Converter
 * Developed By Santhosh A
 *
 * Supports: internet, fetch/XHR, media, video, audio,
 * localStorage, IndexedDB, drag & drop, clipboard,
 * file dialogs, fullscreen, and all web APIs.
 */

const {
  app, BrowserWindow, shell, ipcMain,
  dialog, clipboard, Menu, screen, session
} = require('electron');
const path = require('path');
const fs   = require('fs');
const url  = require('url');

// App metadata — injected by Python build pipeline
const APP_NAME    = '__APP_NAME__';
const APP_VERSION = '__APP_VERSION__';

// ── GPU / performance flags ───────────────────────────────────────
app.commandLine.appendSwitch('enable-gpu-rasterization');
app.commandLine.appendSwitch('enable-zero-copy');
app.commandLine.appendSwitch('enable-accelerated-video-decode');
app.commandLine.appendSwitch('enable-accelerated-mjpeg-decode');
// Allow mixed content (http inside https and vice versa)
app.commandLine.appendSwitch('allow-running-insecure-content');
// Ignore certificate errors (self-signed certs, dev APIs, etc.)
app.commandLine.appendSwitch('ignore-certificate-errors');
app.commandLine.appendSwitch('ignore-ssl-errors');
// Allow all CORS — makes fetch/XHR work to any domain
app.commandLine.appendSwitch('disable-web-security');
// Media codec support
app.commandLine.appendSwitch('enable-features', 'VaapiVideoDecoder,VaapiVideoEncoder');
app.commandLine.appendSwitch('autoplay-policy', 'no-user-gesture-required');

let mainWindow = null;

// ── Find the webapp folder ────────────────────────────────────────
function getWebappPath() {
  const candidates = [
    path.join(app.getAppPath(), 'webapp'),
    path.join(__dirname, '..', 'webapp'),
    path.join(process.resourcesPath || '', 'webapp'),
    path.join(process.resourcesPath || '', 'app', 'webapp'),
    path.join(process.resourcesPath || '', 'app.asar', 'webapp'),
  ];
  for (const p of candidates) {
    try {
      if (fs.existsSync(p)) return p;
    } catch (_) {}
  }
  return path.join(__dirname, '..', 'webapp');
}

// ── Find index.html inside webapp ────────────────────────────────
function findIndexFile(webappDir) {
  const candidates = [
    'index.html',
    'index.htm',
    'public/index.html',
    'dist/index.html',
    'build/index.html',
  ];
  for (const rel of candidates) {
    const full = path.join(webappDir, rel);
    try {
      if (fs.existsSync(full)) return full;
    } catch (_) {}
  }
  // Search one level deep
  try {
    for (const entry of fs.readdirSync(webappDir, { withFileTypes: true })) {
      if (entry.isDirectory()) {
        const sub = path.join(webappDir, entry.name, 'index.html');
        if (fs.existsSync(sub)) return sub;
      }
      if (entry.name === 'index.html' || entry.name === 'index.htm') {
        return path.join(webappDir, entry.name);
      }
    }
  } catch (_) {}
  return null;
}

// ── Create main window ───────────────────────────────────────────
function createWindow() {
  const { width, height } = screen.getPrimaryDisplay().workAreaSize;

  mainWindow = new BrowserWindow({
    width:           Math.min(1400, width),
    height:          Math.min(900, height),
    minWidth:        600,
    minHeight:       400,
    title:           APP_NAME,
    backgroundColor: '#000000',
    show:            false,
    frame:           true,
    autoHideMenuBar: false,
    webPreferences: {
      // ── Security settings ──────────────────────────────────────
      preload:                  path.join(__dirname, '..', 'preload', 'preload.js'),
      contextIsolation:         true,
      nodeIntegration:          false,
      nodeIntegrationInWorker:  false,
      sandbox:                  false,

      // ── The key settings that restore app features ─────────────
      webSecurity:                  false,  // allows cross-origin fetch/XHR/iframe
      allowRunningInsecureContent:  true,   // allows http:// resources in app
      experimentalFeatures:         true,   // enables newer web APIs

      // ── Media & storage ────────────────────────────────────────
      webviewTag:    false,
      plugins:       true,   // enables PDF viewer, media plugins

      // ── Permissions ────────────────────────────────────────────
      // granted via session.setPermissionRequestHandler below
    }
  });

  // ── Grant ALL permission requests ───────────────────────────────
  // This is what makes camera, microphone, notifications,
  // geolocation, media autoplay, etc. all work.
  mainWindow.webContents.session.setPermissionRequestHandler(
    (webContents, permission, callback) => {
      // Grant everything — the app is a trusted local package
      callback(true);
    }
  );

  // Also handle permission checks (for APIs that query permission state)
  mainWindow.webContents.session.setPermissionCheckHandler(
    (webContents, permission) => {
      return true; // always granted
    }
  );

  // ── Remove all Content-Security-Policy headers ──────────────────
  // CSP blocks inline scripts, eval(), external resources.
  // For a packaged desktop app we don't need CSP.
  mainWindow.webContents.session.webRequest.onHeadersReceived(
    (details, callback) => {
      const headers = { ...details.responseHeaders };
      // Remove any CSP headers that would block app functionality
      delete headers['content-security-policy'];
      delete headers['Content-Security-Policy'];
      delete headers['x-frame-options'];
      delete headers['X-Frame-Options'];
      callback({ responseHeaders: headers });
    }
  );

  // ── CORS: allow all origins for all requests ─────────────────────
  mainWindow.webContents.session.webRequest.onBeforeSendHeaders(
    (details, callback) => {
      const headers = details.requestHeaders;
      headers['Origin']  = headers['Origin']  || '*';
      callback({ requestHeaders: headers });
    }
  );

  buildMenu();

  // ── Load the app ─────────────────────────────────────────────────
  const webappPath = getWebappPath();
  const indexFile  = findIndexFile(webappPath);

  if (indexFile) {
    const fileUrl = url.pathToFileURL(indexFile).toString();
    mainWindow.loadURL(fileUrl);
  } else {
    mainWindow.loadURL(
      'data:text/html,<body style="background:#111;color:#fff;font-family:sans-serif;' +
      'display:grid;place-items:center;height:100vh;margin:0">' +
      '<div><h2>index.html not found</h2>' +
      '<p>webapp/ folder path: ' + webappPath + '</p></div></body>'
    );
  }

  mainWindow.once('ready-to-show', () => {
    mainWindow.show();
    mainWindow.focus();
  });

  // ── Navigation: allow ALL http/https inside the app window ───────
  // This is critical — the old code was blocking all internet navigation.
  mainWindow.webContents.on('will-navigate', (event, navUrl) => {
    // Only intercept plain external links that should open in browser
    // Let ALL app internal navigation (fetch, XHR, SPA routing) through
    const isFile = navUrl.startsWith('file://');
    const isData = navUrl.startsWith('data:');
    const isBlob = navUrl.startsWith('blob:');

    if (isFile || isData || isBlob) return; // always allow

    // If it's an http/https URL, allow it to load INSIDE the app window
    // Only send to system browser if it's clearly an external standalone link
    // (opened via window.open or <a target="_blank">)
  });

  // window.open() and <a target="_blank"> → open in system browser
  mainWindow.webContents.setWindowOpenHandler(({ url: targetUrl }) => {
    if (targetUrl.startsWith('http://') || targetUrl.startsWith('https://')) {
      shell.openExternal(targetUrl);
    }
    return { action: 'deny' };
  });

  mainWindow.on('closed', () => { mainWindow = null; });
}

// ── Menu ─────────────────────────────────────────────────────────
function buildMenu() {
  const template = [
    {
      label: 'File',
      submenu: [
        { label: 'Reload',       accelerator: 'CmdOrCtrl+R',       click: () => mainWindow?.webContents.reload() },
        { label: 'Force Reload', accelerator: 'CmdOrCtrl+Shift+R', click: () => mainWindow?.webContents.reloadIgnoringCache() },
        { type: 'separator' },
        { label: 'Quit',         accelerator: 'Alt+F4', role: 'quit' },
      ]
    },
    {
      label: 'View',
      submenu: [
        { label: 'Zoom In',          accelerator: 'CmdOrCtrl+=', click: () => adjustZoom(0.1) },
        { label: 'Zoom Out',         accelerator: 'CmdOrCtrl+-', click: () => adjustZoom(-0.1) },
        { label: 'Reset Zoom',       accelerator: 'CmdOrCtrl+0', click: () => mainWindow?.webContents.setZoomLevel(0) },
        { type: 'separator' },
        { label: 'Toggle Fullscreen', accelerator: 'F11', click: () => mainWindow?.setFullScreen(!mainWindow.isFullScreen()) },
      ]
    },
    {
      label: 'Tools',
      submenu: [
        { label: 'Dev Tools (Debug)', accelerator: 'F12', click: () => mainWindow?.webContents.toggleDevTools() },
        { label: 'Copy Current URL',  click: () => clipboard.writeText(mainWindow?.webContents.getURL() || '') },
      ]
    },
    {
      label: 'About',
      click: () => {
        dialog.showMessageBox(mainWindow, {
          type:    'info',
          title:   'About ' + APP_NAME,
          message: APP_NAME + ' v' + APP_VERSION,
          detail:  'Built with Electron\nNPM to EXE Converter\n\nDeveloped By Santhosh A\nhttps://a-santhosh-hub.github.io/in/',
          buttons: ['OK']
        });
      }
    }
  ];
  Menu.setApplicationMenu(Menu.buildFromTemplate(template));
}

function adjustZoom(delta) {
  if (!mainWindow) return;
  mainWindow.webContents.setZoomLevel(mainWindow.webContents.getZoomLevel() + delta);
}

// ── IPC handlers ─────────────────────────────────────────────────
ipcMain.handle('app:info', () => ({
  name: APP_NAME, version: APP_VERSION,
  platform: process.platform, arch: process.arch
}));

ipcMain.handle('app:open-url', (_, target) => {
  if (typeof target === 'string' && (target.startsWith('http://') || target.startsWith('https://'))) {
    shell.openExternal(target);
    return { ok: true };
  }
  return { ok: false };
});

ipcMain.handle('clipboard:write', (_, text) => { clipboard.writeText(String(text)); return { ok: true }; });
ipcMain.handle('clipboard:read',  ()         => ({ ok: true, text: clipboard.readText() }));

ipcMain.handle('dialog:open-file', async (_, opts) => dialog.showOpenDialog(mainWindow, opts || {}));
ipcMain.handle('dialog:save-file', async (_, opts) => dialog.showSaveDialog(mainWindow, opts || {}));

ipcMain.handle('window:fullscreen', (_, flag) => {
  mainWindow?.setFullScreen(flag === undefined ? !mainWindow.isFullScreen() : !!flag);
});
ipcMain.handle('window:minimize', () => mainWindow?.minimize());
ipcMain.handle('window:maximize', () => {
  mainWindow?.isMaximized() ? mainWindow.unmaximize() : mainWindow?.maximize();
});

// ── App lifecycle ─────────────────────────────────────────────────
app.whenReady().then(() => {
  createWindow();
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});

// Single instance lock
const gotLock = app.requestSingleInstanceLock();
if (!gotLock) {
  app.quit();
} else {
  app.on('second-instance', () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.focus();
    }
  });
}
