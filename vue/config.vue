<template>
	<div class="iot-config">
		<section class="iot-config-card iot-config-device" aria-labelledby="device-summary-title">
			<h2 id="device-summary-title">{{shortName === 'unknown' || !shortName ? 'Current device' : shortName}}</h2>
			<dl class="iot-config-metrics">
				<div><dt>Chipset</dt><dd>{{chipset}}</dd></div>
				<div><dt>IP address</dt><dd>{{ip}}</dd></div>
				<div><dt>Uptime</dt><dd>{{formattedUptime}}</dd></div>
				<div><dt>Firmware</dt><dd>{{build}}</dd></div>
			</dl>
			<details class="iot-config-detail">
				<summary>Device details</summary>
				<dl class="iot-config-metrics">
					<div><dt>MAC address</dt><dd>{{mac}}</dd></div>
					<div><dt>MQTT server</dt><dd>{{mqtthost}}</dd></div>
					<div><dt>MQTT topic</dt><dd>{{mqtttopic}}</dd></div>
					<div><dt>WebApp URL</dt><dd>{{webapp}}</dd></div>
					<div><dt>Flags</dt><dd>{{flags}}</dd></div>
					<div><dt>Version</dt><dd>{{currentversion}} <span v-html="lateststr"></span></dd></div>
				</dl>
			</details>
			<p v-if="error" class="iot-config-error" role="status">{{error}}</p>
		</section>

		<section class="iot-config-card iot-config-pins" aria-labelledby="pin-settings-title">
			<div class="iot-config-card-header">
				<h2 id="pin-settings-title">Pin settings</h2>
				<button class="iot-config-primary" type="button" @click="savePins">Save pin settings</button>
			</div>
			<p>You may need to reboot the device for changes to take effect.</p>
			<details class="iot-config-detail">
				<summary>Flags and startup command</summary>
				<div class="iot-config-fields">
					<label for="deviceFlag">Flags</label>
					<input id="deviceFlag" v-model="deviceFlag" />
					<label for="deviceCommand">Startup command</label>
					<input id="deviceCommand" v-model="deviceCommand" />
				</div>
			</details>
			<div class="iot-config-pin-grid iot-config-grid-header" aria-hidden="true">
				<span>Pin</span><span>Role</span><span>Channel</span>
			</div>
			<div class="iot-config-pin-grid iot-config-pin-row" v-for="(role, index) in pins.roles" :key="index">
				<span class="pin-index">{{index}}</span>
				<select :aria-label="'Pin ' + index + ' role'" v-model="pins.roles[index]">
					<option v-for="option in sortedPinRoles" :value="option.id" :key="option.id">{{option.name}}</option>
				</select>
				<input type="number" min="0" max="32" step="1" :aria-label="'Pin ' + index + ' channel'" v-model="pins.channels[index]">
			</div>
			<p class="iot-config-pin-note">Some roles require a second channel, which you can set in the native device UI. LED channel order is R, G, B, C, W.</p>
		</section>

		<aside class="iot-config-extra">
			<section class="iot-config-card">
				<h2>Channels and templates</h2>
				<details class="iot-config-detail iot-config-channel-debug" @toggle="channelControlsOpen = $event.currentTarget.open">
					<summary>Channel debug controls</summary>
					<slot v-if="channelControlsOpen" name="channel-controls"></slot>
				</details>
				<details class="iot-config-detail">
					<summary>Channel types</summary>
					<p>Channel types are used for TuyaMCU devices and advanced scripting. Changing a type can change the controls on the native device UI.</p>
					<div class="iot-config-channel-grid iot-config-grid-header" aria-hidden="true">
						<span>Channel</span><span>Type</span>
					</div>
					<div class="iot-config-channel-grid iot-config-channel-row" v-for="(role, index) in channelTypes.types" :key="index">
						<span class="channel-index">{{index}}</span>
						<select :aria-label="'Channel ' + index + ' type'" v-model="channelTypes.types[index]">
							<option v-for="option in sortedChannelTypes" :value="option.id" :key="option.id">{{option.name}}</option>
						</select>
					</div>
					<button class="iot-config-secondary" type="button" @click="saveChannelTypes">Save channel types</button>
				</details>
				<details class="iot-config-detail">
					<summary>Export current template</summary>
					<p>Complete the missing fields before submitting a new template to <a href="https://www.elektroda.com/rtvforum/forum390.html" target="_blank" rel="noopener noreferrer">Elektroda</a>.</p>
					<textarea id="deviceTemplate" aria-label="Current device template" spellcheck="false" placeholder="The generated template appears here."></textarea>
					<div class="iot-config-actions">
						<button class="iot-config-secondary" type="button" @click="getTemplateAsFile">Download template</button>
						<button class="iot-config-secondary" type="button" @click="getTemplateAsClipboard">Copy to clipboard</button>
					</div>
				</details>
			</section>
			<section v-if="peers.length" class="iot-config-card">
				<h2>SSDP devices</h2>
				<p v-for="peer in peers" :key="peer.url"><a :href="peer.url" target="_blank" rel="noopener noreferrer">{{peer.name}}</a></p>
			</section>
		</aside>
	</div>
</template>

<script>
const optionLabelCollator = new Intl.Collator(undefined, { sensitivity: 'base' });

function sortOptionsByLabel(names) {
	return names
		.map((name, id) => ({ name, id }))
		.sort((a, b) => optionLabelCollator.compare(a.name, b.name) || a.id - b.id);
}

  module.exports = {
    data: ()=>{
      return {
        uptime_s: 0,
        build:'unknown',
        sys:'unknown',
        ip:'unknown',
        mac:'unknown',
        mqtthost:'unknown',
        mqtttopic:'unknown',
        shortName:'unknown',
        webapp:'unknown',
        chipset:'unknown',
        shortStartupCommand:'',
        flags:0,
        supportsClientDeviceDB: false,

        pins:{ rolenames:[], roles:[], channels:[] },
        channelTypes:{ typenames:[], types:[] },
		channelControlsOpen: false,
        deviceFlag:"",
        deviceCommand: "",
        deviceTemplate: "",

        error:'',
        interval: null,

        releases: [],
        latest: "", // read from github
        latest_base: "", // numeric version extracted from latest
        currentversion: "", // extracted from build
        currentversion_base: "", // numeric version extracted from currentversion
        lateststr: "",

        peers:[],
      }
    },
    computed:{
		sortedPinRoles() {
			return sortOptionsByLabel(this.pins.rolenames);
		},
		sortedChannelTypes() {
			return sortOptionsByLabel(this.channelTypes.typenames);
		},
      formattedUptime(){
        return this.formatUptime(this.uptime_s);
      }
    },
    methods:{
      getinfo(){
        let url = window.device+'/api/info';
        fetch(url)
            .then(response => response.json())
            .then(res => {
                this.uptime_s   = res.uptime_s;
                this.build      = res.build;
                this.sys        = res.sys;
                this.ip         = res.ip;
                this.mac        = res.mac;
                this.mqtthost   = res.mqtthost;
                this.mqtttopic  = res.mqtttopic;
                this.shortName  = res.shortName;
                this.webapp     = res.webapp;
                this.chipset    = res.chipset;
                this.flags      = res.flags;
                this.shortStartupCommand = res.startcmd;
                this.supportsClientDeviceDB = res.supportsClientDeviceDB;

                this.currentversion = this.build.split(' ').pop();
                this.currentversion_base = this.extractBaseVersion(this.currentversion);
                // only get releases the first time.
                if (!this.releases.length){
                  this.getReleases();
                }
                //Only if chip supplied supports SSDP=true or did not supply it at all (backward compatibility)
                if (res.supportsSSDP === undefined || res.supportsSSDP === 1){
                  this.getPeers();
                }
				this.refreshTemplate();
            })
            .catch(err => {
              this.error = err.toString();
              console.error(err)
            }); // Never forget the final catch!

      },

      getPeers(){
        let url = window.device+'/obkdevicelist';
        fetch(url)
          .then(response => response.json())
          .then(res => {
            this.peers = [];
            for (let i = 0; i < res.length; i++){
              let peer = { url:'http://'+res[i].ip, name:res[i].ip };
              this.peers.push(peer);
            }
          });
      },
	  refreshTemplate() {
		const device = {
		  vendor: 'Tuya',
		  bDetailed: '0',
		  name: 'Full Device Name Here',
		  model: 'enter short model name here',
		  chip: 'BK7231T',
		  board: 'TODO',
      flags: 0,
		  keywords : [
				"TODO",
				"TODO",
				"TODO"
			  ],
		  pins : {
			  },
      command: "",
		  image: 'https://obrazki.elektroda.pl/YOUR_IMAGE.jpg',
		  wiki: 'https://www.elektroda.com/rtvforum/topic_YOUR_TOPIC.html',
		};
    device.command = this.shortStartupCommand;
    device.flags = this.flags;
		device.chip = this.chipset;
		//device.pins = 
    for (let i = 0; i < this.pins.roles.length; i++){
			if(this.pins.roles[i] == 0)
			{
				continue;
			}
			if(this.pins.roles[i] == undefined)
			{
				continue;
			}
			let rName = this.pins.rolenames[this.pins.roles[i]];
			let ch1 = 0;
      if(this.pins.channels && i < this.pins.channels.length)
      {
          ch1 = this.pins.channels[i];
      }
			//let obj = { "5", "Relay;1" };
			device.pins[i] = rName+";"+ch1;
      if(this.pins.channels2 && i < this.pins.channels2.length)
      {
			  let ch2 = this.pins.channels2[i];
        device.pins[i] += ";"+ch2;
      }
    }
		deviceTemplate = JSON.stringify(device, null, 2);
		// fix for not working textArea for me?
		this.deviceTemplateElement.value = deviceTemplate;
	  },
      getPins(){
        let url = window.device+'/api/pins';
        fetch(url)
            .then(response => response.json())
            .then(res => {
              this.pins = res;
			  this.refreshTemplate();
            })
            .catch(err => {
              this.error = err.toString();
              console.error(err)
            }); // Never forget the final catch!

      },
      getChannelTypes(){
        let url = window.device+'/api/channelTypes';
        fetch(url)
            .then(response => response.json())
            .then(res => {
              this.channelTypes = res;
			  this.refreshTemplate();
            })
            .catch(err => {
              this.error = err.toString();
              console.error(err)
            }); // Never forget the final catch!

      },
      savePins() {
        let tosave = {};

        //Send more data pieces conditionally to prevent errors
        if (this.supportsClientDeviceDB) {
          //Valid deviceFlag is >=0 and <=10 (see new_pins.h)
          if (this.deviceFlag){ //Check flag value if populated
            var deviceFlagParsed = parseInt(this.deviceFlag, 10);
            if (!isFinite(deviceFlagParsed) || isNaN(deviceFlagParsed) || (deviceFlagParsed < 0) || (deviceFlagParsed > 10)){
              alert("Invalid flag value. Valid values are integers >= 0 and <= 10");
              return;
            }
          }

          tosave.deviceFlag = deviceFlagParsed;

          //Only send non-empty string value
          var deviceCommandParsed = (this.deviceCommand || "").trim();
          if (deviceCommandParsed){
            tosave.deviceCommand = deviceCommandParsed;
          }
        }

        for (let i = 0; i < this.pins.channels.length; i++){
          this.pins.channels[i] = +this.pins.channels[i];
        }
        for (let i = 0; i < this.pins.roles.length; i++){
          this.pins.roles[i] = +this.pins.roles[i];
        }
        tosave.channels = this.pins.channels;
        tosave.roles = this.pins.roles;

        let url = window.device+'/api/pins';
        fetch(url, {
                method: 'POST',
                body: JSON.stringify(tosave),
            })
            .then(response => response.json())
            .then(res => {
              this.error = JSON.stringify(res);
            })
            .catch(err => {
              this.error = err.toString();
              console.error(err)
            }); // Never forget the final catch!

        console.log('would save',this.pins);
      },
      saveChannelTypes() {
        let tosave = {};

        for (let i = 0; i < this.channelTypes.types.length; i++){
          this.channelTypes.types[i] = +this.channelTypes.types[i];
        }
        tosave.types = this.channelTypes.types;

        let url = window.device+'/api/channelTypes';
        fetch(url, {
                method: 'POST',
                body: JSON.stringify(tosave),
            })
            .then(response => response.json())
            .then(res => {
              this.error = JSON.stringify(res);
            })
            .catch(err => {
              this.error = err.toString();
              console.error(err)
            }); // Never forget the final catch!

        console.log('would save',this.channelTypes);
      },
      getTemplateAsFile() {  
        let baseName = "Unnamed";
        if(this.shortName != undefined && this.shortName.length > 0) {
          baseName = this.shortName;
        } else {
          baseName = this.mqtttopic;
        }
        let text = this.deviceTemplateElement.value;
        let timestamp = new Date().toLocaleString().replace(/[:/]/g, '-');
        timestamp = timestamp.replace(", ","_");
        const filename = `${baseName}_${timestamp}.json`;
        const blob = new Blob([text], { type: 'text/plain' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.setAttribute('download', filename);
        a.setAttribute('href', url);
        a.click();
        URL.revokeObjectURL(url);
      },
      getTemplateAsClipboard() {
        this.deviceTemplateElement.select();
        document.execCommand('copy');
        this.deviceTemplateElement.blur();
      },
      extractBaseVersion(input){
        if (input === undefined || input === null) return "";
        const s = String(input);

        // Extract the first dotted numeric sequence (e.g. 1.18.245) from:
        // "1.18.245_hlw8112", "v1.18.245", "Release 1.18.245", etc.
        const m = s.match(/(\d+(?:\.\d+){1,4})/);
        return m ? m[1] : "";
      },
      compareVersions(a, b){
        const pa = String(a).split('.').map(x => parseInt(x, 10));
        const pb = String(b).split('.').map(x => parseInt(x, 10));

        const len = Math.max(pa.length, pb.length);
        for (let i = 0; i < len; i++){
          const av = (pa[i] || 0);
          const bv = (pb[i] || 0);
          if (av > bv) return 1;
          if (av < bv) return -1;
        }
        return 0;
      },
      getReleases(){
        let base = "https://api.github.com/repos/openshwprojects/OpenBK7231T_App/releases";
        fetch(base)
          .then(response => response.json())
          .then(data => {

            // If GitHub returns an error object (rate limit, etc.), do not break the UI
            if (!Array.isArray(data) || !data.length){
              this.lateststr = "";
              return;
            }

            this.releases = data;

            const rel = data.find(r => r && !r.draft && !r.prerelease) || data[0];

            this.latest = rel.name || "";
            this.latest_base = this.extractBaseVersion(this.latest);

            this.lateststr = "";

            if (this.latest_base && this.currentversion_base){
              if (this.compareVersions(this.latest_base, this.currentversion_base) > 0){
                this.lateststr = `(<a href="${rel.html_url}" target="_blank" rel="noopener noreferrer">${this.latest_base}</a> available)`;
              }
              return;
            }

            // Fallback to old behaviour if we couldn't extract versions
            if (this.latest && this.latest !== this.currentversion){
              this.lateststr = `(<a href="${rel.html_url}" target="_blank" rel="noopener noreferrer">${this.latest}</a> available)`;
            }
          })
          .catch(err => {
              this.error = err.toString();
              console.error(err)
            });
      },
      formatUptime(totalSeconds){
        let s = Math.max(0, Math.floor(Number(totalSeconds) || 0));

        // Note: months/years are approximate (30-day months, 365-day years)
        const units = [
          ["year",   365 * 24 * 3600],
          ["month",   30 * 24 * 3600],
          ["week",     7 * 24 * 3600],
          ["day",          24 * 3600],
          ["hour",             3600],
          ["minute",             60],
          ["second",              1],
        ];

        const parts = [];
        for (const [name, size] of units) {
          const value = Math.floor(s / size);
          s -= value * size;

          // Omit zero units, but always show seconds if nothing else is present
          if (value === 0 && !(name === "second" && parts.length === 0)) continue;

          parts.push(`${value} ${name}${value === 1 ? "" : "s"}`);
        }

        return parts.join(", ");
      }
    },
    mounted (){
        this.msg = 'fred';
        console.log('mounted controller');
		    this.deviceTemplateElement = document.getElementById("deviceTemplate");
        this.getPins();
        this.getChannelTypes();
        this.getinfo();
        this.interval = setInterval(()=>{
          this.getinfo();
        }, 10000);
    },
    destroyed(){
      clearInterval(this.interval);
    }

  }
//@ sourceURL=/vue/config.vue
</script>

<style scoped>
	.iot-config {
		display: grid;
		grid-template-columns: minmax(0, 1.65fr) minmax(0, 1fr);
		align-items: start;
		gap: 1rem;
		max-width: 68rem;
		margin: 0 auto;
	}

	.iot-config-card {
		min-width: 0;
		padding: clamp(.85rem, 2vw, 1.35rem);
		border: 1px solid var(--iot-line);
		border-radius: .8rem;
		background: #fff;
		box-shadow: 0 2px 4px #16304708;
	}

	.iot-config-card h2 {
		margin: 0;
		font-size: 1.14rem;
		letter-spacing: -.02em;
		overflow-wrap: anywhere;
	}

	.iot-config-device {
		grid-column: 1 / -1;
	}

	.iot-config-metrics {
		display: grid;
		grid-template-columns: repeat(4, minmax(0, 1fr));
		gap: .8rem 1rem;
		margin: .85rem 0 0;
	}

	.iot-config-metrics dt {
		color: var(--iot-muted);
		font-size: .8rem;
	}

	.iot-config-metrics dd {
		margin: .18rem 0 0;
		font-size: .95rem;
		font-weight: 600;
		overflow-wrap: anywhere;
	}

	.iot-config-extra {
		display: grid;
		gap: 1rem;
		min-width: 0;
	}

	.iot-config-card-header, .iot-config-actions {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: .55rem .75rem;
	}

	.iot-config-card-header {
		justify-content: space-between;
	}

	.iot-config-card p {
		margin: .65rem 0 0;
		color: var(--iot-muted);
		font-size: .875rem;
		line-height: 1.45;
		overflow-wrap: anywhere;
	}

	.iot-config-card a {
		color: var(--iot-accent);
	}

	.iot-config-detail {
		margin-top: .85rem;
		border-top: 1px solid var(--iot-line);
	}

	.iot-config-detail summary {
		padding: .7rem 0 .1rem;
		color: var(--iot-text);
		font-size: .9rem;
		font-weight: 650;
		cursor: pointer;
	}

	.iot-config-channel-debug h4 {
		display: none;
	}

	.iot-config-channel-debug input[type=range] {
		min-height: auto;
		padding: 0;
	}

	.iot-config-channel-debug .label {
		width: auto;
		margin-top: .45rem;
	}

	.iot-config-channel-debug .radiused {
		box-sizing: border-box;
		width: 100%;
		margin: .2rem 0 .5rem;
	}

	.iot-config-fields {
		display: grid;
		grid-template-columns: fit-content(45%) minmax(0, 1fr);
		align-items: center;
		gap: .55rem .65rem;
		margin-top: .65rem;
		font-size: .875rem;
	}

	.iot-config-pin-grid, .iot-config-channel-grid {
		display: grid;
		align-items: center;
		gap: .5rem;
	}

	.iot-config-pin-grid {
		grid-template-columns: 2.1rem minmax(0, 1fr) 4.4rem;
	}

	.iot-config-channel-grid {
		grid-template-columns: 3.5rem minmax(0, 1fr);
	}

	.iot-config-grid-header {
		margin-top: 1rem;
		padding-bottom: .35rem;
		color: var(--iot-muted);
		font-size: .76rem;
		font-weight: 650;
	}

	.iot-config-pin-row, .iot-config-channel-row {
		padding: .25rem 0;
		border-top: 1px solid #edf1f5;
		font-variant-numeric: tabular-nums;
	}

	.iot-config-card input, .iot-config-card select, .iot-config-card textarea {
		box-sizing: border-box;
		width: 100%;
		min-width: 0;
		min-height: 2rem;
		padding: .31rem .45rem;
		border: 1px solid #c8d5df;
		border-radius: .38rem;
		color: var(--iot-text);
		background: #fff;
		font: inherit;
		font-size: .875rem;
	}

	.iot-config-card textarea {
		min-height: 11rem;
		margin: .65rem 0;
		resize: vertical;
		font-family: Consolas, monospace;
	}

	.iot-config-card button {
		min-height: 2.15rem;
		padding: .36rem .62rem;
		border: 1px solid var(--iot-line);
		border-radius: .4rem;
		font: inherit;
		font-size: .875rem;
		font-weight: 650;
		cursor: pointer;
	}

	.iot-config-card .iot-config-primary {
		border-color: var(--iot-accent);
		color: #fff;
		background: var(--iot-accent);
	}

	.iot-config-card .iot-config-primary:hover {
		background: #19495f;
	}

	.iot-config-card .iot-config-secondary {
		color: var(--iot-accent);
		background: #f6f9fb;
	}

	.iot-config-card .iot-config-secondary:hover {
		background: var(--iot-accent-soft);
	}

	.iot-config-detail > .iot-config-secondary {
		margin-top: .6rem;
	}

	.iot-config-card :focus-visible {
		outline: 2px solid var(--iot-accent);
		outline-offset: 2px;
	}

	.iot-config-card .iot-config-error {
		color: #9b2b23;
	}

	@media (max-width: 960px) {
		#app .iot-config {
			grid-template-columns: minmax(0, 1fr);
		}
	}

	@media (max-width: 550px) {
		#app .iot-config-metrics {
			grid-template-columns: repeat(2, minmax(0, 1fr));
		}

		#app .iot-config-card input, #app .iot-config-card select, #app .iot-config-card textarea {
			min-height: 2.4rem;
			font-size: 1rem;
		}
	}
</style>
