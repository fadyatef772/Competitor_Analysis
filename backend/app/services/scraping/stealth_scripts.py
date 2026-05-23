"""
JavaScript payloads injected into Playwright browser pages.

All constants are multi-line JS strings consumed by:
  - page.add_init_script(STEALTH_JS)          — browser fingerprint hardening
  - page.evaluate(EXTRACT_PROFILE_DATA_JS)    — Instagram profile data
  - page.evaluate(EXTRACT_POST_DATA_JS)       — single post data
  - page.evaluate(SCROLL_AND_EXTRACT_COMMENTS_JS) — paginated comment extraction
  - page.evaluate(EXTRACT_HASHTAG_POSTS_JS)   — hashtag page posts
  - page.evaluate(HUMAN_MOUSE_MOVE_JS, args)  — bezier mouse movement
  - page.evaluate(CLOSE_COOKIE_DIALOG_JS)     — dismiss consent dialogs

No classes — module-level constants only.
"""

# ---------------------------------------------------------------------------
# 1. STEALTH_JS
# Full anti-detection fingerprint hardening.  Must be injected BEFORE page
# navigation via: await page.add_init_script(STEALTH_JS)
# ---------------------------------------------------------------------------

STEALTH_JS = """
(function () {
  'use strict';

  // ── navigator.webdriver ──────────────────────────────────────────────────
  Object.defineProperty(navigator, 'webdriver', {
    get: () => undefined,
    configurable: true,
  });

  // ── navigator.plugins ────────────────────────────────────────────────────
  const makePlugin = (name, filename, description, mimeTypes) => {
    const plugin = Object.create(Plugin.prototype);
    Object.defineProperties(plugin, {
      name:        { value: name,        enumerable: true },
      filename:    { value: filename,    enumerable: true },
      description: { value: description, enumerable: true },
      length:      { value: mimeTypes.length, enumerable: true },
    });
    mimeTypes.forEach((mt, i) => {
      const mime = Object.create(MimeType.prototype);
      Object.defineProperties(mime, {
        type:          { value: mt.type,        enumerable: true },
        description:   { value: mt.description, enumerable: true },
        suffixes:      { value: mt.suffixes,    enumerable: true },
        enabledPlugin: { value: plugin,         enumerable: true },
      });
      Object.defineProperty(plugin, i,       { value: mime, enumerable: true });
      Object.defineProperty(plugin, mt.type, { value: mime, enumerable: true });
    });
    return plugin;
  };

  const fakeMimeTypes = [
    { type: 'application/x-google-chrome-pdf', description: 'Portable Document Format', suffixes: 'pdf' },
    { type: 'application/pdf',                 description: 'Portable Document Format', suffixes: 'pdf' },
  ];

  const fakePlugins = [
    makePlugin('Chrome PDF Plugin',  'internal-pdf-viewer',          'Portable Document Format', [fakeMimeTypes[0]]),
    makePlugin('Chrome PDF Viewer',  'mhjfbmdgcfjbbpaeojofohoefgiehjai', 'Portable Document Format', [fakeMimeTypes[1]]),
    makePlugin('Native Client',      'internal-nacl-plugin',         '', [
      { type: 'application/x-nacl',  description: 'Native Client Executable',          suffixes: '' },
      { type: 'application/x-pnacl', description: 'Portable Native Client Executable', suffixes: '' },
    ]),
  ];

  const pluginArray = Object.create(PluginArray.prototype);
  fakePlugins.forEach((p, i) => {
    Object.defineProperty(pluginArray, i,      { value: p, enumerable: true });
    Object.defineProperty(pluginArray, p.name, { value: p, enumerable: true });
  });
  Object.defineProperty(pluginArray, 'length', { value: fakePlugins.length, enumerable: true });
  pluginArray.item      = (i) => fakePlugins[i] || null;
  pluginArray.namedItem = (n) => fakePlugins.find((p) => p.name === n) || null;
  pluginArray.refresh   = () => {};

  Object.defineProperty(navigator, 'plugins', {
    get: () => pluginArray,
    configurable: true,
  });

  const allMimes = [
    ...fakeMimeTypes,
    { type: 'application/x-nacl',  description: 'Native Client Executable',          suffixes: '' },
    { type: 'application/x-pnacl', description: 'Portable Native Client Executable', suffixes: '' },
  ];
  Object.defineProperty(navigator, 'mimeTypes', {
    get: () => {
      const mta = Object.create(MimeTypeArray.prototype);
      allMimes.forEach((mt, i) => {
        const m = Object.create(MimeType.prototype);
        Object.defineProperties(m, {
          type:        { value: mt.type,        enumerable: true },
          description: { value: mt.description, enumerable: true },
          suffixes:    { value: mt.suffixes,    enumerable: true },
        });
        Object.defineProperty(mta, i,       { value: m, enumerable: true });
        Object.defineProperty(mta, mt.type, { value: m, enumerable: true });
      });
      Object.defineProperty(mta, 'length', { value: allMimes.length, enumerable: true });
      return mta;
    },
    configurable: true,
  });

  // ── navigator.languages ──────────────────────────────────────────────────
  Object.defineProperty(navigator, 'languages', {
    get: () => Object.freeze(['en-US', 'en', 'ar']),
    configurable: true,
  });
  Object.defineProperty(navigator, 'language', {
    get: () => 'en-US',
    configurable: true,
  });

  // ── window.chrome ────────────────────────────────────────────────────────
  if (!window.chrome) window.chrome = {};

  window.chrome.runtime = {
    onConnect:  { addListener: () => {} },
    onMessage:  { addListener: () => {} },
    connect:    () => ({
      onDisconnect: { addListener: () => {} },
      onMessage:    { addListener: () => {} },
      postMessage:  () => {},
    }),
    sendMessage:  () => {},
    getManifest:  () => ({ manifest_version: 3, name: 'Chrome', version: '120.0.0.0' }),
    id:           undefined,
    getURL:       (path) => `chrome-extension://invalid/${path}`,
    PlatformOs:   { MAC: 'mac', WIN: 'win', ANDROID: 'android', CROS: 'cros', LINUX: 'linux', OPENBSD: 'openbsd' },
    PlatformArch: { ARM: 'arm', ARM64: 'arm64', X86_32: 'x86-32', X86_64: 'x86-64', MIPS: 'mips', MIPS64: 'mips64' },
    RequestUpdateCheckStatus: {
      THROTTLED:        'throttled',
      NO_UPDATE:        'no_update',
      UPDATE_AVAILABLE: 'update_available',
    },
  };

  window.chrome.loadTimes = function () {
    const nav = performance.timing || {};
    const ns  = nav.navigationStart || 0;
    return {
      requestTime:                nav.requestStart    ? nav.requestStart    / 1000 : ns / 1000,
      startLoadTime:              ns / 1000,
      commitLoadTime:             (ns + 15) / 1000,
      finishDocumentLoadTime:     nav.domContentLoadedEventEnd ? nav.domContentLoadedEventEnd / 1000 : 0,
      finishLoadTime:             nav.loadEventEnd    ? nav.loadEventEnd    / 1000 : 0,
      firstPaintTime:             (ns + 100) / 1000,
      firstPaintAfterLoadTime:    0,
      navigationType:             'Other',
      wasFetchedViaSpdy:          true,
      wasNpnNegotiated:           true,
      npnNegotiatedProtocol:      'h2',
      wasAlternateProtocolAvailable: false,
      connectionInfo:             'h2',
    };
  };

  window.chrome.csi = function () {
    return {
      startE:  performance.timing ? performance.timing.navigationStart : 0,
      onloadT: performance.timing ? performance.timing.loadEventEnd    : 0,
      pageT:   performance.now(),
      tran:    15,
    };
  };

  window.chrome.app = {
    isInstalled:    false,
    getDetails:     () => null,
    getIsInstalled: () => false,
    installState:   () => 'not_installed',
    runningState:   () => 'cannot_run',
    InstallState: { DISABLED: 'disabled', INSTALLED: 'installed', NOT_INSTALLED: 'not_installed' },
    RunningState: { CANNOT_RUN: 'cannot_run', READY_TO_RUN: 'ready_to_run', RUNNING: 'running' },
  };

  // ── navigator.permissions ────────────────────────────────────────────────
  if (navigator.permissions && navigator.permissions.query) {
    const _origQuery = navigator.permissions.query.bind(navigator.permissions);
    navigator.permissions.query = (parameters) => {
      if (parameters && parameters.name === 'notifications') {
        return Promise.resolve({
          state:    typeof Notification !== 'undefined' ? Notification.permission : 'default',
          onchange: null,
        });
      }
      return _origQuery(parameters);
    };
  }

  // ── WebGL fingerprint spoofing ────────────────────────────────────────────
  const _patchWebGL = (Ctx) => {
    if (!Ctx) return;
    const orig = Ctx.prototype.getParameter;
    Ctx.prototype.getParameter = function (parameter) {
      if (parameter === 37445) return 'Intel Inc.';               // UNMASKED_VENDOR_WEBGL
      if (parameter === 37446) return 'Intel Iris OpenGL Engine'; // UNMASKED_RENDERER_WEBGL
      return orig.call(this, parameter);
    };
  };
  _patchWebGL(window.WebGLRenderingContext);
  _patchWebGL(window.WebGL2RenderingContext);

  // ── Canvas noise injection ────────────────────────────────────────────────
  const _origGetImageData = CanvasRenderingContext2D.prototype.getImageData;
  CanvasRenderingContext2D.prototype.getImageData = function (sx, sy, sw, sh) {
    const imageData = _origGetImageData.call(this, sx, sy, sw, sh);
    const data = imageData.data;
    for (let i = 0; i < data.length; i += 4) {
      if (Math.random() < 0.05) {
        const delta = Math.random() > 0.5 ? 1 : -1;
        data[i]     = Math.max(0, Math.min(255, data[i]     + delta));
        data[i + 1] = Math.max(0, Math.min(255, data[i + 1] + delta));
        data[i + 2] = Math.max(0, Math.min(255, data[i + 2] + delta));
      }
    }
    return imageData;
  };

  // ── screen dimensions ────────────────────────────────────────────────────
  [
    ['width',       1920],
    ['height',      1080],
    ['availWidth',  1920],
    ['availHeight', 1040],
    ['colorDepth',  24],
    ['pixelDepth',  24],
  ].forEach(([prop, val]) => {
    try {
      Object.defineProperty(screen, prop, { get: () => val, configurable: true });
    } catch (_) {}
  });

  // ── navigator.getBattery ─────────────────────────────────────────────────
  if (navigator.getBattery) {
    navigator.getBattery = () =>
      Promise.resolve({
        charging:               true,
        chargingTime:           0,
        dischargingTime:        Infinity,
        level:                  1.0,
        onchargingchange:       null,
        onchargingtimechange:   null,
        ondischargingtimechange: null,
        onlevelchange:          null,
        addEventListener:       () => {},
        removeEventListener:    () => {},
        dispatchEvent:          () => false,
      });
  }

  // ── navigator.hardwareConcurrency ────────────────────────────────────────
  Object.defineProperty(navigator, 'hardwareConcurrency', {
    get: () => 8,
    configurable: true,
  });

  // ── navigator.deviceMemory ───────────────────────────────────────────────
  Object.defineProperty(navigator, 'deviceMemory', {
    get: () => 8,
    configurable: true,
  });

  // ── navigator.platform ───────────────────────────────────────────────────
  Object.defineProperty(navigator, 'platform', {
    get: () => 'Win32',
    configurable: true,
  });

  // ── navigator.connection ─────────────────────────────────────────────────
  const fakeConnection = {
    downlink:            10,
    downlinkMax:         Infinity,
    effectiveType:       '4g',
    rtt:                 50,
    saveData:            false,
    type:                'wifi',
    onchange:            null,
    ontypechange:        null,
    addEventListener:    () => {},
    removeEventListener: () => {},
    dispatchEvent:       () => false,
  };
  ['connection', 'mozConnection', 'webkitConnection'].forEach((prop) => {
    Object.defineProperty(navigator, prop, { get: () => fakeConnection, configurable: true });
  });

  // ── Silence known automation property probes ─────────────────────────────
  [
    '__nightmare', '__selenium_evaluate', '__webdriver_evaluate',
    '__fxdriver_evaluate', '__driver_unwrapped', '__webdriver_unwrapped',
    '__driver_evaluate', '__selenium_unwrapped', '__fxdriver_unwrapped',
    '_Selenium_IDE_Recorder', '_selenium', 'calledSelenium',
    '$chrome_asyncScriptInfo', '$cdc_asdjflasutopfhvcZLmcfl_',
  ].forEach((prop) => {
    try {
      Object.defineProperty(window, prop, { get: () => undefined, configurable: true });
    } catch (_) {}
  });

})();
"""


# ---------------------------------------------------------------------------
# 2. EXTRACT_PROFILE_DATA_JS
# Extracts Instagram profile data from a loaded profile page.
# Usage: data = await page.evaluate(EXTRACT_PROFILE_DATA_JS)
# ---------------------------------------------------------------------------

EXTRACT_PROFILE_DATA_JS = """
(function extractProfileData() {
  'use strict';

  function safeGet(fn) {
    try { return fn(); } catch (_) { return null; }
  }

  function parseCount(raw) {
    if (raw == null) return 0;
    if (typeof raw === 'number') return raw;
    const s = String(raw).replace(/,/g, '').trim();
    if (/k$/i.test(s)) return Math.round(parseFloat(s) * 1000);
    if (/m$/i.test(s)) return Math.round(parseFloat(s) * 1000000);
    return parseInt(s, 10) || 0;
  }

  function mapPostType(node) {
    if (!node) return 'post';
    if (node.__typename === 'GraphSidecar') return 'carousel';
    if (node.__typename === 'GraphVideo')   return 'reel';
    return 'post';
  }

  function buildPostFromNode(node) {
    if (!node) return null;
    return {
      post_id:        node.id || '',
      shortcode:      node.shortcode || '',
      likes:          safeGet(() => node.edge_liked_by ? node.edge_liked_by.count : (node.edge_media_preview_like ? node.edge_media_preview_like.count : 0)) || 0,
      comments_count: safeGet(() => node.edge_media_to_comment.count) || 0,
      caption:        safeGet(() => node.edge_media_to_caption.edges[0].node.text) || '',
      image_url:      node.display_url || node.thumbnail_src || '',
      thumbnail_src:  node.thumbnail_src || node.display_url || '',
      is_video:       !!node.is_video,
      views:          node.video_view_count || 0,
      timestamp:      node.taken_at_timestamp || 0,
      content_type:   mapPostType(node),
    };
  }

  // ── Strategy 1: window._sharedData ────────────────────────────────────────
  const sd = safeGet(() => window._sharedData.entry_data.ProfilePage[0].graphql.user);
  if (sd) {
    return {
      source:          'sharedData',
      username:        sd.username || '',
      full_name:       sd.full_name || '',
      biography:       sd.biography || '',
      followers:       safeGet(() => sd.edge_followed_by.count) || 0,
      following:       safeGet(() => sd.edge_follow.count) || 0,
      post_count:      safeGet(() => sd.edge_owner_to_timeline_media.count) || 0,
      profile_pic_url: sd.profile_pic_url_hd || sd.profile_pic_url || '',
      is_private:      !!sd.is_private,
      is_verified:     !!sd.is_verified,
      is_business:     !!sd.is_business_account,
      posts:           (safeGet(() => sd.edge_owner_to_timeline_media.edges.map((e) => buildPostFromNode(e.node))) || []).filter(Boolean),
    };
  }

  // ── Strategy 2: window.__initialData ─────────────────────────────────────
  const id2 = safeGet(() => window.__initialData.data.user);
  if (id2) {
    return {
      source:          'initialData',
      username:        id2.username || '',
      full_name:       id2.full_name || '',
      biography:       id2.biography || '',
      followers:       safeGet(() => id2.edge_followed_by.count) || 0,
      following:       safeGet(() => id2.edge_follow.count) || 0,
      post_count:      safeGet(() => id2.edge_owner_to_timeline_media.count) || 0,
      profile_pic_url: id2.profile_pic_url_hd || id2.profile_pic_url || '',
      is_private:      !!id2.is_private,
      is_verified:     !!id2.is_verified,
      is_business:     !!id2.is_business_account,
      posts:           (safeGet(() => id2.edge_owner_to_timeline_media.edges.map((e) => buildPostFromNode(e.node))) || []).filter(Boolean),
    };
  }

  // ── Strategy 3: JSON-LD <script type="application/ld+json"> ───────────────
  const ldJson = safeGet(() => {
    for (const s of document.querySelectorAll('script[type="application/ld+json"]')) {
      try {
        const j = JSON.parse(s.textContent);
        if (j['@type'] === 'ProfilePage' || j.mainEntity || j.author) return j;
      } catch (_) {}
    }
    return null;
  });
  if (ldJson) {
    const entity = ldJson.mainEntity || ldJson;
    const followerStat = safeGet(() =>
      entity.interactionStatistic
        ? entity.interactionStatistic.find((s) => s.interactionType && s.interactionType.includes('Follow'))
        : null
    );
    return {
      source:          'jsonLd',
      username:        safeGet(() => entity.identifier || entity.alternateName) || '',
      full_name:       safeGet(() => entity.name) || '',
      biography:       safeGet(() => entity.description) || '',
      followers:       followerStat ? parseCount(followerStat.userInteractionCount) : 0,
      following:       0,
      post_count:      0,
      profile_pic_url: safeGet(() => Array.isArray(entity.image) ? entity.image[0] : entity.image) || '',
      is_private:      false,
      is_verified:     false,
      is_business:     false,
      posts:           [],
    };
  }

  // ── Strategy 4: DOM meta-tag + grid fallback ─────────────────────────────
  const metaTitle = safeGet(() => document.querySelector('meta[property="og:title"]').content) || '';
  const metaDesc  = safeGet(() => document.querySelector('meta[property="og:description"]').content) || '';
  const metaImage = safeGet(() => document.querySelector('meta[property="og:image"]').content) || '';
  const usernameFromUrl = safeGet(() =>
    location.pathname.split('/').filter(Boolean)[0]
  ) || '';

  const followerMatch  = metaDesc.match(/([\\d.,]+[km]?)\\s*Followers?/i);
  const followingMatch = metaDesc.match(/([\\d.,]+[km]?)\\s*Following/i);
  const postsMatch     = metaDesc.match(/([\\d.,]+[km]?)\\s*Posts?/i);

  const gridImages = Array.from(
    document.querySelectorAll('article a[href*="/p/"] img, main a[href*="/p/"] img')
  ).slice(0, 12);

  const domPosts = gridImages.map((img) => {
    const link    = img.closest('a');
    const href    = link ? link.getAttribute('href') : '';
    const scMatch = href.match(/\\/p\\/([A-Za-z0-9_-]+)/);
    return {
      post_id: '', shortcode: scMatch ? scMatch[1] : '',
      likes: 0, comments_count: 0, caption: img.alt || '',
      image_url: img.src || '', thumbnail_src: img.src || '',
      is_video: false, views: 0, timestamp: 0, content_type: 'post',
    };
  });

  const titleMatch = metaTitle.match(/^(.+?)\\s*(?:\\(@[^)]+\\))?\\s*[•·]/);
  const bioMatch   = metaDesc.match(/Posts?\\s*[-–]\\s*(.+)/s);

  return {
    source:          'dom',
    username:        usernameFromUrl,
    full_name:       titleMatch ? titleMatch[1].trim() : '',
    biography:       bioMatch ? bioMatch[1].trim() : metaDesc,
    followers:       followerMatch  ? parseCount(followerMatch[1])  : 0,
    following:       followingMatch ? parseCount(followingMatch[1]) : 0,
    post_count:      postsMatch     ? parseCount(postsMatch[1])     : domPosts.length,
    profile_pic_url: metaImage,
    is_private:      !!document.querySelector('[aria-label*="private"], [data-testid*="private"]'),
    is_verified:     !!document.querySelector('[aria-label*="Verified"]'),
    is_business:     false,
    posts:           domPosts,
  };
})();
"""


# ---------------------------------------------------------------------------
# 3. EXTRACT_POST_DATA_JS
# Extracts single Instagram post data from a loaded /p/ page.
# Usage: data = await page.evaluate(EXTRACT_POST_DATA_JS)
# ---------------------------------------------------------------------------

EXTRACT_POST_DATA_JS = """
(function extractPostData() {
  'use strict';

  function safeGet(fn) {
    try { return fn(); } catch (_) { return null; }
  }

  function parseCount(raw) {
    if (raw == null) return 0;
    if (typeof raw === 'number') return raw;
    const s = String(raw).replace(/,/g, '').trim();
    if (/k$/i.test(s)) return Math.round(parseFloat(s) * 1000);
    if (/m$/i.test(s)) return Math.round(parseFloat(s) * 1000000);
    return parseInt(s, 10) || 0;
  }

  function mapType(node) {
    if (!node) return 'post';
    if (node.__typename === 'GraphSidecar') return 'carousel';
    if (node.__typename === 'GraphVideo')   return 'reel';
    return 'post';
  }

  function buildMediaFromEdge(edge) {
    const n = edge.node || edge;
    return {
      id:        n.id || '',
      is_video:  !!n.is_video,
      image_url: n.display_url || '',
      video_url: n.video_url   || '',
      thumbnail: n.display_url || '',
      views:     n.video_view_count || 0,
    };
  }

  function buildResult(m, source) {
    const taggedUsers = safeGet(() =>
      m.edge_media_to_tagged_user.edges.map((e) => e.node.user.username)
    ) || [];

    const mediaItems = safeGet(() =>
      m.edge_sidecar_to_children
        ? m.edge_sidecar_to_children.edges.map(buildMediaFromEdge)
        : []
    ) || [];

    const location = safeGet(() =>
      m.location && (m.location.name || m.location.slug)
    ) || '';

    const audioName = safeGet(() => {
      if (!m.clips_metadata) return '';
      if (m.clips_metadata.original_sound_info) return m.clips_metadata.original_sound_info.original_audio_title || '';
      if (m.clips_metadata.music_info) return m.clips_metadata.music_info.music_asset_info.title || '';
      return '';
    }) || '';

    return {
      source:         source,
      post_id:        m.id || '',
      shortcode:      m.shortcode || '',
      content_type:   mapType(m),
      caption:        safeGet(() => m.edge_media_to_caption.edges[0].node.text) || '',
      likes:          safeGet(() => m.edge_liked_by ? m.edge_liked_by.count : (m.edge_media_preview_like ? m.edge_media_preview_like.count : 0)) || 0,
      comments_count: safeGet(() => m.edge_media_to_comment.count) || 0,
      saves:          safeGet(() => m.edge_saved_media ? m.edge_saved_media.count : (m.saved_count || 0)) || 0,
      shares:         safeGet(() => m.share_count || m.reshare_count || 0) || 0,
      views:          m.video_view_count || 0,
      image_url:      m.display_url || '',
      video_url:      m.video_url   || '',
      media:          mediaItems,
      thumbnail_url:  m.thumbnail_src || m.display_url || '',
      username:       safeGet(() => m.owner.username) || '',
      followers:      safeGet(() => m.owner.edge_followed_by.count) || 0,
      is_verified:    safeGet(() => !!m.owner.is_verified) || false,
      is_sponsored:   !!m.is_ad,
      location:       location,
      posted_at:      m.taken_at_timestamp || 0,
      audio_name:     audioName,
      tagged_users:   taggedUsers,
    };
  }

  // ── Strategy 1: window._sharedData ────────────────────────────────────────
  const sdMedia = safeGet(() =>
    window._sharedData.entry_data.PostPage[0].graphql.shortcode_media
  );
  if (sdMedia) return buildResult(sdMedia, 'sharedData');

  // ── Strategy 2: scan all inline <script> tags for shortcode_media JSON ────
  for (const script of document.querySelectorAll('script:not([src])')) {
    const text = script.textContent || '';
    if (!text.includes('shortcode_media')) continue;

    // Attempt 1: extract the shortcode_media object directly
    const match = text.match(/"shortcode_media"\\s*:\\s*(\\{[\\s\\S]{10,})/);
    if (match) {
      // Find the balanced closing brace
      let depth = 0, end = -1;
      const src = match[1];
      for (let i = 0; i < src.length; i++) {
        if (src[i] === '{') depth++;
        else if (src[i] === '}') { depth--; if (depth === 0) { end = i; break; } }
      }
      if (end !== -1) {
        try {
          const parsed = JSON.parse(src.slice(0, end + 1));
          if (parsed && parsed.id) return buildResult(parsed, 'scriptScan');
        } catch (_) {}
      }
    }

    // Attempt 2: look for a top-level JSON object containing shortcode
    const fullMatch = text.match(/\\{[^{}]{0,200}"shortcode"\\s*:\\s*"[A-Za-z0-9_-]+"[^{}]{0,500}\\}/);
    if (fullMatch) {
      try {
        const parsed = JSON.parse(fullMatch[0]);
        if (parsed.shortcode) return buildResult(parsed, 'scriptScanBroad');
      } catch (_) {}
    }
  }

  // ── Strategy 3: DOM + OG-meta fallback ──────────────────────────────────
  const getMeta = (prop) => {
    const el = document.querySelector(`meta[property="${prop}"], meta[name="${prop}"]`);
    return el ? el.getAttribute('content') || '' : '';
  };

  const scMatch     = location.pathname.match(/\/p\/([A-Za-z0-9_-]+)/);
  const shortcode   = scMatch ? scMatch[1] : '';

  // Caption: OG description is most reliable
  const ogDesc      = getMeta('og:description');
  // OG desc format: "X likes, Y comments - username: caption text"
  const captionMatch = ogDesc.match(/^[^:]+:\\s*(.+)$/s);
  const caption     = captionMatch ? captionMatch[1].trim() : ogDesc.trim();

  // Likes from OG description e.g. "40,000 likes"
  const likesMatch  = ogDesc.match(/([\d,.]+[km]?)\s+likes?/i);
  const likes       = likesMatch ? parseCount(likesMatch[1]) : 0;

  // Comments from OG description
  const cmtMatch    = ogDesc.match(/([\d,.]+[km]?)\s+comments?/i);
  const comments    = cmtMatch ? parseCount(cmtMatch[1]) : 0;

  // Saves & shares — scan inline scripts (available to post owner only; 0 for others)
  let saves = 0, shares = 0;
  for (const s of document.querySelectorAll('script:not([src])')) {
    const t = s.textContent || '';
    if (!t.includes('saved_count') && !t.includes('share_count') && !t.includes('reshare_count')) continue;
    const svMatch = t.match(/"saved_count"\\s*:\\s*(\\d+)/);
    const shMatch = t.match(/"(?:share_count|reshare_count)"\\s*:\\s*(\\d+)/);
    if (svMatch) saves  = parseInt(svMatch[1], 10);
    if (shMatch) shares = parseInt(shMatch[1], 10);
    if (saves || shares) break;
  }

  // Image
  const ogImage     = getMeta('og:image');
  const videoType   = getMeta('og:type') === 'video' || getMeta('og:video:type').includes('video');

  // Username from OG title: "username on Instagram: ..."
  const ogTitle     = getMeta('og:title');
  const userMatch   = ogTitle.match(/^(.+?)\s+(?:on Instagram|(@[^\s:]+))/i);
  const username    = userMatch ? userMatch[1].trim() : '';

  // Timestamp from <time> element
  const timeEl      = document.querySelector('time[datetime]');
  const postedAt    = timeEl ? (new Date(timeEl.getAttribute('datetime')).getTime() / 1000) : 0;

  // Article image (higher res than OG when available)
  const article     = document.querySelector('article') || document.querySelector('main');
  const imgEl       = article && article.querySelector('img[srcset], img[src]');
  const videoEl     = article && article.querySelector('video');
  const imageUrl    = (imgEl && imgEl.src) || ogImage || '';

  return {
    source:         'dom',
    post_id:        shortcode,
    shortcode:      shortcode,
    content_type:   (videoEl || videoType) ? 'reel' : 'post',
    caption:        caption,
    likes:          likes,
    comments_count: comments,
    saves:          saves,
    shares:         shares,
    views:          0,
    image_url:      imageUrl,
    video_url:      videoEl ? (videoEl.src || '') : '',
    media:          [],
    thumbnail_url:  imageUrl,
    username:       username,
    followers:      0,
    is_verified:    false,
    is_sponsored:   false,
    location:       '',
    posted_at:      postedAt,
    audio_name:     '',
    tagged_users:   [],
  };
})();
"""


# ---------------------------------------------------------------------------
# 4. SCROLL_AND_EXTRACT_COMMENTS_JS
# Async IIFE — scrolls the post comments dialog and collects up to 60 unique
# comments with 700-1200 ms delays between scroll iterations.
# Usage: comments = await page.evaluate(SCROLL_AND_EXTRACT_COMMENTS_JS)
# ---------------------------------------------------------------------------

SCROLL_AND_EXTRACT_COMMENTS_JS = """
(async function scrollAndExtractComments() {
  'use strict';

  const MAX_COMMENTS = 60;
  const SCROLL_ITERS = 10;

  const seen    = new Set();
  const results = [];

  function randDelay(min, max) {
    return new Promise((res) => setTimeout(res, min + Math.random() * (max - min)));
  }

  function parseCount(raw) {
    if (!raw) return 0;
    const s = String(raw).replace(/,/g, '').trim();
    if (/k$/i.test(s)) return Math.round(parseFloat(s) * 1000);
    if (/m$/i.test(s)) return Math.round(parseFloat(s) * 1000000);
    return parseInt(s, 10) || 0;
  }

  function extractCurrentComments() {
    if (results.length >= MAX_COMMENTS) return;

    const selectors = [
      'ul[class*="comment"] li',
      'div[role="dialog"] ul li',
      'article ul li',
      '[data-testid="post-comment-root"] + * li',
    ];

    let items = [];
    for (const sel of selectors) {
      const found = Array.from(document.querySelectorAll(sel));
      if (found.length > 0) { items = found; break; }
    }

    for (const li of items) {
      if (results.length >= MAX_COMMENTS) break;

      const usernameEl = li.querySelector('a[href*="/"]');
      const username   = usernameEl ? usernameEl.textContent.trim() : '';
      if (!username) continue;

      // Comment text: spans not inside anchor tags
      const commentSpans = Array.from(li.querySelectorAll('span')).filter(
        (s) => !s.closest('a') && s.textContent.trim().length > 0
      );
      const comment = commentSpans.map((s) => s.textContent.trim()).join(' ').trim();
      if (!comment) continue;

      const key = username + '::' + comment.slice(0, 40);
      if (seen.has(key)) continue;
      seen.add(key);

      let likes = 0;
      for (const btn of li.querySelectorAll('button[aria-label]')) {
        const m = (btn.getAttribute('aria-label') || '').match(/([\\d.,]+[km]?)\\s*like/i);
        if (m) { likes = parseCount(m[1]); break; }
      }

      let replies = 0;
      for (const btn of li.querySelectorAll('button, span[role="button"]')) {
        const m = (btn.textContent || '').match(/View\\s+(\\d+)\\s+repl/i);
        if (m) { replies = parseInt(m[1], 10); break; }
      }

      results.push({ username, comment, likes, replies });
    }
  }

  // Find the scrollable container (prefers dialog, falls back to article ancestor)
  function findScrollContainer() {
    const dialog = document.querySelector('div[role="dialog"]');
    if (dialog) {
      for (const div of dialog.querySelectorAll('div')) {
        if (div.scrollHeight > div.clientHeight + 10 && div.clientHeight > 100) return div;
      }
      return dialog;
    }
    const article = document.querySelector('article');
    if (article) {
      let el = article.parentElement;
      while (el && el !== document.body) {
        if (el.scrollHeight > el.clientHeight + 10) return el;
        el = el.parentElement;
      }
    }
    return document.documentElement;
  }

  extractCurrentComments();
  const container = findScrollContainer();

  for (let i = 0; i < SCROLL_ITERS; i++) {
    if (results.length >= MAX_COMMENTS) break;
    container.scrollBy({ top: 600, behavior: 'smooth' });
    await randDelay(700, 1200);
    extractCurrentComments();
  }

  return results;
})();
"""


# ---------------------------------------------------------------------------
# 5. EXTRACT_HASHTAG_POSTS_JS
# Extracts post listings from an Instagram hashtag page.
# Usage: data = await page.evaluate(EXTRACT_HASHTAG_POSTS_JS)
# ---------------------------------------------------------------------------

EXTRACT_HASHTAG_POSTS_JS = """
(function extractHashtagPosts() {
  'use strict';

  function safeGet(fn) {
    try { return fn(); } catch (_) { return null; }
  }

  function mapPostType(node) {
    if (!node) return 'post';
    if (node.__typename === 'GraphSidecar') return 'carousel';
    if (node.__typename === 'GraphVideo')   return 'reel';
    return 'post';
  }

  function buildPostFromNode(node) {
    if (!node) return null;
    return {
      post_id:        node.id || '',
      shortcode:      node.shortcode || '',
      likes:          safeGet(() => node.edge_liked_by ? node.edge_liked_by.count : (node.edge_media_preview_like ? node.edge_media_preview_like.count : 0)) || 0,
      comments_count: safeGet(() => node.edge_media_to_comment.count) || 0,
      caption:        safeGet(() => node.edge_media_to_caption.edges[0].node.text) || '',
      image_url:      node.display_url || node.thumbnail_src || '',
      thumbnail_src:  node.thumbnail_src || node.display_url || '',
      is_video:       !!node.is_video,
      views:          node.video_view_count || 0,
      timestamp:      node.taken_at_timestamp || 0,
      content_type:   mapPostType(node),
    };
  }

  // ── Strategy 1: window._sharedData ────────────────────────────────────────
  const tagData = safeGet(() =>
    window._sharedData.entry_data.TagPage[0].graphql.hashtag
  );
  if (tagData) {
    const posts = safeGet(() =>
      tagData.edge_hashtag_to_media.edges.map((e) => buildPostFromNode(e.node))
    ) || [];
    return {
      source:      'sharedData',
      hashtag:     tagData.name || '',
      total_posts: safeGet(() => tagData.edge_hashtag_to_media.count) || posts.length,
      posts:       posts.filter(Boolean),
    };
  }

  // ── Strategy 2: scan inline script tags for edge_hashtag_to_media ─────────
  for (const script of document.querySelectorAll('script:not([src])')) {
    const text = script.textContent || '';
    if (!text.includes('edge_hashtag_to_media')) continue;
    try {
      // Pull out the first {...} blob that contains edge_hashtag_to_media
      const match = text.match(/\\{[^{}]*"edge_hashtag_to_media"[\\s\\S]+\\}/);
      if (!match) continue;
      const parsed = JSON.parse(match[0]);
      const ht = safeGet(() => parsed.hashtag || (parsed.data && parsed.data.hashtag));
      if (!ht) continue;
      const posts = safeGet(() =>
        ht.edge_hashtag_to_media.edges.map((e) => buildPostFromNode(e.node))
      ) || [];
      return {
        source:      'scriptScan',
        hashtag:     ht.name || location.pathname.replace(/\\/explore\\/tags\\//i, '').replace(/\\//g, ''),
        total_posts: safeGet(() => ht.edge_hashtag_to_media.count) || posts.length,
        posts:       posts.filter(Boolean),
      };
    } catch (_) {}
  }

  // ── Strategy 3: DOM fallback ─────────────────────────────────────────────
  const hashtagFromUrl = location.pathname
    .replace(/\\/explore\\/tags\\//i, '')
    .replace(/\\//g, '');

  const gridImages = Array.from(
    document.querySelectorAll('article a[href*="/p/"] img, main a[href*="/p/"] img')
  ).slice(0, 33);

  const domPosts = gridImages.map((img) => {
    const link    = img.closest('a');
    const href    = link ? link.getAttribute('href') : '';
    const scMatch = href.match(/\\/p\\/([A-Za-z0-9_-]+)/);
    return {
      post_id: '', shortcode: scMatch ? scMatch[1] : '',
      likes: 0, comments_count: 0, caption: img.alt || '',
      image_url: img.src || '', thumbnail_src: img.src || '',
      is_video: false, views: 0, timestamp: 0, content_type: 'post',
    };
  });

  const totalEl = document.querySelector('h2, [class*="hashtag"] span, header span');
  const totalRaw = totalEl ? totalEl.textContent.replace(/[^\\d]/g, '') : '';
  const total   = totalRaw ? parseInt(totalRaw, 10) : 0;

  return {
    source:      'dom',
    hashtag:     hashtagFromUrl,
    total_posts: total || domPosts.length,
    posts:       domPosts,
  };
})();
"""


# ---------------------------------------------------------------------------
# 6. HUMAN_MOUSE_MOVE_JS
# Async function that simulates human-like mouse movement using a cubic
# Bezier curve.  Call with positional argument object:
#   await page.evaluate(HUMAN_MOUSE_MOVE_JS, {"fromX": 100, "fromY": 200,
#                                              "toX": 400, "toY": 350})
# ---------------------------------------------------------------------------

HUMAN_MOUSE_MOVE_JS = """
async function humanMouseMove({ fromX, fromY, toX, toY }) {
  'use strict';

  function cubicBezier(t, p0, p1, p2, p3) {
    const mt = 1 - t;
    return mt * mt * mt * p0 +
           3 * mt * mt * t  * p1 +
           3 * mt * t  * t  * p2 +
               t  * t  * t  * p3;
  }

  function randBetween(a, b) {
    return a + Math.random() * (b - a);
  }

  function delay(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  // Randomised cubic Bezier control points
  const cx1 = fromX + randBetween(-80, 80) + (toX - fromX) * 0.3;
  const cy1 = fromY + randBetween(-80, 80) + (toY - fromY) * 0.1;
  const cx2 = toX   + randBetween(-80, 80) - (toX - fromX) * 0.3;
  const cy2 = toY   + randBetween(-80, 80) - (toY - fromY) * 0.1;

  const steps   = Math.floor(randBetween(18, 35));
  const totalMs = randBetween(300, 800);

  let prevX = fromX;
  let prevY = fromY;

  for (let i = 1; i <= steps; i++) {
    const t = i / steps;
    const x = Math.round(cubicBezier(t, fromX, cx1, cx2, toX));
    const y = Math.round(cubicBezier(t, fromY, cy1, cy2, toY));

    const baseEvt = {
      bubbles: true, cancelable: true,
      clientX: x, clientY: y,
      screenX: x, screenY: y,
      movementX: x - prevX, movementY: y - prevY,
      view: window,
    };

    document.dispatchEvent(new MouseEvent('mousemove', baseEvt));

    const el = document.elementFromPoint(x, y);
    if (el && el !== document) {
      el.dispatchEvent(new MouseEvent('mousemove', baseEvt));
    }

    prevX = x;
    prevY = y;

    // Slow down in the middle of the arc for realism
    const midFactor = 1 + 0.5 * Math.sin(Math.PI * t);
    await delay((totalMs / steps) * midFactor + randBetween(0, 8));
  }

  // Fire mouseenter / mouseover on the destination element
  const target = document.elementFromPoint(toX, toY);
  if (target) {
    const arrivalEvt = {
      bubbles: true, cancelable: true,
      clientX: toX, clientY: toY, screenX: toX, screenY: toY, view: window,
    };
    target.dispatchEvent(new MouseEvent('mouseenter', arrivalEvt));
    target.dispatchEvent(new MouseEvent('mouseover',  arrivalEvt));
  }

  return { moved: true, from: [fromX, fromY], to: [toX, toY], steps };
}
"""


# ---------------------------------------------------------------------------
# 7. CLOSE_COOKIE_DIALOG_JS
# Finds and clicks Instagram's cookie/consent "Accept" or "Allow" button.
# Usage: result = await page.evaluate(CLOSE_COOKIE_DIALOG_JS)
# Returns: { clicked: bool, text?: str, selector?: str }
# ---------------------------------------------------------------------------

CLOSE_COOKIE_DIALOG_JS = """
(function closeCookieDialog() {
  'use strict';

  const ACCEPT_PATTERNS = [
    /^allow\\s*(all)?\\s*cookies?$/i,
    /^accept\\s*(all)?\\s*cookies?$/i,
    /^allow\\s*(all)?$/i,
    /^accept$/i,
    /^agree$/i,
    /^ok$/i,
    /^got\\s*it$/i,
    /^i\\s*agree$/i,
    /^موافق$/,
    /^قبول$/,
    /^السماح\\s*بالكل/,
  ];

  const BUTTON_SELECTORS = [
    '[data-cookiebanner="accept_button"]',
    '[data-testid="cookie-policy-banner-accept"]',
    'button[class*="accept"]',
    'button[class*="allow"]',
    'button[class*="cookie"]',
    '[role="dialog"] button',
    '[aria-modal="true"] button',
    'button',
  ];

  function isVisible(el) {
    const rect = el.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0;
  }

  function tryClick(el) {
    if (!el || !isVisible(el)) return false;
    el.click();
    return true;
  }

  // Pass 1: text-content match across known selectors
  for (const sel of BUTTON_SELECTORS) {
    for (const btn of document.querySelectorAll(sel)) {
      const text = (btn.textContent || btn.innerText || '').trim();
      if (ACCEPT_PATTERNS.some((re) => re.test(text))) {
        if (tryClick(btn)) return { clicked: true, text, selector: sel };
      }
    }
  }

  // Pass 2: aria-label / title attribute match
  for (const el of document.querySelectorAll('button, [role="button"], a[href="#"]')) {
    const label = (el.getAttribute('aria-label') || el.getAttribute('title') || '').trim();
    if (ACCEPT_PATTERNS.some((re) => re.test(label))) {
      if (tryClick(el)) return { clicked: true, text: label, selector: 'aria-label' };
    }
  }

  return { clicked: false };
})();
"""


# ─────────────────────────────────────────────────────────────────────────────
# OG-meta extraction — survives Instagram's login wall
#
# When the four primary extraction sources (sharedData, additionalData,
# jsonScript, domFallback) all return empty, the page is almost certainly
# a logged-out wall view.  In that case Instagram STILL serves the
# canonical Open Graph + JSON-LD metadata in the page's <head>, because
# Facebook/Twitter previews require it.  We harvest those tags as a final
# fallback so an anonymous scrape always recovers at least the caption,
# image, video URL, and owner.
#
# Returned shape:
#   { source: 'og_meta', data: { caption, image, video_url, type, username,
#                                 title, published_at } }
# ─────────────────────────────────────────────────────────────────────────────

EXTRACT_OG_META_JS = """
(function() {
  function meta(prop) {
    var el = document.querySelector('meta[property="' + prop + '"], meta[name="' + prop + '"]');
    return el ? (el.getAttribute('content') || '').trim() : '';
  }

  var image       = meta('og:image');
  var description = meta('og:description');
  var title       = meta('og:title');
  var type        = meta('og:type');
  var video       = meta('og:video') || meta('og:video:secure_url');
  var ogUrl       = meta('og:url');

  // Pull JSON-LD if present (richer for posts).
  var ld = null;
  try {
    var ldNode = document.querySelector('script[type="application/ld+json"]');
    if (ldNode && ldNode.textContent) {
      ld = JSON.parse(ldNode.textContent);
    }
  } catch (e) { ld = null; }

  // Username from URL or JSON-LD
  var username = '';
  try {
    if (ld && ld.author && ld.author.alternateName) {
      username = String(ld.author.alternateName).replace(/^@/, '');
    } else if (ogUrl) {
      var m = ogUrl.match(/instagram\\.com\\/([^\\/?#]+)/);
      if (m && m[1] !== 'p' && m[1] !== 'reel' && m[1] !== 'tv') username = m[1];
    }
  } catch (e) {}

  // Caption — prefer JSON-LD `articleBody`/`caption`, else use og:title
  // (which Instagram formats as `<full_name> on Instagram: "<caption>"`).
  var caption = '';
  if (ld) {
    caption = ld.caption || ld.articleBody || ld.description || '';
  }
  if (!caption && title) {
    var qmatch = title.match(/[:"]\\s*[""'"]([\\s\\S]+?)["'""]\\s*$/);
    if (qmatch) caption = qmatch[1];
    else        caption = title;
  }
  if (!caption && description) caption = description;

  // Shortcode from og:url
  var shortcode = '';
  if (ogUrl) {
    var sm = ogUrl.match(/\\/(?:p|reel|tv)\\/([A-Za-z0-9_-]+)/);
    if (sm) shortcode = sm[1];
  }

  // Published date from JSON-LD
  var publishedAt = (ld && (ld.uploadDate || ld.datePublished)) || '';

  // If we got nothing useful at all, return null
  if (!image && !caption && !video && !username) {
    return { source: 'og_meta', data: null };
  }

  return {
    source: 'og_meta',
    data: {
      image:        image,
      thumbnail:    image,
      video_url:    video,
      caption:      caption,
      title:        title,
      description:  description,
      type:         type,           // 'video.other' for reels, 'instapp:photo' for images
      username:     username,
      shortcode:    shortcode,
      published_at: publishedAt,
    }
  };
})();
"""
