async function waitForApi() {
  return new Promise((resolve) => {
    if (window.pywebview && window.pywebview.api) {
      resolve(window.pywebview.api);
      return;
    }
    window.addEventListener("pywebviewready", () => {
      resolve(window.pywebview.api);
    });
  });
}

const api = {
  async getSubscriptions() {
    const pyApi = await waitForApi();
    return pyApi.get_subscriptions();
  },

  async subscribe(url) {
    const pyApi = await waitForApi();
    return pyApi.subscribe(url);
  },

  async unsubscribe(podcastId) {
    const pyApi = await waitForApi();
    return pyApi.unsubscribe(podcastId);
  },

  async getEpisodes(podcastId) {
    const pyApi = await waitForApi();
    return pyApi.get_episodes(podcastId);
  },

  async getAppState() {
    const pyApi = await waitForApi();
    return pyApi.get_app_state();
  },

  async getPodcastDetail(podcastId) {
    const pyApi = await waitForApi();
    return pyApi.get_podcast_detail(podcastId);
  },

  async refreshFeed(podcastId) {
    const pyApi = await waitForApi();
    return pyApi.refresh_feed(podcastId);
  },

  async saveProgress(episodeId, position) {
    const pyApi = await waitForApi();
    return pyApi.save_progress(episodeId, position);
  },

  async getProgress(episodeId) {
    const pyApi = await waitForApi();
    return pyApi.get_progress(episodeId);
  },

  async downloadEpisode(episodeId) {
    const pyApi = await waitForApi();
    return pyApi.download_episode(episodeId);
  },

  async getDownloadedEpisodes() {
    const pyApi = await waitForApi();
    return pyApi.get_downloaded_episodes();
  },

  async getPodcastSettings(podcastId) {
    const pyApi = await waitForApi();
    return pyApi.get_podcast_settings(podcastId);
  },

  async savePodcastSettings(podcastId, settings) {
    const pyApi = await waitForApi();
    return pyApi.save_podcast_settings(podcastId, settings);
  },
};

window.api = api;
