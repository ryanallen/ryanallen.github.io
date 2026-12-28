// The game with no internet. The page asks for this file as sw.js, which tools/offline.mjs writes with the list of files and their fingerprints in place of FILES.
// Every file is kept under its fingerprint, so a new version fetches only what changed, a download cut short goes on where it stopped, and the last whole version stays playable until the next one is whole.
// With internet the newest file always comes from the site. Without it, or when the site is slow to answer, the kept one does.
const LIST = {"index.html":"456e278a80b7c59d","all-roads-beasts.js":"86fda937592387d9","all-roads-faces.js":"59c92bc1715d81f4","all-roads-materials.js":"65622b977a77dbbb","all-roads-rivers.js":"6deff42f1dd16941","all-roads-shrubs.webp":"929e206a0aea39dc","all-roads-sound-mp3.js":"c00eb2aa8ec878b3","all-roads-sound-place-arena.js":"899c2a40e47c0e66","all-roads-sound.js":"924b8266d70ddb9c","all-roads-start-1.webp":"998ea00b64805789","all-roads-start-2.webp":"da992d34eb55c714","all-roads-start-4.webp":"5f47d093d6f6cdd6","all-roads-start-5.webp":"e765b7a7361b0bf0","all-roads-start-6.webp":"6b4964d697f1de17","all-roads-start.webp":"10b66bb16402fa3a","all-roads-statues.js":"9e4fc019f7ddef37","all-roads-trees.js":"90b840eba78119f2","all-roads-veii.js":"c5c5db2837bb8900","credits.html":"3d099bd00992e733","icon.png":"a441197293581343"}, KEPT = "paverome-files", HOME = new URL("./", self.location).pathname;
const keyOf = name => HOME + name + "?kept=" + LIST[name], fromKept = new Set();
const print = async b => [...new Uint8Array(await crypto.subtle.digest("SHA-256", b))].map(n => n.toString(16).padStart(2, "0")).join("").slice(0, 16);
async function keep(cache, name) {
	if (await cache.match(keyOf(name))) return;
	const r = await fetch(name === "index.html" ? HOME : HOME + name, { cache: "no-cache" }); if (!r.ok) throw new Error(name + " did not load");
	const b = await r.arrayBuffer(); if (await print(b) !== LIST[name]) throw new Error(name + " is from another version");
	await cache.put(keyOf(name), new Response(b, { headers: { "content-type": r.headers.get("content-type") || "application/octet-stream" } }));
}
self.addEventListener("install", e => e.waitUntil((async () => {
	const cache = await caches.open(KEPT); for (const name in LIST) await keep(cache, name);
})()));
self.addEventListener("activate", e => e.waitUntil((async () => {
	const cache = await caches.open(KEPT), mine = new Set(Object.keys(LIST).map(keyOf));
	for (const r of await cache.keys()) { const u = new URL(r.url); if (!mine.has(u.pathname + u.search)) await cache.delete(r); }
	await self.clients.claim();
})()));
self.addEventListener("fetch", e => {
	const u = new URL(e.request.url), name = u.pathname.slice(HOME.length) || "index.html";
	if (e.request.method !== "GET" || u.origin !== self.location.origin || !u.pathname.startsWith(HOME) || !Object.hasOwn(LIST, name)) return;
	const page = e.request.mode === "navigate", kept = () => caches.open(KEPT).then(c => c.match(keyOf(name)));
	e.respondWith((async () => {
		// A page that came from here takes the rest of its files from here too, so they all fit together.
		if (!page && fromKept.has(e.clientId)) { const k = await kept(); if (k) return k; }
		const site = page ? fetch(e.request.url, { cache: "no-cache" }) : fetch(e.request); site.catch(() => {});
		try {
			const r = await Promise.race([site, new Promise((_, no) => setTimeout(no, 5000, new Error("slow")))]); if (r.ok) return r;
		} catch {}
		const k = await kept(); if (k) { if (page) fromKept.add(e.resultingClientId); return k; }
		return site;
	})());
});
