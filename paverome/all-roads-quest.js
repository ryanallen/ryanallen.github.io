// The passage that closes behind you like a throat. It belongs to the story in quest.js and is packed into the same file.
// How far shut each ring is follows from one thing only: how far behind the player it lies, on the sword's side. Nothing on the way out ever closes, and a ring opens ahead of anybody who turns back. So nobody can be caught in it, and there is nothing to save.
const THROAT = (() => {
	const STEP = .75, FROM = -12.55, N = 15, NEAR = .75, FULL = 2.1; // a ring to each rib: they stand every 0.75 m, the first just past the house. A ring starts to close this far behind the player, and is shut by there.
	let lastZ;
	const want = new Float32Array(20), now_ = new Float32Array(20), speed = new Float32Array(N + 1);
	const ringZ = k => FROM - k * STEP, ease = x => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); };
	// The most a ring may be shut with the player at z. The picture lags a little, as muscle does, but never past this.
	const most = (k, z) => ease((z - ringZ(k) - NEAR) / (FULL - NEAR)) + .6 * ease((z - ringZ(k) - FULL) / 1.5); // past 1 the bones are home and only the skin goes on, until nothing is left of the way
	// The bones that reach across, sculpted once and stood in many places: root at 0, tip along +x, a meter long, bowed along +y. They grow out of both walls by turns, swing in from behind the wall and end up in the far one.
	const ACROSS = 6, spots = Array.from({ length: (N + 1) * ACROSS }, () => new Float32Array(16)), some = x => { x = Math.sin(x * 12.9898 + 4.1) * 43758.5453; return x - Math.floor(x); };
	function bones(middle) {
		const out = []; let layers = 0;
		for (let k = 0; k <= N && layers < 4; k++) {
			const c = Math.min(1, now_[k]); if (c < .02) continue; layers++;
			const z = ringZ(k), [mx, my] = middle(z), lean = (k % 2 ? 1 : -1) * (.3 + .25 * some(k + .5));
			for (let j = 0; j < ACROSS; j++) {
				const n = k * ACROSS + j, a = some(n), b = some(n + .37), side = (j + k) % 2 ? 1 : -1, in_ = ease(c * 1.18 - .18 * a), away_ = 1 - in_;
				const high = (j + .5) / ACROSS * 2.3 - 1.15 + (b - .5) * .14, wide = 1.2 * Math.sqrt(Math.max(.12, 1 - high * high / 2.1)), t = (side > 0 ? Math.PI : 0) + lean * (.75 + .5 * a) + away_ * (.36 + .18 * b) * side, long = 2.45 + .35 * a, fat = 1.3 + .32 * b;
				const x = mx + side * (wide + .14 + away_ * 2.2) , y = my + high + side * Math.sin(lean) * wide * .8 - away_ * .3, up = b > .5 ? 1 : -1, zz = z + (j % 3 - 1) * .15 + (a - .5) * .1, cs = Math.cos(t), sn = Math.sin(t);
				const m = spots[n]; m.set([cs * long, sn * long, 0, 0, -sn * fat * up, cs * fat * up, 0, 0, 0, 0, fat, 0, x, y, zz, 1]); out.push(m);
			}
		}
		return out;
	}
	return {
		bones, STEP, FROM, N, ringZ, amount: now_, most,
		// z: where the player stands along the passage. on: the sword is out. Calls shut(k) as a ring closes and open(k) as one gives way.
		step(dt, z, on, shut, open) {
			if (on ? lastZ === z : !this.on && lastZ === undefined) return;
			lastZ = on ? z : undefined;
			let any = false;
			for (let k = 0; k <= N; k++) {
				const top = on ? most(k, z) : 0, was = want[k]; want[k] = top;
				if (was < .5 && top >= .5) shut?.(k); else if (was >= .5 && top < .5) open?.(k);
				speed[k] += ((top - now_[k]) * 150 - speed[k] * 15) * Math.min(dt, .03); now_[k] = Math.max(0, now_[k] + speed[k] * Math.min(dt, .03));
				if (now_[k] > top) { now_[k] = top; speed[k] = Math.min(0, speed[k]); }
				any ||= now_[k] > .001;
			}
			this.on = any;
		},
		// A bowed shaft with stacked rings on each swollen joint. Distances along it are fractions of its length.
		shaft() {
			const v = [], i = [], sides = 14;
			for (let k = 0; k <= 96; k++) {
				const t = k / 96, y = .09 * Math.sin(Math.PI * t), slope = .09 * Math.PI * Math.cos(Math.PI * t);
				const d = Math.min(Math.abs(t - .31), Math.abs(t - .68));
				const collar = Math.exp(-410 * d * d) * (.024 + .012 * Math.cos(188 * d));
				const radius = (.057 + .012 * Math.cos(t * 12) + collar) * Math.sqrt(Math.min(1, (1 - t) * 22));
				for (let j = 0; j <= sides; j++) {
					const a = 2 * Math.PI * j / sides, c = Math.cos(a), s = Math.sin(a), r = radius * (1 + .035 * Math.cos(5 * a + t * 12));
					const m = v.length / 8, b = m - sides - 1;
					v.push(t, y + c * r, s * r, -slope * c + .8 * Math.sin(188 * d) * Math.exp(-410 * d * d) * Math.sign((t < .5 ? t - .31 : t - .68)), c, s, t, j / sides);
					if (j && k) i.push(b - 1, b, m, b - 1, m, m - 1);
				}
			}
			return { v: new Float32Array(v), i: new Uint32Array(i) };
		},
		// The bands draw inward behind the reaching bones. The floor and everything ahead stay put.
		PULL: `
uniform vec4 uShut[5];
uniform int uThroat;
float ringShut(int i){ return uShut[i >> 2][i & 3]; }
vec3 pulled(vec3 p){
	float k = (${FROM} - p.z) / ${STEP};
	if (uThroat == 0 || k < 0.0 || k > ${N}.0) return p;
	int i = min(int(k), ${N-1});
	float c = mix(ringShut(i), ringShut(i + 1), smoothstep(0.0, 1.0, k - float(i)));
	if (c <= 0.0) return p;
	float t = -12.5 - p.z;
	vec2 mid = vec2(0.8 * sin(t * 0.3) * smoothstep(0.0, 4.0, t) * (1.0 - smoothstep(10.0, 13.0, t)), -5.08 - 1.3 * smoothstep(1.0, 11.0, t));
	vec2 q = p.xy - mid;
	float fold = 0.09 * sin(atan(q.y, q.x) * 9.0 + p.z * 4.0);
	p.xy = mid + q * max(0.0, 1.0 - c * (0.24 + fold) - 0.81 * smoothstep(1.0, 1.55, c));
	return p;
}`
	};
})();

"use strict";
// The Stone's Shadow, part one. A road falls in, and under it is a house of Mithras with a black stone in it. Where the stone's shadow falls, the wall is not a wall.
// The page loads this file only when a story is asked for. The story is in lore/story.md. Nothing here puts a word on the screen.
// The whole place is worked out point by point in one shader, in meters round the hole: y is up from the road and -z is the way the road was being walked.
(() => {
	const M = .001, F = -6.2, HALF = 3.4, BACK = 2.6, END = -12.5, BENCH = .85, STONE = [0, -6.2], EYE = 1.62, HOLE = 1.9;
	const SWORD = [0, -30.4], ABYSS = -58, MAPSPAN = 520;
	const SHARED = `
const float F = ${F.toFixed(2)}, HALF = ${HALF.toFixed(2)}, BACK = ${BACK.toFixed(2)}, END = ${END.toFixed(2)}, BENCH = ${BENCH.toFixed(2)}, ABYSS = ${ABYSS.toFixed(1)};
const vec3 STONE = vec3(${STONE[0].toFixed(2)}, 0.0, ${STONE[1].toFixed(2)}), SWORD = vec3(${SWORD[0].toFixed(2)}, 0.0, ${SWORD[1].toFixed(2)});`;
	const VS = HEADER + `
uniform int uUnder; uniform mat4 uViewProj; uniform vec3 uSpot; uniform float uWide;
void main(){
	vec2 q = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2.0;
	if (uUnder > 0){ gl_Position = vec4(q * 2.0 - 1.0, 0.0, 1.0); return; }
	q = vec2(gl_VertexID == 1 || gl_VertexID == 2 || gl_VertexID == 4 ? 1.0 : -1.0, gl_VertexID == 2 || gl_VertexID == 4 || gl_VertexID == 5 ? 1.0 : -1.0);
	gl_Position = uViewProj * vec4(uSpot + vec3(q.x, 0.0, q.y) * uWide, 1.0);
}`;
	const FS = HEADER + CAMERA_RAY + NOISE_2D + `
#define PI 3.14159265359
uniform int uOne; // always 1, so a loop is not written out in full
uniform vec3 uSunDir; uniform float uNight, uExposure;
vec3 saturate(vec3 x){ return clamp(x, 0.0, 1.0); }
uniform int uUnder, uAway; // in the ground, and on the far side of the shadow
uniform mat4 uViewProj;
uniform vec2 uSize, uTurnQ;
uniform vec3 uEyeQ, uLampQ, uWickQ, uBladeQ, uBladeUp;
uniform vec4 uLit; // lamp, blade, roads below, how awake
uniform float uTime, uLampTurn, uBeatQ;
uniform sampler2DArray uWall, uWallN;
uniform sampler2D uRoadsQ, uMaskQ, uHideQ, uReliefQ, uShadeQ, uGlossQ;
uniform highp usampler2D uGeo1Q, uGeo2Q; // the sculpted pieces, on this side of the shadow and past it
uniform int uHave; // which pieces are sculpted: 1 stone, 2 lamp, 4 sword, 8 room, 16 rubble, 32 log, 64 hole, 128 the passage's walls, 256 its floor, 512 the slab under the stone, 1024 the ledge at its end
bool whole = true; // false while looking for what is seen. Then a shape with a sculpted piece in its place steps aside; for shade and shadow it stays.
uniform vec3 uMaskX, uMaskY, uMaskZ; uniform float uMaskAt; // the stone as the lamp sees it
${SHARED}
vec3 hash3q(vec3 p){ return vec3(pcg3d(uvec3(ivec3(floor(p)) + 4096))) * (1.0 / 4294967295.0); }
float hq(vec2 p){ return hash12(p + 311.0); }
float nq(vec2 p){ return noised(p).x; }
float sminq(float a, float b, float k){ float h = max(k - abs(a - b), 0.0) / k; return min(a, b) - h * h * k * 0.25; }
float boxq(vec3 p, vec3 b, float r){ vec3 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0) - r; }
float capq(vec3 p, vec3 a, vec3 b, float r){ vec3 q = p - a, d = b - a; return length(q - d * clamp(dot(q, d) / dot(d, d), 0.0, 1.0)) - r; }
mat2 rot(float a){ float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
// Everything the lamp's light can't reach because the stone is in the way. 1 is full shadow.
float shadowOf(vec3 p){
	if (uLit.x < 0.02 || (uHave & 1) == 0) return 0.0;
	vec3 q = p - uLampQ; float w = dot(q, uMaskZ), a = 0.0; if (w < uMaskAt) return 0.0; vec2 u = vec2(dot(q, uMaskX), dot(q, uMaskY)) / w * 0.5 + 0.5; if (min(u.x, u.y) < 0.0 || max(u.x, u.y) > 1.0) return 0.0;
	for (int i = 0; i < 8 + uOne; i++){ float k = float(i) * 2.39996; a += textureLod(uMaskQ, u + 0.0022 * sqrt(float(i)) * vec2(cos(k), sin(k)), 0.0).r; } return smoothstep(0.15, 0.85, a / 9.0);
}
// Inside the opening, the light from the passage dies out at the edge of the iron's silhouette.
float shadowRim(vec3 p){
	vec3 d = p - uLampQ;
	vec2 uv = 0.5 + 0.5 * vec2(dot(d, uMaskX), dot(d, uMaskY)) / max(0.02, dot(d, uMaskZ));
	// Find the closest edge in the lamp's view so the falloff follows each hollow.
	float edge = 1.0;
	for (int i = 0; i < 8; i++){
		float a = float(i) * 0.78539816;
		vec2 ray = 0.036 * vec2(cos(a), sin(a));
		if (textureLod(uMaskQ, uv + ray * edge, 0.0).r >= 0.5) continue;
		float lo = 0.0, hi = edge;
		for (int j = 0; j < 5; j++){
			float mid = (lo + hi) * 0.5;
			if (textureLod(uMaskQ, uv + ray * mid, 0.0).r < 0.5) hi = mid;
			else lo = mid;
		}
		edge = 0.5 * (lo + hi);
	}
	return 1.0 - smoothstep(0.24, 1.0, edge);
}
float torn(vec3 p){ return nq(p.xy * 5.0 + p.z * 3.7) * 0.5 + nq(p.zy * 11.0 - p.x * 7.0) * 0.25; }
// Is the other place showing here? Only where the stone's shadow falls on the far wall, so it never cuts through a bench, the floor or the vault. There it is an ordinary dark shadow.
// With the lamp out the other place is everywhere the blade and the day do not reach.
float otherAt(vec3 p){
	float s = p.z < END + 0.45 && p.y > F + 0.03 ? shadowOf(p) : 0.0, dark = (1.0 - smoothstep(0.02, 0.4, uLit.x)) * uLit.w;
	float kept = max(1.0 - smoothstep(3.3, 4.0, length(p - uBladeQ) + torn(p) * 0.8), 0.0);
	kept = max(kept, 1.0 - smoothstep(2.4, 3.1, length(p.xz) + torn(p) * 0.6));
	return max(s, dark * (1.0 - kept));
}
// In some places the edge doesn't cut, it runs: the wall softens into slime and hangs down in strings. Elsewhere it stays clean.
float melts(vec3 p){ return smoothstep(0.02, 0.4, nq(p.xz * 0.75 + p.y * 0.8 + 5.0)) * smoothstep(F + 1.0, F + 1.6, p.y); }
float strings(vec3 p){ float w = p.x + p.z; return max(0.0, 0.35 + nq(vec2(w * 6.0, p.y * 0.35)) + 0.5 * nq(vec2(w * 15.0, p.y * 0.6 + uTime * 0.01))); }
float runsAt(vec3 p, float far){ float m = melts(p), o = otherAt(p); if (m < 0.01 || o > 0.99) return o; float k = strings(p) * m * far; return max(o, otherAt(p + vec3(0.25 * k * nq(p.xz * 3.0), k, 0.25 * k * nq(p.zx * 3.0 + 4.0)))); }
// ---- the house of Mithras ----
float holeR(vec3 p){ float a = atan(p.x, p.z); return ${HOLE.toFixed(2)} + 0.2 * sin(a * 3.0 + 1.0) + 0.13 * sin(a * 7.0 + floor(p.y * 3.4) * 2.1) + 0.1 * sin(a * 13.0 + floor(p.y * 3.4) * 4.0); }
float vaultAt(vec3 p){ return (HALF - length(vec2(p.x, max(p.y + 4.1, 0.0) * 2.1))) * 0.6; }
float roomAt(vec3 p){ return min(min(min(HALF - abs(p.x), vaultAt(p)), p.y - F), min(p.z - END, BACK - p.z)); } // above 0 inside
const vec4 SLABS[11] = vec4[11](vec4(-0.7, 0.55, 0.5, 0.4), vec4(0.8, 0.45, 0.7, 1.3), vec4(0.1, 0.95, -0.1, 2.2), vec4(-1.4, 0.2, -0.7, 3.0), vec4(1.5, 0.2, -0.3, 0.9), vec4(0.3, 0.35, -1.5, 4.1), vec4(-0.3, 0.6, 1.3, 5.2), vec4(1.1, 0.25, -1.3, 2.7), vec4(-1.2, 0.35, 1.2, 1.9), vec4(0.6, 0.16, 1.9, 0.2), vec4(-0.5, 0.14, -2.2, 3.7));
int gm; // what was hit
float rubble(vec3 p){
	vec3 q = p - vec3(0.0, F, 0.1); float R = length(q.xz), near = max(R - 3.0, q.y - 1.7); if (near > 0.6) return near;
	float d = (q.y - max(0.0, 0.75 - 0.30 * R) - 0.09 * nq(q.xz * 3.0) - 0.05 * nq(q.xz * 9.0)) * 0.7; gm = 8;
	for (int i = 0; i < 10 + uOne; i++){
		vec4 s = SLABS[i]; vec3 v = q - s.xyz; v.xz *= rot(s.w * 2.0); v.xy *= rot(0.5 * sin(s.w * 5.0)); v.yz *= rot(0.6 * cos(s.w * 3.0));
		float b = boxq(v, vec3(0.42 + 0.12 * sin(s.w * 9.0), 0.13, 0.34 + 0.1 * cos(s.w * 7.0)), 0.035); if (b < d){ d = b; gm = 6; }
	}
	return d;
}
float logAt(vec3 p){
	const vec3 a = vec3(-0.9, F, -1.9), b = vec3(-1.35, 0.35, 1.2); vec3 q = p - a, d = b - a; float h = clamp(dot(q, d) / dot(d, d), 0.0, 1.0), step_ = abs(fract(h * 15.0) - 0.5);
	return (length(q - d * h) - 0.13 + 0.05 * smoothstep(0.3, 0.42, step_) * smoothstep(-0.02, 0.06, dot(q - d * h, vec3(0.2, 0.4, -0.9)))) * 0.8;
}
float lampAt(vec3 p){
	vec3 q = p - uWickQ + vec3(0.0, 0.055, 0.0); float far = length(q); if (far > 0.5) return far - 0.3;
	q.xz *= rot(uLampTurn); q.z += 0.1;
	float d = (length(q / vec3(0.068, 0.03, 0.075)) - 1.0) * 0.03;
	d = sminq(d, capq(q, vec3(0.0, 0.004, 0.06), vec3(0.0, 0.012, 0.115), 0.021), 0.02);
	d = max(d, 0.018 - length(q - vec3(0.0, 0.036, 0.0)));
	vec2 h = vec2(length(q.yz - vec2(0.012, -0.088)) - 0.022, q.x); return min(d, length(h) - 0.0065);
}
float bladeAt(vec3 p){
	vec3 q = (p - uBladeQ) / 1.25; float far = length(q); if (far > 1.6) return far - 1.2;
	vec3 u = uBladeUp, s = normalize(cross(u, abs(u.z) > 0.9 ? vec3(1, 0, 0) : vec3(0, 0, 1))), f = cross(s, u); q = vec3(dot(q, s), dot(q, u), dot(q, f)); // q.y runs from the point, below, to the grip
	float w = 0.036 * smoothstep(-0.62, -0.48, q.y), d = max(max(abs(q.x) + abs(q.z) * 3.2 - w, q.y - 0.1), -0.62 - q.y) * 0.3;
	d = min(d, boxq(q - vec3(0.0, 0.11, 0.0), vec3(0.075, 0.014, 0.018), 0.008));
	d = min(d, max(length(q.xz) - 0.016 - 0.003 * sin(q.y * 140.0), abs(q.y - 0.19) - 0.075));
	return min(d, length(vec2(length(q.xy - vec2(0.0, 0.3)) - 0.034, q.z)) - 0.01);
}
float hall(vec3 p){
	float d = min(max(max(roomAt(p), min((holeR(p) - length(p.xz)) * 0.7, p.y + 4.5)), p.y), 10.0); gm = p.y > -2.35 && length(p.xz) > 1.2 ? 9 : p.y < F + 0.06 ? 1 : p.y > -4.1 && p.z > END + 0.05 && p.z < BACK - 0.05 ? 3 : 2;
	bool bare = !whole && (uHave & 8) > 0; float b = 9.0;
	if (!whole && (uHave & 64) > 0 && p.y > -2.45) d = 0.25; else if (bare && p.y < -2.45) d = max(0.1, -2.44 - p.y);
	if (!bare){
	float x = abs(p.x); b = boxq(vec3(x - (1.75 + HALF) * 0.5, p.y - F - BENCH * 0.5 + 0.03, p.z + 6.6), vec3((HALF - 1.75) * 0.5 + 0.02, BENCH * 0.5 - 0.03, 4.4), 0.02); if (b < d){ d = b; gm = 4; }
	b = boxq(vec3(x - (1.68 + HALF) * 0.5, p.y - F - BENCH + 0.035, p.z + 6.6), vec3((HALF - 1.68) * 0.5 + 0.03, 0.04, 4.46), 0.012); if (b < d){ d = b; gm = 5; }
	// The picture of the god stands with its face to the wall. This is its rough back, with iron to hold it.
	b = boxq(p - vec3(0.0, F + 1.22, END), vec3(1.0, 1.22, 0.1), 0.02); if (b < 0.3) b += 0.012 * nq(p.xy * 7.0) + 0.006 * nq(p.xy * vec2(31.0, 6.0)); if (b < d){ d = b * 0.9; gm = 7; }
	vec3 c = vec3(abs(p.x) - 0.97, p.y - F - (p.y > F + 1.2 ? 1.95 : 0.5), p.z - END - 0.1); b = boxq(c, vec3(0.16, 0.022, 0.03), 0.006); if (b < d){ d = b; gm = 12; }
	}
	if ((uHave & 512) == 0 || whole) b = boxq(p - vec3(STONE.x, F + 0.03, STONE.z), vec3(0.31, 0.05, 0.27), 0.012); if (b < d){ d = b; gm = 5; }
	int was = gm; if (whole || (uHave & 16) == 0){ b = rubble(p); if (b < d) d = b; else gm = was; }
	b = whole || (uHave & 32) == 0 ? logAt(p) : 9.0; if (b < d){ d = b; gm = 10; }
	b = (uHave & 2) > 0 ? 9.0 : lampAt(p); if (b < d){ d = b; gm = 13; }
	if (uLit.y > 0.02 && uAway == 0 && (uHave & 4) == 0){ b = bladeAt(p); if (b < d){ d = b; gm = 14; } }
	return d;
}
// ---- the far side ----
float bend(float z){ float t = max(0.0, END - z); return 0.8 * sin(t * 0.3) * smoothstep(0.0, 4.0, t) * (1.0 - smoothstep(10.0, 13.0, t)); }
float sink(float z){ return -1.3 * smoothstep(1.0, 11.0, END - z); }
float ridge(float x){ x = abs(fract(x) - 0.5) * 2.0; return sqrt(max(0.0, 1.0 - x * x)); }
float bones(float along, float round_, float n){ // ribs across, pipes along, and small joints where they meet
	float w = 0.5 + 0.5 * cos(6.2832 * along), r = smoothstep(0.38, 0.86, w), k = abs(fract(round_ * n * 0.36) - 0.5), p = ridge(round_ * n);
	return r * (0.2 - 0.045 * smoothstep(0.93, 1.0, w) + 0.06 * exp(-k * k * 90.0)) + (1.0 - r) * (0.06 * p + 0.014 * ridge(along * 8.0) * smoothstep(0.2, 0.7, p) + 0.03 * exp(-pow((fract(round_ * n * 0.5) - 0.5) * 7.0, 2.0)));
}
// The walls swallow. A slow swell runs along them, every part a little out of step, and quicker near the sword.
float swell(vec3 p){ float side = 1.4 * nq(p.xy * 0.9 + 3.0), a = 0.5 + 0.5 * sin(p.z * 1.05 + uTime * 0.7 + side), b = 0.5 + 0.5 * sin(p.z * 1.5 + uTime * 1.5 + side); return mix(a * a, b * b, smoothstep(-16.0, -28.0, p.z)); }
// Plain broken rock, until the sculpted walls are in. squareish keeps the way through from being round.
float rock(vec2 q){ return 0.15 * nq(q) + 0.07 * abs(nq(q * 2.7 + 3.0)) + 0.025 * nq(q * 7.0); }
float squareish(vec2 q){ q = abs(q); return pow(q.x * q.x * q.x * q.x + q.y * q.y * q.y * q.y, 0.25); }
float away(vec3 p){
	gm = 20; float d = 1e3;
	if (!whole && (uHave & 384) == 384 && p.z < END - 1.1 && p.z > -24.4 && uBladeQ.z < -27.0){
		// Only the sculpted pieces occupy this stretch while the sword is on the ledge.
		return max(0.26, min(END - 1.1 - p.z, p.z + 24.4));
	}
	if (p.z > END - 1.1){ // deeper than its rough end wall, or a look at the corner slips past it
		// The same room, made of something else. It lies a hand's breadth behind the wall.
		float side = HALF + 0.42 - abs(p.x), top = (HALF + 0.42 - length(vec2(p.x, max(p.y + 4.1, 0.0) * 1.9))) * 0.6, low = p.y - F + 0.34, end = p.z - END + 0.45;
		float a = p.y > -4.1 ? atan(p.x, (p.y + 4.1) * 1.9 + 0.001) * 0.32 + 0.0 : (p.y + 4.1) * 0.3;
		float shell = min(side, top); d = shell - 0.1 - rock(vec2(p.z * 1.1, a * 6.0));
		d = sminq(d, low - 0.1 - 0.5 * rock(p.xz * 1.3), 0.1);
		float r = squareish(vec2(p.x * 1.15, (p.y - F - 1.0) * 0.8)); end -= rock(p.xy * 1.2);
		d = sminq(d, max(end, (!whole && (uHave & 128) > 0 ? 1.75 : 0.98) - r), 0.12); // wide enough that the sculpted ribs start at the shadow's edge
	}
	if (p.z < END + 0.2){
		vec3 q = p; float s = sink(p.z); q.x -= bend(p.z); q.y -= F + 1.12 + s; float a = atan(q.x, q.y) / 6.2832;
		float R = squareish(q.xy * vec2(1.12, 0.86)), wall = 1.32 - R;
		float tube = (wall - rock(vec2(p.z * 1.2, a * 9.0))) * 0.9;
		// The floor is worn flat enough to walk on.
		float low = p.y - F - s + 0.03 - 0.045 * ridge(p.z / 0.37 + abs(q.x) * 0.35);
		// Past the mouth there is a ledge, and then nothing.
		vec3 g = vec3(p.x, p.y - F - s, p.z + 28.0); float w = 2.5 - 0.5 * smoothstep(0.0, 4.5, -g.z), ledge = max(max(abs(g.x) - w + 0.12 * ridge(p.z / 0.74), g.y + 0.03 - 0.045 * ridge(p.z / 0.37 + abs(q.x) * 0.35) - 0.05 * exp(-g.x * g.x * 40.0) * ridge(p.z / 0.37 + 0.5) - 0.12 * smoothstep(1.2, 2.2, abs(g.x)) * ridge(p.z / 0.74 + 0.25)), -g.z - 4.6 + g.x * g.x * 0.25); ledge = max(ledge, -1.1 - g.y - 0.55 * smoothstep(4.0, -3.0, g.z) + 0.3 * ridge(p.z / 0.74));
		float rr = squareish(vec2(p.x, p.y - F - s - 1.1)), solid = max(-24.6 - p.z, 1.42 - rr * 0.93); // the cliff, with its mouth cut out
		if ((uHave & 128) > 0 && p.z <= -24.4){
			// The rock closes around the last hoop. Keep the face inside the stretch sampled for the cliff.
			vec2 mouth = vec2(p.x - bend(-24.55), (p.y - F - s - 1.14) * 0.82);
			float lip = length(mouth) - 1.43 - 0.14 * (1.0 - smoothstep(-0.93, -0.32, mouth.y));
			float scarp = rock(p.xy * 1.1);
			float collar = 1.0 - smoothstep(0.0, 0.65, lip);
			float face = -24.85 - p.z - clamp(scarp * (1.6 - collar), -0.25, 0.32) - 0.09 * collar;
			float throat = lip + 0.10 * scarp + 0.021 * nq(p.zy * 2.8) - 0.10 * smoothstep(-24.65, -24.42, p.z);
			solid = -sminq(-face, throat, 0.16);
            if ((uHave & 2048) > 0 && p.x < -1.0){
                float xx = abs(p.x + 5.61);
                float edge = 3.97 + 0.062 * nq(p.xy*3.7) + 0.033 * nq(p.xy*9.4) - 0.42 * smoothstep(-2.4, -1.2, p.y) + 0.59 * scarp;
                float reveal = min(edge - xx, -1.12 - p.y);
                solid = max(solid, min(reveal, p.y + 7.5));
                float rim = max(reveal, -25.31 - p.z + 1.21 * scarp + 0.085 * nq(4.7*p.xy));
                float bed = max(p.y + 7.404 - 0.085 * scarp, -26.56 - p.z + 0.84 * scarp);
                solid = min(solid, max(p.x + 1.41 + 0.36 * rock(1.8*p.zy), min(rim, bed)));
                solid = min(solid, max(p.x + 10.48 + rock(p.zy * 1.6), -30.85 - p.z));
            }
		} else solid -= p.z < -23.0 ? 1.6 * rock(p.xy * 0.7) : 0.0;
		if (!whole && (uHave & 128) > 0) tube = 0.4; if (!whole && (uHave & 256) > 0) low = 0.4; if (!whole && (uHave & 1024) > 0) ledge = max(0.3, ledge);
		d = p.z > -24.4 ? min(d, min(tube, low)) : min(ledge, solid * 0.7);
		float b;
		if ((uHave & 1024) == 0){
			vec3 k = p - vec3(SWORD.x, F + s, SWORD.z); b = length(k) - 1.0; if (b < 0.2){ vec3 e = abs(vec3(k.x + 0.05 * k.y, k.y, k.z)); b = max(max(max(e.x + 0.42 * k.y, dot(e.xz, vec2(0.76, 0.65)) + 0.30 * k.y) - 0.56, dot(e.xz, vec2(0.35, 0.94)) + 0.36 * k.y - 0.50), k.y - 0.52 + 0.16 * k.x) - 0.06 * nq(k.xz * 5.0 + k.y * 3.0) - 0.035 * nq(k.xy * 13.0 + k.z * 9.0); b *= 0.7; } if (b < d){ d = b; gm = 11; } // a broken boulder, wide at the foot
		}
		if ((uLit.y > 0.02 || uAway > 0) && (uHave & 4) == 0){ b = bladeAt(p); if (b < d){ d = b; gm = 14; } }
	}
	return d * 0.72;
}
float world(vec3 p, bool far){ return far ? away(p) : hall(p); }
float litFrom(vec3 p, vec3 l, float soft){
	vec3 d = l - p; float L = length(d), t = 0.03, k = 1.0; d /= L;
	for (int i = 0; i < 40 + uOne; i++){ float h = hall(p + d * t); if (h < 0.002) return 0.0; k = min(k, soft * h / t); t += clamp(h, 0.02, 0.8); if (t > L - 0.16) break; }
	return k;
}
// ---- what things are made of ----
vec4 look(vec3 p, vec3 n, float layer, float size, float t, inout vec3 bump, float deep){
	vec3 w = pow(abs(n), vec3(6.0)); w /= w.x + w.y + w.z; vec4 c = vec4(0.0); vec3 g = vec3(0.0); float lod = log2(max(1.0, t * uTanHalf.y * 2.0 / uSize.y * 1024.0 / size / max(0.25, abs(dot(n, normalize(p - uEyeQ))))));
	for (int i = 0; i < 2 + uOne; i++) if (w[i] > 0.02){
		vec2 q = (i == 0 ? p.zy : i == 1 ? p.xz : p.xy) / size; vec3 a = textureLod(uWall, vec3(q, layer), lod).rgb, b = textureLod(uWallN, vec3(q, layer), lod).rgb; vec2 s = (b.xy * 2.0 - 1.0) * deep;
		c += w[i] * vec4(a, b.z); g += w[i] * (i == 0 ? vec3(0.0, s.y, s.x) : i == 1 ? vec3(s.x, 0.0, s.y) : vec3(s.x, s.y, 0.0));
	}
	bump += g; return c;
}
float seg(vec2 p, vec2 a, vec2 b){ vec2 q = p - a, d = b - a; return length(q - d * clamp(dot(q, d) / dot(d, d), 0.0, 1.0)); }
// A child scratched this in the plaster with a nail: a lamp, the stone, and somebody small walking into its shadow.
float scratched(vec2 p){
	p += 0.008 * vec2(nq(p * 14.0), nq(p * 13.0 + 5.0)); float d = 1.0;
	d = min(d, seg(p, vec2(-0.62, -0.2), vec2(-0.44, -0.21))); d = min(d, seg(p, vec2(-0.44, -0.21), vec2(-0.4, -0.13))); d = min(d, seg(p, vec2(-0.62, -0.2), vec2(-0.65, -0.12))); d = min(d, seg(p, vec2(-0.65, -0.12), vec2(-0.4, -0.13)));
	for (int i = 0; i < 4 + uOne; i++){ float a = 0.25 + float(i) * 0.63; vec2 e = vec2(cos(a), sin(a)); d = min(d, seg(p, vec2(-0.44, -0.06) + e * 0.06, vec2(-0.44, -0.06) + e * 0.15)); }
	d = min(d, seg(p, vec2(-0.2, -0.3), vec2(-0.08, 0.12))); d = min(d, seg(p, vec2(-0.08, 0.12), vec2(0.05, -0.3))); d = min(d, seg(p, vec2(0.05, -0.3), vec2(-0.2, -0.3)));
	for (int i = 0; i < 4 + uOne; i++){ float y = -0.2 + float(i) * 0.07, w = 0.09 - float(i) * 0.02; d = min(d, seg(p, vec2(-0.08 - w, y), vec2(-0.07 + w, y + 0.03))); }
	d = min(d, seg(p, vec2(0.28, -0.32), vec2(0.27, 0.3))); d = min(d, seg(p, vec2(0.27, 0.3), vec2(0.7, 0.33))); d = min(d, seg(p, vec2(0.7, 0.33), vec2(0.71, -0.32)));
	for (int i = 0; i < 12 + uOne; i++){ float x = 0.29 + float(i) * 0.034; if (x > 0.41 && x < 0.55) continue; d = min(d, seg(p, vec2(x, -0.3 + 0.03 * sin(float(i) * 3.0)), vec2(x + 0.02, 0.3))); }
	d = min(d, abs(length(p - vec2(0.48, -0.03)) - 0.035)); d = min(d, seg(p, vec2(0.48, -0.07), vec2(0.48, -0.19))); d = min(d, seg(p, vec2(0.48, -0.19), vec2(0.44, -0.3))); d = min(d, seg(p, vec2(0.48, -0.19), vec2(0.53, -0.3))); d = min(d, seg(p, vec2(0.42, -0.12), vec2(0.55, -0.1)));
	return d;
}
// The small hawk is how the child signs. A merlin is a kind of hawk.
float hawk(vec2 p){ p.x = abs(p.x); float d = seg(p, vec2(0.0, -0.09), vec2(0.0, 0.05)); d = min(d, seg(p, vec2(0.0, 0.03), vec2(0.13, 0.07))); d = min(d, seg(p, vec2(0.13, 0.07), vec2(0.19, -0.03))); return min(d, seg(p, vec2(0.0, -0.09), vec2(0.04, -0.14))); }
struct Skin { vec3 c; float rough, shine; vec3 n, glow; };
Skin skinOf(int m, vec3 p, vec3 n, float t){
	Skin s = Skin(vec3(0.3), 0.8, 0.04, n, vec3(0.0)); vec3 g = vec3(0.0), g1 = g, g2 = g; vec4 a, b;
	vec4 one = vec4(-1.0, 1.0, 0.0, 0.0), two = one; // which photograph, how wide it lies, how deep it is
	if (m == 1) one = vec4(8.0, 1.4, 0.5, 0.0); else if (m <= 4){ one = vec4(2.0, 1.5, 0.9, 0.0); two = vec4(3.0, 2.2, 0.5, 0.0); } else if (m == 5) one = vec4(0.0, 1.6, 0.4, 0.0); else if (m == 6) one = vec4(6.0, 1.3, 0.9, 0.0); else if (m == 7) one = vec4(1.0, 1.9, 1.1, 0.0);
	else if (m == 8){ one = vec4(8.0, 1.1, 1.0, 0.0); two = vec4(10.0, 0.9, 1.0, 0.0); } else if (m == 9) one = vec4(p.y > -0.42 ? 6.0 : p.y > -0.8 ? 7.0 : 8.0, 1.2, 1.0, 0.0); else if (m == 10) one = vec4(5.0, 0.7, 0.8, 0.0); else if (m == 20) one = vec4(3.0, 0.8, 0.8, 0.0);
	for (int i = 0; i < 1 + uOne; i++){ vec4 k = i == 0 ? one : two; if (k.x < 0.0) continue; vec3 e = vec3(0.0); vec4 c = look(p, n, k.x, k.y, t, e, k.z); if (i == 0){ a = c; g1 = e; } else { b = c; g2 = e; } }
	g = g1;
	if (m == 1){
		// Black and white mosaic. Bands across the floor, one for each gate, worn along the middle.
		vec2 q = p.xz, cell = floor(q / 0.021), f = abs(fract(q / 0.021) - 0.5); vec2 mid = (cell + 0.5) * 0.021; float z = mid.y + 11.2, k = 0.0;
		float i = floor(z / 1.25), r = length(vec2(mid.x, fract(z / 1.25) * 1.25)) ; if (z > 0.0 && z < 8.75) k = max(smoothstep(0.03, 0.02, abs(r - 1.05)), smoothstep(0.02, 0.012, abs(r - 0.92)));
		k = max(k, smoothstep(0.05, 0.04, abs(abs(mid.x) - 1.55))); k = max(k, step(1.62, abs(mid.x)) * step(0.5, fract((mid.y + abs(mid.x)) * 3.0)) * step(abs(mid.x), 1.74));
		float r1 = hq(cell), joint = smoothstep(0.42, 0.49, max(f.x, f.y)); s.c = mix(vec3(0.5, 0.46, 0.38), vec3(0.055, 0.052, 0.055), k) * (0.75 + 0.5 * r1);
		float gone = smoothstep(0.25, 0.5, nq(p.xz * 0.9 + 3.0) + 0.4 * nq(p.xz * 4.0)); s.c = mix(mix(s.c, vec3(0.12, 0.1, 0.08), joint * 0.8), a.rgb * 0.7, gone); s.rough = mix(0.32, 0.9, max(gone, joint)); g += vec3(r1 - 0.5, 0.0, hq(cell + 9.0) - 0.5) * 0.12 * (1.0 - gone);
		float dust_ = smoothstep(4.5, 1.0, length(p.xz)); s.c = mix(s.c, vec3(0.3, 0.26, 0.2), dust_ * 0.6); s.rough = mix(s.rough, 0.95, dust_);
	} else if (m == 2 || m == 3 || m == 4){
		// Painted plaster, with the brick showing where it has come away. Red below, and a night sky over the vault.
		float hole = nq(p.zy * 0.8 + p.x * 0.7) + 0.5 * nq(p.zy * 2.7 + p.x * 1.9) + 0.22 * nq(p.zy * 9.0 + p.xx * 3.0), lost = smoothstep(0.36, 0.4, hole + (m == 3 ? 0.55 * smoothstep(4.2, 1.6, length(p.xz)) - 0.05 : m == 4 ? -0.25 : 0.0)); 
		vec4 q = b; b = a; vec3 paint;
		if (m == 3){
			float along = asin(clamp(p.x / HALF, -1.0, 1.0)) * 2.6; vec2 u = vec2(along, p.z) / 0.62, c = floor(u); u = fract(u) - 0.5; float w = hq(c), an, rr; u += 0.14 * vec2(sin(w * 40.0), cos(w * 70.0)); an = atan(u.x, u.y); rr = length(u);
			float star = step(0.3, w) * smoothstep(0.012, 0.0, rr - 0.13 * (0.3 + 0.7 * pow(abs(cos(an * 4.0)), 5.0))); paint = mix(vec3(0.028, 0.06, 0.15), w > 0.75 ? vec3(0.5, 0.13, 0.06) : vec3(0.62, 0.45, 0.16), star * 0.9);
		} else {
			paint = vec3(0.34, 0.062, 0.035); float y = p.y - F; if (m == 2){ paint = mix(paint, vec3(0.6, 0.46, 0.22), smoothstep(0.012, 0.006, abs(y - 2.02)) + smoothstep(0.012, 0.006, abs(y - 1.0))); if (y > 2.05) paint = vec3(0.5, 0.4, 0.24); }
		}
		paint *= 0.55 + 0.75 * dot(q.rgb, vec3(0.6)) + 0.12 * nq(p.zy * 3.0); paint = mix(paint, vec3(0.4, 0.36, 0.3), 0.18 + 0.12 * nq(p.zy * 6.0 + p.x)); float edge = smoothstep(0.3, 0.37, hole + (m == 3 ? 0.0 : 0.0)) * (1.0 - lost);
		if (m == 2 && p.x > HALF - 0.2){ float d = scratched((vec2(-(p.z + 3.5), p.y - F - 1.52)) / 1.15), h = hawk((vec2(-(p.z + 2.45), p.y - F - 1.4)) / 0.8); float k = 1.0 - smoothstep(0.007, 0.014, min(d, h)); lost *= smoothstep(1.0, 1.5, length((p.zy - vec2(-3.4, F + 1.5)) * vec2(1.0, 1.4))); paint = mix(paint, vec3(0.74, 0.68, 0.58), k); g2 += vec3(0.0, k * 0.3, 0.0); }
		s.c = mix(mix(paint, vec3(0.55, 0.5, 0.42), edge * 0.6), b.rgb * 0.62, lost); g = mix(g2, g1, lost); s.rough = mix(0.62, 0.92, lost);
	} else if (m == 5){ s.c = a.rgb * vec3(0.62, 0.57, 0.49) * (0.8 + 0.3 * nq(p.xz * 3.0 + p.y)); s.rough = 0.45; }
	else if (m == 6){ s.c = a.rgb * 0.8; s.rough = 0.75; }
	else if (m == 7){ s.c = a.rgb * vec3(0.8, 0.74, 0.66); s.rough = 0.8; float y = p.y - F; float h = hawk((p.xy - vec2(0.62, F + 0.62)) / 0.6); s.c = mix(s.c, vec3(0.8, 0.74, 0.62), 1.0 - smoothstep(0.008, 0.016, h)); }
	else if (m == 8){ float k = smoothstep(-0.2, 0.3, nq(p.xz * 2.0)); s.c = mix(a.rgb, b.rgb, k) * 0.85; g = mix(g, g2, k); s.rough = 0.95; }
	else if (m == 9){ s.c = a.rgb * 0.8; s.rough = 0.95; }
	else if (m == 10){ s.c = a.rgb * 0.75; s.rough = 0.8; }
	else if (m == 11){
		// Black glass with a sky in it. The points lie deep inside, so they slide as you walk round.
		vec3 v = normalize(p - uEyeQ), r = refract(v, n, 0.62); s.c = vec3(0.006, 0.0065, 0.008); s.rough = 0.13; s.shine = 0.075; g += 0.05 * vec3(nq(p.xy * 14.0), nq(p.yz * 13.0), nq(p.zx * 15.0));
		for (int i = 0; i < 2 + uOne; i++){ vec3 q = (p + r * (0.12 + 0.14 * float(i))) * 17.0, c = floor(q), h = hash3q(c + 40.0 * float(i)); float d = length(q - c - 0.2 - 0.6 * h); s.glow += step(0.86, h.x) * smoothstep(0.1, 0.0, d) * mix(vec3(0.5, 0.7, 1.0), vec3(1.0, 0.75, 0.5), h.y) * (0.25 + 0.75 * h.z) * 1.3 * (0.75 + 0.25 * sin(uTime * (1.0 + h.z) + h.y * 40.0)); }
	}
	else if (m == 12){ s.c = vec3(0.09, 0.05, 0.035); s.rough = 0.7; g += 0.3 * vec3(nq(p.xy * 60.0), nq(p.yz * 50.0), 0.0); }
	else if (m == 13){ s.c = vec3(0.36, 0.15, 0.07); s.rough = 0.6; g += 0.06 * vec3(nq(p.xy * 160.0), nq(p.yz * 170.0), nq(p.xz * 150.0)); }
	else if (m == 14){ // watered steel with a groove down the middle, and a bronze grip
		vec3 q = p - uBladeQ, e = normalize(cross(uBladeUp, abs(uBladeUp.z) > 0.9 ? vec3(1, 0, 0) : vec3(0, 0, 1))); float up = dot(q, uBladeUp) / 1.25, x = dot(q, e) / 1.25, mid = smoothstep(0.013, 0.004, abs(x)), wave = 0.5 + 0.5 * sin(up * 90.0 + 9.0 * nq(vec2(x * 60.0, up * 9.0)));
		s.c = up > 0.095 ? vec3(0.34, 0.19, 0.06) : vec3(0.23, 0.23, 0.25) * (0.7 + 0.5 * wave) * (1.0 - 0.55 * mid); s.rough = up > 0.095 ? 0.38 : 0.2 + 0.12 * wave; s.shine = 0.55; g += e * (x > 0.0 ? 0.35 : -0.35) * (1.0 - mid);
		if (up < 0.095) s.glow = vec3(1.0, 0.6, 0.22) * (0.05 + uLit.y * (0.1 + 0.9 * mid) * 0.75 + 0.35 * uLit.y * smoothstep(0.022, 0.034, abs(x))); }
	else { // worn bone, and dark purple tubes and sinew between
		float w = nq(p.xz * 2.3 + p.y) + 0.5 * nq(p.zy * 7.0); s.c = mix(vec3(0.050, 0.042, 0.040), vec3(0.135, 0.108, 0.085), smoothstep(-0.4, 0.8, w)); s.rough = 0.46 + 0.08 * w; s.shine = 0.035; g += 0.07 * vec3(nq(p.xy * 21.0), nq(p.yz * 23.0), nq(p.zx * 19.0));
		s.c *= 0.45 + 1.2 * dot(a.rgb, vec3(0.333)); // a fine grain
		// Old trails, shiny over dry.
		float run = smoothstep(0.25, 0.5, nq(vec2(p.z * 7.0 + p.x * 3.0, p.y * 0.5)) + 0.4 * nq(vec2(p.z * 19.0, p.y * 0.8 + 3.0))) * (1.0 - smoothstep(0.5, 0.9, n.y)); s.c *= 1.0 - 0.5 * run; s.rough = mix(s.rough, 0.27, run); }
	s.n = normalize(n - (g - n * dot(g, n)) * 0.8); return s;
}
vec3 shineOf(Skin s, vec3 v, vec3 l, vec3 light){
	float nl = max(dot(s.n, l), 0.0); if (nl <= 0.0) return vec3(0.0); vec3 h = normalize(l + v); float a = s.rough * s.rough, a2 = a * a, nh = max(dot(s.n, h), 0.0), nv = max(dot(s.n, v), 0.05), d = nh * nh * (a2 - 1.0) + 1.0, k = a * 0.5;
	float spec = a2 / (PI * d * d) * (s.shine + (1.0 - s.shine) * pow(1.0 - max(dot(h, v), 0.0), 5.0)) / (4.0 * (nl * (1.0 - k) + k) * (nv * (1.0 - k) + k)); return light * nl * (s.c / PI + spec);
}
const vec3 FLAME = vec3(1.0, 0.5, 0.17), COLD = vec3(0.52, 0.78, 0.58), WINE = vec3(0.10, 0.045, 0.075);
vec3 sunQ(){ return vec3(uTurnQ.x * uSunDir.x - uTurnQ.y * uSunDir.z, uSunDir.y, uTurnQ.y * uSunDir.x + uTurnQ.x * uSunDir.z); }
// Does the sun come straight in through the hole to this point?
float sunIn(vec3 p, vec3 l){ if (l.y < 0.05) return 0.0; vec3 a = p + l * max(0.0, (-2.4 - p.y) / l.y), b = p + l * max(0.0, -p.y / l.y); return smoothstep(0.0, 0.12, holeR(vec3(a.x, -2.4, a.z)) - length(a.xz)) * smoothstep(0.0, 0.12, holeR(vec3(b.x, -0.1, b.z)) - length(b.xz)); }
vec3 daylight(){ return mix(vec3(1.0, 0.98, 0.95), vec3(0.03, 0.045, 0.08), uNight); }
// How much of the lamp's flame a point sees past the sculpted pieces, from a picture of how far the light gets each way. A few looks side by side soften the edge.
uniform samplerCube uGlowQ; uniform int uGlowOn;
float flameOn(vec3 p, vec3 n){
	vec3 d = p - uLampQ; float L = length(d); d += n * (0.012 + 0.012 * L); vec3 u = normalize(cross(d, abs(d.y) > 0.9 * L ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 1.0, 0.0))), v = cross(d / L, u); float a = 0.0, turn = 6.2832 * hash12(gl_FragCoord.xy);
	for (int i = 0; i < 9 + uOne; i++){ float k = float(i) * 2.39996 + turn, w = 0.0045 * L * sqrt(float(i) + 0.5); vec3 q = d + u * cos(k) * w + v * sin(k) * w, b = abs(q); float z = max(b.x, max(b.y, b.z)), seen = textureLod(uGlowQ, q, 0.0).r, far = 2.0 * 0.03 * 24.0 / (24.03 - (seen * 2.0 - 1.0) * 23.97); a += step(z - 0.006 - 0.008 * z, far); }
	return a / 10.0;
}
// The brickwork again, laid course for course over the sculpted one, so its joints stay sharp up close. x is how much is mortar, y a shade for each brick, zw which way the edge leans.
vec4 courses(vec3 p, vec3 n, float px){
	vec2 q; if (abs(n.z) > 0.75) q = vec2(p.x + HALF, p.y - F); else {
		float spring = -4.1 - F, s = p.y - F; if (p.y > -4.1){ float b = HALF / 2.1, t = atan((p.y + 4.1) / b, -p.x / HALF), h = t / 14.0; s = spring; for (int i = 0; i < 14; i++){ float a = (float(i) + 0.5) * h; s += h * length(vec2(HALF * sin(a), b * cos(a))); } }
		else if (p.x > 0.0) s = 2.0 * spring + 8.1341 - s; q = vec2(p.z - END, s); }
	q = vec2(q.x + 0.012 * sin(q.y * 9.0 + 2.0 * sin(q.x * 1.3)), q.y + 0.006 * sin(q.x * 1.9 + 1.3 * sin(q.y * 0.7)));
	float row = floor(q.y / 0.098), u = q.x / 0.36 + mod(row, 2.0) * 0.5 + fract(row * 0.618) * 0.12; vec2 f = vec2(fract(u), fract(q.y / 0.098)), w = min(f, 1.0 - f) * vec2(0.36, 0.098);
	float g = 0.0022 * nq(q * 55.0) + 0.002 * nq(q * 21.0), e = min(w.x, w.y) + g; return vec4(1.0 - smoothstep(0.0078 - px, 0.0105 + px, e), hq(vec2(floor(u), row)), (w.x < w.y ? vec2(f.x < 0.5 ? -1.0 : 1.0, 0.0) : vec2(0.0, f.y < 0.5 ? -1.0 : 1.0)) * smoothstep(0.018, 0.009, e));
}
// Fractures follow the iron in three dimensions, including the sides of its pits.
vec3 veinsOf(vec3 d, float pulse, float pixel){
	vec2 q = d.xy + d.z * vec2(0.62, -0.57);
	float rough = 0.0048 * nq(95.0 * q) + 0.0017 * nq(211.0 * d.zy + d.x * 83.0);
	float a = d.y - 0.19 - d.x * 0.59 + d.z * 0.19 + 0.047 * nq(14.0 * q) + rough;
	float split = 0.012 * nq(d.xz * 39.0 + d.y * 18.0);
	float b = d.x - 0.025 + 0.25 * d.y - 0.46 * d.z + 0.027 * nq(19.0 * d.yz + d.x * 9.0) - rough;
	float e = d.z + 0.71 * d.x - 0.28 * d.y - 0.04 + 0.056 * smoothstep(0.19, 0.32, d.y) + 0.021 * nq(16.0 * d.xz + d.y * 8.0) + rough;
	float fork = abs(b - a * 0.86 + 0.009 * nq(32.0 * q)) + max(0.0, -a) + max(0.0, a - 0.084);
	float spur = abs(b - 0.066 + a * 0.68 + split) + max(0.0, a) + max(0.0, -0.085 - a);
	float branch = abs(b + 0.22 * a + split) + max(0.0, -a) + max(0.0, d.y - 0.32);
	float vein = min(abs(a), min(branch * 1.33, min(abs(e) * 1.55, min(fork * 2.3, spur * 2.1))));
	float width = (0.0021 + 0.0012 * nq(32.0 * q)) * (0.52 + pulse * 0.7);
	float core = (1.0 - smoothstep(0.0, width + pixel, vein)) * min(1.0, 2.0 * width / pixel);
	float glow = exp(-vein * 101.0);
	float depth = smoothstep(-0.82, 0.38, nq(22.0 * d.xy + d.z * 19.0) + 0.36 * nq(74.0 * q));
	return pulse * (0.24 + 0.76 * depth) * (vec3(4.2, 0.029, 0.002) * core + vec3(0.58, 0.003, 0.0004) * glow);
}
// The writing in the walls: one patch on each side by the stone and a small one overhead. Gives how deep a stroke is cut here.
uniform sampler2D uInkQ;
float inkOf(vec3 p){
	float up = p.y - F, k; vec2 q;
	if (p.y < -4.15){ if (abs(p.x) < 3.2) return 0.0; k = p.x < 0.0 ? 0.0 : 1.0; q = vec2(p.x < 0.0 ? (-4.7 - p.z) / 3.0 : (p.z + 8.4) / 3.0, (1.83 - up) / 0.8); }
	else { k = 2.0; q = vec2((-5.0 - p.z) / 2.4, (-1.45 - p.x) / 0.95); if (p.x > 0.0) return 0.0; }
	if (min(q.x, q.y) < 0.0 || max(q.x, q.y) > 1.0) return 0.0;
	return textureLod(uInkQ, vec2(q.x, (q.y + k) / 3.0), max(0.0, log2(length(p - uEyeQ) * uTanHalf.y * 2.0 / uSize.y * 341.0))).r;
}
vec3 lightHall(vec3 p, Skin s, vec3 n, vec3 rd, int m, float ao){
	vec3 v = -rd, o = p + n * 0.012, c = vec3(0.0);
	vec3 at[3], glow[3], l = sunQ(), sky = mix(daylight(), vec3(1.0, 0.70, 0.46) * dot(daylight(), vec3(0.3, 0.5, 0.2)), 0.75), up = vec3(0.0, -2.0, 0.0) - p; float soft[3]; float L = length(uLampQ - p), U = length(up), in_ = sunIn(o, l) * (1.0 - uNight);
	at[0] = uLampQ; glow[0] = FLAME * uLit.x * 120.0 / (L * L + 3.2); soft[0] = 22.0;
	at[1] = vec3(0.0, -1.6, 0.0); glow[1] = sky * 20.0 * max(up.y / U, 0.0) / (U * U + 1.5); soft[1] = 3.0;
	at[2] = o + l * min(4.0, -o.y / max(l.y, 0.1)); glow[2] = vec3(1.0, 0.87, 0.68) * 30.0 * in_; soft[2] = 30.0;
	for (int i = 0; i < 2 + uOne; i++) if (glow[i].r > 0.001){ vec3 b = shineOf(s, v, normalize(at[i] - p), glow[i]); if (b.r > 0.0004) c += b * (m == 13 && i == 0 ? 0.05 : m == 30 && i == 0 ? 0.1 * flameOn(p, n) : i == 0 && uGlowOn > 0 ? flameOn(p, n) : litFrom(o + n * (m >= 30 ? 0.08 : 0.0), at[i], soft[i])); }
	c += (s.c * mix(FLAME, vec3(0.8, 0.6, 0.45), 0.3) * 1.0 / (1.0 + 0.12 * L * L) + s.c * s.c * FLAME * 1.2 / (1.0 + 0.35 * L * L)) * uLit.x * ao * (m == 30 ? 1.0 : 1.0 - 0.94 * shadowOf(p)) + s.c * vec3(0.10, 0.082, 0.085) * ao + s.c * sky * ao * 0.28 / (1.0 + 0.2 * dot(p.xz, p.xz));
	if (uLit.y > 0.02){ vec3 d = uBladeQ - p; float L = length(d); if (L < 9.0) c += (m == 14 ? 0.15 : 1.0) * shineOf(s, v, d / L, vec3(1.0, 0.74, 0.42) * uLit.y * 26.0 / (L * L + 0.15)) * ao; }
	if (m == 30){ // iron shows the lit floor and the dim room round it
		vec3 r = reflect(rd, s.n); float f = s.shine + (1.0 - s.shine) * pow(1.0 - max(dot(s.n, v), 0.0), 5.0); vec3 around = FLAME * 0.05 * (0.6 + 0.8 * max(r.y, 0.0));
		if (r.y < -0.02){ vec3 q = p + r * (p.y - F) / -r.y - uLampQ; float L = length(q); around += FLAME * 0.16 / ((0.25 + L) * (1.0 + L * L)); } around += vec3(0.05, 0.065, 0.085) * smoothstep(0.1, 0.9, r.y);
		c += f * around * uLit.x * ao * (1.0 - 0.6 * s.rough);
		float glancing = pow(1.0 - clamp(dot(s.n, v), 0.0, 1.0), 2.6);
		float rim = smoothstep(-0.55, 0.35, s.n.y) * smoothstep(0.45, 0.96, ao);
		c += FLAME * uLit.x * glancing * rim * (2.7 - 2.1 * s.rough) / (0.6 + L * L);
	}
	if (m == 11){ vec3 r = reflect(rd, s.n); float f = 0.05 + 0.95 * pow(1.0 - max(dot(s.n, v), 0.0), 5.0); c += f * (sky * 1.4 * smoothstep(0.75, 0.95, dot(r, normalize(vec3(0.0, -1.0, 0.0) - p))) + FLAME * uLit.x * 0.12); }
	if (uBeatQ > 0.001){
		vec3 d = p - vec3(STONE.x, F + 0.08, STONE.z);
		if (m == 30) c += veinsOf(d, uBeatQ, max(0.0006, length(p - uEyeQ) * uTanHalf.y * 2.0 / uSize.y));
		else if (m == 32){ // a little red reaches the walls, and the writing shows in it
			float far = dot(d, d), reach = exp(-far * 0.045), ink = inkOf(p), lip = ink > 0.01 ? clamp(ink - inkOf(p + vec3(0.0, 0.011, 0.007)), -1.0, 1.0) : 0.0; // a cut stroke: its lower lip catches the light, its upper side lies in the dark
			c += uBeatQ * reach * (s.c * vec3(1.5, 0.05, 0.03) * max(0.0, dot(n, -d) / sqrt(far)) + ink * (0.30 + 0.45 * ink) * (1.0 + (lip > 0.0 ? -0.75 : -1.6) * lip) * vec3(2.6, 0.075, 0.03));
		}
		else if ((m == 31 || m == 33) && dot(d, d) < 0.64){
			vec3 toIron = vec3(0.0, 0.14, 0.0) - d;
			float bounce = max(0.0, dot(s.n, normalize(toIron))) * (1.0 - smoothstep(0.16, 0.69, length(toIron)));
			c += vec3(0.28, 0.003, 0.001) * uBeatQ * bounce * ao;
		}
	}
	return c + s.glow * (m == 14 ? 1.0 : 0.35);
}
vec3 coldFrom(vec3 r){ return COLD * (0.015 + 0.75 * smoothstep(-0.1, -1.0, r.z) + 0.6 * smoothstep(0.0, -0.9, r.y)); }
// The passage is lit from its far end, by a pale green glow the sword stands dark against. How strong it is at a place, 0 at the shadow and 1 by the sword.
float farGlow(float z){ return smoothstep(1.0, 10.5, END - z); }
const vec3 PALE = vec3(0.46, 0.78, 0.47);
// Slow folds stretch along the channel. The fluid drags against the bone at each edge.
vec3 poolLight(vec3 p, vec3 rd){
	float x = p.x - bend(p.z);
	float drag = 0.23 * smoothstep(0.2, 0.63, abs(x));
	vec2 uv = vec2(x, p.z - 0.051 * uTime + drag);
	vec3 curl = noised(uv * vec2(3.6, 2.5));
	vec3 roll = noised(uv * vec2(9.5, 4.0) + curl.x * 1.1);
	float swell = sin(27.0 * x + 4.3 * curl.x + 2.7 * roll.x);
	float lip = 0.165 - 0.16 * smoothstep(0.08, 1.10, abs(x)) + 0.024 * sin(5.6 * x);
	float along = mod(END - 0.05 + lip - p.z, 0.75);
	float edge = exp(-23.0 * min(along, 0.75 - along));
	vec2 slope = vec2(0.036, 0.022) * roll.yz + 0.034 * curl.yz;
	slope.x += 0.075 * swell + 0.16 * x * x * x;
	slope.y += edge * sign(0.375 - along) * 0.16;
	vec3 n = normalize(vec3(slope.x, 1.0, slope.y));
	vec3 r = reflect(rd, n);
	// The arch and the sword catch in the ridges. Only a thin film transmits the red light.
	float light = (0.12 + 0.88 * uLit.z) * (0.83 + 0.45 * farGlow(p.z));
	float thin = saturate(0.11 + edge + 0.44 * abs(x) + 0.23 * roll.x + 0.26 * swell + 0.17 * curl.x);
	vec3 c = vec3(0.011, 0.0011, 0.002) + vec3(0.24, 0.004, 0.005) * thin * thin;
	float shine = pow(1.0 - saturate(-dot(rd, n)), 3.0);
	float width = x + r.x * 1.45;
	float line = exp(-96.0 * width * width);
	float z = p.z + r.z * 2.15 / max(0.22, r.y);
	float rib = abs(fract((z - END + 0.05) / 0.75 + 0.5) - 0.5);
	float band = 1.0 - smoothstep(0.018, 0.089, rib);
	vec3 blade = uBladeQ - p;
	float glint = pow(saturate(dot(r, normalize(blade))), 135.0) * uLit.y * 4.0 / (0.7 + dot(blade, blade));
	vec3 sheen = vec3(0.98, 0.77, 0.62) * (glint + line * uLit.x * smoothstep(0.3, 0.93, rd.z) * 0.15);
	sheen += vec3(0.92, 0.81, 0.72) * (0.006 + 0.29 * band + line * (0.081 + band * 1.15)) * (0.18 + 1.7 * shine);
	return (c + sheen) * light;
}
// Light from the opening grazes the breaks in the stone and runs down the wet roots.
vec3 cliffLight(vec3 p, Skin s, vec3 n, vec3 rd, int m, float ao, float plane){
	vec3 face = s.n;
    bool cutStone = m == 20 && p.x < -1.21 && p.z < -24.41;
    float near = cutStone ? 1.0 : 1.0 - smoothstep(0.6, 3.7, length(p - uEyeQ));
	if (near > 0.0){
		vec3 bump = vec3(0.0);
		vec3 grain = look(p, n, 3.0, 0.41, length(p - uEyeQ), bump, 0.48).rgb;
		if(cutStone){
            vec3 grain1 = noised(38.0*(p.xy+vec2(0.37,0.72)*p.z));
            float chip = abs(nq(12.1*p.xy+grain1.x*0.38));
            s.c = (grain+0.04)*vec3(0.16,0.13,0.11)*(0.69+0.74*grain1.x+chip*0.57);
            face = normalize(face+0.32*grain1.yzx);
            plane = saturate(dot(face,normalize(vec3(0.73,0.63,-0.46))));
        }
        face = normalize(face - (bump - n * dot(n, bump)) * near);
		s.c *= 1.0 + (dot(grain, vec3(0.31, 0.53, 0.16)) - 0.42) * near * 0.78;
	}
	vec3 key = normalize(vec3(0.78, 0.46, -0.59));
	vec3 reflected = reflect(rd, face);
	float wet = smoothstep(0.13, 0.21, s.shine);
	float fall = mix(plane, saturate(dot(face, key)), 0.42);
	float gleam = pow(saturate(dot(reflected, key)), 48.0);
	float edge = pow(1.0 - saturate(dot(face, -rd)), 3.0);
	vec3 color = s.c;
	if (m == 39){
		float brown = dot(color, vec3(0.31, 0.53, 0.16));
		color = mix(color, brown * vec3(1.12, 1.01, 0.92), 0.56) * 0.27;
	}
	if (m == 40) color *= vec3(0.29, 0.28, 0.25);
	// Low green light over the ledge leaves a warm reflection on the opposite faces.
	float bounce = saturate(dot(face, normalize(vec3(-0.76, 0.41, -0.62))));
	float side = smoothstep(-3.8, 3.8, p.x);
	vec3 light = vec3(0.42, 0.45, 0.40) + vec3(3.4, 6.7, 5.6) * fall * (0.32 + 0.68 * fall) * (1.18 - 0.68 * side)
		+ vec3(4.8, 4.25, 3.41) * bounce * (0.34 + 0.66 * bounce) * (0.38 + 0.98 * side);
	vec3 stone = color * light;
    if (cutStone) stone *= vec3(.58,.38,.31)*(1.-.56*smoothstep(8.7,10.4,-p.x));
	vec3 glint = PALE * (0.088 * edge + (0.14 + 0.66 * wet) * gleam);
	if (m == 38) glint += PALE * wet * (0.10 + 0.38 * fall);
	if (m == 40) glint = vec3(0.32, 0.25, 0.17) * (0.13 * edge + 0.58 * gleam);
	vec3 blade = uBladeQ - p;
	float shine = pow(saturate(dot(reflected, normalize(blade))), 43.0);
	return (stone + glint) * (0.12 + 0.88 * ao * (0.37 + 0.63 * ao)) * (0.13 + 0.87 * uLit.z) + vec3(1.0, 0.54, 0.24) * uLit.y * ao * (color + shine * 0.37) * 6.0 / (0.8 + dot(blade, blade));
}
// Cold light catches the stretched edges of the skin and the metal behind the open ribs.
vec3 idolLight(vec3 p, Skin s, vec3 rd, float ao, float packedRow) {
 float material = floor((packedRow + 0.1)/8.0);
 float hem = clamp((packedRow-8.0*material)/7.0,0.0,1.0);
	vec3 q = p - vec3(-5.61, -7.18, -24.815);
	vec2 at = q.xy + q.z * vec2(0.38, -0.26);
	vec3 grit = noised(at * 179.0), stain = noised(at * 9.1);
	vec3 n = normalize(s.n + (0.038 * grit.yzx + 0.02 * stain.xyz));
	vec3 r = reflect(rd, n);
	float depth = smoothstep(-0.13, 0.045, q.z);
	float rim = pow(1.0 - saturate(dot(n, -rd)), 2.25);
	float stripe = 0.5 + 0.5 * sin(q.y * 158.0);
	float hose = depth * (1.0 - smoothstep(0.02, 0.078, s.c.r)) * smoothstep(0.008, 0.021, s.c.r);
	float flank = exp(-4.6 * pow(abs(abs(q.x) - 2.37), 2.0));
	float key = saturate(dot(n, vec3(0.55, 0.64, -0.54)));
	float sheen = pow(saturate(dot(r, vec3(0.39, 0.67, -0.63))), 17.0);
	float glint = pow(saturate(dot(r, vec3(-0.74, 0.08, -0.665))), 43.0);
	float light = (0.12 + 0.88 * uLit.z) * (0.16 + 0.84 * ao);
	vec3 base = s.c * vec3(1.03, 1.02, 1.1) * (0.85 + 0.29 * stain.x + 0.18 * grit.x);
	base *= mix(1.0, 0.36 + 2.3 * stripe, hose);
	vec3 color = base * (0.38 + 1.27 * key + 2.14 * flank * depth);
	color += vec3(0.82, 0.86, 1.0) * (rim * 0.19 + (sheen + glint * 0.78) * (0.18 + s.shine)) * smoothstep(0.005, 0.066, s.c.r);
	float lamp = exp(-14.0 * (r.x + 0.22) * (r.x + 0.22)) * smoothstep(-0.39, 0.13, r.y);
	float strips = pow(0.5 + 0.5 * cos(r.x * 22.0 - r.y * 5.9 + 2.2), 9.0);
	float shine = (0.05 + 0.54 * s.shine) * (0.18 + 0.82 * ao);
	color += vec3(0.91, 0.86, 0.78) * (0.64 * strips + lamp + 0.73 * rim) * shine;
	float socket = exp(-29.0 * dot(q.xy - vec2(0.0,3.78), q.xy - vec2(0.0,3.78)));
	float beam = pow(saturate(0.78 * abs(n.x) - 0.62 * n.z), 12.0);
	float shineThrough = (0.27 + 0.73 * smoothstep(0.0, 1.8, q.y)) * (1.0 - smoothstep(4.1,5.3,q.y));
	bool rockFace = material == 4.0 && hem > 0.6;
    if (rockFace) {
        vec2 rockUV = q.xy + q.z * vec2(0.91,-0.43);
        vec3 f = noised(rockUV*21.0) + 0.69*noised(rockUV*77.0) + 0.39*noised(rockUV*153.5);
        vec3 bump = vec3(0);
        vec3 grains = look(p,n,3.0,0.41,length(p-uEyeQ),bump,0.48).rgb;
        vec3 chisel = normalize(n+0.15*f.yzx-0.63*(bump-n*dot(n,bump)));
        float value = 0.22+0.78*abs(dot(chisel,vec3(.52,.83,-.17)));
        float crack = smoothstep(.007,.084,abs(stain.x+0.19*f.x));
        color = (0.065+grains*0.63)*vec3(1.02,0.77,0.63) * (0.81+.46*f.x+.28*stain.x) * value * (.48+.52*crack);
    } else if (material >= 6.5) {
		float span = abs(q.x);
		float crease = span + 0.13 * sin(q.y * 4.1 + 1.2 * span) + 0.062 * stain.x;
        float folds = noised(vec2(41.0*crease,9.0*q.y)).x;
        float lace = 0.5+0.5*sin(350.0*crease + 6.0*folds + 2.0*grit.x);
        float line = pow(lace,8.0);
        float lightBehind = 0.23 + 0.19 * flank + 0.19 * pow(0.5+0.5*sin(30.0*(p.x+rd.x*(0.08-q.z))),4.0);
        float thin = 0.36*hem + 0.26*rim + 0.09*line + 0.04*folds;
        vec3 parchment = vec3(0.40,0.315,0.279) * (0.52+0.39*key+lightBehind+0.12*stain.x+0.13*grit.x);
        color = parchment + thin * vec3(1.0,0.92,0.89);
        color = mix(color, vec3(0.47,0.444,0.485) * (lightBehind+0.17),0.21);
    } else if (material >= 4.5) {
		float worn = pow(saturate(-0.65*n.z+0.76*n.y),10.0);
        float fleck = noised(q.xy*49.0+q.z).x;
        float polish = 1.04*worn + 0.88*glint + 0.36*beam + 0.27*rim + 0.53*sheen;
        color = color * vec3(0.52,0.462,0.396) * (0.72+stain.x*0.54+fleck*0.24) + vec3(1.0,0.91,0.83)*polish*(0.73+0.52*grit.x);
		color = mix(color, base * (0.92 + 1.04 * key) + vec3(0.047,0.054,0.078), socket);
	} else {
		color += vec3(0.82,0.83,1.0) * flank * depth * (beam * 1.04 + 0.15) * shineThrough;
		float litPipes = exp(-.54*pow(abs(abs(q.x)-1.42),2.0))*exp(-.27*pow(abs(q.y-2.72),2.0));
        color *= mix(1.0,.14+.41*litPipes,depth);
        color *= (0.44 + 0.56 * shineThrough) * smoothstep(0.3,0.8,material);
	}
	vec3 arch = PALE * (0.40 + 0.84 * saturate(n.x)) + vec3(0.16, 0.12, 0.03);
	float bounce = smoothstep(-2.12, -0.36, p.x);
	color *= mix(vec3(1.0), vec3(0.3) + arch, bounce);
	if (!rockFace) color += arch * bounce * (sheen + glint + rim * 0.32) * 0.29;
	float margin = max(smoothstep(2.35,4.04,abs(q.x)),smoothstep(3.95,5.12,q.y));
    float veins = nq(vec2(p.x*23.0+stain.x*.57,p.y*1.37));
    float streak = smoothstep(0.42,0.76,veins+.20*stain.x);
    float moss = smoothstep(0.22,0.72,.83*stain.x+veins*.53+.38*margin);
    vec3 warmth = vec3(1.12,.93,.74);
    vec3 cool = vec3(.67,.98,.83);
    color *= mix(warmth,cool,smoothstep(-1.8,2.95,q.x+stain.x));
    color *= mix(vec3(1.),vec3(.31,.41,.21),moss*.77);
    color *= (1.0-.55*margin)*(1.0-.42*streak);
    if (!rockFace) color += vec3(.57,.71,.53)*(.29+.71*ao)*(pow(saturate(-r.z),24.)*.35+streak*.26*glint+rim*.064);
    color += vec3(.016,.023,.022)*smoothstep(2.7,9.5,length(p-uEyeQ));
    vec3 blade = uBladeQ - p;
	return color * light + base * uLit.y * vec3(1.0, 0.52, 0.26) * 5.6 / (0.7 + dot(blade, blade));
}
// Each length of the fall and channel has a distance from the chest, increasing downstream.
vec3 pitchLight(vec3 p, vec3 n, vec3 rd){
	float join = smoothstep(-24.51, -24.11, p.z);
	vec3 r = reflect(rd,n);
	float thin = pow(1.0 - saturate(-dot(n, rd)), 2.6);
	float shine = pow(saturate(dot(r, vec3(0.57, 0.46, -0.68))), 57.0);
	float seam = pow(saturate(dot(r, vec3(-0.83, 0.52, 0.19))), 76.0);
	vec3 liquid = vec3(0.026, 0.0009, 0.0023) + vec3(0.084, 0.003, 0.005) * thin;
    float crest = pow(saturate(0.80*r.y-0.60*r.z),8.0);
    liquid += vec3(0.028,0.009,0.008)*crest + vec3(0.36,0.31,0.29)*pow(crest,15.0);
	liquid += vec3(0.83, 0.75, 0.62) * (0.69 * shine + 0.42 * seam + thin * 0.066);
	float arc = pow(0.5 + 0.5 * cos(8.3 * r.x + 4.6 * r.y), 10.0);
	liquid += vec3(1.0, 0.76, 0.71) * arc * (0.064 + 0.052 * thin);
	liquid *= 1.0-smoothstep(-5.36,-4.02,p.y);
    return mix(liquid * (0.12 + 0.88 * uLit.z), poolLight(p,rd), join);
}
vec3 lightAway(vec3 p, Skin s, vec3 n, vec3 rd, int m, float ao, float graze){
	if ((m >= 38 && m <= 40) || (m == 20 && p.z < -24.39)) return cliffLight(p, s, n, rd, m, ao, graze);
	float bone = m == 34 ? 1.0 : 0.0;
	if (m == 35) return poolLight(p, rd);
	if (m == 43){
		// Only the raised rings and the wet side facing the sword catch a sharp reflection.
		vec3 toBlade = uBladeQ - p, lamp = normalize(toBlade);
		float fall = 1.0 / (0.9 + dot(toBlade, toBlade));
		float wet = pow(saturate(dot(reflect(rd, s.n), lamp)), 42.0);
		float rim = pow(1.0 - saturate(dot(n, -rd)), 4.0);
		vec3 ivory = mix(vec3(0.16, 0.084, 0.046), s.c, 0.33);
		return ivory * (0.24 + 5.4 * fall * saturate(dot(s.n, lamp))) + vec3(1.0, 0.76, 0.48) * (1.9 * wet * fall + 0.055 * rim);
	}
	if (m == 41) return idolLight(p, s, rd, ao, graze * 63.0);
	if (m == 42) return pitchLight(p, s.n, rd);
	if (m == 34 || m == 36){
		float gray = dot(s.c, vec3(0.3, 0.5, 0.2));
		if (m == 36){
			// The dark hoses share a sheet with the bronze clamps and worn steel.
			s.c = mix(s.c, gray * vec3(1.1, 0.90, 1.04), 0.16);
			// They are black rubber and old iron, so they stand back from the bone in front of them and show by their wet edges.
			s.c *= mix(vec3(0.30, 0.25, 0.25), vec3(0.62), farGlow(p.z)) / (1.0 + 2.2 * gray);
			s.shine = mix(0.065, 0.24, saturate((s.shine - 0.04) / 0.46));
		} else {
			s.c = mix(s.c, gray * vec3(0.99, 1.07, 0.89), 0.22 + 0.54 * farGlow(p.z));
			s.rough = mix(s.rough, 0.34, 0.45);
			// Striations run around the bone and along the ridges in the collars.
			float close = 1.0 - smoothstep(0.8, 3.9, length(uEyeQ - p));
			if (close > 0.0){
				vec3 q = vec3(p.x - bend(p.z), p.y - F - sink(p.z) - 1.28, p.z);
				vec2 ribs = vec2(atan(q.x, q.y) * 34.0, p.z * 133.0);
				float grain = nq(ribs + 0.54 * nq(ribs * 0.21)) + 0.45 * nq(q.xy * 120.0 + q.z * 31.0);
				s.c *= 1.0 + 0.23 * grain * close;
				s.rough = clamp(s.rough + 0.07 * grain * close, 0.14, 0.78);
			}
		}
	}
	if (m == 20 && p.z >= -24.39) s.c = mix(vec3(0.045, 0.024, 0.036) + s.c * 0.15, s.c * 1.25, smoothstep(0.35, 0.9, ao));
	vec3 v = -rd, c = vec3(0.0), r = reflect(rd, s.n); float f = s.shine + (1.0 - s.shine) * pow(1.0 - max(dot(s.n, v), 0.0), 5.0), wake = 0.12 + 0.88 * uLit.z;
	s.rough = max(s.rough, min(0.50, length(p - uEyeQ) * 0.046)); // far off the shine spreads, or it sparkles
	// The opening lights the underside of the ribs. The reflected light reaches the far side of each band.
	float deep = p.z < END ? 1.0 : 0.62, outward = smoothstep(0.0, 0.82, rd.z);
	float bounce = (16.0 - 12.45 * outward) * (1.0 - smoothstep(-25.0, END - 3.0, p.z));
	float top = smoothstep(2.2, 2.76, p.y - F - sink(p.z));
	if (m == 34 || m == 36) bounce *= 1.0 - 0.38 * top * smoothstep(0.0, 0.72, -s.n.y);
	if (m == 34) bounce *= 1.0 - 0.51 * top * smoothstep(16.0, 21.5, -p.z);
	c += (s.c * coldFrom(s.n) * (1.4 + bounce) + f * coldFrom(r) * 0.8) * ao * wake * deep + s.c * (vec3(0.45, 0.38, 0.34) * (1.0 - 0.75 * smoothstep(END - 3.0, -24.0, p.z)) + COLD * 0.3 + vec3(0.92, 0.61, 0.35) * uLit.x * (m == 36 ? 0.78 + 2.15 * saturate(dot(n, vec3(0.47, -0.24, 0.85))) : 2.6) * smoothstep(END - 4.0, END, p.z) * smoothstep(0.1, 1.1, -p.x)) * (0.3 + 0.7 * ao);
	if ((m == 20 || m == 34 || m == 36) && p.z < END && p.z > -29.0){
		// Pale light comes from deep behind the ribs. It has no shape: it is strongest far back, gathers and thins along the way, and catches the edges of what stands in front.
		float R = length(vec2((p.x - bend(p.z)) / 1.42, (p.y - F - sink(p.z) - 1.25) / 1.62)), back = smoothstep(1.02, 1.22, R), soft_ = smoothstep(-0.5, 0.75, nq(vec2(p.z * 0.75, atan(p.x - bend(p.z), p.y - F - sink(p.z) - 1.25) * 1.1 + 4.0))), edge = pow(mix(1.0 - saturate(dot(s.n, -rd)), graze, bone * mix(0.52, 1.0, smoothstep(0.5, 3.6, length(p - uEyeQ)))), 2.6);
		c += PALE * vec3(0.8, 1.0, 0.85) * (m == 36 ? 0.10 + 0.5 * farGlow(p.z) : 1.0) * back * soft_ * (1.0 - 0.72 * outward) * (0.18 + 0.35 * farGlow(p.z)) * wake * (0.4 + 0.6 * ao);
		if (m == 36){
			float wash = soft_ * soft_ * (0.16 + 0.84 * farGlow(p.z));
			// A cold reflection along the raised bands behind each arch.
			float wall = sign(p.x - bend(p.z));
			vec3 strip = normalize(vec3(-0.56 * wall, 0.26 + 0.38 * sin(p.z * 1.4 + wall + 1.8 * soft_), -0.76));
			float wet = pow(saturate(dot(r, strip)), 23.0);
			c += PALE * vec3(0.68, 1.0, 0.86) * wake * (0.32 + 0.68 * ao) * ((0.14 + 2.1 * soft_) * (0.23 + 0.77 * farGlow(p.z))) * wet;
			float brass = smoothstep(0.09, 0.19, s.shine);
			vec3 sky = normalize(vec3(0.44 * sign(bend(p.z) - p.x), 0.46, -0.77));
			float stripe = pow(saturate(dot(r, sky)), 11.0);
			c += vec3(0.95, 0.57, 0.21) * brass * (0.06 + 0.82 * stripe) * (0.52 + 0.48 * ao) * (0.38 + 0.62 * wake);
			c += PALE * vec3(0.68, 1.0, 0.84) * wash * wake * (0.12 + 0.48 * ao) * (0.05 + 0.25 * farGlow(p.z) + 1.2 * edge);
		}
		if ((m == 34 || m == 36) && outward > 0.0){
			vec3 reflected = vec3(1.23, 0.94, 0.71) * (0.34 + 0.86 * soft_);
			c *= mix(vec3(1.0), reflected, outward * 0.66 * wake);
			c += COLD * wake * outward * ao * pow(saturate(-r.z), 29.0) * (0.34 + 0.83 * soft_);
		}
		float toward = 1.0 - 0.82 * outward;
		float reach = farGlow(p.z) * (0.84 + 0.46 * soft_) * toward * smoothstep(0.65, 4.0, length(p - uEyeQ)), glint = pow(saturate(-r.z), 9.0);
		float rim = edge * (bone * (0.16 + (5.8 - (3.6 - 2.7 * soft_) * top) * reach * reach) + (1.0 - bone) * 0.12) + bone * reach * smoothstep(0.66, 0.96, graze) * 1.58;
		if (m == 34 && p.z < -15.5){
			// The far opening catches short stretches on the inner curve of each rib.
			float angle = atan(p.x - bend(p.z), p.y - F - sink(p.z) - 1.25);
			float wet = smoothstep(-0.22, 0.55, nq(vec2(p.z * 1.6, angle * 3.2)) + 0.28 * soft_);
			float light = smoothstep(16.5, 24.4, -p.z);
			float crest = smoothstep(0.53, 0.91, graze);
			float streak = (edge * edge + 0.38 * crest * crest) * (0.48 + 15.2 * light * light) * (0.06 + 1.35 * wet * wet);
			streak *= (1.0 - 0.62 * top) * smoothstep(0.08, 0.33, p.y - F - sink(p.z));
			float span = smoothstep(15.5, 18.0, -p.z);
			float shade = span * smoothstep(0.04, 0.74, graze) * (1.0 - wet) * toward;
			c *= 1.0 - 0.66 * shade;
			rim = mix(rim, 0.16 * edge + streak * toward * toward, span);
		}
		c += PALE * (0.34 + 0.66 * ao) * wake * (rim + glint * (0.10 + 0.52 * reach));
		// The wet tops of the steps face the light beyond the last arch.
		float tread = bone * (1.0 - smoothstep(0.10, 0.38, p.y - F - sink(p.z)));
		float lip = pow(saturate(n.y), 18.0) * (1.0 - smoothstep(0.56, 0.91, abs(p.x - bend(p.z))));
		float sill = 1.0 - smoothstep(0.08, 0.26, abs(fract((p.z - END - 0.092) / 0.75 + 0.5) - 0.5));
		float bead = pow(saturate(-r.z + 0.1 * r.y), 75.0);
		c += PALE * wake * tread * lip * (0.19 + (1.6 + 3.2 * soft_) * reach * reach * sill + bead * 3.9) * (0.45 + 0.55 * ao);
	}
	for (int i = 0; i < 2 + uOne; i++){ float z = p.z > END - 0.5 ? (floor(p.z / 3.1) + float(i)) * 3.1 : min(END - 1.0, (floor(p.z / 2.96) + float(i)) * 2.96); if (z < -24.5) z = -24.5; vec3 at = p.z > END - 0.5 ? vec3(p.x > 0.0 ? HALF + 0.1 : -HALF - 0.1, F + 0.3, z) : vec3(bend(z) + (mod(floor(z), 2.0) < 1.0 ? 0.8 : -0.8), F + sink(z) + 0.45, z); vec3 d = at - p; float L = length(d); c += shineOf(s, v, d / L, COLD * 3.2 / (L * L + 0.2)) * ao * wake; }
	if (m == 34 && p.z > -19.0 && p.z < END && uLit.x > 0.02){
		// Light from the lamp skims the wet edges. The hollows between the collars catch very little of it.
		float near = smoothstep(-19.0, -15.0, p.z) * smoothstep(0.05, 0.46, p.y - F - sink(p.z));
		float hollow = 0.23 + 0.40 * ao * ao;
		c *= mix(vec3(1.0), vec3(1.06, 0.96, 1.09) * hollow, near);
		float lamp = saturate(dot(r, normalize(uLampQ - p)));
		float wet = smoothstep(0.1, 0.92, -p.x) * pow(lamp, 58.0);
		c += near * ao * uLit.x * (vec3(1.0, 0.64, 0.35) * wet * 2.35 + PALE * pow(saturate(-r.z), 56.0) * 0.31);
	}
	if (m == 34 && p.z > -24.85 && p.z < END + 0.21){
		// A thin coat clings to the bone above the fluid.
		float h = p.y - F - sink(p.z);
		float wet = 1.0 - smoothstep(0.09, 0.32, h);
		float x = p.x - bend(p.z);
		// Looking uphill, the lamp catches the collars and green light grazes the outer curve.
		float uphill = outward * (1.0 - wet) * uLit.z * smoothstep(13.0, 16.0, -p.z);
		if (uphill > 0.0){
			float hollow = (0.36 + 0.30 * ao * ao) * (1.0 - 0.56 * smoothstep(22.1, 24.1, -p.z));
			c *= mix(vec3(1.0), vec3(1.01, 0.78, 1.07) * hollow, uphill);
			vec3 lamp = normalize(vec3(-0.22 * x, 0.13, 1.0));
			float edge = pow(saturate(1.0 - dot(n, v)), 4.0);
			float rim = pow(saturate(dot(r, lamp)), 55.0);
			c += uphill * ao * (vec3(0.94, 0.67, 0.43) * rim * 1.48 + PALE * edge * (0.22 + 0.57 * farGlow(p.z)));
		}
		float side = smoothstep(0.51, 0.81, abs(x));
		vec3 glaze = mix(vec3(0.65, 0.46, 0.41), vec3(0.55, 0.34, 0.30), side);
		c *= mix(vec3(1.0), glaze * (0.65 + 0.45 * ao), wet);
		float stain = 1.0 - smoothstep(-0.015, 0.074, h + 0.014 * nq(p.xz * 17.0));
		c = mix(c, c * vec3(0.34, 0.021, 0.031) + vec3(0.013, 0.001, 0.002) * wake, stain);
		vec3 ray = normalize(vec3(-0.4 * x, 0.27, -1.0));
		float flash = pow(saturate(dot(ray, r)), 92.0);
		c += vec3(0.75, 0.97, 0.80) * wake * wet * flash * (0.48 + 2.4 * ao);
	}
	{ vec3 d = uBladeQ - vec3(0.0, 0.1, 0.0) - p; float L = length(d); c += shineOf(s, v, d / L, vec3(1.0, 0.72, 0.38) * uLit.y * 20.0 / (L * L + 0.2)) * (0.3 + 0.7 * ao) * (m == 14 ? 0.15 : 1.0); }
	if (m == 11 || m == 14) c += s.c * COLD * 0.6 * ao;
	if (m == 37){
		vec3 light = normalize(vec3(-1.0, 0.65, -0.5));
		float altar = length(p.xz - SWORD.xz);
		// A chalky grain on the broken face under the blade.
		float chalk = smoothstep(0.12, 0.31, p.y - F + 1.3) * (1.0 - smoothstep(0.48, 0.75, altar));
		if (chalk > 0.0) {
			vec2 uv = abs(n.y) > 0.61 ? p.xz : abs(n.z) > abs(n.x) ? p.xy : p.zy;
			float grain = nq(uv * 62.0) + 0.52 * nq(uv * 153.0);
			c *= 1.0 + 0.23 * grain * chalk * (1.0 - smoothstep(1.4, 4.0, length(p - uEyeQ)));
		}
		float rim = pow(1.0 - saturate(dot(n, v)), 4.0) * smoothstep(0.09, 0.24, p.y - F + 1.3);
		float path = smoothstep(0.85, 1.6, altar) * smoothstep(0.74, 0.99, n.y) * pow(saturate(-r.z), 8.0);
		float line = pow(saturate(n.y), 4.0) * pow(1.0 - saturate(dot(n, v)), 6.0);
		float roll = smoothstep(0.32, 0.93, n.y) * pow(saturate(dot(r, vec3(0.0, 0.15, -0.988))), 70.0);
		path += roll * smoothstep(1.6, 2.0, altar) * 2.25;
		path += smoothstep(0.94, 1.8, altar) * line * 4.0;
		path *= 0.42 + 0.76 * smoothstep(1.3, 5.0, length(p - uEyeQ));
		float flank = smoothstep(1.16, 2.16, abs(p.x)) * (1.0 - smoothstep(0.05, 0.25, p.y - F + 1.3));
		c += PALE * vec3(0.74, 1.0, 0.83) * wake * flank * (0.05 + 0.12 * saturate(n.y));
		c += PALE * wake * ((0.08 + 1.3 * saturate(dot(light, n))) * s.c * ao + 0.78 * rim + 0.45 * path);
	}
	if (m == 20 && uAway > 0 && uLit.x > 0.02 && abs(p.z - END + 0.06) < 0.001){
		float pores = nq(p.xy * 124.0) + 0.68 * nq(p.xy * 41.0);
		c += uLit.x * (s.c + vec3(0.05, 0.022, 0.012)) * (0.43 + 0.58 * ao);
		c *= 1.0 + (0.18 * pores + 0.08 * nq(p.xy * 15.0)) * (1.0 - smoothstep(2.4, 6.0, length(p - uEyeQ)));
	}
	if (uAway == 0 && p.z > END) c *= mix(vec3(1.0), vec3(0.24, 0.30, 0.20), smoothstep(0.3, 0.8, n.y));
	if (m == 34 || m == 36 || m == 20){
		// The bones and the iron between them keep the light but none of its green.
		float plain = 0.56 * c.r + 0.44 * c.b, extra = max(0.0, c.g - plain);
		c = (vec3(c.r, c.g - extra, c.b) + extra * vec3(0.20, 0.17, 0.13)) * vec3(1.0, 0.97, 0.84) * (m == 36 ? 0.62 : 1.0);
		// Their rims are lit bone, never a glowing outline.
		c /= 1.0 + 1.6 * max(0.0, dot(c, vec3(0.3, 0.6, 0.1)) - 0.12);
	}
	return c + s.glow * (m == 14 ? max(0.25, uLit.y) : 0.35);
}
// ---- what is under the city ----
// Every road that has been drawn is there too, seen from below, and two things lie asleep across it.
float roadsAt(vec2 q){ q = q / ${MAPSPAN.toFixed(1)} + 0.5; if (min(q.x, q.y) < 0.0 || max(q.x, q.y) > 1.0) return 0.0; return textureLod(uRoadsQ, q, 0.0).r; }
// The pale thing far off, past everything the roads light: a ribbed back, wider than a town, that breathes. It is so far away that walking does not move it, and its foot is lost in the mist.
// Keep the sleeping face still while the chest, heads and hoses move at their own pace.
float weightQ(vec2 a, vec2 c, vec2 scale){
 vec2 v = (a - c) * scale;
 float b = max(0.0,1.0-dot(v,v)); return b*b*(3.0-2.0*b);
}
vec2 swayQ(vec2 a, float time){
 vec2 off = vec2(0.0);
 float breath = sin(0.75*time-0.6+0.23*sin(time*0.39));
 float roll = sin(0.56*time+0.82);
 float left = sin(0.63*time-1.8), right = sin(0.47*time+2.4);
 vec2 p = a - vec2(0.38,0.56);
 off += vec2(0.072*p.x,0.041*p.y-0.019)*breath*weightQ(a,vec2(0.36,0.44),vec2(4.7,2.85));
 off.y -= 0.019*breath*weightQ(a,vec2(0.50,0.22),vec2(4.5,4.9));
 off += vec2(0.007*roll,-0.020*sin(0.61*time+0.4+a.x*4.9))*weightQ(a,vec2(0.563,0.075),vec2(3.41,8.25));
 off += vec2(0.012*sin(0.5*time-1.7),-0.017*roll)*weightQ(a,vec2(0.735,0.11),vec2(6.6,7.9));
 vec2 h = a - vec2(0.179,0.231);
 off += vec2(0.011-h.y*0.055,h.x*0.214)*left*weightQ(a,vec2(0.209,0.15),vec2(6.3,3.7));
 off.y += 0.017*sin(0.88*time-1.1)*weightQ(a,vec2(0.276,0.159),vec2(15.,23.));
 h = a - vec2(0.816,0.351);
 off += vec2(-0.009-h.y*0.056,h.x*0.209)*right*weightQ(a,vec2(0.789,0.257),vec2(7.8,4.7));
 off += vec2(0.007*roll,0.022*sin(0.91*time+29.0*a.x))*weightQ(a,vec2(0.71,0.266),vec2(17.,11.9));
 off.x += 0.013*sin(0.78*time+a.y*11.0)*weightQ(a,vec2(0.858,0.547),vec2(12.0,3.2));
 off.xy += vec2(0.009*sin(a.y*12.0+time*0.56),0.01*left)*weightQ(a,vec2(0.18,0.37),vec2(10.5,4.68));
 off.y += 0.023*sin(time*0.83-13.8*a.x)*smoothstep(0.69,0.95,a.y);
 off.y -= 0.019*(0.5 + 0.5*sin(0.68*time+1.5))*weightQ(a,vec2(0.77,0.12),vec2(7.0,9.2));
 off.y = mix(off.y * 2.41, max(-0.015,off.y * 1.73),smoothstep(0.88,1.0,1.0-a.y));
 off.x *= 2.34;
 return a - off*(1.0-weightQ(a,vec2(0.518,0.39),vec2(11.0,8.0)));
}
vec3 farThing(vec3 rd, vec3 haze){
 vec3 f = vec3(0.16, 0.0, -0.987117);
 float d = dot(rd,f);
 if (d < 0.46 || (uHave & 2048) == 0) return haze;
 float zoom = 0.731;
 vec2 uv = vec2(0.5 + dot(rd,vec3(-f.z,0.0,f.x))/(d*1.22*zoom), 0.779-rd.y/(d*0.61*zoom));
 vec2 cloud = uv * vec2(6.6,3.85) + vec2(uTime*0.046,uTime*0.013);
 cloud += vec2(0.55*nq(cloud*0.93+vec2(3.7,0.04*uTime)),0.6*nq(cloud*1.13-0.039*uTime));
 float curl = nq(cloud) + 0.55*nq(cloud*2.03+vec2(1.54,-0.053*uTime)) + 0.25*nq(cloud*4.91);
 float drift = nq(uv*vec2(4.8,3.42)-vec2(0.031*uTime,1.87+uTime*0.015)+curl*0.37);
 float bank = smoothstep(-0.53,0.69,curl+drift*0.21);
 float low = smoothstep(0.49,0.79,uv.y+0.11*curl);
 float band = exp(-8.3*abs(rd.y+0.024+0.069*curl));
 float crest = exp(-8.8*abs(rd.y-0.117+0.063*drift));
 float ground = exp(-54.0*abs(rd.y+0.049+0.007*curl));
 float horizon = smoothstep(0.46,0.81,d);
 vec3 fog = vec3(0.060,0.096,0.105)*horizon;
 haze += fog*(band*(0.18+1.27*bank)+crest*(0.34+0.29*drift)+0.15*bank);
 haze *= 1.0-0.32*ground;
 uv = swayQ(uv,uTime);
 if (min(min(uv.x,1.0-uv.x),min(uv.y,1.0-uv.y))<0.0) return haze;
 vec4 skin = textureLod(uHideQ,uv,0.9);
 vec3 n = normalize(textureLod(uReliefQ,uv,0.9).xyz*2.0-1.0);
 float ao = textureLod(uShadeQ,uv,0.9).r, gloss = textureLod(uGlossQ,uv,0.9).r;
 float light = max(dot(n,vec3(-0.54,0.78,0.32)),0.0);
 float rim = pow(1.0-clamp(n.z,0.0,1.0),2.0);
 vec3 bone = skin.rgb*skin.rgb*(0.14+0.91*light)*vec3(0.73,0.91,0.91) + vec3(0.33,0.52,0.5)*rim*(0.21+gloss*0.24);
 float glimmer = nq(uv*vec2(6.6,4.8)-vec2(uTime*0.039,0.0));
 float face = exp(-41.0*dot(uv-vec2(0.519,0.35),uv-vec2(0.519,0.35)));
 float glimpse = smoothstep(-0.32,0.68,glimmer+0.56*face+0.19*sin(22.0*uv.x+uTime*0.19));
 float seen = (1.0-low)*(1.0-0.84*bank)*(0.15+0.91*glimpse);
 vec3 lit = bone*(0.15+0.85*ao*ao)*vec3(0.92,1.11,1.15)*(0.18+0.82*uLit.z);
 float core = weightQ(uv,vec2(0.378,0.52),vec2(9.2,4.2));
 return haze*(1.0-0.76*(1.0-low)*(1.0-0.69*bank)*max(core,skin.a)) + lit*skin.a*seen*0.417;
}
vec3 abyss(vec3 o, vec3 rd, out float far){
	float t = 0.0; far = 9e3; vec3 haze = COLD * (0.012 + 0.05 * smoothstep(0.1, -0.7, rd.y)) * (0.15 + 0.85 * uLit.z);
	for (int i = 0; i < 110 + uOne; i++){
		vec3 p = o + rd * t; float road = roadsAt(p.xz), cell = nq(p.xz * 0.05) + 0.5 * nq(p.xz * 0.13), h = (1.0 - smoothstep(0.02, 0.55, road)) * (5.0 + 4.0 * cell + 2.2 * ridge(p.x / 9.0 + 0.3 * sin(p.z * 0.07)) * ridge(p.z / 11.0)); float d = (p.y - ABYSS - h) * 0.55;
		if (d < 0.004 * t + 0.03){ far = t; break; } t += max(d, 0.12); if (t > 560.0) return farThing(rd, haze);
	}
	if (far > 560.0) return farThing(rd, haze);
	vec3 p = o + rd * far; float road = roadsAt(p.xz), fog = 1.0 - exp(-far * mix(0.0032, 0.0014, road)); vec3 c;
	vec2 e = vec2(0.5, 0.0); vec3 n;
	#define TALL(q) ((1.0 - smoothstep(0.02, 0.55, roadsAt(q))) * (5.0 + 4.0 * (nq((q) * 0.05) + 0.5 * nq((q) * 0.13)) + 2.2 * ridge((q).x / 9.0 + 0.3 * sin((q).y * 0.07)) * ridge((q).y / 11.0)))
	n = normalize(vec3(TALL(p.xz - e.xy) - TALL(p.xz + e.xy), 2.0 * e.x, TALL(p.xz - e.yx) - TALL(p.xz + e.yx)));
	float glow = smoothstep(0.12, 0.85, road); c = vec3(0.035) * (0.4 + n.y) * COLD + COLD * pow(1.0 - max(dot(n, -rd), 0.0), 3.0) * 0.16; vec2 g = vec2(roadsAt(p.xz + vec2(3.0, 0.0)) - roadsAt(p.xz - vec2(3.0, 0.0)), roadsAt(p.xz + vec2(0.0, 3.0)) - roadsAt(p.xz - vec2(0.0, 3.0))); c += COLD * max(0.0, dot(n.xz, g)) * 0.7 + COLD * road * 0.12; c += (COLD + 0.08) * glow * (0.55 + 0.43 * glow) + COLD * smoothstep(0.03, 0.4, road) * 0.16; c *= mix(1.0, 0.0, 0.0) * (0.03 + 0.97 * uLit.z);
	return mix(c, haze, fog);
}
#define EYE_RAY vec2 uv = gl_FragCoord.xy / uSize; vec3 w = viewRay(uv), rd = vec3(uTurnQ.x * w.x - uTurnQ.y * w.z, w.y, uTurnQ.y * w.x + uTurnQ.x * w.z)
#define SEEN uvec4 g = texelFetch(uHitQ, ivec2(gl_FragCoord.xy), 0); float t = uintBitsToFloat(g.x), seam = uintBitsToFloat(g.z), from = uUnder == 0 ? max(0.0, (0.02 - uEyeQ.y) / rd.y) : 0.0; int m = int(g.y & 255u); bool other = (g.y & 256u) > 0u, hit = (g.y & 512u) > 0u, gap = (g.y & 1024u) > 0u; uvec4 cut = sculpted(g, t, gap); bool mesh = cut.x > 0u; if (mesh){ t = uintBitsToFloat(cut.x); hit = true; gap = false; m = int(cut.w >> 24); } vec3 p = uEyeQ + rd * t
// The sculpted piece seen here, if one is. Past the shadow's edge it is a piece of the far side.
uvec4 sculpted(uvec4 g, float t, bool gap){
	if (g.y == 0u) return uvec4(0u);
	if ((g.y & 2048u) > 0u){ uvec4 k = texelFetch(uGeo2Q, ivec2(gl_FragCoord.xy), 0); return k.x > 0u && (gap || uintBitsToFloat(k.x) < t) ? k : uvec4(0u); }
	return (g.y & 255u) == 64u || gap ? texelFetch(uGeo1Q, ivec2(gl_FragCoord.xy), 0) : uvec4(0u);
}
vec4 bytes4(uint k){ return vec4(uvec4(k, k >> 8, k >> 16, k >> 24) & 255u) / 255.0; }
vec3 wayOf(uint k){ vec2 e = unpackSnorm2x16(k); vec3 n = vec3(e, 1.0 - abs(e.x) - abs(e.y)); if (n.z < 0.0) n.xy = (1.0 - abs(n.yx)) * vec2(n.x < 0.0 ? -1.0 : 1.0, n.y < 0.0 ? -1.0 : 1.0); return normalize(n); }
// Dust in the light that falls through the hole, and the lamp's flame.
// Mist lying on the floor of the other place, below the eye. It crawls, thins and gathers, and pours off the end of the ledge. Gives its light, and how much of what is behind still shows.
float curls(vec2 q){ return nq(q * 1.1 + vec2(uTime * 0.035, uTime * 0.06)) + 0.5 * nq(q * 2.7 + vec2(-uTime * 0.05, uTime * 0.09)); }
vec4 lowMist(vec3 rd, float from, float far){
	float top = F + 0.83 + (uAway > 0 ? sink(uEyeQ.z) * step(uEyeQ.z, END) * step(0.0, -rd.z) : 0.0), a = from, b = min(far, from + 19.0); if (rd.z < -0.001) b = min(b, (-33.2 - uEyeQ.z) / rd.z); if (rd.y < -0.001) a = max(a, (top - uEyeQ.y) / rd.y); else if (uEyeQ.y > top) return vec4(0.0, 0.0, 0.0, 1.0);
	if (a >= b) return vec4(0.0, 0.0, 0.0, 1.0); float dt = (b - a) / 12.0, jit = 0.46 + 0.08 * hash12(gl_FragCoord.xy), clear = 1.0; vec3 c = vec3(0.0), lit = mix(vec3(0.55, 0.74, 0.62), vec3(0.21, 0.19, 0.16), smoothstep(22.0, 27.0, -uEyeQ.z)) * (0.15 + 0.85 * uLit.z);
	for (int i = 0; i < 11 + uOne; i++){
		vec3 q = uEyeQ + rd * (a + dt * (float(i) + jit));
		float ledge = 1.0 - smoothstep(-26.5, -24.0, q.z);
		float x = abs(q.x - bend(q.z)), foot = smoothstep(0.35, 1.05, x) * (1.0 - ledge);
		// Over the edge the mist drops away on either side of the path.
		float width = 2.21 - 0.54 * smoothstep(28.0, 32.0, -q.z);
		float over = max(max(0.0, -31.8 - q.z), (x - width) * ledge);
		float wallFog = smoothstep(1.05,2.4,-q.x)*(1.0-smoothstep(26.4,28.5,-q.z))*smoothstep(23.7,24.8,-q.z);
        over *= 1.0-wallFog;
        float h = q.y - (q.z > END ? F - 0.25 : F + sink(q.z)) + over * over * 1.3;
		float n = curls(q.xz + vec2(0.0, over));
		h -= wallFog*(0.082+0.19*n);
        float thick = 1.0 - smoothstep(-0.08, 0.30 + 0.20 * n + 0.36 * foot + 0.11 * ledge, h);
		thick *= smoothstep(-2.5, -0.5, h + over) * clamp(0.49 + 1.02 * n, 0.12, 1.2);
		thick *= mix(0.46,1.0,smoothstep(0.25,1.35,x)); thick *= (0.56 + 1.16 * foot + 0.35 * ledge) * (q.z > END ? 0.12 : 1.0) * (1.0 - smoothstep(0.0, 1.4, over)) * mix(0.19, 1.0, smoothstep(-29.0, -25.7, q.z));
		thick *= 1.0-wallFog*(.74+.14*sin(q.x*1.61+q.z*3.1+uTime*.27));
        float k = exp(-thick * 1.65 * dt); c += clear * (1.0 - k) * lit * (0.46 + 0.90 * farGlow(q.z) + vec3(0.9, 0.55, 0.25) * uLit.y * 1.3 / (0.6 + dot(q - uBladeQ, q - uBladeQ))); clear *= k;
	}
	return vec4(c, clear);
}
// The same between the roads in the deep, lit by them from below.
vec4 deepMist(vec3 o, vec3 rd, float far){
	float top = ABYSS + 7.0; if (rd.y > -0.001) return vec4(0.0, 0.0, 0.0, 1.0); float a = max(0.0, (top - o.y) / rd.y), b = min(far, 420.0); if (a >= b) return vec4(0.0, 0.0, 0.0, 1.0);
	float dt = (b - a) / 9.0, jit = hash12(gl_FragCoord.xy + 7.0), clear = 1.0; vec3 c = vec3(0.0);
	for (int i = 0; i < 8 + uOne; i++){
		vec3 q = o + rd * (a + dt * (float(i) + jit)); float n = nq(q.xz * 0.045 + vec2(uTime * 0.012, 0.0)) + 0.5 * nq(q.xz * 0.12 - vec2(0.0, uTime * 0.02)), h = q.y - ABYSS, thick = smoothstep(4.6 + 2.2 * n, 0.0, h) * saturate(0.55 + 0.8 * n), road = roadsAt(q.xz);
		// Mist drifts between the streets. Leave the bright core of each road clear.
		float k = exp(-thick * (1.0 - smoothstep(0.03, 0.60, road)) * 0.022 * dt);
		c += clear * (1.0 - k) * vec3(0.20, 0.18, 0.15) * (0.1 + 0.9 * uLit.z);
		clear *= k;
	}
	return vec4(c, clear);
}
// Light standing in the air round a lamp, all the way along the view.
float mistAt(vec3 q, vec3 rd, float from, float far){ vec3 o = uEyeQ - q; float b = dot(rd, o), h = sqrt(max(dot(o, o) - b * b, 0.01)); return (atan((far + b) / h) - atan((from + b) / h)) / h; }
float hazeAt(vec3 q, vec3 rd, float from, float far){ vec3 o = uEyeQ - q; float b = dot(rd, o), h = sqrt(max(dot(o, o) - b * b, 0.0) + 5.0); return (atan((far + b) / h) - atan((from + b) / h)) / h; } // the same from a wide source, with no bright point in it
vec3 airOn(vec3 rd, float from, float far){
	vec3 c = vec3(0.0);
	if (uAway == 0) c += FLAME * uLit.x * 0.0014 * mistAt(uLampQ, rd, from, min(far, 30.0));
	else c += COLD * (0.2 + 0.8 * uLit.z) * (0.10 * smoothstep(-30.0, -24.0, uEyeQ.z) * uLit.z * hazeAt(vec3(0.0, F - 1.6, -34.0), rd, from, min(far, 60.0)) + 0.12 * smoothstep(-27.0, -20.0, uEyeQ.z) * hazeAt(vec3(0.0, F - 0.2, -33.5), rd, from, min(far, 60.0)));
	if (uAway == 0){
		float jit = hash12(gl_FragCoord.xy), end = min(far, 16.0), a = 0.0, b = 0.0; vec3 l = sunQ(); for (int i = 0; i < 13 + uOne; i++){ vec3 q = uEyeQ + rd * mix(from, end, (float(i) + jit) / 14.0); if (q.y > -0.1 || roomAt(q) < 0.0 && q.y < -2.4) continue; float n = 0.65 + 0.5 * nq(q.xz * 1.3 + vec2(q.y * 0.9, uTime * 0.05)); a += sunIn(q, l) * n; b += n * smoothstep(1.9, 0.5, length(q.xz)) / (1.0 + 0.1 * q.y * q.y); }
		float k = max(0.0, end - from) / 14.0; c += k * (vec3(1.0, 0.87, 0.68) * a * 0.2 * (1.0 - uNight) + daylight() * b * 0.045);
	}
	if (uLit.x > 0.01){
		vec3 q = uLampQ - uEyeQ;
		float s = dot(q, rd);
		if (s > 0.0 && s < far + 0.12){
			vec3 z = q - rd * s, lean = uLampQ - uWickQ;
			float off = smoothstep(1.2, 5.0, length(q));
			c += FLAME * uLit.x * 0.29 * exp(-dot(z, z) * 225.0);
			if (dot(z, z) < 0.036){
				// The foot grips the wick while the tip bends with the light.
				vec3 foot = uWickQ - uEyeQ - vec3(0.0, 0.023, 0.0);
				vec3 axis = vec3(0.0, mix(0.073, 0.145, off), 0.0) + lean * 1.8;
				foot -= rd * dot(rd, foot);
				axis -= rd * dot(rd, axis);
				float h = clamp(-dot(foot, axis) / max(0.000001, dot(axis, axis)), 0.0, 1.0);
				float radius = mix(0.014, 0.025, off) * (0.48 + 0.52 * smoothstep(0.0, 0.23, h)) * (1.0 - 0.95 * smoothstep(0.24, 1.08, h));
				float r = length(foot + h * axis) / radius;
				float skin = 1.0 - smoothstep(0.55, 1.35, r);
				float core = (1.0 - smoothstep(0.12, 0.76, r)) * (1.0 - smoothstep(0.24, 0.82, h));
				c += uLit.x * (vec3(3.2, 0.74, 0.06) * skin + vec3(10.0, 6.2, 1.7) * core);
			}
		}
	}
	return c;
}
// Under the ground all of it is said to lie close by, so the game puts no haze, grass or sea between.
float said(float far){ return (uUnder > 0 ? min(far, 0.4) : far) * 0.001; }
void deepen(vec3 w, float far){ if (uUnder > 0){ vec4 z = uViewProj * vec4(uCamPos + w * min(far, 0.4) * 0.001, 1.0); gl_FragDepth = z.z / z.w * 0.5 + 0.5; } else gl_FragDepth = gl_FragCoord.z; }
`;
	// One long shader takes the driver half a minute to build and four short ones a second or two, so the work goes in turns: what is seen, how it lies, its light, and the deep.
	const FS_HIT = FS + `
layout(location = 0) out uvec4 oHit;
void main(){
	whole = false; EYE_RAY; vec3 p = uEyeQ; float t = 0.0, seam = 0.0; bool other = uAway > 0, gap = false, hit = false, over = false; int m = 0; uvec4 cut = texelFetch(uGeo1Q, ivec2(gl_FragCoord.xy), 0); float wall = cut.x > 0u ? uintBitsToFloat(cut.x) : 1e9, gate = 0.0;
	if (uUnder == 0){ if (rd.y > -0.01) discard; t = max(0.0, (0.02 - p.y) / rd.y); vec3 q = p + rd * t; if ((uHave & 64) > 0 && length(q.xz) > holeR(vec3(q.x, -0.1, q.z))) discard; }
	float from = t;
	for (int i = 0; i < 190 + uOne; i++){
		p = uEyeQ + rd * t;
		if (!other && p.y > 0.12 && rd.y > 0.0) break;
		if (other && p.z < -24.8 && (p.y < F - 5.0 || p.z < -33.5 || abs(p.x) > 5.0 && p.z < -26.5 && !(p.x < 0.0 && rd.z > 0.0 && (uHave & 2048) > 0))){ gap = true; break; }
		bool mesh = !over && t >= wall; float d = 0.0, e = 0.0006 + t * 0.0009; if (mesh) m = 64; else { d = world(p, other); m = gm;
			// The distance to the blade is conservative. A large tolerance makes it wider seen from afar.
			if (m == 14 && other) e = min(e, 0.0022);
		}
		// Leaving the far side by the way you came in.
		bool out_ = other && uAway > 0 && p.z > END - 0.06 && rd.z > 0.0 && uLit.x > 0.02, touch_ = d < e, skin = !other && touch_ && (m <= 5 || m == 7 || m == 12 || mesh && (cut.w & 65536u) > 0u);
		// Only the rear plaster and its stone panel open in lamplight.
		if (skin && uLit.x > 0.02) skin = p.z < END + 0.24 && abs(p.x) < HALF - 0.06 && (mesh ? (cut.w & 131072u) != 0u : m == 2 || m == 7 || m == 12);
		if (out_ || skin){
			// On the way out, sample the shadow at the panel and look beyond its inner face.
			vec3 q = out_ ? uEyeQ + rd * ((END + 0.12 - uEyeQ.z) / rd.z) : p; float o = out_ || uLit.x > 0.02 ? otherAt(q) : runsAt(q, 0.55), k = o + 0.88 * torn(q) * o * (1.0 - o);
			if (out_){
				if (abs(q.x) < HALF - 0.06 && o > 0.5){
					other = false; over = true; gate = (END + 0.24 - uEyeQ.z) / rd.z; t = gate; continue;
				}
				t = (END - 0.06 - uEyeQ.z) / rd.z; hit = true; m = 20; break;
			}
			if (k > 0.5){ other = true; over = true; gate = t; seam = uLit.x > 0.02 ? shadowRim(q) : 1.0 - smoothstep(0.5, 0.75, k); t += 0.03; continue; }
		}
		if (touch_){ hit = true; break; }
		t += d; if (!over) t = min(t, wall); if (t > 80.0) break;
	}
	if (!hit && other && p.z < END - 4.0) gap = true; // a long look down the passage can run out of steps before it is out of the mouth
	if (uUnder == 0 && (!hit && !gap || hit && !other && p.y > -0.05)) discard;
	oHit = uvec4(floatBitsToUint(t), uint(m) | (other ? 256u : 0u) | (hit ? 512u : 0u) | (gap ? 1024u : 0u) | (over ? 2048u : 0u), floatBitsToUint(seam), floatBitsToUint(gate));
}`;
	const FS_LIE = FS + `
uniform highp usampler2D uHitQ;
layout(location = 0) out vec4 oLie; // which way it faces, and how open it lies
void main(){
	EYE_RAY; SEEN; if (mesh){ oLie = vec4(wayOf(cut.y), bytes4(cut.z).a); return; } if (!hit) discard;
	if (m == 20 && uAway > 0 && uLit.x > 0.02 && rd.z > 0.0 && abs(p.z - END + 0.06) < 0.001){
		// The rear of the wall faces the last hoop. It shares the grain of the rock at the mouth.
		vec3 rock = noised(p.xy * 8.0) + 0.33 * noised(p.xy * 29.0) + 0.09 * noised(p.xy * 105.0);
		oLie = vec4(normalize(vec3(rock.yz * 0.15, -1.0)), clamp(0.70 + 0.165 * rock.x, 0.25, 1.0));
		return;
	}
	float e = other ? 0.004 : 0.0025 + t * 0.0004; vec3 n = vec3(0.0); float o = 0.0, k = 1.0;
	for (int i = 0; i < 7 + uOne; i++){
		if (i < 4){ vec3 v = 0.5773 * (2.0 * vec3(((i + 3) >> 1) & 1, (i >> 1) & 1, i & 1) - 1.0); n += v * world(p + v * e, other); if (i == 3) n = normalize(n); }
		else { float h = 0.11 + 0.09 * float(i - 4); o += (h - world(p + n * h, other)) * k; k *= 0.7; }
	}
	oLie = vec4(n, saturate(1.0 - 1.5 * o));
}`;
	const FS_LIGHT = FS + `
layout(location = 0) out vec4 oC; // color, and how far away it is, in km
uniform highp usampler2D uHitQ; uniform sampler2D uLieQ;
void main(){
	EYE_RAY; SEEN; if (g.y == 0u && uUnder == 0 || gap) discard; float far = t; vec3 c = vec3(0.0);
	if (!hit){ if (uUnder > 0 && p.y < 0.0){ oC = vec4(0.0, 0.0, 0.0, said(far)); deepen(w, far); return; } oC = vec4(0.0, 0.0, 0.0, 65000.0); gl_FragDepth = 0.0; return; }
	vec4 lie = texelFetch(uLieQ, ivec2(gl_FragCoord.xy), 0); vec3 n = lie.xyz; Skin s; if (mesh){ vec4 a = bytes4(cut.z), b = bytes4(cut.w); s = Skin(a.rgb * a.rgb, max(0.08, b.r), m == 34 ? 0.045 : mix(0.04, 0.5, b.g), n, vec3(0.0));
		if (m == 30) s.c *= 0.79 * (1.0 - 0.8 * b.g);
		// A picture over a whole room is soft up close, so the grain of what each spot is made of is laid over it. The piece says what that is in place of metal.
		if (m == 31 || m == 32 || m == 33){
			s.shine = 0.04; if (m != 31) s.rough = max(s.rough, 0.78); s.c = mix(vec3(dot(s.c, vec3(0.3, 0.55, 0.15))), s.c, 0.86);
			vec4 g = b.g < 0.33 ? vec4(8.0, 0.8, 0.8, 1.0) : b.g < 0.47 ? vec4(3.0, 0.9, 0.28, 0.14) : b.g < 0.62 ? vec4(3.0, 0.45, 0.4, 0.35) : b.g < 0.77 ? vec4(3.0, 0.4, 0.8, 0.6) : b.g < 0.92 ? vec4(3.0, 0.55, 0.3, 0.25) : vec4(5.0, 0.6, 0.5, 0.4);
			if (b.g > 0.05 && b.g < 0.17){ // the little stones of the floor, each its own shade, with a joint round it
				vec2 q = p.xz / 0.021, f = abs(fract(q) - 0.5); float px = t * uTanHalf.y * 2.0 / uSize.y / 0.021 / max(0.12, abs(rd.y)), k = 1.0 - smoothstep(0.25, 0.9, px), joint = smoothstep(0.36 - px * 0.5, 0.47, max(f.x, f.y)); vec3 h = hash3q(vec3(floor(q), 3.0));
				s.c *= mix(1.0, (0.72 + 0.56 * h.x) * (1.0 - 0.62 * joint), k); s.n = normalize(s.n + k * 0.22 * vec3(h.y - 0.5, 0.0, h.z - 0.5)); s.rough = mix(s.rough, 0.9, joint * k);
			} else if (b.g >= 0.17){
				vec3 e = vec3(0.0); vec4 k = look(p, n, g.x, g.y, t, e, 1.0); float mean = dot(textureLod(uWall, vec3(0.5, 0.5, g.x), 10.0).rgb, vec3(0.333));
				s.n = normalize(s.n - (e - n * dot(e, n)) * g.z); s.c *= mix(1.0, clamp(dot(k.rgb, vec3(0.333)) / mean, 0.25, 2.2), g.w);
				// Grain fine enough to stay sharp with your face against it: sand in the mortar, pits in the stone.
				float dot_ = t * uTanHalf.y * 2.0 / uSize.y / max(0.2, abs(dot(n, rd))), sand = 1.0 - smoothstep(0.0012, 0.005, dot_), pit = 1.0 - smoothstep(0.004, 0.014, dot_); if (pit > 0.01){ vec3 a = abs(n); vec2 q = a.y > max(a.x, a.z) ? p.xz : a.x > a.z ? p.zy : p.xy; vec3 one = noised(q * 230.0), two = noised(q * 62.0), low = noised(q * 9.0); float rough_ = b.g < 0.47 ? 0.35 : 1.0, hole = smoothstep(0.62, 0.8, two.x + 0.3 * low.x);
					s.c *= 1.0 + rough_ * (0.26 * one.x * sand + 0.12 * two.x * pit) - 0.35 * rough_ * hole * pit; vec2 lean = one.yz * 0.10 * sand + two.yz * 0.16 * pit; s.n = normalize(s.n - rough_ * (a.y > max(a.x, a.z) ? vec3(lean.x, 0.0, lean.y) : a.x > a.z ? vec3(0.0, lean.y, lean.x) : vec3(lean, 0.0))); }
				float brick = m == 32 && p.y < -2.46 && min(min(HALF - abs(p.x), vaultAt(p)), min(p.z - END, BACK - p.z)) < 0.13 && (p.y > F + 0.13 || abs(n.y) < 0.4) ? smoothstep(0.62, 0.68, b.g) : 0.0;
				if (brick > 0.01){ float px = t * uTanHalf.y * 2.0 / uSize.y / max(0.2, abs(dot(n, rd))); vec4 k = courses(p, n, px * 0.6); float near = brick * (1.0 - smoothstep(0.006, 0.02, px)); vec3 along = abs(n.z) > 0.75 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 0.0, 1.0), over = abs(n.z) > 0.75 ? vec3(0.0, 1.0, 0.0) : normalize(vec3(n.y, -n.x, 0.0));
					s.c = mix(s.c, mix(s.c * (0.72 + 0.6 * k.y), vec3(0.085, 0.066, 0.048), k.x), near); s.n = normalize(s.n + near * 0.7 * (1.0 - k.x) * (along * k.z + over * k.w)); }
			}
		}
	} else s = skinOf(m, p, n, t);
	if (!other && uAway == 0 && (m <= 5 || m == 7 || m == 32 || m == 33)){
		// Round a melting edge the plaster is already wet and going dark.
		float wet = melts(p); if (wet > 0.01) wet *= runsAt(p, 1.25); s.c = mix(s.c, s.c * vec3(0.10, 0.17, 0.09) + vec3(0.008, 0.016, 0.009), wet * 0.92); s.rough = mix(s.rough, 0.14, wet); s.shine = mix(s.shine, 0.08, wet); s.n = normalize(s.n + wet * 0.5 * vec3(nq(vec2((p.x + p.z) * 13.0, p.y * 1.2)), 0.0, nq(vec2((p.x + p.z) * 11.0 + 5.0, p.y))));
	}
	if (other) c = lightAway(p, s, n, rd, m, lie.w, float((cut.w >> 18) & 63u) / 63.0); else c = lightHall(p, s, n, rd, m, lie.w);
	if (m == 38 && uAway > 0){
		// A nearby projecting edge blocks the light in a cleft. Measure the depth on each side of it.
		float scale = max(0.001, 2.0 * t * uTanHalf.y / uSize.y);
		float shadow = 0.0;
		vec2 dir = vec2(1.0, 0.0);
		for (int i = 0; i < 7 + uOne; i++){
			vec2 at = clamp(floor(gl_FragCoord.xy + dir * clamp(0.084 / scale, 3.0, 36.0)) + 0.5, vec2(0.5), uSize - 0.5);
			float depth = uintBitsToFloat(texelFetch(uGeo1Q, ivec2(at), 0).x);
			if (depth > 0.0 && abs(t - depth) < 0.47){
				vec3 ray = viewRay(at / uSize);
				vec3 delta = vec3(uTurnQ.x * ray.x - uTurnQ.y * ray.z, ray.y, uTurnQ.y * ray.x + uTurnQ.x * ray.z) * depth - rd * t;
				shadow += max(0.0, dot(n, normalize(delta)) - 0.14) * (1.0 - smoothstep(0.16, 0.47, length(delta)));
			}
			dir = mat2(0.7071, 0.7071, -0.7071, 0.7071) * dir;
		}
		c *= exp(-0.39 * shadow);
	}
	if (uLit.x <= 0.02) c *= 1.0 - 0.75 * seam;
	if (other){
		float glow = p.z < END ? farGlow(p.z) : 0.0;
		// Looking uphill, most of the light in the mist falls behind the eye.
		float scatter = glow * (1.0 - 0.74 * smoothstep(0.0, 0.85, rd.z));
		c = mix(c, PALE * (0.035 + 0.85 * scatter) * uLit.z, 1.0 - exp(-max(0.0, t - 2.5) * (0.017 + 0.052 * scatter)));
	}
	if (other && uAway > 0 && uEyeQ.z > -25.0 && (m == 20 || m == 34 || m == 36)){
		// Light through the skin falls on the inner edges of the ribs. The broad faces take warm reflected light.
		float reach = uLit.z * smoothstep(-25.0, -21.0, uEyeQ.z) * (1.0 - smoothstep(0.0, 0.85, rd.z));
		float depth = smoothstep(1.2, 6.0, t);
		c += reach * (vec3(0.030, 0.019, 0.022) * (0.72 + 0.36 * lie.w) + c * (0.38 + 0.66 * depth));
		if (m == 36 && s.shine < 0.10){
			float web = smoothstep(0.25, 0.73, nq(vec2(p.z * 1.6, p.y * 3.1 + p.x))) * smoothstep(0.72, 1.13, abs(p.x - bend(p.z)));
			c += reach * web * vec3(0.13, 0.21, 0.16) * (0.18 + 0.82 * depth);
		}
	}
	if (other){ vec4 low = lowMist(rd, (g.y & 2048u) > 0u ? uintBitsToFloat(g.w) : 0.0, far); c = c * low.a + low.rgb; }
	// The lamp in the upper room is seen through the same mist as the steps in front of it.
	if (!other && uAway > 0 && rd.z > 0.0){
		float air = smoothstep(0.4, 10.5, END - uEyeQ.z);
		float rise = 1.0 - smoothstep(0.0, 2.2, uEyeQ.y - F + rd.y * (END - uEyeQ.z) / rd.z);
		c = mix(c, PALE * 0.21, (0.26 + 0.24 * rise) * air * uLit.z);
	}
	if (uLit.x > 0.02) c *= 1.0 - 0.995 * seam;
	c += airOn(rd, from, far);
	if (other && m == 34){
		// Even through mist the wet bone keeps its brown color.
		float green = max(0.0, c.g - dot(c.rb, vec2(0.65, 0.35)));
		c += green * vec3(0.84, -0.53, 0.22);
	}
	oC = vec4(max(c, 0.0) / uExposure * 0.62, said(far)); deepen(w, far);
}`;
	// The sculpted pieces, in meters round the hole. A pixel keeps how far, which way, what color, and how rough, how much metal, whether the shadow can open it, and what it is.
	const VS_GEO = HEADER + `
layout(location = 0) in vec3 aP; layout(location = 1) in vec3 aN; layout(location = 2) in vec2 aUv; layout(location = 3) in float aSoft;
uniform float uTime; uniform int uSoft, uDrawIn;
${THROAT.PULL}
uniform mat4 uPlaceQ; uniform vec3 uEyeQ, uCamFwd, uCamRight, uCamUp; uniform vec2 uTurnQ, uTanHalf; out vec3 vP, vN; out vec2 vUv;
vec3 turnQ(vec3 w){ return vec3(uTurnQ.x * w.x - uTurnQ.y * w.z, w.y, uTurnQ.y * w.x + uTurnQ.x * w.z); }
void main(){ vP = (uPlaceQ * vec4(aP, 1.0)).xyz; vN = transpose(inverse(mat3(uPlaceQ))) * aN; vUv = aUv; if (uSoft > 0 && aSoft > 0.0){ float side = sin(vP.x * 2.1 + vP.y * 1.7) * 1.2, a = 0.5 + 0.5 * sin(vP.z * 1.05 + uTime * 0.7 + side), b = 0.5 + 0.5 * sin(vP.z * 1.5 + uTime * 1.5 + side); vP += normalize(vN) * 0.08 * aSoft * mix(a * a, b * b, smoothstep(-16.0, -28.0, vP.z)); } if (uDrawIn > 0) vP = pulled(vP); vec3 d = vP - uEyeQ; float w = dot(d, turnQ(uCamFwd)); gl_Position = vec4(dot(d, turnQ(uCamRight)) / uTanHalf.x, dot(d, turnQ(uCamUp)) / uTanHalf.y, w - 0.04, w); }`;
	const FS_GEO = HEADER + `
in vec3 vP, vN; in vec2 vUv; uniform vec3 uEyeQ; uniform sampler2D uBaseQ, uBumpQ; uniform highp usampler2D uHitQ; uniform int uPast, uWhat, uOpens, uHave; uniform float uTime;
layout(location = 0) out uvec4 oGeo;
uint four(vec4 v){ uvec4 b = uvec4(clamp(v, 0.0, 1.0) * 255.0 + 0.5); return b.x | b.y << 8 | b.z << 16 | b.w << 24; }
void main(){
	if ((uHave & 2048) > 0 && uWhat == 38 && vUv.y < 0.75 && vP.y > -7.49 && vP.y < -1.05){
        float edge = 3.93 - 0.42 * smoothstep(-2.4, -1.2, vP.y);
        if (abs(vP.x + 5.61) < edge) discard;
    }
    float t = length(vP - uEyeQ); vec4 a = texture(uBaseQ, vUv), b = texture(uBumpQ, vUv); if (uPast > 0){ uvec4 g = texelFetch(uHitQ, ivec2(gl_FragCoord.xy), 0); if ((g.y & 2048u) == 0u || t < uintBitsToFloat(g.w)) discard; }
	vec3 n = normalize(vN), px = dFdx(vP), py = dFdy(vP);
	// The iron fittings show both sides. Face the normal toward the visible side before applying the bump map.
	if ((uWhat == 36 || uWhat == 38 || uWhat == 41 || uWhat == 42) && dot(n, cross(px, py)) < 0.0) n = -n;
	vec2 ux = dFdx(vUv), uy = dFdy(vUv); vec3 cx = cross(py, n), cy = cross(n, px), T = cx * ux.x + cy * uy.x, B = cx * ux.y + cy * uy.y; float k = max(dot(T, T), dot(B, B));
	if (uWhat == 42) {
		float drag = 0.17 * abs(vUv.x - 0.5);
		float distance_ = vUv.y - 0.075 * uTime + drag;
		float curl = sin(20.0 * vUv.x + 4.1 * distance_ + sin(5.4 * distance_));
		float fold = sin(14.0 * distance_ + 3.1 * curl);
		vec3 across = normalize(cross(n, abs(n.y) > 0.78 ? vec3(0.0,0.0,1.0) : vec3(0.0,1.0,0.0)));
		n = normalize(n + across * (0.058 * curl + 0.061 * fold) + cross(across, n) * (0.027 * fold));
	}
	// Keep the angle of the bone before the normal map so its rim stays continuous at a distance.
	uint graze = uWhat == 34 ? uint(63.0 * (1.0 - clamp(dot(n, uEyeQ - vP) / t, 0.0, 1.0)) + 0.5) : 0u;
	vec2 e = b.xy * 2.0 - 1.0; if (uWhat == 43) e *= 0.34; if (k > 0.0) n = normalize((T * e.x + B * e.y) / sqrt(k) + n * sqrt(max(0.05, 1.0 - dot(e, e))));
	n /= abs(n.x) + abs(n.y) + abs(n.z); vec2 o = n.z >= 0.0 ? n.xy : (1.0 - abs(n.yx)) * vec2(n.x < 0.0 ? -1.0 : 1.0, n.y < 0.0 ? -1.0 : 1.0);
	// Bone and iron share the last quarter of the cliff texture.
	uint material = uint(uWhat);
    if (uWhat == 41) graze = uint(floor(vUv.y * 8.0))*8u + uint(7.0*clamp((fract(vUv.y * 8.0)-0.32)/0.36,0.0,1.0)+0.5);
	if (uWhat == 38){
		if (vUv.y > 0.75) material = abs(vUv.x - 0.269) < 0.054 ? 40u : 39u;
		// Keep the light on each broad fracture plane beneath the finer mineral grain.
		vec3 plane = normalize(vN) * (dot(vN, cross(px, py)) < 0.0 ? -1.0 : 1.0);
		graze = uint(63.0 * clamp(dot(plane, normalize(vec3(0.78, 0.46, -0.59))), 0.0, 1.0) + 0.5);
	}
	// Keep the sign in each 16-bit half. Metal can return zero for packSnorm2x16 in this pass.
	uvec2 bits = uvec2(ivec2(roundEven(clamp(o, -1.0, 1.0) * 32767.0)));
	oGeo = uvec4(floatBitsToUint(t), (bits.x & 65535u) | (bits.y << 16), four(a), four(vec4(b.b, b.a, 0.0, 0.0)) | (uint(uOpens) << 16) | (graze << 18) | material << 24);
}`;
	const VS_MASK = HEADER + `
layout(location = 0) in vec3 aP; uniform mat4 uPlaceQ; uniform vec3 uLampQ, uMaskX, uMaskY, uMaskZ;
void main(){ vec3 d = (uPlaceQ * vec4(aP, 1.0)).xyz - uLampQ; gl_Position = vec4(dot(d, uMaskX), dot(d, uMaskY), 0.0, dot(d, uMaskZ)); }`;
	const VS_GLOW = HEADER + `
layout(location = 0) in vec3 aP; uniform mat4 uPlaceQ; uniform vec3 uLampQ; uniform int uFace;
void main(){ vec3 d = (uPlaceQ * vec4(aP, 1.0)).xyz - uLampQ; vec3 k = uFace == 0 ? vec3(-d.z, -d.y, d.x) : uFace == 1 ? vec3(d.z, -d.y, -d.x) : uFace == 2 ? vec3(d.x, d.z, d.y) : uFace == 3 ? vec3(d.x, -d.z, -d.y) : uFace == 4 ? vec3(d.x, -d.y, d.z) : vec3(-d.x, -d.y, -d.z); gl_Position = vec4(k.xy, (24.03 * k.z - 1.44) / 23.97, k.z); }`;
	const FS_GLOW = HEADER + `
layout(location = 0) out vec4 oNone; void main(){ oNone = vec4(1.0); }`;
	const FS_MASK = HEADER + `
layout(location = 0) out vec4 oMask; void main(){ oMask = vec4(1.0); }`;
	// Veins creep in from the edges of the screen, thick at the edge and thin at their tips, with finer ones branching off. They glow and swell with each beat.
	const FS_VEINS = FS_FXAA.replace("void main(){", `uniform vec3 uDreadQ;
float vq(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash12(i), hash12(i + vec2(1.0, 0.0)), f.x), mix(hash12(i + vec2(0.0, 1.0)), hash12(i + 1.0), f.x), f.y); }
void main(){`).replace("o = vec4(col", `{
		float k = uDreadQ.x, beat = uDreadQ.y; vec2 q = vUV - 0.5; float wide = uSrcTexel.y / uSrcTexel.x; q *= wide > 1.0 ? vec2(wide, 1.0) : vec2(1.0, 1.0 / wide);
		float edge = length((vUV - 0.5) * vec2(1.1, 1.15)), reach = mix(0.80, 0.24, k) - 0.025 * beat * k;
		{
			float vein = 0.0, core = 0.0, halo = 0.0;
			for (int i = 0; i < 3; i++){
				// How far this spot is from the middle of the vein, in screen heights, so a vein keeps its width and never pools.
				float fi = float(i), f = 2.6 * pow(2.15, fi), at = smoothstep(reach + 0.05 * fi, reach + 0.05 * fi + 0.36, edge);
				vec2 w = q * f + vec2(vq(q * f * 0.6 + 7.31 + fi * 1.37), vq(q * f * 0.6 + 13.43 - fi * 1.19)) * 1.1 + 40.37 * fi + 90.29;
				float n = vq(w) * 0.7 + vq(w * 2.3 + 5.0 + fi) * 0.3, d = abs(n - 0.5) / max(length(vec2(dFdx(n), dFdy(n))), 0.35 * f * uSrcTexel.y) * uSrcTexel.y;
				float wd = max((0.0068 - 0.0019 * fi) * at * (1.0 + 0.4 * beat) * (0.45 + 0.55 * k), 0.8 * uSrcTexel.y), on = smoothstep(0.0, 0.3, at);
				vein = max(vein, (1.0 - smoothstep(wd * 0.45, wd, d)) * on); core = max(core, (1.0 - smoothstep(0.0, wd * 0.5, d)) * on * at); halo += exp(-d / (wd * 2.6)) * on * (1.0 - 0.25 * fi);
			}
			float vig = smoothstep(reach - 0.1, reach + 0.5, edge);
			col = mix(col, col * vec3(0.50, 0.13, 0.11), vig * (0.5 + 0.25 * beat) * k);
			col = mix(col, vec3(0.16, 0.003, 0.006), vein * (0.35 + 0.5 * k));
			col += (vec3(0.42, 0.016, 0.010) * halo * (0.18 + 0.82 * beat) + vec3(0.62, 0.05, 0.02) * vein * (0.12 + 0.88 * beat) + vec3(0.35, 0.30, 0.16) * core * beat) * k;
		}
	}
	o = vec4(col`);
	const FS_DEEP = FS + `
layout(location = 0) out vec4 oC; // color, and how far away it is, in km
uniform highp usampler2D uHitQ;
void main(){ EYE_RAY; SEEN; if (!gap) discard; float a; vec3 c = abyss(p, rd, a); vec4 low = deepMist(p, rd, a); c = c * low.a + low.rgb; low = lowMist(rd, (g.y & 2048u) > 0u ? uintBitsToFloat(g.w) : 0.0, t + a); c = c * low.a + low.rgb; { vec3 b = vec3(SWORD.x, F - 0.35, SWORD.z) - uEyeQ; float L = length(b), off = length(rd - b / L) * max(4.0, L), in_ = 1.0 - smoothstep(-18.0, -27.0, uEyeQ.z); c = mix(c, PALE * (0.21 + 1.55 * exp(-off * off * 0.24) + 1.55 * exp(-off * off * 1.56)) * uLit.z, 0.93 * in_); } c += airOn(rd, from, 60.0); oC = vec4(max(c, 0.0) / uExposure * 0.62, said(t + a)); deepen(w, t + a); }`;

	// ---- the same place for the feet ----
	const bend = z => { const t = Math.max(0, END - z); return .8 * Math.sin(t * .3) * smoothstep(0, 4, t) * (1 - smoothstep(10, 13, t)); }, sink = z => -1.3 * smoothstep(1, 11, END - z);
	// ---- where water is heard dripping on the far side ----
	const STRETCH = .74, OOZE = new Float32Array(68), part = x => x - Math.floor(x);
	for (let k = 0; k < 17; k++) { const w = part(Math.sin(k * 12.9898 + 4.1) * 43758.5453), a = (part(w * 91.7) - .5) * 2.2, z = END - (k + .3 + .4 * part(w * 37.3)) * STRETCH; const out = 1.32 / Math.hypot(Math.abs(Math.sin(a) * 1.12) ** 2, Math.abs(Math.cos(a) * .86) ** 2) ** .5 - .12; OOZE.set([bend(z) + Math.sin(a) * out, F + 1.12 + sink(z) + Math.cos(a) * out, z, w], k * 4); }
	// A drop that lands near by is heard, softly.
	const heard = new Float32Array(17);
	function dripSounds() {
		if (!S.away) return;
		for (let k = 0; k < 17; k++) {
			const [x, y, z, w] = OOZE.subarray(k * 4, k * 4 + 4), T = 9 + 7 * w, s = ((now % 3600) + w * 97) % T - (T - 2.6) - Math.sqrt(Math.max(0, y - .74 - F - sink(z)) / 4.4), far = Math.hypot(x - S.lx, z - S.lz);
			if (s >= 0 && heard[k] < 0 && far < 8) { const v = .05 / (1 + far * .7); tone(0, .16, 210 + 160 * w, 95, v); tone(.03, .12, 520 + 200 * w, 260, v * .35); noise(0, .1, 700, 240, v * .5); } heard[k] = s;
		}
	}
	// ---- sculpted pieces ----
	// bit: what it stands in for in the shapes above. what: how it is lit. opens: the shadow can open it. far: it belongs to the other side. at: where it stands now.
	const KINDS = {
		stone: { bit: 1, what: 30, at: () => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, STONE[0], F + .08, STONE[1], 1] },
		lamp: { bit: 2, what: 13, at: () => { const c = Math.cos(S.lampTurn || 2.4), s = Math.sin(S.lampTurn || 2.4); return [c, 0, -s, 0, 0, 1, 0, 0, s, 0, c, 0, S.lamp[0], S.lamp[1] - .09, S.lamp[2], 1]; } },
		base: { bit: 512, what: 31, opens: true, at: () => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, STONE[0], F, STONE[1], 1] },
		"room-walls": { bit: 8, what: 32, opens: 3 }, "room-floor": { bit: 8, what: 33, opens: true }, room: { bit: 8, what: 32, opens: true }, rubble: { bit: 16 }, log: { bit: 32 }, hole: { bit: 64 },
		passage: { what: 34, far: true }, "passage-wall": { bit: 128, what: 36, far: true }, "passage-floor-pool": { what: 35, far: true }, "passage-floor": { bit: 256, what: 34, far: true }, "passage-ledge": { bit: 1024, what: 37, far: true }, "passage-cliff": { what: 38, far: true },
		"passage-idol": { bit: 2048, what: 41, far: true }, "passage-pitch": { what: 42, far: true }
	}, HERE = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
	const pieces = {}; let have = 0, shape = null;
	// How high the fallen things stand, every four centimeters, read off the sculpted piece itself, so feet stand on what is seen.
	const LAID = { x: -3.4, z: -3, w: 170, d: 141, step: .04, high: null };
	function layGround(v, i) {
		const { x, z, w, d, step } = LAID, h = new Float32Array(w * d).fill(F);
		for (let k = 0; k < i.length; k += 3) {
			const [a, b, c] = [0, 1, 2].map(n => [0, 1, 2].map(q => v[i[k + n] * 8 + q])), n = Math.max(1, Math.ceil(Math.max(Math.hypot(a[0] - b[0], a[2] - b[2]), Math.hypot(b[0] - c[0], b[2] - c[2]), Math.hypot(c[0] - a[0], c[2] - a[2])) / step * 1.5));
			for (let p = 0; p <= n; p++) for (let q = 0; p + q <= n; q++) { const [e, f, g] = [0, 1, 2].map(m => a[m] + (b[m] - a[m]) * p / n + (c[m] - a[m]) * q / n), o = Math.round((e - x) / step), l = Math.round((g - z) / step); if (o >= 0 && l >= 0 && o < w && l < d) h[o + l * w] = Math.max(h[o + l * w], f); }
		}
		LAID.high = h;
	}
	const laidAt = (x, z) => { const a = Math.round((x - LAID.x) / LAID.step), b = Math.round((z - LAID.z) / LAID.step); return LAID.high && a >= 0 && b >= 0 && a < LAID.w && b < LAID.d ? LAID.high[a + b * LAID.w] : F; };
	const RING = Array.from({ length: 12 }, (_, k) => [Math.sin(k * Math.PI / 6), Math.cos(k * Math.PI / 6)]);
	const underFoot = (x, z) => { let sum = laidAt(x, z); for (const [a, b] of RING) sum += laidAt(x + a * .1, z + b * .1); return sum / 13; };
	const besideMe = (x, z) => { let top = laidAt(x, z); for (const [a, b] of RING) top = Math.max(top, laidAt(x + a * .2, z + b * .2)); return top; };
	// Round things to walk about: the stone, the lamp on the floor, and the log where it leans across a body.
	function bumpsAt(x, z) {
		const near = [[Math.hypot(x - STONE[0], z - STONE[1]), (shape ? shape.wide : .3) + .22]]; if (!S.held && !S.went && S.lit > .02) near.push([S.feet > S.lamp[1] + .4 ? 9 : Math.hypot(x - S.lamp[0], z - S.lamp[2]), .24]);
		const [A, B] = CLIMB; for (const up of [.3, .9, 1.5]) { const k = (S.feet + up - A[1]) / (B[1] - A[1]); if (k >= 0 && k <= 1) near.push([Math.hypot(x - A[0] - (B[0] - A[0]) * k, z - A[2] - (B[2] - A[2]) * k), .34]); } return near;
	}
	const free = (x, z) => { const now_ = bumpsAt(S.lx, S.lz); if (bumpsAt(x, z).some(([d, r], k) => d < r && d < now_[k][0])) return false; const top = besideMe(x, z); return top <= Math.max(S.feet, F) + .5 || top < besideMe(S.lx, S.lz) - .01; };
	// v: 8 numbers a corner (place, way it faces, place in the picture), in meters with its foot at 0. base: color, and how open it lies in alpha. bump: the slope in red and green, roughness in blue, metal in alpha.
	function piece(name, { v, i, base, bump, soft, drips, ...more }) {
		const vao = gl.createVertexArray(); gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, v, gl.STATIC_DRAW);
		[[3, 0], [3, 12], [2, 24]].forEach(([n, o], k) => { gl.enableVertexAttribArray(k); gl.vertexAttribPointer(k, n, gl.FLOAT, false, 32, o); });
		if (soft) { gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, soft, gl.STATIC_DRAW); gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 1, gl.UNSIGNED_BYTE, true, 0, 0); }
		for (const at of more.places || [HERE]) for (const d of drips || []) { const [x, y, z] = [0, 1, 2].map(r => at[r] * d[0] + at[4 + r] * d[1] + at[8 + r] * d[2] + at[12 + r]), k = Math.floor((END - z) / STRETCH); if (k >= 0 && k < 17) OOZE.set([x, y, z], k * 4); }
		gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, i, gl.STATIC_DRAW); gl.bindVertexArray(null);
		const picture = im => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, im); gl.generateMipmap(gl.TEXTURE_2D); const any = gl.getExtension("EXT_texture_filter_anisotropic"); if (any) gl.texParameterf(gl.TEXTURE_2D, any.TEXTURE_MAX_ANISOTROPY_EXT, 8); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); return t; };
		const kind = { bit: 0, what: 31, at: () => HERE, ...(KINDS[name] || KINDS[name.split("-", 2).join("-")] || KINDS[name.split("-")[0]]), ...more }; pieces[name] = { ...kind, vao, count: i.length, base: picture(base), bump: picture(bump) }; have |= kind.bit;
		if (name === "rubble") layGround(v, i);
		if (name !== "stone") return;
		// How far the stone reaches from its middle, for the feet and the shadow.
		let lo = [9, 9, 9], hi = [-9, -9, -9]; for (let k = 0; k < v.length; k += 8) for (let a = 0; a < 3; a++) { lo[a] = Math.min(lo[a], v[k + a]); hi[a] = Math.max(hi[a], v[k + a]); }
		const mid = lo.map((l, a) => (l + hi[a]) / 2); let r = 0; for (let k = 0; k < v.length; k += 8) r = Math.max(r, Math.hypot(v[k] - mid[0], v[k + 1] - mid[1], v[k + 2] - mid[2]));
		shape = { mid, r, v, i, wide: Math.max(-lo[0], hi[0], -lo[2], hi[2]) };
	}
	// The pieces come after the place is up. Until then, and without the file, the shapes above stand in for them.
	let monster = [];
	async function horizonMap(src) {
		const file = await fetch("data:image/png;base64," + src);
		const im = await createImageBitmap(await file.blob(), { premultiplyAlpha: "none", colorSpaceConversion: "none" });
		const t = gl.createTexture();
		gl.bindTexture(gl.TEXTURE_2D, t);
		gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, im);
		gl.generateMipmap(gl.TEXTURE_2D);
		gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
		im.close();
		return t;
	}
	async function loadPieces() {
		await loadPack("all-roads-quest-models.js");
		monster = await Promise.all(window.SHADOWHORIZON.map(horizonMap));
		window.SHADOWHORIZON = 0;
		for (const [name, { about: o, shape: b, pics }] of Object.entries(window.SHADOWPIECES)) {
			const raw = new Uint8Array(await new Response(new Blob([bytesOf(b)]).stream().pipeThrough(new DecompressionStream("deflate"))).arrayBuffer()), n = o.corners, m = o.turns, v = new Float32Array(n * 8), i = new Uint32Array(m), q = new Uint16Array(8), soft = o.soft ? new Uint8Array(n) : null;
			for (let k = 0; k < n; k++) {
				for (let a = 0; a < 8; a++) q[a] += raw[a * n + k] | raw[(a + 8) * n + k] << 8; if (soft) soft[k] = q[7];
				const x = (q[5] - 32768) / 32767, y = (q[6] - 32768) / 32767, z = 1 - Math.abs(x) - Math.abs(y), w = z < 0 ? [(1 - Math.abs(y)) * (x < 0 ? -1 : 1), (1 - Math.abs(x)) * (y < 0 ? -1 : 1), z] : [x, y, z];
				v.set([...[0, 1, 2].map(a => o.lo[a] + q[a] / 65535 * o.span[a]), ...v3.norm(w), ...[0, 1].map(a => o.u0[a] + q[a + 3] / 65535 * o.us[a])], k * 8);
			}
			for (let k = 0, at = 16 * n, last = 0; k < m; k++) i[k] = last = last + (raw[at + k] | raw[at + m + k] << 8 | raw[at + 2 * m + k] << 16 | raw[at + 3 * m + k] << 24) | 0;
			// Three pictures come in and two go up, so that no picture carries anything in its alpha on the way.
			const seen = []; for (const p of pics) { const im = await openPicture(p), c = new OffscreenCanvas(im.width, im.height), g = c.getContext("2d", { willReadFrequently: true }); g.drawImage(im, 0, 0); seen.push(g.getImageData(0, 0, im.width, im.height)); im.close(); }
			const [base, bump, more] = seen; for (let k = 0; k < base.data.length; k += 4) { base.data[k + 3] = more.data[k]; bump.data[k + 3] = more.data[k + 1]; }
			// One sphere per repeated piece, allowing for the bend, the slope and the swelling of the skin.
			const bounds = o.places?.map(m => {
				const half = o.span.map(x => x * .5), mid = o.lo.map((x, k) => x + half[k]);
				const center = [0, 1, 2].map(k => m[12+k] + m[k] * mid[0] + m[4+k] * mid[1] + m[8+k] * mid[2]);
				const size = [0, 1, 2].map(k => Math.abs(m[k]) * half[0] + Math.abs(m[4+k]) * half[1] + Math.abs(m[8+k]) * half[2]);
				return { center, radius: Math.hypot(...size) + .09 };
			});
			piece(name, { v, i, base, bump, soft, drips: o.drips, places: o.places, bounds });
			if (name === "passage-rib") piece("reach", { ...THROAT.shaft(), base, bump, what: 43, far: true, many: () => THROAT.on ? THROAT.bones(z => [bend(z), F + 1.12 + sink(z)]) : [] });
			await new Promise(requestAnimationFrame);
		}
		window.SHADOWPIECES = 0;
	}
	// The lamp's view of the stone: three axes, the first two stretched so the stone fills the picture.
	function lampView(l) {
		const at = KINDS.stone.at(), d = [0, 1, 2].map(a => at[12 + a] + shape.mid[a] - l[a]), L = Math.hypot(...d), z = d.map(q => q / L), x = v3.norm([z[2], 0, -z[0]]), y = v3.cross(z, x), r = shape.r * 1.12, k = Math.sqrt(Math.max(.02, L * L - r * r)) / r;
		return { uMaskX: x.map(q => q * k), uMaskY: y.map(q => q * k), uMaskZ: z, uMaskAt: Math.max(.02, L - shape.r * .2) };
	}
	// Does the stone stand between the lamp and this point? Asked of its own triangles.
	const shaded = (x, y, z) => {
		if (!shape) return false; const { v, i } = shape, at = KINDS.stone.at(), l = S.lamp, o = [l[0] - at[12], l[1] - at[13], l[2] - at[14]], d = [x - l[0], y - l[1], z - l[2]];
		for (let j = 0; j < i.length; j += 3) {
			const [a, b, c] = [0, 1, 2].map(k => i[j + k] * 8), e = [0, 1, 2].map(k => v[b + k] - v[a + k]), f = [0, 1, 2].map(k => v[c + k] - v[a + k]), p = v3.cross(d, f), det = e[0] * p[0] + e[1] * p[1] + e[2] * p[2]; if (Math.abs(det) < 1e-12) continue;
			const t = [0, 1, 2].map(k => o[k] - v[a + k]), u = (t[0] * p[0] + t[1] * p[1] + t[2] * p[2]) / det; if (u < 0 || u > 1) continue;
			const q = v3.cross(t, e), w = (d[0] * q[0] + d[1] * q[1] + d[2] * q[2]) / det; if (w < 0 || w + u > 1) continue; const far = (f[0] * q[0] + f[1] * q[1] + f[2] * q[2]) / det; if (far > 0 && far < 1) return true;
		}
		return false;
	};
	const door = { at: "", open: false }, doorShaded = () => { const at = S.lamp.map(q => q.toFixed(3)).join() + !!shape; if (at !== door.at) Object.assign(door, { at, open: [[-.3, .5], [.3, .5], [0, 1.1], [0, 1.6]].every(([x, y]) => shaded(x, F + y, END + .12)) }); return door.open; };
	// The way through is open when the shadow covers somebody's height of it.
	const doorOpen = () => S.lit > .02 ? doorShaded() : S.blade >= 1;
	function floorAt(x, z) {
		if (S.away) {
			if (z > END - .3 && !doorOpen()) return Infinity;
			const s = sink(z), dx = Math.abs(x - bend(z));
			if (z > -24.4) return dx > .62 + .16 * smoothstep(1, 1.9, END - z) ? Infinity : F + s;
			// Follow the rock on both sides until the mouth opens onto the ledge.
			const width = .78 + 1.37 * smoothstep(25.15, 27.25, -z) - .42 * smoothstep(28.1, 29.48, -z) - .57 * smoothstep(30.5, 31.79, -z);
			return dx > width || z < -31.7 || Math.hypot(x - SWORD[0], z - SWORD[1]) < .72 ? Infinity : F + s;
		}
		if (z < END + .34) return z > END - .2 && Math.abs(x) < .62 && doorOpen() ? F : Infinity;
		if (Math.abs(x) > HALF - .32 || z > BACK - .32 || Math.hypot(x - STONE[0], z - STONE[1]) < (shape ? shape.wide : .3) + .1) return Infinity;
		if (Math.abs(x) > 1.6 && z < -2.1 && z > -11.1) return F + BENCH;
		return LAID.high ? underFoot(x, z) : F + Math.max(0, .75 - .3 * Math.hypot(x, z - .1));
	}

	// ---- the state of it ----
	const S = { state: "wait", blade: 0, lamp: null, lit: 0, away: false, under: false, dread: 0, y: 0, vy: 0, rev: -1, shake: 0 };
	const toWorld = (x, z) => { const c = Math.cos(S.rot), s = Math.sin(S.rot); return [S.x + (c * x + s * z) * M, S.z + (c * z - s * x) * M]; };
	const toLocal = (x, z) => { const c = Math.cos(S.rot), s = Math.sin(S.rot), a = (x - S.x) / M, b = (z - S.z) / M; return [c * a - s * b, s * a + c * b]; };
	const turned = d => { const c = Math.cos(S.rot), s = Math.sin(S.rot); return [c * d[0] - s * d[2], d[1], s * d[0] + c * d[2]]; };
	const LAMP = [0, F + .09, -5.05], REST = [SWORD[0], F - 1.3 + .88, SWORD[1]];
	function reset() { Object.assign(S, { state: "wait", climb: 0, blade: 0, bladeAt: null, lamp: LAMP.slice(), held: false, lit: 1, away: false, under: false, dread: 0, dark: 0, roads: 1, shake: 0, fell: 0, went: null, done: false, rev: -1 }); soundUnder(false); }
	// The longest flat stretch of the newest road gives way, clear of corners.
	function choose() {
		let best = null;
		for (const e of edges) {
			if (isCanal(e) || e.up || e.len < .05 || now < e.birth + e.len / .9 + 1.5) continue;
			for (let s = .025; s <= e.len - .025; s += .005) {
				const lane = e.kind ? HW[e.kind] * .5 : 0, x = e.a.x + e.dx * s - e.dz * lane, z = e.a.z + e.dz * s + e.dx * lane, y = walkFloor(x, z); if (!Number.isFinite(y) || y > landHeight(x, z) + .003 || y < WATER + .0095) continue;
				let flat = 0; for (const [a, b] of [[3, 0], [-3, 0], [0, 3], [0, -3]]) flat = Math.max(flat, Math.abs(walkFloor(x + (e.dx * a - e.dz * b) * M, z + (e.dz * a + e.dx * b) * M) - y));
				if (!(flat < .0004)) continue;
				const score = e.order - flat * 9e3 - Math.abs(s - e.len / 2) * 9; if (!best || score > best.score) best = { score, x, z, y, e, ux: e.dx, uz: e.dz };
			}
		}
		return best;
	}
	function place(b) { Object.assign(S, { x: b.x, z: b.z, y0: b.y, rot: Math.atan2(-b.ux, -b.uz), e: b.e, state: "open", fell: now, mapRev: -1 }); }
	function keepTale() { const r = v => +v.toFixed(6); S.tale = tale = { story: "shadow", at: [S.x, S.z, -Math.sin(S.rot), -Math.cos(S.rot)].map(r), lamp: S.lamp.map(v => +v.toFixed(3)), blade: S.blade >= 1, done: S.done, ...(quest.long?.keep() && { long: quest.long.keep() }) }; save(); }
	function takeUp() {
		reset(); S.tale = tale; if (tale?.story !== "shadow") return;
		const [x, z, ux, uz] = tale.at, y = walkFloor(x, z); if (!Number.isFinite(y)) return;
		const e = [...edges].find(e => !isCanal(e) && along(e, x, z).d < HW[e.kind]); if (!e) return;
		place({ x, z, y, ux, uz, e }); S.fell = -99; S.lamp = tale.lamp.slice(); if (tale.blade) Object.assign(S, { blade: 1, lit: 0, dark: 1, roads: 0, done: tale.done });
	}

	// ---- drawing it ----
	let progs = null, veiny = null, set = false, roads = null; const Q = {};
	// Every road within reach, as light on black, the way it lies seen from underneath.
	function drawRoads() {
		const n = 512, c = document.createElement("canvas"), g = c.getContext("2d"); c.width = c.height = n; g.fillRect(0, 0, n, n); g.lineCap = "round"; g.globalCompositeOperation = "lighter"; const k = n / MAPSPAN;
		for (const [w, v] of [[26, 14], [17, 26], [10, 60], [5.5, 155]]) { g.strokeStyle = `rgb(${v},${v},${v})`; g.lineWidth = w * k; g.beginPath(); for (const e of edges) if (!isCanal(e)) { const a = toLocal(e.a.x, e.a.z), b = toLocal(e.b.x, e.b.z); if (Math.min(Math.hypot(...a), Math.hypot(...b)) > MAPSPAN * 1.2) continue; g.moveTo(n / 2 + a[0] * k * -1, n / 2 + (a[1] - 125) * k); g.lineTo(n / 2 + b[0] * k * -1, n / 2 + (b[1] - 125) * k); } g.stroke(); }
		// Softened as fractions, so the slopes beside the roads have no steps in them.
		const d = g.getImageData(0, 0, n, n).data; let a = Float32Array.from({ length: n * n }, (_, i) => d[i * 4] / 255), b = new Float32Array(n * n);
		for (let k = 0; k < 4; k++) { const across = k & 1 ? n : 1, along_ = k & 1 ? 1 : n; for (let i = 0; i < n; i++) { let sum = 0; for (let j = -2; j < n; j++) { sum += j + 2 < n ? a[i * along_ + (j + 2) * across] : 0; if (j > 2) sum -= a[i * along_ + (j - 3) * across]; if (j >= 0) b[i * along_ + j * across] = sum / 5; } } [a, b] = [b, a]; }
		const T = gl.TEXTURE_2D; if (roads) gl.deleteTexture(roads); roads = tex2D(n, n, gl.R16F, gl.RED, gl.FLOAT, gl.LINEAR, gl.CLAMP_TO_EDGE, a); gl.bindTexture(T, roads); for (const [p, v] of [["MIN_FILTER", gl.LINEAR], ["MAG_FILTER", gl.LINEAR], ["WRAP_S", gl.CLAMP_TO_EDGE], ["WRAP_T", gl.CLAMP_TO_EDGE]]) gl.texParameteri(T, gl["TEXTURE_" + p], v);
	}
	const INK = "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";
	let ink = null, mask = null, maskFB = null; const GLOW = 1024, glow = { tex: null, fbs: [], at: "" };
	function inkPicture() {
		const T = gl.TEXTURE_2D, t = tex2D(1, 1, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, gl.LINEAR, gl.CLAMP_TO_EDGE, new Uint8Array(4)); fetch("data:image/webp;base64," + INK).then(r => r.blob()).then(b => createImageBitmap(b)).then(im => { gl.bindTexture(T, t); gl.texImage2D(T, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, im); gl.generateMipmap(T); gl.texParameteri(T, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); im.close(); }, () => {});
		return t;
	}
	// Drawn again only when the lamp moves or a piece comes in.
	function drawGlow(l) {
		const C = gl.TEXTURE_CUBE_MAP, T = gl.TEXTURE_2D;
		if (!glow.tex) {
			glow.tex = gl.createTexture(); gl.bindTexture(C, glow.tex); gl.texStorage2D(C, 1, gl.DEPTH_COMPONENT24, GLOW, GLOW); for (const [k, v] of [["MIN_FILTER", gl.NEAREST], ["MAG_FILTER", gl.NEAREST], ["WRAP_S", gl.CLAMP_TO_EDGE], ["WRAP_T", gl.CLAMP_TO_EDGE]]) gl.texParameteri(C, gl["TEXTURE_" + k], v);
			for (let i = 0; i < 6; i++) { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_CUBE_MAP_POSITIVE_X + i, glow.tex, 0); gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE); glow.fbs.push(f); }
		}
		const casts = Object.entries(pieces).filter(([n, p]) => !p.far && n !== "lamp" && n !== "room-scratches"), key = l.join() + ":" + casts.length; if (key === glow.at) return; glow.at = key;
		gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.depthFunc(gl.LESS); gl.viewport(0, 0, GLOW, GLOW);
		glow.fbs.forEach((f, i) => { gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.clearBufferfv(gl.DEPTH, 0, [1]); use(progs[6], { uPlaceQ: HERE, uLampQ: l, uFace: i }); for (const [, p] of casts) { gl.bindVertexArray(p.vao); for (const m of p.places || [p.at()]) { gl.uniformMatrix4fv(progs[6].uniforms.uPlaceQ.loc, false, m); gl.drawElements(gl.TRIANGLES, p.count, gl.UNSIGNED_INT, 0); } } });
	}
	// The wick stays put. Only the rendered light moves, so the door stays walkable.
	const stillFlame = matchMedia("(prefers-reduced-motion: reduce)");
	function flameAt(t) {
		const [x, y, z] = S.lamp;
		if (stillFlame.matches || !S.under || S.away || S.lit <= .02) return { l: S.lamp, flick: 1 };
		const gust = Math.max(0, Math.sin(t * 2.73) * .58 + Math.sin(t * 4.17 + .6) * .42);
		const flutter = (.18 + .82 * gust * gust) * (Math.sin(t * 23.1) * .6 + Math.sin(t * 37.7) * .4);
		const lean = .63 * Math.sin(t * 2.26) + .26 * Math.sin(t * 4.13 + 1.3) + .11 * flutter;
		const rise = .50 * Math.sin(t * 7.31) + .50 * flutter;
		return { l: [x + .02 * lean, y + .008 * rise, z + .005 * Math.sin(t * 3.81)], flick: 1 + .16 * rise - .07 * lean * lean };
	}
	function paintPlace(VP) {
		if (quest.long?.inside) return quest.long.paint(VP);
		if (!set || S.state !== "open") return;
		const x = S.x - TOFF[0], z = S.z - TOFF[1], eye = cam.eye, far = Math.hypot(eye[0] - x, eye[2] - z), under = S.under;
		if (!under && far > 1.5) return;
		if (S.mapRev !== edgeOrder) { S.mapRev = edgeOrder; drawRoads(); }
		const c = Math.cos(S.rot), s = Math.sin(S.rot), a = (eye[0] - x) / M, b = (eye[2] - z) / M, y = (eye[1] + curv(eye[0], eye[2]) - S.y0) / M;
		const { l, flick } = flameAt(now), blade = S.bladeAt || REST;
		const W = canvas.width, H = canvas.height; if (Q.w !== W || Q.h !== H) { for (const k of ["hit", "lie", "one", "two"]) { gl.deleteTexture(Q[k]); gl.deleteFramebuffer(Q[k + "FB"]); } Object.assign(Q, { w: W, h: H, hit: tex2D(W, H, gl.RGBA32UI, gl.RGBA_INTEGER, gl.UNSIGNED_INT, gl.NEAREST), lie: rgba16(W, H, gl.NEAREST), one: bits32(W, H), two: bits32(W, H) }); if (Q.deep) gl.deleteRenderbuffer(Q.deep); Q.deep = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, Q.deep); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, W, H); Q.oneFB = makeFBO([Q.one], Q.deep); Q.twoFB = makeFBO([Q.two], Q.deep); Q.hitFB = makeFBO([Q.hit]); Q.lieFB = makeFBO([Q.lie]); }
		const vals = { uPlaceQ: HERE, uUnder: under ? 1 : 0, uAway: S.away ? 1 : 0, uViewProj: VP, uSize: [W, H], uTurnQ: [c, s], uEyeQ: [c * a - s * b, y, s * a + c * b], uLampQ: l, uWickQ: S.lamp, uBladeQ: blade, uBladeUp: S.bladeUp || [0, 1, 0], uLit: [S.lit * flick, Math.max(.16, Math.min(1, S.blade)) * (.9 + .1 * Math.sin(now * 3)), S.roads, S.dark], uLampTurn: S.lampTurn || 2.4, uTime: now % 3600, uBeatQ: beatNow(), uRoadsQ: roads, uHideQ: monster[0] || roads, uReliefQ: monster[1] || roads, uShadeQ: monster[2] || roads, uGlossQ: monster[3] || roads, uHitQ: Q.hit, uLieQ: Q.lie, uGeo1Q: Q.one, uGeo2Q: Q.two, uHave: have, uGlowQ: glow.tex, uGlowOn: 0, uInkQ: ink ||= inkPicture(), uMaskQ: mask ||= tex2D(1024, 1024, gl.R8, gl.RED, gl.UNSIGNED_BYTE, gl.LINEAR), ...(shape ? lampView(l) : { uMaskX: [1, 0, 0], uMaskY: [0, 1, 0], uMaskZ: [0, 0, 1], uMaskAt: 1e3 }), uSpot: [x, S.y0 + .00004 - curv(x, z), z], uWide: 2.7 * M };
		const draw = (p, fb) => { gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.viewport(0, 0, W, H); use(p, vals); gl.bindVertexArray(vaoEmpty); gl.drawArrays(gl.TRIANGLES, 0, under ? 3 : 6); };
		// The pieces on one side of the shadow. The far side's wait until it is known where the shadow opens.
		const turn = d => [c * d[0] - s * d[2], d[1], s * d[0] + c * d[2]];
		const forward = turn(G.uCamFwd), right = turn(G.uCamRight), up = turn(G.uCamUp), [tx, ty] = G.uTanHalf, mx = Math.hypot(tx, 1), my = Math.hypot(ty, 1);
		const outside = ({ center, radius }) => {
			const d = v3.sub(center, vals.uEyeQ), z = v3.dot(d, forward);
			return z < -radius || Math.abs(v3.dot(d, right)) > z * tx + radius * mx || Math.abs(v3.dot(d, up)) > z * ty + radius * my;
		};
		const sculpt = (fb, past) => {
			gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.viewport(0, 0, W, H); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.depthFunc(gl.LESS); gl.clearBufferuiv(gl.COLOR, 0, [0, 0, 0, 0]); gl.clearBufferfv(gl.DEPTH, 0, [1]);
			for (const p of Object.values(pieces)) if (!!p.far === (S.away !== past)) {
				use(progs[4], { ...vals, uPast: past ? 1 : 0, uBaseQ: p.base, uBumpQ: p.bump, uSoft: p.far ? 1 : 0, uDrawIn: +(p === pieces["passage-rib"] || p.what === 36 || p === pieces["passage-spine"]), uShut: THROAT.amount, uThroat: +THROAT.on, uWhat: p.what, uOpens: Number(p.opens) || 0 });
				gl.bindVertexArray(p.vao);
				const places = p.many ? p.many() : p.places || [p.at()];
				for (let k = 0; k < places.length; k++) {
					const j = p.far && forward[2] > 0 ? places.length - 1 - k : k;
					if (p.bounds && outside(p.bounds[j])) continue;
					gl.uniformMatrix4fv(progs[4].uniforms.uPlaceQ.loc, false, places[j]);
					gl.drawElements(gl.TRIANGLES, p.count, gl.UNSIGNED_INT, 0);
				}
			}
		};
		const culls = gl.isEnabled(gl.CULL_FACE); gl.disable(gl.CULL_FACE); gl.disable(gl.BLEND);
		if (S.lit > .02 && !S.away) drawGlow(l); vals.uGlowQ = glow.tex; vals.uGlowOn = glow.tex && have & 8 ? 1 : 0;
		if (pieces.stone) { maskFB ||= makeFBO([mask]); gl.disable(gl.DEPTH_TEST); gl.bindFramebuffer(gl.FRAMEBUFFER, maskFB); gl.viewport(0, 0, 1024, 1024); gl.clearBufferfv(gl.COLOR, 0, [0, 0, 0, 0]); use(progs[5], { ...vals, uPlaceQ: pieces.stone.at() }); gl.bindVertexArray(pieces.stone.vao); gl.drawElements(gl.TRIANGLES, pieces.stone.count, gl.UNSIGNED_INT, 0); if (pieces.base) { const at = pieces.base.at(); at[0] = at[10] = .7; gl.uniformMatrix4fv(progs[5].uniforms.uPlaceQ.loc, false, at); gl.bindVertexArray(pieces.base.vao); gl.drawElements(gl.TRIANGLES, pieces.base.count, gl.UNSIGNED_INT, 0); } } // the slab too, or light slips under the stone and breaks its shadow into stripes
		sculpt(Q.oneFB, false);
		gl.disable(gl.DEPTH_TEST); gl.bindFramebuffer(gl.FRAMEBUFFER, Q.hitFB); gl.clearBufferuiv(gl.COLOR, 0, [0, 0, 0, 0]); draw(progs[0], Q.hitFB); sculpt(Q.twoFB, true); if (culls) gl.enable(gl.CULL_FACE); gl.disable(gl.DEPTH_TEST); draw(progs[1], Q.lieFB);
		gl.enable(gl.DEPTH_TEST); if (under) gl.depthFunc(gl.ALWAYS); else { gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(-4, -12); gl.depthFunc(gl.LEQUAL); }
		draw(progs[2], R.terrainFB); if (under) draw(progs[3], R.terrainFB);
		if (!under) { gl.polygonOffset(0, 0); gl.disable(gl.POLYGON_OFFSET_FILL); }
		gl.depthFunc(gl.LESS);
	}

	// ---- sound, all of it made here ----
	let bus = null, drone = null;
	function ready() {
		if (!SND.active || !SND.ctx) return null;
		if (!bus) { bus = SND.ctx.createGain(); bus.gain.value = .8; bus.connect(SND.ctx.destination); }
		return SND.ctx;
	}
	function noise(at, len, from, to, loud, q = .7) { const c = ready(); if (!c) return; const t = c.currentTime + at, n = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain(); n.buffer = hiss(); n.loop = true; f.type = "bandpass"; f.Q.value = q; f.frequency.setValueAtTime(from, t); f.frequency.exponentialRampToValueAtTime(to, t + len); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(loud, t + len * .08); g.gain.exponentialRampToValueAtTime(1e-4, t + len); n.connect(f).connect(g).connect(bus); n.start(t, Math.random()); n.stop(t + len + .05); }
	function tone(at, len, from, to, loud, type = "sine") { const c = ready(); if (!c) return; const t = c.currentTime + at, o = c.createOscillator(), g = c.createGain(); o.type = type; o.frequency.setValueAtTime(from, t); o.frequency.exponentialRampToValueAtTime(to, t + len); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(loud, t + len * .15); g.gain.exponentialRampToValueAtTime(1e-4, t + len); o.connect(g).connect(bus); o.start(t); o.stop(t + len + .05); }
	const fallSound = () => { tone(0, 2.6, 58, 27, .5); noise(0, 2.4, 300, 70, .5); for (let i = 0; i < 9; i++) noise(.2 + Math.random() * 1.6, .25, 900 + Math.random() * 900, 240, .14, 2); };
	const setDownSound = () => { tone(0, .09, 620, 410, .1, "triangle"); noise(0, .07, 2600, 900, .09, 2); };
	const pullSound = () => { for (const [a, f] of [[0, 392], [.5, 588], [1, 784]]) tone(a, 3.4, f, f * 1.012, .05); noise(0, 2.4, 1800, 5200, .07, 6); };
	const turnSound = () => { tone(0, 7, 41, 23, .55); tone(.4, 6, 61, 30, .3, "triangle"); noise(.2, 6, 160, 50, .5); };
	// The stone's heart. The two thumps take turns, and one clock drives the sound and the red in the stone. In both recordings the first knock tops out .03 s in and the softer second one at .33 s.
	const THUMPS = [
		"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"], heart = { at: -1, n: 0, takes: null, out: null };
	const knock = (t, at, loud) => t < at - .03 ? 0 : t < at ? loud * smoothstep(at - .03, at, t) : loud * Math.exp(-(t - at) / .14);
	// How close to the stone, 0 to 1. Its heart beats faster and louder there, and staying brings on the dread: veins at the edge of sight and a view that will not hold still.
	const nearStone = () => S.under && !S.away && S.state === "open" ? 1 - smoothstep(.7, 4.6, Math.hypot(S.lx - STONE[0], S.lz - STONE[1])) : 0, beatGap = () => 2.4 * (.58 / 2.4) ** Math.max(nearStone(), .8 * S.dread);
	const beatNow = () => heart.at < 0 ? 0 : Math.max(knock(now - heart.at, .03, 1), knock(now - heart.at, .33, .4));
	function beatOn() {
		if (!S.under || S.state !== "open") { heart.at = -1; return; }
		const c = ready(); if (c && !heart.takes) { heart.takes = []; heart.out = c.createGain(); heart.out.connect(bus); THUMPS.forEach((b, i) => c.decodeAudioData(Uint8Array.from(atob(b), q => q.charCodeAt(0)).buffer).then(q => heart.takes[i] = q, () => {})); }
		if (heart.at >= 0 && now >= heart.at && now - heart.at < beatGap()) return;
		heart.at = now; const take = heart.takes?.[heart.n++ % 2]; if (!c || !take) return;
		heart.out.gain.value = S.away ? .25 : .16 + .8 * nearStone() ** 1.5; const n = c.createBufferSource(); n.buffer = take; n.connect(heart.out); n.start();
	}
	function hum() {
		beatOn(); const c = ready(); if (!c) return;
		if (!drone) { const g = c.createGain(), f = c.createBiquadFilter(); g.gain.value = 0; f.type = "lowpass"; f.frequency.value = 220; for (const [h, v] of [[43.65, .5], [43.95, .5], [65.6, .25], [87.7, .16]]) { const o = c.createOscillator(), k = c.createGain(); o.frequency.value = h; o.type = "triangle"; k.gain.value = v; o.connect(k).connect(f); o.start(); } f.connect(g).connect(bus); drone = g; }
		const [x, z] = toLocal(cam.wx, cam.wz), near = Math.exp(-Math.hypot(x - STONE[0], z - STONE[1]) / 2.4); drone.gain.setTargetAtTime(S.under ? S.away ? .13 + .1 * smoothstep(-14, -30, z) : .015 + .12 * near + .1 * S.dark : 0, c.currentTime, .4);
	}

	// ---- moving about ----
	// A small dark room looks stretched through the wide eye that suits an open road, so the view draws in under the ground.
	const openEye = gaitView; gaitView = () => {
		const g = openEye(), wide = g.wide - .25 * (S.close || 0), k = S.dread; if (k < .01 || reducedMapMotion.matches) return { ...g, wide };
		const jolt = k * (.3 + .7 * beatNow()), way = (a, b, c) => Math.sin(now * a) * .5 + Math.sin(now * b + 1.7) * .3 + Math.sin(now * c + 4) * .2, f = cam.fw, r = v3.norm([-f[2], 0, f[0]]), u = v3.cross(r, f), a = way(13, 29, 47) * jolt * .022, b = way(17, 31, 43) * jolt * .018;
		cam.fw = v3.norm(f.map((v, i) => v + r[i] * a + u[i] * b)); return { ...g, wide: wide - .03 * k * beatNow(), roll: g.roll + (way(1.1, 1.9, .7) * .022 + way(11, 23, 37) * .014 * beatNow()) * k, y: g.y + way(19, 37, 53) * jolt * .008 * M };
	};
	const CLIMB = [[-.9, F, -1.9], [-1.35, .35, 1.2]];
	function enter() { const [x, z] = toLocal(cam.wx, cam.wz); S.under = true; S.vy = 0; S.feet = (stride.feet - S.y0) / M; S.eye = S.feet + 1.9; S.climb = 0; S.lx = x; S.lz = z; soundUnder(true); }
	function surface(x, z) { S.under = S.away = false; [cam.wx, cam.wz] = toWorld(x, z); stride.feet = walkFloor(cam.wx, cam.wz); stride.air = false; stride.vx = stride.vz = 0; cam.wy = stride.feet + .0019; soundUnder(false); if (S.blade >= 1 && !S.done) { S.done = true; S.shake = 1.6; turnSound(); } keepTale(); }
	// Takes the walking over from the game while the player is under the road.
	const shutSound = k => { const v = 1 / (1 + .35 * Math.max(0, S.lz - THROAT.ringZ(k) - 1)), a = part(k * .618); if (!S.away || v < .3) return; tone(0, .55, 74 - 10 * a, 36, .34 * v); noise(0, .6, 520 - 120 * a, 110, .26 * v, 1.1); for (let i = 0; i < 3; i++) noise(.14 + .07 * i + .04 * a, .05, 1500 + 500 * a, 700, .07 * v, 5); };
	const openSound = k => { if (S.away && S.lz - THROAT.ringZ(k) < 3) noise(0, .7, 130, 420, .12, .9); };
	function walk(dt, forward, side, slow) {
		if (quest.long?.busy && quest.long.walk(dt, forward, side, slow)) return true;
		if (S.state !== "open") return false;
		if (!S.under) { const [x, z] = toLocal(cam.wx, cam.wz); if (Math.hypot(x, z) > HOLE - .15 || now < S.fell + .8 || stride.feet > S.y0 + .5 * M && stride.air) return false; enter(); }
		const fromX = cam.wx, fromZ = cam.wz, run = keys.has("ShiftLeft") || keys.has("ShiftRight"), v = slow ? Math.min(5.5, slow * 1e3 * .55) : run ? 5.5 : 3, n = Math.hypot(forward, side) || 1, go = forward || side ? v / Math.max(1, n) : 0;
		const f = turned([Math.sin(cam.wyaw), 0, -Math.cos(cam.wyaw)]), r = [-f[2], 0, f[0]]; let mx = (f[0] * forward + r[0] * side) * go * dt, mz = (f[2] * forward + r[2] * side) * go * dt;
		if (S.pull) mx = mz = 0;
		const [A, B] = CLIMB, near = Math.hypot(S.lx - (A[0] + (B[0] - A[0]) * S.climb), S.lz - (A[2] + (B[2] - A[2]) * S.climb));
		// The notched log: walk at its foot and you go up it, walk away and you come down.
		if (S.climb > 0 || !S.away && near < .62 && S.feet < F + .9 && go && mz > Math.abs(mx) * 1.6) {
			const k = S.climb + clamp(forward ? forward * Math.sign(f[2] + .2) : 0, -1, 1) * dt * v * .2; S.climb = clamp(k, 0, 1);
			if (S.climb > 0) { S.lx = A[0] + (B[0] - A[0]) * S.climb; S.lz = A[2] + (B[2] - A[2]) * S.climb - .35 * (1 - S.climb); S.feet = A[1] + (B[1] - A[1]) * S.climb; S.vy = 0; if (S.climb >= .97) { surface(-1.75, 2.1); return true; } }
		} else {
			S.vy -= 14 * dt; for (let i = 0, k = Math.max(1, Math.ceil(Math.hypot(mx, mz) / .04)); i < k; i++) {
				const can = (x, z) => { if (S.feet > -4.2) return Math.hypot(x, z) < HOLE - .35 ? -9 : Infinity; const y = floorAt(x, z); return y > Math.max(S.feet, S.away ? -99 : F) + (S.away ? .95 : .5) || !S.away && !free(x, z) ? Infinity : y; };
				// What stands in the way turns the step aside, a little at first, then along it.
				for (const a of [0, .5, -.5, 1, -1, 1.45, -1.45]) { const c = Math.cos(a), s = Math.sin(a), far = c / k, x = S.lx + (mx * c - mz * s) * far, z = S.lz + (mx * s + mz * c) * far; if (can(x, z) < 1e3) { S.lx = x; S.lz = z; break; } }
				if (!S.away && S.lz < END + .02) { S.away = true; S.lz = Math.min(S.lz, END - .32); } else if (S.away && S.lz > END - .28) { S.away = false; S.lz = END + .36; }
			}
			let y = floorAt(S.lx, S.lz); if (!Number.isFinite(y)) y = S.away ? F + sink(S.lz) : F;
			S.feet += S.vy * dt; if (S.feet <= y) { if (S.vy < -5) { landGait(-S.vy * M); noise(0, .4, 400, 120, .3); } S.feet = y; S.vy = 0; } else if (S.vy > -2.2 && S.feet - y < .5) S.feet = Math.max(y, S.feet - dt * 3);
		}
		const eye = S.feet + EYE; S.eye += (eye - S.eye) * (S.vy < -1 ? 1 : 1 - Math.exp(-11 * dt)); if (Math.abs(S.eye - eye) > 1.2) S.eye = eye;
		[cam.wx, cam.wz] = toWorld(S.lx, S.lz); cam.wy = S.y0 + S.eye * M + (S.shake > 0 ? Math.sin(now * 47) * .012 * Math.min(1, S.shake) * M : 0); stride.feet = S.y0 + S.feet * M; stride.air = false;
		gaitStep(dt, cam.wx - fromX, cam.wz - fromZ, S.vy < -1); cam.x = cam.tx = cam.wx; cam.z = cam.tz = cam.wz;
		return true;
	}
	const gazeAt = q => { const d = [q[0] - S.lx, q[1] - S.eye, q[2] - S.lz], L = Math.hypot(...d), f = turned(cam.fw); return { L, k: (d[0] * f[0] + d[1] * f[1] + d[2] * f[2]) / L }; };
	// A press takes the lamp, puts it down where you look, or draws the blade.
	function act() {
		if (quest.long?.busy && quest.long.act()) return true;
		if (!S.under || !cam.walk || S.pull) return false;
		if (S.away) { const g = gazeAt([REST[0], REST[1] + .1, REST[2]]); if (S.blade === 0 && g.L < 2.3 && g.k > .8) { S.pull = now; pullSound(); return true; } return false; }
		if (S.lit < .02) return false;
		if (!S.held) { const g = gazeAt(S.lamp); if (g.L < 2.7 && g.k > .9) { S.held = true; S.took = now; setDownSound(); return true; } return false; }
		const f = turned(cam.fw); let at = null;
		for (let t = .5; t < 3; t += .04) { const p = [S.lx + f[0] * t, S.eye + f[1] * t, S.lz + f[2] * t], y = floorAt(p[0], p[2]); if (!Number.isFinite(y)) break; at = [p[0], y + .09, p[2]]; if (p[1] <= y) break; }
		if (!at) return true;
		S.held = false; S.went = { from: S.lamp.slice(), to: at, t: 0 }; return true;
	}
	let tap = null;
	canvas.addEventListener("pointerdown", e => { if (e.pointerType === "touch") tap = [e.clientX, e.clientY, performance.now()]; else if (e.button === 0) act(); });
	canvas.addEventListener("pointerup", e => { if (e.pointerType === "touch" && tap && Math.hypot(e.clientX - tap[0], e.clientY - tap[1]) < 12 && performance.now() - tap[2] < 350) act(); tap = null; });
	addEventListener("keydown", e => { if ((e.key === "Enter" || e.code === "KeyE") && !e.repeat && cam.walk) act(); });
	// Where a thing carried in the hand is: ahead, to the right, and a little down.
	const hand = (ahead, right, down) => { const f = turned(cam.fw), r = v3.norm([-f[2], 0, f[0]]), u = v3.cross(r, f); return [0, 1, 2].map(i => [S.lx, S.eye, S.lz][i] + f[i] * ahead + r[i] * right - u[i] * down); };

	quest = {
		scene: S, act, walk, paint: paintPlace, kneel: 0, birds: 1, lamps: 1, draw() {}, floorAt, doorOpen, piece, pieces, loadPieces, keep: keepTale, bend, toLocal, toWorld,
		// Keep the exposure and the light through the hole steady as the sun moves over the city.
		light: outside => S.under ? sunlight(8.5) : outside,
		// The last pass over the screen, with the veins in it while there is dread.
		get last() { if (S.dread < .01 || !veiny) return null; G.uDreadQ = [S.dread, beatNow(), now % 1000]; return veiny; }, get gap() { return beatGap(); },
		get on() { return S.under || !!quest.long?.inside; }, get bus() { return bus; }, get beat() { return beatNow(); }, get heart() { return heart; }, get ready() { return set && R.walls > 1; },
		// Dust stands over the hole, so it can be found from the air.
		air() { if (S.state !== "open" || S.under) return; const t = now - S.fell; for (let i = 0; i < 14; i++) { const k = (i / 14 + now * .045) % 1, a = i * 2.4, big = t < 9 ? 1 - t / 9 : 0; puff(S.x + Math.sin(a) * (.8 + 2.5 * k) * M, S.y0 + (.2 + (9 + 14 * big) * k) * M, S.z + Math.cos(a) * (.8 + 2.5 * k) * M, (1 + 4 * k) * M, .5, .43, .34, (.05 + .5 * big) * smoothstep(0, .12, k) * (1 - k)); } },
		step(dt) {
			if (tale !== S.tale) { takeUp(); quest.long?.take(tale?.long || null); }
			quest.long?.step(dt);
			if (!set && progs.every(programReady)) { progs.forEach(finishProgram); set = true; S.built = performance.now() - S.began; }
			if (!quest.ready) return;
			if (S.state === "wait") { if (S.rev !== edgeOrder || now > S.again) { S.rev = edgeOrder; S.again = now + 2; const b = playing && edges.size ? choose() : null; if (b) { place(b); S.shake = 1; fallSound(); keepTale(); } } return; }
			if (!edges.has(S.e)) { const e = [...edges].find(e => !isCanal(e) && along(e, S.x, S.z).d < HW[e.kind]); if (e) S.e = e; else if (!S.under) { reset(); S.tale = tale = null; return; } }
			if (S.under && !cam.walk) { S.under = S.away = false; S.climb = 0; if (S.held) { S.held = false; S.lamp = LAMP.slice(); } soundUnder(false); keepTale(); }
			S.close = (S.close || 0) + ((S.under ? 1 : 0) - (S.close || 0)) * (1 - Math.exp(-dt * 2.5));
			S.shake = Math.max(0, S.shake - dt); { const near = smoothstep(.15, .9, nearStone()); S.dread += clamp(near - S.dread, -dt * .5, dt * (.08 + .14 * near)); } quest.birds += ((S.under ? 0 : 1) - quest.birds) * Math.min(1, dt * 3); hum(); dripSounds();
			THROAT.step(dt, S.lz, S.under && S.blade >= 1, shutSound, openSound);
			for (let i = agents.length; i--;) if (Math.hypot(agents[i].x - S.x, agents[i].z - S.z) < 6 * M) agents.splice(i, 1);
			if (!S.asked) { S.asked = true; loadPieces().catch(() => {}); } // without the file the plain shapes stay
			if (!S.under) return;
			if (opening) endRegion(); // the news of new land is not shown over a story
			if (S.held) { const to = hand(.44, .2, .19), k = 1 - Math.exp(-dt * 16); S.lamp = S.lamp.map((v, i) => v + (to[i] - v) * (now - S.took < .4 ? k : 1)); S.lampTurn = Math.atan2(turned(cam.fw)[0], turned(cam.fw)[2]); }
			if (S.went) { const g = S.went; g.t = Math.min(1, g.t + dt / .28); const e = g.t * g.t * (3 - 2 * g.t); S.lamp = g.from.map((v, i) => v + (g.to[i] - v) * e + (i === 1 ? .1 * Math.sin(Math.PI * e) * (1 - e) : 0)); if (g.t === 1) { S.went = null; setDownSound(); keepTale(); } }
			if (S.pull) {
				// It comes out slowly. Then the roads below go dark, the lamp in the room behind goes out, and what was asleep turns over.
				const t = now - S.pull; S.blade = Math.min(.99, t / 2.4); S.bladeAt = [REST[0], REST[1] + .62 * smoothstep(.2, 2.4, t), REST[2]]; S.roads = 1 - smoothstep(2.4, 4.4, t);
				if (t > 2.4 && !S.turned) { S.turned = true; S.shake = 5; turnSound(); }
				if (t > 2.4) { S.dark = smoothstep(2.4, 5, t); S.lit = 1 - smoothstep(2.6, 3.4, t); }
				if (t > 3) { const to = hand(.55, .24, .3), k = smoothstep(3, 4.2, t); S.bladeAt = S.bladeAt.map((v, i) => v + (to[i] - v) * k); S.bladeUp = v3.norm([0, 1, 2].map(i => [0, 1, 0][i] * (1 - k) + bladeWay()[i] * k)); }
				if (t > 5) { S.pull = 0; S.blade = 1; S.turned = false; S.held = false; keepTale(); }
			} else if (S.blade >= 1) { S.bladeAt = hand(.55, .24, .3); S.bladeUp = bladeWay(); }
		}
	};
	// The point is up and ahead, so its grip is toward you.
	const bladeWay = () => { const f = turned(cam.fw), r = v3.norm([-f[2], 0, f[0]]), u = v3.cross(r, f); return v3.norm([0, 1, 2].map(i => -(f[i] * .5 + u[i] * .85 - r[i] * .12))); };
	reset(); S.tale = undefined; S.again = 0;
	S.began = performance.now(); progs = [[VS, FS_HIT], [VS, FS_LIE], [VS, FS_LIGHT], [VS, FS_DEEP], [VS_GEO, FS_GEO], [VS_MASK, FS_MASK], [VS_GLOW, FS_GLOW]].map(([v, f], i) => program(v, f, "quest" + i)); progs.forEach(buildProgram); { const p = program(VS_FULL, FS_VEINS, "veins"); buildProgram(p); const done = () => programReady(p) ? (finishProgram(p), veiny = p) : setTimeout(done, 60); done(); }
})();
