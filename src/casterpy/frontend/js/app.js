let currentView = "home";
let currentPodcast = null;
let libraryCollapsed = false;
let contextMenuTarget = null;
let cachedSubs = [];
let cachedEpisodes = [];

// Global stores — episode/podcast data keyed by ID, no JSON in onclick
const epStore = {};
const podStore = {};

function storeEpisode(ep) {
  epStore[ep.id] = ep;
}

function storePodcast(p) {
  podStore[p.id] = p;
}

function bootstrap() {
  initTheme();
  player.init();
  setupEventListeners();
  showSplash();

  if (window.pywebview && window.pywebview.api) {
    onApiReady();
  } else {
    window.addEventListener("pywebviewready", onApiReady);
    const poll = setInterval(() => {
      if (window.pywebview && window.pywebview.api) {
        clearInterval(poll);
        onApiReady();
      }
    }, 50);
  }
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", bootstrap);
} else {
  bootstrap();
}

function showSplash() {
  const main = document.getElementById("main-content");
  main.innerHTML = `
    <div class="flex flex-col items-center justify-center h-full gap-4">
      <div class="animate-spin w-10 h-10 border-3 border-purple-500 border-t-transparent rounded-full"></div>
      <p class="text-zinc-400 text-sm">로딩 중...</p>
    </div>`;
}

let _apiReady = false;
async function onApiReady() {
  if (_apiReady) return;
  _apiReady = true;
  // 1회 호출로 구독 목록 + 전체 에피소드를 가져와 캐싱
  const data = await api.getAppState();
  cachedSubs = data.subscriptions;
  cachedEpisodes = data.episodes;
  cachedSubs.forEach(storePodcast);
  cachedEpisodes.forEach((ep) => {
    ep._podcastTitle = ep.podcast_title;
    ep._artworkUrl = ep.podcast_artwork;
    storeEpisode(ep);
  });
  renderSidebarPodcasts(cachedSubs);
  navigateTo("home");
}

// --- Event Listeners ---

function setupEventListeners() {
  document.getElementById("nav-home")?.addEventListener("click", () => navigateTo("home"));
  document.getElementById("theme-toggle")?.addEventListener("click", toggleTheme);
  document.getElementById("nav-recent-updates")?.addEventListener("click", () => navigateTo("latest"));
  document.getElementById("nav-programs")?.addEventListener("click", () => navigateTo("subscriptions"));
  document.getElementById("nav-downloads")?.addEventListener("click", () => navigateTo("downloads"));
  document.getElementById("nav-latest-episodes")?.addEventListener("click", () => navigateTo("latest"));
  document.getElementById("library-toggle")?.addEventListener("click", toggleLibrary);
  document.getElementById("add-sub-btn")?.addEventListener("click", showSubscribeDialog);

  // Player bar
  document.getElementById("play-pause-btn")?.addEventListener("click", () => player.togglePlay());
  document.getElementById("skip-back-btn")?.addEventListener("click", () => player.seekRelative(-15));
  document.getElementById("skip-fwd-btn")?.addEventListener("click", () => player.seekRelative(30));
  document.getElementById("speed-btn")?.addEventListener("click", () => player.cyclePlaybackRate());

  const progressTrack = document.getElementById("progress-track");
  if (progressTrack) {
    progressTrack.addEventListener("click", (e) => {
      const rect = progressTrack.getBoundingClientRect();
      const pct = (e.clientX - rect.left) / rect.width;
      player.seekTo(pct * (player.audio.duration || 0));
    });
  }

  const volumeBtn = document.getElementById("volume-btn");
  const volumeSlider = document.getElementById("volume-slider");
  if (volumeBtn && volumeSlider) {
    volumeBtn.addEventListener("click", () => volumeSlider.classList.toggle("hidden"));
    volumeSlider.addEventListener("input", (e) => player.setVolume(e.target.value / 100));
  }

  document.addEventListener("click", () => hideContextMenu());
  window.addEventListener("beforeunload", () => player.saveCurrentProgress());
}

// --- Navigation ---

function navigateTo(view, data) {
  currentView = view;
  updateNavHighlight(view);
  if (view === "home") loadHome();
  else if (view === "subscriptions") loadProgramList();
  else if (view === "podcast") { currentPodcast = data; loadPodcastDetail(data); }
  else if (view === "downloads") loadDownloads();
  else if (view === "latest") loadLatestEpisodes();
}

function updateNavHighlight(view) {
  document.querySelectorAll(".nav-item").forEach((el) => {
    el.classList.remove("bg-purple-600", "text-white");
    el.classList.add("text-zinc-700", "dark:text-zinc-300");
  });
  const map = { home: "nav-home", subscriptions: "nav-programs", downloads: "nav-downloads", latest: "nav-latest-episodes" };
  const id = map[view];
  if (id) {
    const el = document.getElementById(id);
    if (el) { el.classList.add("bg-purple-600", "text-white"); el.classList.remove("text-zinc-700", "dark:text-zinc-300"); }
  }
}

function toggleLibrary() {
  libraryCollapsed = !libraryCollapsed;
  const section = document.getElementById("library-items");
  const chevron = document.getElementById("library-chevron");
  if (section) section.classList.toggle("hidden", libraryCollapsed);
  if (chevron) chevron.style.transform = libraryCollapsed ? "rotate(-90deg)" : "";
}

// --- Sidebar ---

async function refreshCache() {
  const data = await api.getAppState();
  cachedSubs = data.subscriptions;
  cachedEpisodes = data.episodes;
  cachedSubs.forEach(storePodcast);
  cachedEpisodes.forEach((ep) => {
    ep._podcastTitle = ep.podcast_title;
    ep._artworkUrl = ep.podcast_artwork;
    storeEpisode(ep);
  });
  renderSidebarPodcasts(cachedSubs);
}

function renderSidebarPodcasts(subs) {
  const list = document.getElementById("podcast-list");
  if (!list) return;
  list.innerHTML = subs.length
    ? subs.map((p) => `
      <button class="flex items-center gap-2.5 w-full px-3 py-1.5 rounded-lg hover:bg-zinc-200 dark:hover:bg-zinc-700/60 transition-colors text-left group"
              onclick="onPodcastClick(${p.id})"
              oncontextmenu="event.preventDefault(); showPodcastContextMenu(event, ${p.id})">
        <img src="${p.artwork_url || ''}" class="w-7 h-7 rounded object-cover bg-zinc-300 dark:bg-zinc-600 flex-shrink-0" alt="" onerror="this.style.visibility='hidden'">
        <span class="text-sm truncate dark:text-zinc-200">${escapeHtml(p.title)}</span>
      </button>`).join("")
    : '<p class="px-3 text-xs text-zinc-400">구독 없음</p>';
}

function onPodcastClick(podcastId) {
  navigateTo("podcast", podStore[podcastId]);
}

// --- Context Menu ---

function showPodcastContextMenu(e, podcastId) {
  e.stopPropagation();
  contextMenuTarget = podStore[podcastId];
  const menu = document.getElementById("context-menu");
  if (!menu) return;
  menu.innerHTML = `
    <button onclick="unsubscribePodcast(${podcastId})" class="ctx-item">
      <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M8 12h8"/></svg>
      팔로우 취소
    </button>
    <button onclick="copyFeedLink()" class="ctx-item">
      <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M10 13a5 5 0 007.54.54l3-3a5 5 0 00-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 00-7.54-.54l-3 3a5 5 0 007.07 7.07l1.71-1.71"/></svg>
      링크 복사하기
    </button>
    <div class="ctx-divider"></div>
    <button onclick="onPodcastClick(${podcastId}); hideContextMenu()" class="ctx-item">
      <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M12 1a3 3 0 00-3 3v8a3 3 0 006 0V4a3 3 0 00-3-3z"/><path d="M19 10v2a7 7 0 01-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/></svg>
      프로그램으로 이동
    </button>
    <button onclick="openPodcastSettings(${podcastId})" class="ctx-item">
      <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 00.33 1.82l.06.06a2 2 0 01-2.83 2.83l-.06-.06a1.65 1.65 0 00-1.82-.33 1.65 1.65 0 00-1 1.51V21a2 2 0 01-4 0v-.09A1.65 1.65 0 009 19.4a1.65 1.65 0 00-1.82.33l-.06.06a2 2 0 01-2.83-2.83l.06-.06A1.65 1.65 0 004.68 15a1.65 1.65 0 00-1.51-1H3a2 2 0 010-4h.09A1.65 1.65 0 004.6 9a1.65 1.65 0 00-.33-1.82l-.06-.06a2 2 0 012.83-2.83l.06.06A1.65 1.65 0 009 4.68a1.65 1.65 0 001-1.51V3a2 2 0 014 0v.09a1.65 1.65 0 001 1.51 1.65 1.65 0 001.82-.33l.06-.06a2 2 0 012.83 2.83l-.06.06A1.65 1.65 0 0019.4 9a1.65 1.65 0 001.51 1H21a2 2 0 010 4h-.09a1.65 1.65 0 00-1.51 1z"/></svg>
      설정
    </button>
    <div class="ctx-divider"></div>
    <button class="ctx-item text-red-500">
      <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M15 9l-6 6M9 9l6 6"/></svg>
      다운로드 제거
    </button>`;
  menu.style.left = e.clientX + "px";
  menu.style.top = e.clientY + "px";
  menu.classList.remove("hidden");
}

function hideContextMenu() {
  document.getElementById("context-menu")?.classList.add("hidden");
}

function copyFeedLink() {
  if (contextMenuTarget) navigator.clipboard.writeText(contextMenuTarget.feed_url);
  hideContextMenu();
}

// --- Home View ---

async function loadHome() {
  const main = document.getElementById("main-content");
  if (!cachedEpisodes.length && !cachedSubs.length) {
    main.innerHTML = '<div class="flex items-center justify-center h-full text-zinc-400"><p>구독 중인 팟캐스트가 없습니다.<br>+ 버튼으로 RSS 피드를 추가하세요.</p></div>';
    return;
  }

  const allEpisodes = cachedEpisodes;

  // 재생 대기 목록: 채널별 최신 미재생 에피소드 1개씩
  const seenPodcasts = new Set();
  const queueEpisodes = [];
  for (const ep of allEpisodes) {
    if (!ep.played && !seenPodcasts.has(ep.podcast_id)) {
      seenPodcasts.add(ep.podcast_id);
      queueEpisodes.push(ep);
    }
  }

  const recentPlayed = allEpisodes.filter((e) => e.last_position > 0).slice(0, 10);

  main.innerHTML = `
    <div class="p-6 space-y-8">
      <section>
        <h2 class="text-xl font-bold mb-4 dark:text-white">재생 대기 목록</h2>
        <div class="flex gap-4 overflow-x-auto pb-2">
          ${queueEpisodes.length ? queueEpisodes.map((ep) => renderQueueCard(ep)).join("") : '<p class="text-zinc-400 text-sm">새 에피소드가 없습니다.</p>'}
        </div>
      </section>
      <section>
        <h2 class="text-xl font-bold mb-4 dark:text-white">최근 재생된 항목</h2>
        <div class="divide-y divide-zinc-200 dark:divide-zinc-700">
          ${recentPlayed.length ? recentPlayed.map((ep) => renderRecentRow(ep)).join("") : '<p class="text-zinc-400 text-sm">최근 재생 기록이 없습니다.</p>'}
        </div>
      </section>
    </div>`;
}

function renderQueueCard(ep) {
  const isPlaying = player.currentEpisode && player.currentEpisode.id === ep.id;
  const playing = isPlaying && !player.audio.paused;
  const pct = isPlaying && player.audio.duration
    ? (player.audio.currentTime / player.audio.duration * 100)
    : (ep.last_position > 0 && ep.duration ? (ep.last_position / ep.duration * 100) : 0);
  return `
    <div class="flex-shrink-0 w-72 bg-zinc-100 dark:bg-zinc-800/80 rounded-xl overflow-hidden cursor-pointer"
         onclick="onPlayEpisode(${ep.id})">
      <div class="relative">
        <img src="${ep._artworkUrl || ''}" class="w-full aspect-square object-cover bg-zinc-300 dark:bg-zinc-700" alt="" onerror="this.style.visibility='hidden'">
        <span class="absolute bottom-2 left-2 text-xs text-white bg-black/60 px-2 py-0.5 rounded">${ep.last_position > 0 ? '재개 · ' : ''}${formatTimeAgo(ep.published_at)}</span>
      </div>
      <div class="p-3">
        <p class="text-sm font-medium line-clamp-2 dark:text-white">${escapeHtml(ep.title)}</p>
        <div class="flex items-center gap-2 mt-2">
          <button class="text-purple-500 flex-shrink-0" onclick="event.stopPropagation(); onPlayEpisode(${ep.id})">
            ${playing ? iconPause(14) : iconPlay(14)}
          </button>
          <div class="flex-1 h-1 bg-zinc-300 dark:bg-zinc-600 rounded-full overflow-hidden">
            <div data-ep-progress="${ep.id}" class="h-full bg-purple-500 rounded-full" style="width:${pct}%"></div>
          </div>
          <span data-ep-time="${ep.id}" class="text-xs text-zinc-400 flex-shrink-0">${isPlaying ? formatTime(player.audio.currentTime) + ' / ' + formatTime(player.audio.duration) : formatDurationMinutes(ep.duration)}</span>
          <button class="text-zinc-400 hover:text-zinc-600 dark:hover:text-zinc-300 flex-shrink-0" onclick="event.stopPropagation(); downloadEp(${ep.id})" title="다운로드">
            ${iconAddCircle()}
          </button>
          <button class="text-zinc-400 hover:text-zinc-600 dark:hover:text-zinc-300 flex-shrink-0" onclick="event.stopPropagation()" title="더보기">
            <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 24 24"><circle cx="5" cy="12" r="2"/><circle cx="12" cy="12" r="2"/><circle cx="19" cy="12" r="2"/></svg>
          </button>
        </div>
      </div>
    </div>`;
}

function renderRecentRow(ep) {
  const isPlaying = player.currentEpisode && player.currentEpisode.id === ep.id;
  const playing = isPlaying && !player.audio.paused;
  const pct = isPlaying && player.audio.duration
    ? (player.audio.currentTime / player.audio.duration * 100)
    : (ep.last_position > 0 && ep.duration ? (ep.last_position / ep.duration * 100) : 0);
  return `
    <div class="flex gap-4 py-3 cursor-pointer hover:bg-zinc-50 dark:hover:bg-zinc-800/50 rounded-lg px-2 transition-colors"
         onclick="onPlayEpisode(${ep.id})">
      <img src="${ep._artworkUrl || ''}" class="w-16 h-16 rounded-lg object-cover bg-zinc-200 dark:bg-zinc-700 flex-shrink-0" alt="" onerror="this.style.visibility='hidden'">
      <div class="flex-1 min-w-0">
        <div class="flex items-start justify-between">
          <div class="min-w-0 flex-1">
            <p class="text-sm font-medium truncate dark:text-white">${escapeHtml(ep.title)}</p>
            <p class="text-xs text-zinc-400">${escapeHtml(ep._podcastTitle || '')}</p>
          </div>
          <span class="text-xs text-zinc-400 flex-shrink-0 ml-2">${formatTimeAgo(ep.published_at)}</span>
        </div>
        <div class="flex items-center gap-2 mt-2">
          <button class="text-purple-500 flex-shrink-0" onclick="event.stopPropagation(); onPlayEpisode(${ep.id})">
            ${playing ? iconPause(14) : iconPlay(14)}
          </button>
          <div class="flex-1 h-1 bg-zinc-200 dark:bg-zinc-600 rounded-full overflow-hidden">
            <div data-ep-progress="${ep.id}" class="h-full bg-purple-500 rounded-full" style="width:${pct}%"></div>
          </div>
          <span data-ep-time="${ep.id}" class="text-xs text-zinc-400 flex-shrink-0">${isPlaying ? formatTime(player.audio.currentTime) + ' / ' + formatTime(player.audio.duration) : formatDurationMinutes(ep.duration)}</span>
          <button class="text-zinc-400 hover:text-zinc-600 dark:hover:text-zinc-300 flex-shrink-0" onclick="event.stopPropagation(); downloadEp(${ep.id})" title="다운로드">
            ${iconAddCircle()}
          </button>
          <button class="text-zinc-400 hover:text-zinc-600 dark:hover:text-zinc-300 flex-shrink-0" onclick="event.stopPropagation()" title="더보기">
            <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 24 24"><circle cx="5" cy="12" r="2"/><circle cx="12" cy="12" r="2"/><circle cx="19" cy="12" r="2"/></svg>
          </button>
        </div>
      </div>
    </div>`;
}

// --- Latest Episodes ---

async function loadLatestEpisodes() {
  const main = document.getElementById("main-content");
  const allEpisodes = cachedEpisodes;

  main.innerHTML = `
    <div class="p-6">
      <div class="flex items-center justify-between mb-4">
        <h2 class="text-xl font-bold dark:text-white">최신 에피소드</h2>
      </div>
      <div class="divide-y divide-zinc-200 dark:divide-zinc-700">
        ${allEpisodes.slice(0, 50).map((ep) => renderEpisodeRow(ep)).join("")}
      </div>
    </div>`;
}

// --- Podcast Detail ---

async function loadPodcastDetail(podcast) {
  const main = document.getElementById("main-content");
  main.innerHTML = renderSpinner();

  const detail = await api.getPodcastDetail(podcast.id);
  if (!detail.podcast) return;
  podcast = detail.podcast;
  storePodcast(podcast);
  const episodes = detail.episodes;
  episodes.forEach((ep) => {
    ep._podcastTitle = podcast.title;
    ep._artworkUrl = podcast.artwork_url;
    storeEpisode(ep);
  });

  main.innerHTML = `
    <div class="p-6">
      <div class="flex gap-6 mb-6">
        <img src="${podcast.artwork_url || ''}" class="w-40 h-40 rounded-xl object-cover bg-zinc-200 dark:bg-zinc-700 flex-shrink-0" alt="" onerror="this.classList.add('hidden')">
        <div class="flex-1 min-w-0">
          <h2 class="text-2xl font-bold dark:text-white">${escapeHtml(podcast.title)}</h2>
          <p class="text-zinc-500 dark:text-zinc-400 mt-2 text-sm line-clamp-3">${escapeHtml(podcast.description || '')}</p>
          <div class="flex gap-2 mt-4">
            <button onclick="refreshPodcast(${podcast.id})" class="px-4 py-1.5 bg-purple-600 text-white text-sm rounded-full hover:bg-purple-700 transition-colors">새로고침</button>
            <button onclick="unsubscribePodcast(${podcast.id})" class="px-4 py-1.5 bg-zinc-200 dark:bg-zinc-700 text-zinc-700 dark:text-zinc-300 text-sm rounded-full hover:bg-zinc-300 dark:hover:bg-zinc-600 transition-colors">구독 해제</button>
          </div>
        </div>
      </div>
      <div class="flex items-center justify-between mb-3">
        <h3 class="text-lg font-semibold dark:text-white">최신 에피소드</h3>
      </div>
      <div class="divide-y divide-zinc-200 dark:divide-zinc-700">
        ${episodes.map((ep) => renderEpisodeRow(ep)).join("")}
      </div>
    </div>`;
}

function renderEpisodeRow(ep) {
  const isPlaying = player.currentEpisode && player.currentEpisode.id === ep.id;
  const played = ep.played ? "opacity-40" : "";
  const bgHighlight = isPlaying ? "bg-zinc-100 dark:bg-zinc-800" : "";

  return `
    <div class="flex gap-4 py-4 px-2 rounded-lg transition-colors hover:bg-zinc-50 dark:hover:bg-zinc-800/50 ${played} ${bgHighlight}">
      <img src="${ep._artworkUrl || ''}" class="w-[72px] h-[72px] rounded-lg object-cover bg-zinc-200 dark:bg-zinc-700 flex-shrink-0 cursor-pointer" alt=""
           onclick="onPlayEpisode(${ep.id})" onerror="this.style.visibility='hidden'">
      <div class="flex-1 min-w-0">
        <div class="flex items-start justify-between">
          <div class="min-w-0 flex-1">
            <p class="text-xs text-zinc-400 mb-0.5">${formatTimeAgo(ep.published_at)}</p>
            <p class="text-sm font-semibold truncate dark:text-white">${escapeHtml(ep.title)}</p>
            <p class="text-xs text-zinc-400 mt-0.5">${escapeHtml(ep._podcastTitle || '')}</p>
          </div>
          <div class="flex items-center gap-1 flex-shrink-0 ml-2">
            <button onclick="downloadEp(${ep.id})" class="p-1 rounded-full hover:bg-zinc-200 dark:hover:bg-zinc-700 text-zinc-400 transition-colors" title="다운로드">
              ${ep.local_path ? iconDownloaded() : iconAddCircle()}
            </button>
            <button class="p-1 rounded-full hover:bg-zinc-200 dark:hover:bg-zinc-700 text-zinc-400 transition-colors" title="더보기">
              <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 24 24"><circle cx="12" cy="5" r="2"/><circle cx="12" cy="12" r="2"/><circle cx="12" cy="19" r="2"/></svg>
            </button>
          </div>
        </div>
        <div class="flex items-center gap-2 mt-2">
          ${isPlaying && !player.audio.paused
            ? `<button onclick="player.togglePlay()" class="text-purple-500">${iconPause(16)}</button>
               <div class="flex-1 h-1 bg-zinc-200 dark:bg-zinc-600 rounded-full overflow-hidden cursor-pointer"
                    onclick="seekEpisodeProgress(event, this)">
                 <div data-ep-progress="${ep.id}" class="h-full bg-purple-500 rounded-full" style="width:${player.audio.duration ? (player.audio.currentTime / player.audio.duration * 100) : 0}%"></div>
               </div>
               <span data-ep-time="${ep.id}" class="text-xs text-zinc-400">${formatTime(player.audio.currentTime)} / ${formatTime(player.audio.duration)}</span>`
            : `<button onclick="onPlayEpisode(${ep.id})" class="text-purple-500 text-xs font-medium flex items-center gap-1">${iconPlay(14)} 재생</button>
               <span class="text-xs text-zinc-400 ml-auto">${formatDurationMinutes(ep.duration)}</span>`
          }
        </div>
      </div>
    </div>`;
}

function seekEpisodeProgress(e, el) {
  const rect = el.getBoundingClientRect();
  const pct = (e.clientX - rect.left) / rect.width;
  player.seekTo(pct * (player.audio.duration || 0));
}

// --- Programs List ---

async function loadProgramList() {
  const main = document.getElementById("main-content");
  const subs = await api.getSubscriptions();
  subs.forEach(storePodcast);
  main.innerHTML = subs.length
    ? `<div class="p-6">
        <h2 class="text-xl font-bold mb-4 dark:text-white">프로그램</h2>
        <div class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-4">
          ${subs.map((p) => `
            <button class="text-left group"
                    onclick="onPodcastClick(${p.id})"
                    oncontextmenu="event.preventDefault(); showPodcastContextMenu(event, ${p.id})">
              <img src="${p.artwork_url || ''}" class="w-full aspect-square rounded-xl object-cover bg-zinc-200 dark:bg-zinc-700 group-hover:shadow-lg transition-shadow" alt="" onerror="this.classList.add('hidden')">
              <p class="mt-2 text-sm font-medium truncate dark:text-white">${escapeHtml(p.title)}</p>
            </button>`).join("")}
        </div>
      </div>`
    : '<div class="flex items-center justify-center h-full text-zinc-400"><p>구독 중인 팟캐스트가 없습니다.</p></div>';
}

// --- Downloads ---

async function loadDownloads() {
  const main = document.getElementById("main-content");
  const episodes = await api.getDownloadedEpisodes();
  episodes.forEach((ep) => {
    ep._podcastTitle = ep.podcast_title;
    ep._artworkUrl = ep.podcast_artwork;
    storeEpisode(ep);
  });
  main.innerHTML = `
    <div class="p-6">
      <h2 class="text-xl font-bold mb-4 dark:text-white">다운로드된 항목</h2>
      ${episodes.length
        ? `<div class="divide-y divide-zinc-200 dark:divide-zinc-700">${episodes.map((ep) => renderEpisodeRow(ep)).join("")}</div>`
        : '<p class="text-zinc-400">다운로드된 에피소드가 없습니다.</p>'}
    </div>`;
}

// --- Actions ---

async function onPlayEpisode(episodeId) {
  const ep = epStore[episodeId];
  if (!ep) return;
  await player.play(ep, ep._podcastTitle, ep._artworkUrl);
  if (currentView === "podcast" && currentPodcast) loadPodcastDetail(currentPodcast);
  else if (currentView === "home") loadHome();
  else if (currentView === "latest") loadLatestEpisodes();
  else if (currentView === "downloads") loadDownloads();
}

async function downloadEp(episodeId) {
  await api.downloadEpisode(episodeId);
  if (currentView === "podcast" && currentPodcast) loadPodcastDetail(currentPodcast);
  else if (currentView === "home") loadHome();
  else if (currentView === "downloads") loadDownloads();
}

async function refreshPodcast(podcastId) {
  await api.refreshFeed(podcastId);
  if (currentPodcast && currentPodcast.id === podcastId) loadPodcastDetail(currentPodcast);
  refreshCache();
}

async function unsubscribePodcast(podcastId) {
  hideContextMenu();
  await api.unsubscribe(podcastId);
  currentPodcast = null;
  await refreshCache();
  navigateTo("home");
}

function showSubscribeDialog() {
  const main = document.getElementById("main-content");
  main.innerHTML = `
    <div class="p-6">
      <h2 class="text-xl font-bold mb-4 dark:text-white">구독 추가</h2>
      <div class="flex gap-2">
        <input id="search-url-input" type="text" placeholder="팟캐스트 RSS 피드 URL 입력..."
               class="flex-1 px-4 py-2 rounded-lg bg-zinc-100 dark:bg-zinc-800 border border-zinc-200 dark:border-zinc-700 text-sm dark:text-white focus:outline-none focus:border-purple-500 transition-colors"
               onkeydown="if(event.key==='Enter')subscribeFromInput()">
        <button onclick="subscribeFromInput()" class="px-4 py-2 bg-purple-600 text-white text-sm rounded-lg hover:bg-purple-700 transition-colors">구독</button>
      </div>
      <div id="subscribe-error"></div>
    </div>`;
  document.getElementById("search-url-input")?.focus();
}

async function subscribeFromInput() {
  const input = document.getElementById("search-url-input");
  const url = input?.value?.trim();
  if (!url) return;
  try {
    const podcast = await api.subscribe(url);
    storePodcast(podcast);
    await refreshCache();
    if (podcast) navigateTo("podcast", podcast);
  } catch (e) {
    const err = document.getElementById("subscribe-error");
    if (err) err.innerHTML = `<p class="text-red-500 mt-4 text-sm">피드를 불러올 수 없습니다: ${escapeHtml(String(e))}</p>`;
  }
}

// --- Settings Modal ---

async function openPodcastSettings(podcastId) {
  hideContextMenu();
  const settings = await api.getPodcastSettings(podcastId);
  const podcast = podStore[podcastId];
  const overlay = document.getElementById("modal-overlay");
  const modal = document.getElementById("settings-modal");

  document.getElementById("modal-title").textContent = podcast ? podcast.title : "설정";
  document.getElementById("setting-notify").checked = !!settings.notify;
  document.getElementById("setting-order-newest").checked = settings.episode_order === "newest";
  document.getElementById("setting-order-oldest").checked = settings.episode_order === "oldest";
  document.getElementById("setting-hide-played").value = settings.hide_played ? "1" : "0";
  document.getElementById("setting-auto-download").value = settings.auto_download;
  document.getElementById("setting-remove-played").value = settings.remove_played;
  document.getElementById("setting-playback-speed").value = String(settings.playback_speed);

  document.getElementById("settings-save-btn").onclick = async () => {
    const newSettings = {
      notify: document.getElementById("setting-notify").checked ? 1 : 0,
      episode_order: document.getElementById("setting-order-newest").checked ? "newest" : "oldest",
      hide_played: document.getElementById("setting-hide-played").value === "1" ? 1 : 0,
      auto_download: document.getElementById("setting-auto-download").value,
      remove_played: document.getElementById("setting-remove-played").value,
      playback_speed: parseFloat(document.getElementById("setting-playback-speed").value),
    };
    await api.savePodcastSettings(podcastId, newSettings);
    closeSettingsModal();
  };

  overlay.classList.remove("hidden");
  overlay.classList.add("flex");
}

function closeSettingsModal() {
  const overlay = document.getElementById("modal-overlay");
  if (overlay) {
    overlay.classList.add("hidden");
    overlay.classList.remove("flex");
  }
}

// --- Theme ---

function _storage() {
  try { return localStorage; } catch { return null; }
}

function initTheme() {
  const saved = _storage()?.getItem("theme") ?? null;
  if (saved === "dark" || (!saved && window.matchMedia("(prefers-color-scheme: dark)").matches)) {
    document.documentElement.classList.add("dark");
  } else {
    document.documentElement.classList.remove("dark");
  }
  updateThemeUI();
}

function toggleTheme() {
  const isDark = document.documentElement.classList.toggle("dark");
  _storage()?.setItem("theme", isDark ? "dark" : "light");
  updateThemeUI();
}

function updateThemeUI() {
  const isDark = document.documentElement.classList.contains("dark");
  const iconDark = document.getElementById("theme-icon-dark");
  const iconLight = document.getElementById("theme-icon-light");
  const label = document.getElementById("theme-label");
  if (iconDark) iconDark.classList.toggle("hidden", !isDark);
  if (iconLight) iconLight.classList.toggle("hidden", isDark);
  if (label) label.textContent = isDark ? "다크 모드" : "라이트 모드";
}

// --- Helpers ---

function renderSpinner() {
  return '<div class="flex items-center justify-center h-full"><div class="animate-spin w-8 h-8 border-2 border-purple-500 border-t-transparent rounded-full"></div></div>';
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

function iconAddCircle() {
  return '<svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M12 8v8m-4-4h8"/></svg>';
}

function iconDownloaded() {
  return '<svg class="w-4 h-4 text-purple-500" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M9 12l2 2 4-4"/></svg>';
}
