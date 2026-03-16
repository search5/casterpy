const player = {
  audio: new Audio(),
  currentEpisode: null,
  currentPodcastTitle: "",
  currentArtworkUrl: "",
  playbackRate: 1,
  _saveInterval: null,

  init() {
    this.audio.addEventListener("timeupdate", () => this.onTimeUpdate());
    this.audio.addEventListener("loadedmetadata", () => this.onMetadataLoaded());
    this.audio.addEventListener("ended", () => this.onEnded());
    this.audio.addEventListener("play", () => this.updatePlayButton(true));
    this.audio.addEventListener("pause", () => this.updatePlayButton(false));
  },

  async play(episode, podcastTitle, artworkUrl) {
    if (this.currentEpisode && this.currentEpisode.id === episode.id) {
      if (this.audio.paused) {
        this.audio.play();
      } else {
        this.audio.pause();
      }
      return;
    }

    this.currentEpisode = episode;
    this.currentPodcastTitle = podcastTitle;
    this.currentArtworkUrl = artworkUrl;
    const src = episode.local_path
      ? "file://" + episode.local_path
      : episode.audio_url;
    this.audio.src = src;
    this.audio.playbackRate = this.playbackRate;
    this.audio.play().catch(() => {});
    this.updatePlayerBar(episode, podcastTitle, artworkUrl);
    this.startAutoSave();

    // Restore saved position after play starts (async to not block user gesture)
    api.getProgress(episode.id).then((progress) => {
      if (progress > 0) {
        this.audio.currentTime = progress;
      }
    });
  },

  togglePlay() {
    if (!this.currentEpisode) return;
    if (this.audio.paused) {
      this.audio.play();
    } else {
      this.audio.pause();
    }
  },

  seekRelative(seconds) {
    if (!this.currentEpisode) return;
    this.audio.currentTime = Math.max(
      0,
      Math.min(this.audio.duration || 0, this.audio.currentTime + seconds)
    );
  },

  seekTo(time) {
    if (!this.currentEpisode) return;
    this.audio.currentTime = time;
  },

  setPlaybackRate(rate) {
    this.playbackRate = rate;
    this.audio.playbackRate = rate;
    const btn = document.getElementById("speed-btn");
    if (btn) btn.textContent = rate + "x";
  },

  cyclePlaybackRate() {
    const rates = [1, 1.25, 1.5, 1.75, 2];
    const idx = rates.indexOf(this.playbackRate);
    const next = rates[(idx + 1) % rates.length];
    this.setPlaybackRate(next);
  },

  setVolume(value) {
    this.audio.volume = value;
  },

  onTimeUpdate() {
    const current = this.audio.currentTime;
    const duration = this.audio.duration || 0;
    const pct = duration > 0 ? (current / duration) * 100 : 0;

    // Bottom player bar
    const progressBar = document.getElementById("progress-bar");
    if (progressBar && duration > 0) {
      progressBar.style.width = pct + "%";
    }
    const currentTimeEl = document.getElementById("current-time");
    if (currentTimeEl) {
      currentTimeEl.textContent = formatTime(current);
    }
    const remainEl = document.getElementById("remain-time");
    if (remainEl && duration > 0) {
      remainEl.textContent = "-" + formatTime(duration - current);
    }

    // Inline episode progress bars in main content
    if (this.currentEpisode) {
      const epId = this.currentEpisode.id;
      document.querySelectorAll(`[data-ep-progress="${epId}"]`).forEach((el) => {
        el.style.width = pct + "%";
      });
      document.querySelectorAll(`[data-ep-time="${epId}"]`).forEach((el) => {
        el.textContent = formatTime(current) + " / " + formatTime(duration);
      });
    }
  },

  onMetadataLoaded() {
    const durationEl = document.getElementById("duration-time");
    if (durationEl) {
      durationEl.textContent = formatTime(this.audio.duration);
    }
  },

  onEnded() {
    if (this.currentEpisode) {
      api.saveProgress(this.currentEpisode.id, 0);
    }
    this.stopAutoSave();
  },

  updatePlayButton(playing) {
    const btn = document.getElementById("play-pause-btn");
    if (btn) {
      btn.innerHTML = playing ? iconPause(20) : iconPlay(20);
    }
  },

  updatePlayerBar(episode, podcastTitle, artworkUrl) {
    const bar = document.getElementById("player-bar");
    if (bar) bar.classList.remove("hidden");

    const img = document.getElementById("player-artwork");
    if (img) img.src = artworkUrl || "";

    const titleEl = document.getElementById("player-title");
    if (titleEl) titleEl.textContent = episode.title;

    const podEl = document.getElementById("player-podcast");
    if (podEl) podEl.textContent = podcastTitle || "";
  },

  startAutoSave() {
    this.stopAutoSave();
    this._saveInterval = setInterval(() => {
      if (this.currentEpisode && !this.audio.paused) {
        api.saveProgress(this.currentEpisode.id, this.audio.currentTime);
      }
    }, 5000);
  },

  stopAutoSave() {
    if (this._saveInterval) {
      clearInterval(this._saveInterval);
      this._saveInterval = null;
    }
  },

  async saveCurrentProgress() {
    if (this.currentEpisode && this.audio.currentTime > 0) {
      await api.saveProgress(this.currentEpisode.id, this.audio.currentTime);
    }
  },
};

function formatTime(seconds) {
  if (!seconds || isNaN(seconds)) return "0:00";
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = Math.floor(seconds % 60);
  if (h > 0) {
    return `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  }
  return `${m}:${String(s).padStart(2, "0")}`;
}

function formatTimeAgo(dateStr) {
  if (!dateStr) return "";
  const now = new Date();
  const date = new Date(dateStr);
  const diffMs = now - date;
  const diffMin = Math.floor(diffMs / 60000);
  const diffHr = Math.floor(diffMs / 3600000);
  const diffDay = Math.floor(diffMs / 86400000);
  if (diffMin < 60) return `${diffMin}분 전`;
  if (diffHr < 24) return `${diffHr}시간 전`;
  if (diffDay < 30) return `${diffDay}일 전`;
  return date.toLocaleDateString();
}

function formatDurationMinutes(seconds) {
  if (!seconds) return "";
  const m = Math.ceil(seconds / 60);
  return `${m}분`;
}

// --- SVG Icon helpers ---

function iconPlay(size = 16) {
  return `<svg width="${size}" height="${size}" fill="currentColor" viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg>`;
}

function iconPause(size = 16) {
  return `<svg width="${size}" height="${size}" fill="currentColor" viewBox="0 0 24 24"><path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/></svg>`;
}

window.player = player;
