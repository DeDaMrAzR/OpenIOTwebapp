<template>
    <div>
      <p>A simple companion web app for OpenBekenIOT-equipped devices by <a href="https://github.com/btsimonh">btsimonh</a>.</p>
      <p>This is a lightweight JavaScript web app built with Vue.js as a single-file component (.vue) and loaded directly from the device. The intent is to provide a richer UI while keeping the device UI simple and small.</p>
		<p v-if="webappVersion"><strong>WebApp version</strong> {{webappVersion}}</p>
		<p v-if="updateUrl"><button class="iot-shell-button" type="button" @click="openUpdater">Update WebApp</button></p>
    </div>
</template>

<script>
  module.exports = {
		data() {
			return { updateUrl: '', webappVersion: '' };
		},
		methods: {
			openUpdater() {
				window.location.assign(this.updateUrl);
			}
		},
		async mounted() {
			try {
				const root = new URL(window.root, window.location.href);
				const response = await fetch(new URL('startup.js', root), { method: 'HEAD', cache: 'no-store' });
				if (response.ok && response.headers.get('X-OpenIOT-WebApp-Updater') === '1') {
					this.webappVersion = response.headers.get('X-OpenIOT-WebApp-Version') || '';
					const update = new URL('update/', root);
					update.searchParams.set('device', new URL('/app', window.location.href).href);
					this.updateUrl = update.href;
				}
			} catch {
				// Static hosts may omit CORS headers on HEAD responses.
			}
		},
  }
//@ sourceURL=/vue/about.vue
</script>
