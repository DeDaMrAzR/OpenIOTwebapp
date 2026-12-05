<template>
	<div class="iot-shell">
		<header class="iot-shell-header">
			<div class="iot-shell-brand"><strong>OpenIOT</strong><span>WebApp</span></div>
			<a v-if="nativeurl" :href="nativeurl" target="_blank" rel="noopener noreferrer">Native device UI</a>
		</header>

		<!-- Tab links -->
		<nav class="iot-shell-nav" aria-label="WebApp sections">
			<button v-for="item in tabs" :key="item.id" type="button" class="tablinks"
				:class="{ active: tab === item.id }" :aria-current="tab === item.id ? 'page' : null"
				@click="open(item.id)">{{item.label}}</button>
		</nav>

		<main class="iot-shell-main">
			<!-- Tab content -->
			<div class="tabcontent iot-log-panel" v-show="tab === 'Logs'">
				<h1>Logs</h1>
				<logs-controller></logs-controller>
			</div>

			<div class="tabcontent iot-config-panel" v-if="tab === 'Config'">
				<h1>Config</h1>
				<config-controller>
					<status-controller slot="channel-controls"></status-controller>
				</config-controller>
			</div>

			<div class="tabcontent" v-if="tab === 'About'">
				<h1>About</h1>
				<about-controller></about-controller>
			</div>

			<div class="tabcontent" v-if="tab === 'Maintenance'">
				<div class="iot-maintenance">
					<h1>Maintenance</h1>
					<nav class="iot-maintenance-nav" aria-label="Maintenance sections">
						<button v-for="item in maintenanceSections" :key="item.name" class="iot-shell-button" type="button"
							:aria-current="maintenanceTab === item.name ? 'page' : null"
							@click="maintenanceTab = item.name">{{item.name}}</button>
					</nav>
					<h2 class="iot-maintenance-title">{{maintenanceTab}}</h2>
					<component v-for="item in maintenanceSections" v-if="maintenanceTab === item.name"
						:key="item.name" :is="item.component"></component>
				</div>
			</div>
			<div class="tabcontent" v-if="tab === 'Tools'">
				<h1>Tools</h1>
				<tools-controller></tools-controller>
			</div>
			<div class="tabcontent" v-if="tab === 'Import'">
				<h1>Import</h1>
				<import-controller></import-controller>
			</div>

			<div class="tabcontent" v-if="tab === 'GPIODoctor'">
				<h1>GPIO Finder</h1>
				<p class="helperNote">For best results, update OpenBeken to the latest version. Otherwise, some values may not display correctly.</p>
				<gpio-finder-controller></gpio-finder-controller>
			</div>
		</main>
	</div>
</template>

<script>
  module.exports = {
  components: {
    'ota-controller': window.getComponent('ota'),
    'filesystem-controller': window.getComponent('filesystem'),
    'config-controller': window.getComponent('config'),
    'flash-controller': window.getComponent('flash'),
    'status-controller': window.getComponent('status'),
    'logs-controller': window.getComponent('logs'),
    'tools-controller': window.getComponent('tools'),
    'import-controller': window.getComponent('import'),
    'gpio-finder-controller': window.getComponent('gpio-finder'),
    'about-controller': window.getComponent('about'),
  },
      
    data: ()=>{
      return {
        tab: 'Config',
		tabs: [
			{ id: 'Config', label: 'Config' },
			{ id: 'Logs', label: 'Logs' },
			{ id: 'GPIODoctor', label: 'GPIO Finder' },
			{ id: 'Import', label: 'Import' },
			{ id: 'Maintenance', label: 'Maintenance' },
			{ id: 'Tools', label: 'Tools' },
			{ id: 'About', label: 'About' }
		],
		maintenanceTab: 'OTA',
		maintenanceSections: [
			{ name: 'OTA', component: 'ota-controller' },
			{ name: 'Flash', component: 'flash-controller' },
			{ name: 'Filesystem', component: 'filesystem-controller' }
		],
		nativeurl: '',

      }
    },
    methods:{
        open(name) {
            console.log('select tab '+name);
            this.tab = name;
           // console.log("GPIO controller is " + window.getComponent('gpioDoctor'));
        },       
        
    },
    mounted (){
        this.nativeurl = window.device+'/';
        console.log('mounted myComponent');
    }
  }
//@ sourceURL=/vue/myComponent.vue
</script>

<style scoped>
	.iot-shell {
		--iot-text: #17283a;
		--iot-muted: #526579;
		--iot-line: #dce5ed;
		--iot-accent: #255a70;
		--iot-accent-soft: #e3eff4;
		display: grid;
		grid-template-columns: 12rem minmax(0, 1fr);
		grid-template-rows: auto minmax(0, 1fr);
		height: 100%;
		color: var(--iot-text);
		background: #f5f7fa;
	}

	.iot-shell-header {
		grid-column: 1 / -1;
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: .75rem;
		padding: .9rem clamp(.875rem, 2vw, 1.5rem);
		border-bottom: 1px solid var(--iot-line);
		background: #fff;
	}

	.iot-shell-brand {
		display: flex;
		align-items: baseline;
		gap: .55rem;
		white-space: nowrap;
	}

	.iot-shell-brand strong {
		font-size: 1.2rem;
		letter-spacing: -.045em;
	}

	.iot-shell-brand span {
		color: var(--iot-muted);
		font-size: .8rem;
	}

	.iot-shell-header a {
		color: var(--iot-accent);
		font-size: .875rem;
		font-weight: 600;
	}

	.helperNote {
		margin: 0 0 1.25rem;
		font-size: .875rem;
		color: var(--iot-muted);
	}

	/* Style the tab */
	.iot-shell-nav {
		min-height: 0;
		overflow: auto;
		padding: 1.15rem .75rem;
		border-right: 1px solid var(--iot-line);
		background: #fff;
	}

	/* Style the buttons that are used to open the tab content */
	.iot-shell-nav .tablinks {
		display: block;
		box-sizing: border-box;
		width: 100%;
		min-height: 2.15rem;
		margin: 0 0 .12rem;
		padding: .34rem .625rem;
		border: 1px solid transparent;
		border-radius: .45rem;
		color: var(--iot-text);
		background: transparent;
		font: inherit;
		font-size: .875rem;
		text-align: left;
		cursor: pointer;
	}

	/* Change background color of buttons on hover */
	.iot-shell-nav .tablinks:hover {
		background: #f1f6f8;
	}

	/* Create an active/current tablink class */
	.iot-shell-nav .tablinks.active {
		border-color: #cbdee7;
		color: #154458;
		background: var(--iot-accent-soft);
		font-weight: 650;
	}

	.iot-shell-nav .tablinks:focus-visible,
	.iot-shell-header a:focus-visible {
		outline: 2px solid var(--iot-accent);
		outline-offset: 2px;
	}

	.iot-shell-main {
		display: flex;
		min-width: 0;
		min-height: 0;
	}

	/* Style the tab content */
	.iot-shell-main .tabcontent {
		box-sizing: border-box;
		width: 100%;
		min-width: 0;
		overflow: auto;
		padding: 1.35rem clamp(.875rem, 3vw, 2.15rem) 2rem;
	}

	.iot-shell-main .tabcontent > h1 {
		margin: 0 0 1rem;
		font-size: clamp(1.4rem, 3vw, 1.9rem);
		line-height: 1.25;
		letter-spacing: -.035em;
	}

	.iot-shell-main .iot-config-panel > h1,
	.iot-shell-main .iot-maintenance {
		max-width: 68rem;
		margin-right: auto;
		margin-left: auto;
	}

	.iot-maintenance > h1 {
		margin: 0 0 .75rem;
		font-size: clamp(1.4rem, 3vw, 1.9rem);
		line-height: 1.25;
		letter-spacing: -.035em;
	}

	.iot-maintenance-nav {
		display: flex;
		flex-wrap: wrap;
		gap: .4rem;
		margin-bottom: 1rem;
	}

	.iot-shell .iot-shell-button {
		min-height: 2.15rem;
		padding: .35rem .65rem;
		border: 1px solid var(--iot-line);
		border-radius: .45rem;
		color: var(--iot-text);
		background: #fff;
		font: inherit;
		font-size: .875rem;
		cursor: pointer;
	}

	.iot-maintenance-nav button[aria-current=page] {
		border-color: #cbdee7;
		color: #154458;
		background: var(--iot-accent-soft);
		font-weight: 650;
	}

	.iot-shell .iot-shell-button:focus-visible {
		outline: 2px solid var(--iot-accent);
		outline-offset: 2px;
	}

	.iot-maintenance-title {
		margin: 0 0 .65rem;
		font-size: 1.2rem;
	}

	.iot-maintenance .helpBox {
		padding: 8px 10px;
		border: 1px solid rgba(0, 0, 0, .12);
		border-radius: 6px;
		background: rgba(0, 0, 0, .02);
		font-size: .85em;
		line-height: 1.25;
		overflow-wrap: anywhere;
	}

	.iot-maintenance .helpBox p {
		margin: 0;
	}

	.iot-maintenance .helpBox p + p {
		margin-top: 6px;
	}

	.iot-maintenance .toolbarRow {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 6px;
	}

	.iot-maintenance .maintenance-workspace button,
	.iot-maintenance .maintenance-workspace select,
	.iot-maintenance .maintenance-workspace input[type=file] {
		box-sizing: border-box;
		max-width: 100%;
	}

	.iot-maintenance .maintenance-workspace button:focus-visible,
	.iot-maintenance .maintenance-workspace select:focus-visible,
	.iot-maintenance .maintenance-workspace input:focus-visible {
		outline: 2px solid #2563eb;
		outline-offset: 2px;
	}

	.iot-maintenance button.danger {
		border: 2px solid #a32020;
		color: #8b1b1b;
	}

	.iot-maintenance button.danger:disabled {
		opacity: .5;
	}

	.iot-maintenance .drop {
		box-sizing: border-box;
		display: grid;
		place-items: center;
		width: 240px;
		max-width: 100%;
		height: 120px;
		margin: 10px 0 10px 2px;
		padding: 6px;
		border: 4px solid #3b82f6;
		color: #000;
		background: #fff;
		text-align: center;
		overflow-wrap: anywhere;
	}

	.iot-maintenance .status-box {
		margin: 0;
		padding: 6px 8px;
		border-left: 3px solid #778a9d;
		overflow-wrap: anywhere;
	}

	.iot-maintenance .status-box.lfsNotice {
		border-left-color: #a46a00;
	}

	.iot-maintenance .status-box.warning {
		border-left-color: #f59e0b;
		color: #92400e;
		background: #fffbeb;
	}

	.iot-maintenance .status-box.invalid {
		border-left-color: #ef4444;
		color: #991b1b;
		background: #fef2f2;
	}

	.iot-log-panel {
		display: flex;
		flex-direction: column;
	}

	.iot-log-panel .container {
		position: relative;
		flex: 1;
		min-height: 26rem;
	}

	.iot-log-panel .container .logs {
		box-sizing: border-box;
		width: 100%;
		margin: 0;
	}

	input[type=range] {
		width: 99%;
	}

	@media (max-width: 720px) {
		#app .iot-shell {
			grid-template-columns: minmax(0, 1fr);
			grid-template-rows: auto auto minmax(0, 1fr);
		}

		#app .iot-shell-nav {
			display: grid;
			grid-template-columns: repeat(auto-fit, minmax(min(6.75rem, 100%), 1fr));
			gap: .4rem;
			max-height: 38vh;
			padding: .45rem .55rem;
			border-right: 0;
			border-bottom: 1px solid var(--iot-line);
		}

		#app .iot-shell-nav .tablinks {
			min-height: 1.8rem;
			padding-right: .35rem;
			padding-left: .35rem;
		}

		#app .iot-shell-main .tabcontent {
			padding-top: .95rem;
		}
	}
</style>
