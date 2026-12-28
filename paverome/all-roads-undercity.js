"use strict";
// The city underneath. It has the plan of the player's own town, grown out of bone, and it is made from the same roads and plots the town above is made from, so there is no second town to keep.
// Only what lies near the player is laid out, as short lists of the same few sculpted pieces. While the player is down here nothing of the town above is drawn.
// Meters from a middle that moves along with the player: x east, y up from the street, z south.
(() => {
	const REACH = 170, STEP = 3.2, SIZE = 256, SPAN = 360, EYE = 1.66, HALF = k => HW[k] * 1e3, TALL = k => 5.4 + HALF(k) * .52;
	const LIGHT = `
uniform vec3 uEyeU, uHandU; uniform float uTime, uHandLit; uniform sampler2D uPlanU; uniform sampler2DArray uWall, uWallN;
const vec3 COLD = vec3(0.46, 0.72, 0.52), FAR = vec3(0.022, 0.034, 0.026), WINE = vec3(0.030, 0.010, 0.013), FLAME = vec3(1.0, 0.50, 0.19);
float n3(vec3 p){ return noised(p.xz + p.y * 0.71).x; }
vec4 planAt(vec2 q){ return textureLod(uPlanU, q / ${SPAN.toFixed(1)} + 0.5, 0.0); }
// The air: pale and green the farther you look, with mist lying on the ground.
vec3 throughAir(vec3 c, vec3 p, float glow){
	vec3 d = p - uEyeU; float far = length(d); d /= far;
	vec3 air = FAR * (1.0 + 1.1 * smoothstep(0.35, -0.05, abs(d.y)) ) + COLD * 0.053 * glow; c = mix(c, air, 1.0 - exp(-far * 0.013));
	float a = max(uEyeU.y, 0.0), b = max(p.y, 0.0), H = 0.55, run = abs(b - a) < 0.02 ? exp(-a / H) : H * abs(exp(-b / H) - exp(-a / H)) / abs(b - a);
	vec2 q = mix(uEyeU.xz, p.xz, 0.75); float drift = 0.55 + 0.6 * noised(q * 0.23 + vec2(uTime * 0.05, uTime * 0.03)).x + 0.3 * noised(q * 0.7 - vec2(0.0, uTime * 0.07)).x;
	float k = 1.0 - exp(-run * min(far, 60.0) * 0.065 * max(0.05, drift)); return mix(c, vec3(0.043, 0.040, 0.038) * (0.45 + 1.2 * glow), k);
}`;
	const VS = HEADER + `
layout(location = 0) in vec3 aP; layout(location = 1) in vec3 aN; layout(location = 2) in vec2 aM; layout(location = 3) in vec4 aAt; layout(location = 4) in vec4 aBig;
uniform mat4 uVP; uniform vec3 uLo, uSpan; uniform int uKind; uniform float uTime;
out vec3 vP, vN, vL; out vec2 vM; out float vSeed;
// Half an arch, from the foot at the curb to the crown over the middle of the street.
vec2 arch(float t, float W, float H){ float a = t * 1.5708; return vec2(W * (cos(a) + 0.13 * sin(2.0 * a)), H * sin(a)); }
void main(){
	vec3 p = uLo + aP * uSpan, n = aN; vL = aP; vM = aM; vSeed = aBig.w;
	if (uKind == 0){
		float t = clamp(p.y + 0.5, 0.0, 1.0), W = aBig.x, H = aBig.y, swell = 1.0 + 0.10 * sin(uTime * 0.6 + aBig.w * 40.0 - t * 4.0); vec2 c = arch(t, W, H), g = normalize(arch(t + 0.01, W, H) - arch(t - 0.01, W, H)), in_ = vec2(-g.y, g.x);
		float f = aBig.z * mix(1.25, 0.85, t) * swell; c += in_ * p.z * f; p = vec3(c, p.x * f); n = normalize(vec3(in_ * aN.z + g * aN.y, aN.x));
	} else { if (uKind == 3){ p = vec3(p.x, p.z, -p.y); n = vec3(n.x, n.z, -n.y); } p *= aBig.xyz; n = normalize(n / aBig.xyz); }
	float c = cos(aAt.w), s = sin(aAt.w); vP = vec3(c * p.x - s * p.z, p.y, s * p.x + c * p.z) + aAt.xyz; vN = vec3(c * n.x - s * n.z, n.y, s * n.x + c * n.z);
	gl_Position = uVP * vec4(vP, 1.0);
}`;
	const FS = HEADER + NOISE_2D + LIGHT + `
in vec3 vP, vN, vL; in vec2 vM; in float vSeed; uniform int uKind; layout(location = 0) out vec4 oC;
void main(){
	vec3 v = uEyeU - vP; float far = length(v); v /= far; vec3 n = normalize(vN); if (dot(n, v) < 0.0) n = normalize(n - v * dot(n, v) * 1.02);
	if (uKind == 4) {
		float glow = (1.0 - smoothstep(0.08, 0.30, vL.y)) * (0.96 + 0.04 * sin(uTime + vSeed * 31.0));
		float edge = pow(max(dot(n, v), 0.0), 2.0);
		oC = vec4(throughAir(WINE + glow * vec3(0.48, 0.64, 0.39) * (0.35 + 1.5 * edge), vP, glow), 1.0);
		return;
	}
	float open = vM.x * vM.x, out_ = uKind == 0 || uKind == 1 ? 1.0 : smoothstep(0.35, 0.8, vL.z);
	// Grain and pores, only near enough to be seen.
	float near = 1.0 - smoothstep(6.0, 26.0, far), grain = 0.0; if (near > 0.0){ vec3 q = vL * (uKind == 0 ? vec3(3.0, 22.0, 3.0) : vec3(9.0, 16.0, 3.0)) + vSeed * 9.0; vec3 g1 = noised(q.xy * vec2(6.0, 1.0)), g2 = noised(q.yz * vec2(1.0, 7.0) + 3.0); grain = near * (g1.x + g2.x); n = normalize(n + near * 0.10 * vec3(g1.y, g2.z, g1.z)); }
	float stain = 0.5 + 0.5 * noised(vP.xz * 0.6 + vP.y * 0.5).x; vec3 bone = mix(vec3(0.115, 0.070, 0.042), vec3(0.36, 0.25, 0.155), clamp(0.35 + 0.5 * stain + 0.35 * grain, 0.0, 1.0)), base = mix(WINE * (0.8 + stain), bone, out_) * (0.35 + 0.65 * open);
	vec4 plan = planAt(vP.xz); float lit = plan.y; vec3 l = normalize(vec3(plan.zw * 4.0, 3.4 - vP.y).xzy + 1e-4), h = vec3(0.0);
	float rough = mix(0.30, 0.44, out_), gloss = 2.0 / (rough * rough * rough * rough);
	vec3 c = base * (vec3(0.83, 0.59, 0.51) * (0.10 + 0.065 * n.y) * open + vec3(1.0,0.67,0.46) * lit * 0.84 * (0.25 + 0.75 * max(dot(n, l), 0.0)));
	c += COLD * lit * 0.5 * open * pow(max(dot(n, normalize(l + v)), 0.0), gloss) + COLD * 0.10 * open * pow(1.0 - max(dot(n, v), 0.0), 4.0);
	vec3 d = uHandU - vP; float r2 = dot(d, d); d *= inversesqrt(r2); float fall = uHandLit / (0.7 + r2); c += FLAME * fall * (base * max(dot(n, d), 0.0) * 6.5 + 0.35 * open * pow(max(dot(n, normalize(d + v)), 0.0), gloss));
	// Thin skin with a light behind it.
	float thin = vM.y * 0.35; if (uKind == 2 && thin > 0.0){ float vein = noised(vL.xy * vec2(26.0, 40.0)).x, beat = 0.86 + 0.14 * sin(uTime * 0.8 + vSeed * 50.0); c = mix(c, vec3(0.36, 0.62, 0.36) * (0.55 + 0.45 * vein) * beat * (0.25 + 0.75 * fract(vSeed * 7.0)), thin * 0.40); }
	if (uKind == 2){
		// Rows of narrow openings between the roots. A sill and a curved brow catch light from inside.
		vec2 uv = vec2(fract(vL.x * 3.0), fract(vL.y * 3.0)) - 0.5;
		float edge = max(length(vec2(uv.x, max(uv.y, 0.0))) - 0.21, -uv.y - 0.27);
		float pane = (1.0 - smoothstep(-0.02, 0.02, edge)) * smoothstep(0.12, 0.38, vL.y);
		float home = smoothstep(0.22, 0.81, fract(vSeed * 29.0 + floor(vL.x * 3.0) * 0.35));
		c = mix(c, vec3(0.012, 0.006, 0.009) + COLD * home * (0.23 - uv.y * 0.64), pane);
		c += vec3(0.17, 0.09, 0.045) * exp(-abs(edge - 0.04) * 52.0) * open;
	}
	vec3 light = throughAir(c, vP, min(lit, 1.0));
	if (uKind < 2) light.g = min(light.g, dot(light.rb, vec2(0.68, 0.32)));
	oC = vec4(light, 1.0);
}`;
	// ---- the doors in the streets above ----
	// Across, up and along a door, in meters from the middle of its top step, set on the slope the street has there.
	const DOOR = { wide: .95, long: 3.6, deep: 3.1 }, VS_RIM = VS.replace("uniform mat4 uVP;", "uniform mat4 uViewProj; uniform vec3 uAtD, uAcrossD, uUpD, uAlongD;").replace("gl_Position = uVP * vec4(vP, 1.0);", "gl_Position = uViewProj * vec4(uAtD + (uAcrossD * vP.x + uUpD * vP.y + uAlongD * vP.z) * 0.001, 1.0);");
	const ABOVE = `
uniform vec3 uEyeD; uniform float uExposure, uOpenD, uTime; const vec3 COLD = vec3(0.46, 0.72, 0.52);
vec4 out_(vec3 c, float far){ return vec4(max(c, 0.0) / uExposure * 0.62, far * 0.001); }`;
	const FS_RIM = HEADER + NOISE_2D + ABOVE + `
in vec3 vP, vN, vL; in vec2 vM; in float vSeed; layout(location = 0) out vec4 oC;
void main(){
	vec3 v = uEyeD - vP; float far = length(v); v /= far; vec3 n = normalize(vN); if (dot(n, v) < 0.0) n = -n; float open = vM.x * vM.x, stain = 0.5 + 0.5 * noised(vP.xz * 3.0 + vP.y * 2.0).x;
	vec3 base = mix(vec3(0.115, 0.070, 0.042), vec3(0.34, 0.24, 0.15), stain) * (0.3 + 0.7 * open), l = vec3(0.0, -0.6, 2.4) - vP; float d2 = dot(l, l); l *= inversesqrt(d2);
	oC = out_(base * (vec3(0.05, 0.055, 0.075) * (0.6 + 0.4 * n.y) + vec3(0.95, 0.57, 0.34) * 3.2 * (0.2 + 0.8 * max(dot(n, l), 0.0)) / (0.8 + d2)) + COLD * 0.25 * open * pow(max(dot(n, normalize(l + v)), 0.0), 40.0) / (0.5 + d2), far);
}`;
	const VS_DOOR = HEADER + `
uniform mat4 uViewProj; uniform vec3 uAtD, uAcrossD, uUpD, uAlongD; out vec3 vP;
void main(){ vec2 q = vec2(gl_VertexID == 1 || gl_VertexID == 2 || gl_VertexID == 4, gl_VertexID == 2 || gl_VertexID == 4 || gl_VertexID == 5); vP = vec3((q.x * 2.0 - 1.0) * 1.35, 0.03, q.y * 4.5 - 0.45); gl_Position = uViewProj * vec4(uAtD + (uAcrossD * vP.x + uUpD * vP.y + uAlongD * vP.z) * 0.001, 1.0); }`;
	const FS_DOOR = HEADER + NOISE_2D + ABOVE + `
in vec3 vP; uniform int uOne; layout(location = 0) out vec4 oC;
const vec3 B = vec3(${DOOR.wide.toFixed(2)}, ${DOOR.deep.toFixed(2)}, ${DOOR.long.toFixed(2)});
float step_(float z){ float s = z / 0.36, i = floor(s), f = s - i; return -0.30 * (i + 1.0) + 0.05 * exp(-f * f * 60.0) + 0.05 * exp(-(1.0 - f) * (1.0 - f) * 60.0); } // every step has a rounded lip
float room(vec3 p){ float rib = 0.10 * pow(0.5 + 0.5 * cos(p.z * 8.7), 4.0), wall = B.x * uOpenD - rib - abs(p.x) + 0.05 * noised(p.zy * 4.0).x, end = min(p.z, p.y > -1.15 ? B.z - p.z + 0.06 * noised(p.xy * 5.0).x : 9.0); return min(min(wall, end), (p.y - step_(clamp(p.z, 0.0, B.z + 0.35))) * 0.55); }
void main(){
	vec3 d = normalize(vP - uEyeD), p = vP; float lip = max(abs(p.x) - B.x * uOpenD, max(-p.z, p.z - B.z)) + 0.09 * noised(p.xz * 3.0).x + 0.04 * noised(p.xz * 9.0).x; if (lip > 0.0) discard;
	float t = 0.0; for (int i = 0; i < 44 + uOne; i++){ float h = room(p + d * t); if (h < 0.004 || t > 9.0) break; t += h * 0.8 + 0.002; }
	vec3 q = p + d * t; vec2 e = vec2(0.01, 0.0); vec3 n = normalize(vec3(room(q + e.xyy) - room(q - e.xyy), room(q + e.yxy) - room(q - e.yxy), room(q + e.yyx) - room(q - e.yyx)) + 1e-5), l = vec3(0.0, -2.4, B.z + 0.8) - q; float d2 = dot(l, l); l *= inversesqrt(d2);
	vec3 base = mix(vec3(0.10, 0.062, 0.04), vec3(0.30, 0.21, 0.13), 0.5 + 0.5 * noised(q.xz * 5.0 + q.y * 3.0).x), c = base * COLD * 7.0 * (0.15 + 0.85 * max(dot(n, l), 0.0)) / (0.6 + d2) + COLD * 1.4 * pow(max(dot(n, normalize(l - d)), 0.0), 50.0) / (0.6 + d2);
	c = mix(c, COLD * 0.55, smoothstep(B.z - 0.2, B.z + 0.8, q.z)); c = mix(c, vec3(0.05, 0.035, 0.028), smoothstep(-0.10, 0.0, lip) * 0.8); c += COLD * 0.07 * (1.0 - exp(-t * 0.5)) * (1.0 + 0.4 * noised(q.xz * 2.0 + uTime * 0.15).x);
	oC = out_(c, length(vP - uEyeD));
}`;
	const VS_GROUND = HEADER + `
uniform mat4 uVP; uniform vec3 uEyeU; out vec3 vP; void main(){ vec2 q = vec2(gl_VertexID == 1 || gl_VertexID == 2 || gl_VertexID == 4, gl_VertexID == 2 || gl_VertexID == 4 || gl_VertexID == 5) * 2.0 - 1.0; vP = vec3(uEyeU.x + q.x * 400.0, 0.0, uEyeU.z + q.y * 400.0); gl_Position = uVP * vec4(vP, 1.0); }`;
	const FS_GROUND = HEADER + NOISE_2D + LIGHT + `
uniform vec2 uOriginU;
in vec3 vP; layout(location = 0) out vec4 oC;
void main(){
	vec3 v = uEyeU - vP; float far = length(v); v /= far; vec4 plan = planAt(vP.xz); vec3 r1 = noised(vP.xz * 0.9 + uTime * 0.06), r2 = noised(vP.xz * 2.3 - uTime * 0.05); vec3 n = normalize(vec3((r1.yz * 0.012 + r2.yz * 0.008) / (1.0 + far * 0.08), 1.0).xzy), r = reflect(-v, n);
	float f = 0.03 + 0.97 * pow(1.0 - max(dot(n, v), 0.0), 5.0); vec4 back = planAt(vP.xz + r.xz / max(r.y, 0.12) * 3.4);
	vec3 c = vec3(0.012, 0.001, 0.003) + f * (FAR + vec3(0.48,0.16,0.07) * back.y * 0.54); vec3 d = uHandU - vP; c += FLAME * uHandLit * pow(max(dot(r, normalize(d)), 0.0), 90.0) * 0.5 / (1.0 + dot(d, d) * 0.1);
	// Broad worn pavers rise through the black-red fluid. The nearest rounded lips catch the lamp.
	vec2 ground = vP.xz + uOriginU + 0.043 * r2.xy;
	vec2 q = ground * vec2(1.12, 1.45);
	q.x += 0.5 * mod(floor(q.y), 2.0);
	float rock = noised(floor(q) * 3.14).x;
	vec2 local = fract(q) - 0.5;
	float radius = length(local * (0.96 + 0.13 * abs(local.yx))) + rock * 0.022;
	float fade = 1.0 - smoothstep(10.0, 38.0, far);
	float lip = smoothstep(0.34, 0.5, radius);
	vec3 stoneN = normalize(vec3(local.x * lip, 1.0, local.y * lip) + 0.026 * fade * vec3(r1.y, 0.0, r2.z));
	vec3 reflected = reflect(-v, stoneN);
	vec3 stone = vec3(0.084, 0.046, 0.031) * (0.68 + 0.38 * rock + 0.24 * r1.x) * (0.26 + 0.54 * plan.y + 3.2 / (1.0 + dot(d, d)));
	stone += vec3(0.42, 0.26, 0.14) * pow(clamp(dot(reflected, normalize(d)), 0.0, 1.0), 50.0);
	stone += vec3(0.083, 0.072, 0.059) * pow(max(0.0, planAt(vP.xz + reflected.xz * 3.4 / max(0.1, reflected.y)).y), 3.0) * fade * (0.5 + 0.45 * rock);
	stone += vec3(0.11, 0.07, 0.04) * plan.y * lip * max(reflected.y, 0.0);
	c = mix(c, stone, mix(0.65, 1.0 - smoothstep(0.43, 0.48, radius), fade));
	oC = vec4(throughAir(c, vP, min(plan.y, 1.0)), 1.0);
}`;
	const FS_LAST = HEADER + `
in vec2 vUV; uniform sampler2D uSrc, uBloomU; out vec4 o;
void main(){ vec3 c = texture(uSrc, vUV).rgb + texture(uBloomU, vUV).rgb * 0.05; vec2 q = vUV - 0.5; c *= 1.15 * (1.0 - 0.75 * dot(q, q)); c = c * (2.51 * c + 0.03) / (c * (2.43 * c + 0.59) + 0.14); o = vec4(pow(clamp(c, 0.0, 1.0), vec3(1.0 / 2.2)), 1.0); }`;

	const U = { on: false, x: 0, z: 0, rev: "", lists: {}, times: {} }, KIND = { rib: 0, vertebra: 1, "wall-a": 2, "wall-b": 2, floor: 3, lamp: 4 }, LODS = { lamp: [20, 55], rib: [16, 48], vertebra: [16, 48], "wall-a": [14, 40], "wall-b": [14, 40], floor: [14, 40] };
	let progs = null, set = false, pieces = null, plan = null, view_ = null; const seedOf = (x, z) => { const s = Math.sin(x * 12.9898 + z * 78.233) * 43758.5453; return s - Math.floor(s); };
	async function loadPieces() {
		await loadPack("all-roads-undercity-models.js"); const { about, data } = window.UNDERPIECES, raw = new Uint8Array(await new Response(new Blob([bytesOf(data)]).stream().pipeThrough(new DecompressionStream("deflate"))).arrayBuffer()), made = {}; let at = 0; window.UNDERPIECES = 0;
		for (const [name, o] of Object.entries(about)) made[name] = { ...o, lods: o.lods.map(([n, m]) => {
			const vao = gl.createVertexArray(), more = gl.createBuffer(); gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, raw.subarray(at, at += n * 12), gl.STATIC_DRAW);
			for (const [k, size, type, from] of [[0, 3, gl.UNSIGNED_SHORT, 0], [1, 3, gl.BYTE, 6], [2, 2, gl.UNSIGNED_BYTE, 9]]) { gl.enableVertexAttribArray(k); gl.vertexAttribPointer(k, size, type, true, 12, from); }
			gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, raw.subarray(at, at += m * 2), gl.STATIC_DRAW);
			gl.bindBuffer(gl.ARRAY_BUFFER, more); for (const k of [3, 4]) { gl.enableVertexAttribArray(k); gl.vertexAttribPointer(k, 4, gl.FLOAT, false, 32, (k - 3) * 16); gl.vertexAttribDivisor(k, 1); } gl.bindVertexArray(null);
			return { vao, more, m, room: 0 };
		}) };
		// A pendant narrows to a tendon at the vault. All lamps share a single mesh.
		const lamp = sides => {
			const v = [], i = [];
			for (const [y, radius] of [[0,.03],[.045,.56],[.11,1],[.17,.92],[.24,.52],[.3,.19],[.35,.12],[1,.06]]) {
				for (let j=0;j<sides;j++) {
					const a = 2 * Math.PI * j / sides, x = Math.cos(a), z = Math.sin(a);
					v.push(x*radius,y,z*radius,x,0,z,0,0);
					const k = v.length/8-1, b = j ? k-1 : k+sides-1;
					if (y) i.push(b-sides,b,k,k,k-sides,b-sides);
				}
			}
			const vao = gl.createVertexArray(), more = gl.createBuffer(); gl.bindVertexArray(vao);
			gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(v),gl.STATIC_DRAW);
			for(const k of [0,1,2]) { gl.enableVertexAttribArray(k); gl.vertexAttribPointer(k,k===2?2:3,gl.FLOAT,false,32,k*12); }
			gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint16Array(i),gl.STATIC_DRAW);
			gl.bindBuffer(gl.ARRAY_BUFFER,more);
			for(const k of [3,4]) { gl.enableVertexAttribArray(k); gl.vertexAttribPointer(k,4,gl.FLOAT,false,32,(k-3)*16); gl.vertexAttribDivisor(k,1); }
			gl.bindVertexArray(null); return {vao, more, m:i.length};
		};
		made.lamp = {lo:[0,0,0],span:[1,1,1],lods:[lamp(14),lamp(9),lamp(6)]};
		pieces = made;
	}
	// ---- the plan, read from the roads and plots above ----
	const street = e => !isCanal(e) && !e.up;
	function layOut() {
		const t0 = performance.now(), L = { rib: [], vertebra: [], "wall-a": [], "wall-b": [], floor: [], lamp: [] }, lamps = [], X = U.x, Z = U.z, R = REACH / 1e3, near = [...nearEdges(X, Z, R)].filter(e => street(e) && along(e, X, Z).d < R), m = (x, z) => [(x - X) * 1e3, (z - Z) * 1e3];
		// Houses first: each shows the street its own front, as wide, as deep and as high as it is above.
		const fronts = new Map(), cell = (x, z) => Math.floor(x / 6) * 4096 + Math.floor(z / 6);
		const panel = (x, z, nx, nz, W, H) => { const k = seedOf(x, z); L[k < .5 ? "wall-a" : "wall-b"].push([x, H * .5 - .15, z, Math.atan2(-nx, nz), W * 2.04, H, W * 1.6, k]); };
		for (const b of blocks.values()) if (Math.hypot(b.x - X, b.z - Z) < R + b.R) for (const i of b.items) {
			if (!(i.w > .005 && i.d > .005 && i.h > .0025) || PLANTED[i.m] || Math.hypot(i.x - X, i.z - Z) > R) continue;
			const c = Math.cos(i.rot), s = Math.sin(i.rot), H = clamp(i.h * 1150, 5, 17);
			for (const [nx, nz, long, deep] of [[c, -s, i.d, i.w], [-c, s, i.d, i.w], [s, c, i.w, i.d], [-s, -c, i.w, i.d]]) {
				const fx = i.x + nx * deep / 2, fz = i.z + nz * deep / 2, room = roadRoom(fx + nx * .003, fz + nz * .003, .03); if (room > .016 || room > roadRoom(fx, fz, .03)) continue;
				const n = Math.max(1, Math.round(long * 1e3 / (H * .5))), W = long * 1e3 / n;
				for (let k = 0; k < n; k++) { const u = ((k + .5) / n - .5) * long, [x, z] = m(fx + nz * u, fz - nx * u); if (roadRoom(fx + nz * u, fz - nx * u, .02) < .0005) continue; panel(x, z, nx, nz, W, H); fronts.set(cell(x, z), 1); }
			}
		}
		const housed = (x, z) => { for (const i of [-6, 0, 6]) for (const j of [-6, 0, 6]) if (fronts.has(cell(x + i, z + j))) return true; return false; };
		for (const e of near) {
			const W = HALF(e.kind), H = TALL(e.kind), on = e.way > 0 ? e.at0 * 1e3 : 0, len = e.len * 1e3, clear = n => n.e.size > 2 ? Math.max(...[...n.e].map(g => HALF(g.kind))) + 1.2 : 0, a = clear(e.a), b = len - clear(e.b), ang = Math.atan2(-e.dx, e.dz);
			for (let s = Math.ceil((on + a) / STEP) * STEP - on; s < b; s += STEP) {
				const [x, z] = m(e.a.x + e.dx * s / 1e3, e.a.z + e.dz * s / 1e3); if (Math.hypot(x, z) > REACH) continue; const k = seedOf(x, z), fat = 6.4 + W * .32;
				L.rib.push([x, -.2, z, ang, W * .94, H, fat, k], [x, -.2, z, ang + Math.PI, W * .94, H, fat, k]); L.vertebra.push([x, H - .15, z, ang, 3.4, 3.2, 5.6, k]);
				for (const side of [-1, 1]) { const nx = e.dz * side, nz = -e.dx * side, px = x - nx * (W + 1.5) + e.dx * STEP / 2, pz = z - nz * (W + 1.5) + e.dz * STEP / 2; if (!housed(px, pz) && roadRoom(X + px / 1e3, Z + pz / 1e3, .02) > .0011) panel(px, pz, nx, nz, STEP, H * .82); }
				if (Math.round((s + on) / STEP) % 4 === 0) for (const side of [-1,1]) {
					const lx = x + e.dz * side * W * .82, lz = z - e.dx * side * W * .82;
					L.lamp.push([lx, 3.05, lz, ang, .27, H * .8 - 3.05, .27, k]);
					lamps.push([lx, lz]);
				}
			}
		}
		// Under each door the steps come down out of the dark between small ribs of their own, with a light at their foot.
		for (const o of doorsNear(X, Z).values()) { const [x, z] = m(o.x, o.z), ang = Math.atan2(-o.dx, o.dz); for (let i = 0; i < 11; i++) { const s = 3.4 - i * .42; L.floor.push([x + o.dx * s, .02 + i * .36, z + o.dz * s, ang, 2.1, 2, 1.1, seedOf(i, x)]); if (i % 3 === 0) L.rib.push([x + o.dx * s, i * .36 - .1, z + o.dz * s, ang, 1.2, 2.7, 1.2, seedOf(i, z)], [x + o.dx * s, i * .36 - .1, z + o.dz * s, ang + Math.PI, 1.2, 2.7, 1.2, seedOf(z, i)]); } lamps.push([x + o.dx * 3.6, z + o.dz * 3.6]); }
		U.lists = L; U.lamps = lamps; U.times.list = performance.now() - t0;
		// The light of every lamp worked out once for the ground it falls on: its strength, and which way it comes from.
		const d = new Float32Array(SIZE * SIZE * 4), k = SPAN / SIZE, reach = 26; for (const [x, z] of lamps) { const u = x / k + SIZE / 2, v = z / k + SIZE / 2, r = reach / k; for (let j = Math.max(0, Math.ceil(v - r)); j <= Math.min(SIZE - 1, v + r); j++) for (let i = Math.max(0, Math.ceil(u - r)); i <= Math.min(SIZE - 1, u + r); i++) { const a = (u - i - .5) * k, b = (v - j - .5) * k, q = a * a + b * b, w = Math.max(0, 1 - q / reach / reach) / (1 + q / 11), o = (j * SIZE + i) * 4; d[o + 1] += w; const n = w / (1 + Math.sqrt(q)); d[o + 2] += a * n; d[o + 3] += b * n; } }
		if (!plan) plan = tex2D(SIZE, SIZE, gl.RGBA16F, gl.RGBA, gl.FLOAT, gl.LINEAR, gl.CLAMP_TO_EDGE, d); else { gl.bindTexture(gl.TEXTURE_2D, plan); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, SIZE, SIZE, gl.RGBA, gl.FLOAT, d); }
		U.times.all = performance.now() - t0; U.count = Object.fromEntries(Object.entries(L).map(([k, l]) => [k, l.length]));
	}
	const Q = {}; let room_ = new Float32Array(8 * 4096);
	function draw(dt, view) {
		const rev = edgeOrder + "|" + cityRev + "|" + edges.size, W = S.W, H = S.H; if (U.rev !== rev || Math.hypot(cam.wx - U.x, cam.wz - U.z) > .03) { U.x = cam.wx; U.z = cam.wz; U.rev = rev; layOut(); }
		if (Q.w !== W || Q.h !== H) { if (Q.c) { gl.deleteTexture(Q.c); gl.deleteFramebuffer(Q.fb); gl.deleteRenderbuffer(Q.d); } Q.w = W; Q.h = H; Q.c = rgba16(W, H); Q.d = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, Q.d); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, W, H); Q.fb = makeFBO([Q.c], Q.d); }
		const g = gaitView(), eye = [(cam.wx - U.x + g.x) * 1e3, U.eye + g.y * 1e3, (cam.wz - U.z + g.z) * 1e3], fw = cam.fw, rt = v3.norm(v3.cross(fw, [0, 1, 0])), up = v3.cross(rt, fw), tan = Math.tan(view.fov / 2), aspect = W / H, near = .08, far = 700;
		const VP = mat4mul(new Float32Array([1 / tan / aspect, 0, 0, 0, 0, 1 / tan, 0, 0, 0, 0, (far + near) / (near - far), -1, 0, 0, 2 * far * near / (near - far), 0]), new Float32Array([rt[0], up[0], -fw[0], 0, rt[1], up[1], -fw[1], 0, rt[2], up[2], -fw[2], 0, -v3.dot(rt, eye), -v3.dot(up, eye), v3.dot(fw, eye), 1]));
		const vals = { uVP: VP, uOriginU: [U.x * 1e3, U.z * 1e3], uEyeU: eye, uHandU: [0, 1, 2].map(i => eye[i] + fw[i] * .7 + rt[i] * .35 - up[i] * .35), uHandLit: U.hand ?? 1, uTime: now % 3600, uPlanU: plan };
		gl.bindFramebuffer(gl.FRAMEBUFFER, Q.fb); gl.viewport(0, 0, W, H); gl.clearBufferfv(gl.COLOR, 0, [.009, .005, .013, 1]); gl.clearBufferfv(gl.DEPTH, 0, [1]); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.depthFunc(gl.LESS); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE);
		let tris = 0, drawn = 0; const side = Math.sqrt(1 + tan * tan * (1 + aspect * aspect));
		for (const [name, list] of Object.entries(U.lists)) {
			const p = pieces[name], [a, b] = LODS[name], bins = [[], [], []];
			for (const i of list) { const x = i[0] - eye[0], z = i[2] - eye[2], d = Math.hypot(x, z), r = name === "rib" ? i[4] + 2 : 9; if (d > r) { const f = x * fw[0] + z * fw[2] - eye[1] * fw[1]; if (f < -r) continue; const o = Math.abs(x * rt[0] + z * rt[2]); if (o > Math.max(f, 0) * tan * aspect + r * side) continue; } bins[d < a ? 0 : d < b ? 1 : 2].push(i); }
			bins.forEach((l, k) => {
				if (!l.length) return; const o = p.lods[k]; if (room_.length < l.length * 8) room_ = new Float32Array(l.length * 16); l.forEach((i, n) => room_.set(i, n * 8));
				gl.bindBuffer(gl.ARRAY_BUFFER, o.more); gl.bufferData(gl.ARRAY_BUFFER, room_.subarray(0, l.length * 8), gl.DYNAMIC_DRAW);
				use(progs[0], { ...vals, uLo: p.lo, uSpan: p.span, uKind: KIND[name] }); gl.bindVertexArray(o.vao); gl.drawElementsInstanced(gl.TRIANGLES, o.m, gl.UNSIGNED_SHORT, 0, l.length); tris += o.m / 3 * l.length; drawn += l.length;
			});
		}
		use(progs[1], vals); gl.bindVertexArray(vaoEmpty); gl.drawArrays(gl.TRIANGLES, 0, 6); gl.disable(gl.DEPTH_TEST);
		let src = Q.c, sw = W, sh = H; R.bloom.forEach((b, i) => { fullscreen(PR.bdown, b.fb, b.w, b.h, { uSrc: src, uSrcTexel: [1 / sw, 1 / sh], uFirst: i ? 0 : 1 }); src = b.tex; sw = b.w; sh = b.h; });
		gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); for (let i = R.bloom.length - 2; i >= 0; i--) { const a = R.bloom[i + 1], d = R.bloom[i]; fullscreen(PR.bup, d.fb, d.w, d.h, { uSrc: a.tex, uSrcTexel: [1 / a.w, 1 / a.h] }); } gl.disable(gl.BLEND);
		fullscreen(progs[2], R.ldrFB, W, H, { uSrc: Q.c, uBloomU: R.bloom[0].tex }); fullscreen(PR.fxaa, null, W, H, { uSrc: R.ldr, uSceneDepth: R.tDepth, uSrcTexel: [1 / W, 1 / H] });
		U.tris = tris; U.drawn = drawn; prevVP = prevEye = null; resetHistory = true;
	}
	// ---- walking: anywhere on a street you know ----
	const DOORS = new Map(); let doorRev = "";
	// One door to about every third stretch of street, always in the same place, on flat paving clear of the crossings.
	function doorsNear(x, z) {
		const rev = edgeOrder + "|" + edges.size, key = [rev, Math.round(x / .05), Math.round(z / .05)].join(); if (doorRev === key) return DOORS; doorRev = key; DOORS.clear(); const all = [];
		for (const e of nearEdges(x, z, .22)) if (street(e) && e.len > .03 && e.form.every(f => f === GROUND)) {
			const s = e.len * .5 - DOOR.long / 2e3, lane = HW[e.kind] * .45 * (e.seed & 1 ? 1 : -1), at = t => [e.a.x + e.dx * t - e.dz * lane, e.a.z + e.dz * t + e.dx * lane], p = at(s), q = at(s + DOOR.long / 1e3), h = walkFloor(...p), k = walkFloor(...q); if (!Number.isFinite(h) || !Number.isFinite(k) || Math.abs(h - k) > .0006 || h > landHeight(...p) + .003) continue;
			all.push({ e, x: p[0], z: p[1], y: h, dx: e.dx, dz: e.dz, rise: (k - h) / (DOOR.long / 1e3), d: Math.hypot(p[0] - x, p[1] - z) });
		}
		all.sort((a, b) => a.d - b.d); let any = all.some(o => o.e.seed % 3 === 0); for (const o of all) if (o.e.seed % 3 === 0 || !any && (any = true)) DOORS.set(o.e, o); return DOORS;
	}
	const night = () => smoothstep(19, 20.5, clock.hour) + 1 - smoothstep(4.5, 5.6, clock.hour);
	function doors(VP) {
		const k = Math.min(1, night()); if (!below.ready || U.on || quest?.on || k < .02) return; const list = [...doorsNear(cam.x, cam.z).values()].filter(o => Math.hypot(o.x - cam.x, o.z - cam.z) < .16); if (!list.length || VIEW.dist > .6 && !cam.walk) return;
		gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.depthMask(true); gl.disable(gl.BLEND); const culls = gl.isEnabled(gl.CULL_FACE); gl.disable(gl.CULL_FACE); const o_ = pieces.rib.lods;
		for (const o of list) {
			const x = o.x - TOFF[0], z = o.z - TOFF[1], at = [x, o.y - curv(x, z), z], al = v3.norm([o.dx, o.rise, o.dz]), ac = [o.dz, 0, -o.dx], up = v3.cross(al, ac), d = v3.sub(cam.eye, at).map(v => v * 1e3), vals = { uViewProj: VP, uAtD: at, uAlongD: al, uAcrossD: ac, uUpD: up, uEyeD: [v3.dot(d, ac), v3.dot(d, up), v3.dot(d, al)], uOpenD: k, uTime: now % 3600, uKind: 0, uLo: pieces.rib.lo, uSpan: pieces.rib.span };
			gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(-6, -24); use(progs[4], vals); gl.bindVertexArray(vaoEmpty); gl.drawArrays(gl.TRIANGLES, 0, 6); gl.disable(gl.POLYGON_OFFSET_FILL);
			const m = o_[Math.hypot(...d) < 14 ? 0 : 1], f = []; for (let i = 0; i < 4; i++) for (const a of [0, Math.PI]) f.push(0, -.12, .15 + i * 1.12, a, 1.22 * (.9 + .1 * k), (2.5 - .22 * i) * k, 2.6, seedOf(i, o.e.seed));
			gl.bindBuffer(gl.ARRAY_BUFFER, m.more); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(f), gl.DYNAMIC_DRAW); use(progs[3], vals); gl.bindVertexArray(m.vao); gl.drawElementsInstanced(gl.TRIANGLES, m.m, gl.UNSIGNED_SHORT, 0, 8);
		}
		if (culls) gl.enable(gl.CULL_FACE); gl.depthFunc(gl.LESS);
	}
	const free = (x, z) => { for (const e of nearEdges(x, z, .015)) if (street(e) && along(e, x, z).d < HW[e.kind] - .0011) return true; return false; };
	const within = o => { const x = (cam.wx - o.x) * 1e3, z = (cam.wz - o.z) * 1e3; return [x * o.dz - z * o.dx, x * o.dx + z * o.dz]; };
	// Down the steps, or up them. The street closes over your head and the other one opens under your feet.
	function pass(dt) {
		const w = U.way, o = w.o; w.t += dt / 1.7; const t = Math.min(1, w.t), e = t * t * (3 - 2 * t);
		if (w.down && !U.on) { const s = .7 + 2.7 * Math.min(1, e * 2); cam.wx += (o.x + o.dx * s / 1e3 - cam.wx) * Math.min(1, dt * 7); cam.wz += (o.z + o.dz * s / 1e3 - cam.wz) * Math.min(1, dt * 7); cam.wy = w.from[2] - .0026 * Math.min(1, e * 2); if (e >= .5) { cam.wx = o.x + o.dx * .0034; cam.wz = o.z + o.dz * .0034; enter(); U.eye = EYE + 3; } }
		else if (w.down) U.eye = EYE + 3 * (1 - smoothstep(.5, 1, t)); else { U.eye = EYE + 4.5 * e; }
		gaitStep(dt, 0, .003 * dt, false); cam.x = cam.tx = cam.wx; cam.z = cam.tz = cam.wz; if (t >= 1) { U.way = null; if (w.down) U.eye = EYE; else { cam.wx = o.x - o.dx * .0012; cam.wz = o.z - o.dz * .0012; leave(); } } return true;
	}
	function walk(dt, forward, side, slow) {
		if (U.way) return pass(dt);
		if (!U.on) { if (!(forward || side) || night() < .6 || !below.ready) return false; for (const o of doorsNear(cam.wx, cam.wz).values()) { const [a, b] = within(o); if (b > .1 && b < 1.4 && Math.abs(a) < .8 && Math.abs(stride.feet - o.y) < .0008) { U.way = { o, t: 0, down: true, from: [cam.wx, cam.wz, cam.wy] }; return pass(dt); } } return false; }
		const run = keys.has("ShiftLeft") || keys.has("ShiftRight"), v = (slow ? Math.min(.0055, slow * .55) : run ? .0065 : .0034) * dt / Math.max(1, Math.hypot(forward, side)), s = Math.sin(cam.wyaw), c = Math.cos(cam.wyaw), mx = (s * forward + c * side) * v, mz = (-c * forward + s * side) * v, x = cam.wx, z = cam.wz;
		if (free(x + mx, z + mz)) { cam.wx += mx; cam.wz += mz; } else if (free(x + mx, z)) cam.wx += mx; else if (free(x, z + mz)) cam.wz += mz;
		if (forward || side) for (const o of doorsNear(cam.wx, cam.wz).values()) {
			const [a, b] = within(o);
			if (Math.abs(a) < .92 && b > .65 && b < 2.7) { U.way = { o, t: 0, down: false }; return pass(dt); }
		}
		gaitStep(dt, cam.wx - x, cam.wz - z, false); cam.x = cam.tx = cam.wx; cam.z = cam.tz = cam.wz; return true;
	}
	function enter() { if (!below.ready) return false; U.on = true; U.eye = EYE; U.rev = ""; if (!free(cam.wx, cam.wz)) { let best = null; for (const e of nearEdges(cam.wx, cam.wz, .06)) if (street(e)) { const p = along(e, cam.wx, cam.wz); if (!best || p.d < best[0]) best = [p.d, e, p.t]; } if (!best) return U.on = false; const [, e, t] = best; cam.wx = e.a.x + (e.b.x - e.a.x) * t; cam.wz = e.a.z + (e.b.z - e.a.z) * t; } return true; }
	function leave() { U.on = false; stride.feet = walkFloor(cam.wx, cam.wz); stride.air = false; cam.wy = stride.feet + .0019; }
	below = { scene: U, walk, draw, enter, leave, layOut, free, doors, doorsNear, get on() { return U.on; }, get ready() { return set && !!pieces; }, step() { if (!set && progs.every(programReady)) { progs.forEach(finishProgram); set = true; } if (!cam.walk) { U.on = false; U.way = null; } } };
	progs = [[VS, FS], [VS_GROUND, FS_GROUND], [VS_FULL, FS_LAST], [VS_RIM, FS_RIM], [VS_DOOR, FS_DOOR]].map(([v, f], i) => program(v, f, "under" + i)); progs.forEach(buildProgram); loadPieces();
})();
