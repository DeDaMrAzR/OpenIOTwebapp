#!/usr/bin/env python3
"""Loopback WebApp updater prototype. Run with a private state directory."""

import argparse
import gzip
from html import escape
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import re
import shutil
import tarfile
import tempfile
import threading
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen


REPOSITORY = "DeDaMrAzR/OpenIOTwebapp"
ASSETS = frozenset((
	"startup.js", "templateParser.js", "tuyaExporter.js",
	"lib/httpVueLoader.js", "lib/vue.min.js",
	"vue/about.vue", "vue/config.vue", "vue/filesystem.vue", "vue/flash.vue",
	"vue/gpio-finder.vue", "vue/import.vue", "vue/logs.vue",
	"vue/myComponent.vue", "vue/ota.vue", "vue/status.vue", "vue/tools.vue",
))
CAPABILITY_HEADER = "X-OpenIOT-WebApp-Updater"
VERSION_HEADER = "X-OpenIOT-WebApp-Version"
ARCHIVE_LIMIT = 8 * 1024 * 1024
TAR_LIMIT = 16 * 1024 * 1024
ASSET_LIMIT = 2 * 1024 * 1024
REVISION = re.compile(r"[0-9a-f]{40}\Z")


class UpdateError(Exception):
	pass


def read_bounded(stream, limit):
	data = stream.read(limit + 1)
	if len(data) > limit:
		raise UpdateError("Source exceeds its size limit.")
	return data


def get_github(url, limit):
	request = Request(url, headers={"User-Agent": "OpenIOT-WebApp-Updater"})
	with urlopen(request, timeout=15) as response:
		return read_bounded(response, limit)


def validate_asset(name, data):
	if not data or len(data) > ASSET_LIMIT:
		raise UpdateError(f"Invalid asset size for {name}.")
	try:
		text = data.decode("utf-8")
	except UnicodeDecodeError as error:
		raise UpdateError(f"Invalid UTF-8 in {name}.") from error
	if name.endswith(".vue") and ("<template>" not in text or "<script>" not in text):
		raise UpdateError(f"Missing Vue template or script in {name}.")
	if name == "startup.js" and "window.root" not in text:
		raise UpdateError("startup.js misses the device asset root.")


def write_asset(directory, name, data):
	validate_asset(name, data)
	path = directory / name
	path.parent.mkdir(parents=True, exist_ok=True)
	with path.open("wb") as output:
		output.write(data)
		output.flush()
		os.fsync(output.fileno())


def unpack_release(data, revision, directory):
	with gzip.GzipFile(fileobj=io.BytesIO(data)) as compressed:
		expanded = read_bounded(compressed, TAR_LIMIT)
	prefix = f"OpenIOTwebapp-{revision}"
	seen = set()
	installed = set()
	with tarfile.open(fileobj=io.BytesIO(expanded), mode="r:") as archive:
		for member in archive:
			name = member.name.rstrip("/") if member.isdir() else member.name
			parts = name.split("/")
			if (
				len(seen) >= 128 or name in seen or "\\" in name
				or any(part in ("", ".", "..") for part in parts)
			):
				raise UpdateError("Unsafe, duplicate or excessive archive entries.")
			if parts[0] != prefix or member.type not in (tarfile.DIRTYPE, tarfile.REGTYPE, tarfile.AREGTYPE):
				raise UpdateError("Unexpected archive root or member type.")
			seen.add(name)
			relative = "/".join(parts[1:])
			if relative in ASSETS:
				if not member.isfile() or member.size > ASSET_LIMIT:
					raise UpdateError(f"Invalid archive asset {relative}.")
				with archive.extractfile(member) as source:
					write_asset(directory, relative, read_bounded(source, ASSET_LIMIT))
				installed.add(relative)
	if installed != ASSETS:
		raise UpdateError("Release is missing assets: " + ", ".join(sorted(ASSETS - installed)))


class ReleaseStore:
	def __init__(self, state_dir, seed, ref, fixture):
		self.ref = ref
		self.fixture = fixture
		self.pointer = state_dir / "active.json"
		self.releases = state_dir / "releases"
		self.read_lock = threading.Lock()
		self.mutation_lock = threading.Lock()
		state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
		self.releases.mkdir(mode=0o700, exist_ok=True)
		if self.pointer.exists():
			self.state = json.loads(self.pointer.read_text(encoding="utf-8"))
			for slot in (self.state["active"], self.state["previous"]):
				if slot is not None and (
					not re.fullmatch(r"release-[\w-]+", slot["directory"])
					or not all((self.releases / slot["directory"] / name).is_file() for name in ASSETS)
				):
					raise UpdateError("Invalid active or rollback release in the state directory.")
			return
		stage = self.stage()
		try:
			for name in sorted(ASSETS):
				with (seed / name).open("rb") as source:
					write_asset(stage, name, read_bounded(source, ASSET_LIMIT))
			self.publish({"directory": stage.name, "ref": "Local seed", "revision": None}, None)
		except Exception:
			shutil.rmtree(stage)
			raise

	def stage(self):
		return Path(tempfile.mkdtemp(prefix="release-", dir=self.releases))

	def publish(self, active, previous):
		state = {"active": active, "previous": previous}
		with self.read_lock:
			with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.pointer.parent, delete=False) as output:
				temporary = Path(output.name)
				try:
					json.dump(state, output)
					output.flush()
					os.fsync(output.fileno())
				except Exception:
					output.close()
					temporary.unlink(missing_ok=True)
					raise
			try:
				os.replace(temporary, self.pointer)
				self.state = state
			finally:
				temporary.unlink(missing_ok=True)

	def describe(self):
		with self.read_lock:
			return self.state["active"], self.state["previous"]

	def asset(self, name):
		with self.read_lock:
			active = self.state["active"]
			return (self.releases / active["directory"] / name).read_bytes(), active

	def revision(self):
		if self.fixture:
			with (self.fixture / "head").open("rb") as source:
				revision = read_bounded(source, 128).decode("ascii").strip()
		else:
			url = f"https://api.github.com/repos/{REPOSITORY}/git/ref/heads/{self.ref}"
			record = json.loads(get_github(url, 16 * 1024))
			target = record.get("object") if isinstance(record, dict) else None
			revision = target.get("sha") if isinstance(target, dict) and target.get("type") == "commit" else None
		if not isinstance(revision, str) or not REVISION.fullmatch(revision):
			raise UpdateError("Configured source did not resolve to a commit.")
		return revision

	def archive(self, revision):
		if self.fixture:
			with (self.fixture / f"{revision}.tar.gz").open("rb") as source:
				return read_bounded(source, ARCHIVE_LIMIT)
		url = f"https://codeload.github.com/{REPOSITORY}/tar.gz/{revision}"
		return get_github(url, ARCHIVE_LIMIT)

	def change(self, rollback):
		if not self.mutation_lock.acquire(blocking=False):
			raise UpdateError("A WebApp change is already in progress.")
		try:
			active, previous = self.describe()
			if rollback:
				if previous is None:
					raise UpdateError("No previous release is available.")
				self.publish(previous, active)
				return "Rolled back. Reload the device WebApp."
			revision = self.revision()
			if active["revision"] == revision:
				return "The selected commit is already active. Files are unchanged."
			stage = self.stage()
			try:
				unpack_release(self.archive(revision), revision, stage)
				self.publish({"directory": stage.name, "ref": self.ref, "revision": revision}, active)
			except Exception:
				shutil.rmtree(stage)
				raise
			if previous is not None:
				# Cleanup follows the commit point and does not affect the active pair.
				shutil.rmtree(self.releases / previous["directory"], ignore_errors=True)
			return "Updated. Reload the device WebApp."
		finally:
			self.mutation_lock.release()


def release_label(release, fixture):
	if release is None:
		return "None"
	if not release["revision"]:
		return "Preview build 1"
	if fixture:
		return "Preview build 2"
	return f'{release["ref"]} ({release["revision"][:7]})'


def device_url(query):
	try:
		values = parse_qs(query, max_num_fields=4).get("device", [])
		if len(values) != 1:
			return ""
		value = values[0]
		if len(value) > 512 or not value.isascii() or any(not char.isprintable() or char.isspace() for char in value):
			return ""
		url = urlsplit(value)
		if (
			url.scheme in ("http", "https") and url.path == "/app" and not url.query and not url.fragment
			and re.fullmatch(r"(?:[A-Za-z0-9._-]+|\[[0-9A-Fa-f:.]+\])(?::[0-9]+)?", url.netloc)
			and (url.port is None or url.port > 0)
		):
			return url.geturl()
	except ValueError:
		pass
	return ""


def handler_for(store, public_origin=None):
	class Handler(BaseHTTPRequestHandler):
		def host(self):
			port = self.server.server_port
			host = self.headers.get("Host", "")
			return host if host in (f"127.0.0.1:{port}", f"localhost:{port}") else ""

		def send_body(self, status, body, mime="text/plain; charset=utf-8", headers=()):
			self.send_response(status)
			self.send_header("Content-Type", mime)
			self.send_header("Content-Length", str(len(body)))
			self.send_header("Cache-Control", "no-store")
			self.send_header("X-Content-Type-Options", "nosniff")
			for key, value in headers:
				self.send_header(key, value)
			self.end_headers()
			if self.command != "HEAD":
				self.wfile.write(body)

		def page(self, message="", status=HTTPStatus.OK, after_change=False):
			active, previous = store.describe()
			destination = device_url(self.path.partition("?")[2])
			action_query = escape("?" + urlencode({"device": destination}), quote=True) if destination else ""
			return_label = "Reload WebApp" if after_change else "Back to WebApp"
			return_link = f'<p><a href="{escape(destination, quote=True)}">{return_label}</a></p>' if destination else ""
			is_current = False
			button_label = f"Update from {store.ref}"
			if store.fixture:
				try:
					target = store.revision()
					is_current = target == active["revision"]
					button_label = "Update to " + release_label({"revision": target}, True)
				except (UpdateError, OSError, ValueError):
					pass
			if is_current and not message:
				message = "This preview build is already active."
			notice = f'<p role="status">{escape(message)}</p>' if message else ""
			disabled = " disabled" if previous is None else ""
			update_disabled = " disabled" if is_current else ""
			source = "Local preview" if store.fixture else REPOSITORY + "/" + store.ref
			html = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Update WebApp</title>
<style>
body{{font:1rem system-ui,sans-serif;max-width:42rem;margin:2rem auto;padding:0 1rem;color:#17283a;background:#f5f7fa}}
dt{{font-weight:600}}dd{{margin:.25rem 0 .85rem;overflow-wrap:anywhere}}
form{{display:inline-block;margin:0 .5rem .5rem 0}}button{{font:inherit;padding:.4rem .65rem}}
</style>
<h1>Update WebApp</h1>
<dl><dt>Active release</dt><dd>{escape(release_label(active, store.fixture))}</dd>
<dt>Update source</dt><dd>{escape(source)}</dd>
<dt>Previous release</dt><dd>{escape(release_label(previous, store.fixture))}</dd></dl>
{notice}
<form method="post" action="apply{action_query}"><button{update_disabled}>{escape(button_label)}</button></form>
<form method="post" action="rollback{action_query}"><button{disabled}>Roll back</button></form>
{return_link}
</html>"""
			self.send_body(status, html.encode(), "text/html; charset=utf-8", (
				("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"),
				("X-Frame-Options", "DENY"),
			))

		def do_GET(self):
			if not self.host():
				self.send_body(HTTPStatus.BAD_REQUEST, b"Use the loopback WebApp address.")
				return
			path = self.path.split("?", 1)[0]
			name = path.removeprefix("/")
			if path == "/update/":
				self.page()
			elif path == "/":
				self.send_body(
					HTTPStatus.OK,
					b"OpenIOT WebApp\nSet your device's Configure WebApp URL to this server, then use Launch WebApp.\n",
				)
			elif path in ("/update/apply", "/update/rollback"):
				self.send_body(
					HTTPStatus.METHOD_NOT_ALLOWED, b"Open the update page to confirm.", headers=(("Allow", "POST"),)
				)
			elif name in ASSETS:
				body, active = store.asset(name)
				headers = [("Access-Control-Allow-Origin", "*")]
				if name == "startup.js":
					headers += [
						(CAPABILITY_HEADER, "1"),
						(VERSION_HEADER, release_label(active, store.fixture)),
						("Access-Control-Expose-Headers", f"{CAPABILITY_HEADER}, {VERSION_HEADER}"),
					]
				mime = "application/javascript" if name.endswith(".js") else "text/plain"
				self.send_body(HTTPStatus.OK, body, mime + "; charset=utf-8", headers)
			else:
				self.send_body(HTTPStatus.NOT_FOUND, b"Not found.")

		do_HEAD = do_GET

		def do_POST(self):
			host = self.host()
			if not host or self.headers.get("Origin") != (public_origin or "http://" + host):
				self.send_body(HTTPStatus.FORBIDDEN, b"Confirm changes from the local update page.")
				return
			path = self.path.partition("?")[0]
			if path not in ("/update/apply", "/update/rollback"):
				self.send_body(HTTPStatus.NOT_FOUND, b"Not found.")
				return
			try:
				message = store.change(path == "/update/rollback")
			except (UpdateError, OSError, ValueError, tarfile.TarError, EOFError) as error:
				self.log_error("WebApp change failed: %s", error)
				detail = str(error) if isinstance(error, UpdateError) else "See the updater console for details."
				self.page("WebApp files are unchanged. " + detail, HTTPStatus.CONFLICT)
			else:
				self.page(message, after_change=True)

	return Handler


def main():
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("--state", required=True, type=Path, help="Private release state directory")
	parser.add_argument("--seed", type=Path, default=Path(__file__).resolve().parent, help="Read-only initial asset directory")
	parser.add_argument("--port", default=8765, type=int)
	parser.add_argument("--ref", choices=("main", "webapp-dev"), default="webapp-dev")
	parser.add_argument("--fixture", type=Path, help="Local test source with head and <commit>.tar.gz")
	parser.add_argument("--fixture-label", default="test release", help="Display name for the local test source")
	parser.add_argument("--public-origin", help="Exact browser origin allowed to confirm changes through a reverse proxy")
	args = parser.parse_args()
	if args.public_origin:
		origin = urlsplit(args.public_origin)
		if (
			origin.scheme not in ("http", "https") or not origin.hostname or "@" in origin.netloc
			or args.public_origin != f"{origin.scheme}://{origin.netloc}"
		):
			parser.error("--public-origin must be an HTTP(S) origin without a path or credentials")
	ref = args.fixture_label if args.fixture else args.ref
	store = ReleaseStore(args.state.resolve(), args.seed.resolve(), ref, args.fixture)
	with ThreadingHTTPServer(("127.0.0.1", args.port), handler_for(store, args.public_origin)) as server:
		print(f"OpenIOT WebApp updater at http://127.0.0.1:{server.server_port}/update/", flush=True)
		try:
			server.serve_forever()
		except KeyboardInterrupt:
			pass


if __name__ == "__main__":
	main()
