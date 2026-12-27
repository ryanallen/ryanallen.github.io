"use strict";
// Loaded after the first full landscape. All positions are world km, dimensions in metres.
riverLife = (() => {
	const tiles = new Map(), cell = .12;
	function bank(i, j) {
		const key = i * 65536 + j;
		if (tiles.has(key)) return tiles.get(key);
		if (tiles.size >= 1800) tiles.delete(tiles.keys().next().value);
		const groups = [], roll = rand(i * 62141 ^ j * 81929 ^ 19791);
		tiles.set(key, groups);
		const river = riverAt((i + .5) * cell, (j + .5) * cell)[2];
		if (river < .16) return groups;
		// Trace the natural waterline, once per crossing. A dug channel cannot seed a bed.
		const codes = new Float32Array(81), step = cell / 8;
		for (let b = 0; b <= 8; b++) for (let a = 0; a <= 8; a++)
			codes[b * 9 + a] = landCode(i * cell + a * step, j * cell + b * step);
		for (let b = 0; b < 8; b++) for (let a = 0; a < 8; a++) for (const d of [1, 9]) {
			const n = b * 9 + a, u = codes[n], v = codes[n + d];
			if ((u < 0) === (v < 0)) continue;
			const t = u / (u - v), x = i * cell + (a + (d === 1 ? t : 0)) * step, z = j * cell + (b + (d === 9 ? t : 0)) * step;
			const patch = noised(x * 19 + 13, z * 19 - 7)[0], r = roll(), [fx, fz, flow] = riverAt(x, z);
			if (flow < .32 || r < .12) continue;
			const gx = landCode(x + .004, z) - landCode(x - .004, z), gz = landCode(x, z + .004) - landCode(x, z - .004);
			const slope = Math.hypot(gx, gz);
			if (slope < .005) continue;
			const nx = gx / slope, nz = gz / slope;
			const reed = patch > -.21 && slope < 1.5 && r > .25;
			if (!reed && patch < -.6 && r < .76) continue;
			const size = reed ? 3 + roll() * 5 : 1.1 + roll() * 2.6, items = [], count = reed ? size * size * 2.2 : 6 + roll() * 15;
			const run = Math.hypot(fx, fz), tone = roll(), shift = reed ? roll() * 4 : roll() ** 2 * 23;
			for (let k = 0; k < count; k++) {
				const angle = roll() * 6.283, rad = Math.sqrt(roll()), along = Math.cos(angle) * rad * size * (reed ? 1.42 : 1), deep = Math.sin(angle) * rad * size * .55 + shift;
				const X = x + (nz * along - nx * deep) * .001, Z = z - (nx * along + nz * deep) * .001, c = landCode(X, Z);
				if (c < -2.45 || c > 1.15) continue;
				const h = c * (c < 0 ? .8 : .6), seed = roll(), scale = (1.2 - rad * .4) * (.65 + roll() * .65);
				if (reed) {
					if (h < -.64 || h > .45) continue;
					items.push([X, Z, h, scale * (1.45 + tone * .7), seed, tone, fx, fz]);
				} else {
					const radius = k === 0 ? size * (.55 + shift * .035) : .08 + roll() ** 3 * size * .42;
					const height = radius * (.34 + seed * .57);
					if (h + height < -.15) continue;
					items.push([X, Z, h, radius, seed, height, run ? fx / run : 0, run ? fz / run : 0]);
				}
			}
			// A ribbon of smaller, flatter stones runs along the bank round exposed rocks.
			if (!reed && shift < 4 && items.length) {
				const gravel = rand(i * 359 ^ j * 691 ^ n * 997 ^ d);
				for (let k = 0; k < 32; k++) {
					const s = (gravel() - .5) * size * .004, h = (gravel() - .28) * .003;
					const X = x + nz*s + nx*h, Z = z - nx*s + nz*h, c = landCode(X,Z);
					if (c < -.09 || c > .9) continue;
					const radius = .045 + gravel() ** 2 * .21;
					items.push([X, Z, c * (c < 0 ? .8 : .6), radius, gravel(), radius * .28, fx, fz]);
				}
			}
			if (items.length) groups.push({ x, z, reed, items: reed ? new Float32Array(items.flat()) : items });
		}
		return groups;
	}
	function reeds(x, z) {
		let strength = 0;
		for (let i = Math.floor((x - .03) / cell); i <= Math.floor((x + .03) / cell); i++)
			for (let j = Math.floor((z - .03) / cell); j <= Math.floor((z + .03) / cell); j++)
				for (const g of bank(i, j)) if (g.reed) strength = Math.max(strength, 1 - smoothstep(.004, .03, dist2(x, z, g.x, g.z)));
		return strength;
	}

	// One instanced fan per root. The first three blades stay at distance, widening as the fine ones fold away.
	function rushes(detail) {
		const vertices = [], indices = [], roll = rand(183);
		for (let i = 0; i < 15; i++) {
			const a = i * 2.4, len = .46 + .52 * roll(), arc = (1.25 - len) * (.42 + roll() * .43), hue = roll();
			if ((i >= 3) !== detail) continue;
			const start = vertices.length / 8, steps = detail ? 4 : 2;
			for (let k = 0; k <= steps; k++) {
				const f = k / steps, spread = .024 + arc * f * f;
				for (const side of [-1, 1]) vertices.push(spread, len * f - .09 - .15 * arc * f ** 4, side * (.019 + .015 * f) * (1 - f ** 3), a, hue, f, detail ? 1 : 0, i);
				const n = start + 2 * k;
				if (k) indices.push(n - 2, n - 1, n);
				if (k && k < steps) indices.push(n, n - 1, n + 1);
			}
		}
		if (detail) {
			// Round brown spike, pale tip and a slim stalk sharing a single bending axis.
			const rings = [[-.09,.012],[.84,.011],[.847,.029],[.868,.036],[.999,.032],[1.014,.023],[1.02,.005],[1.09,.001]];
			for (let k = 0; k < rings.length; k++) {
				const [y, w] = rings[k], base = vertices.length / 8;
				for (let j = 0; j < 6; j++) {
					const a = j * Math.PI / 3, p = base + j, q = base + (j + 1) % 6;
					vertices.push(Math.cos(a) * w, y, Math.sin(a) * w, a, .5, y, 2, k);
					if (k) indices.push(p - 6, q - 6, p, p, q - 6, q);
				}
			}
		}
		return mesh(vertices, indices);
	}
	function stones() {
		const vertices = [], indices = [], roll = rand(539), sides = 8;
		for (const [y, r] of [[-.64,.7],[.11,1],[.68,.85],[.94,.53],[1,.01]]) {
			const base = vertices.length / 8;
			for (let k = 0; k < sides; k++) {
				const a = k * Math.PI * 2 / sides + roll() * .28, w = r * (.85 + roll() * .26), p = base + k, q = base + (k + 1) % sides;
				vertices.push(Math.cos(a) * w, y + r * (roll() - .5) * .23, Math.sin(a) * w, a, r, y, 3, k);
				if (base) indices.push(p - sides, p, q, q, q - sides, p - sides);
			}
		}
		return mesh(vertices, indices);
	}
	function mesh(vertices, indices) {
		return vao([[new Float32Array(vertices), [4, 4]], [null, [4, 4]]], new Uint16Array(indices));
	}

	const roots = first => `#HEAD#
layout(location = ${first}) in vec4 iRoot;
layout(location = ${first+1}) in vec4 iInfo;
uniform mat4 uViewProj;
out vec3 vW;
bool clearBank(vec2 p){
	return paintAt(p).a > 0.002;
}
`;
	const solid = program(roots(2) + `
${GUST}
layout(location = 0) in vec4 aPoint;
layout(location = 1) in vec4 aLeaf;
uniform float uTime, uWindAmt;
out vec3 vN, vAlb;
out float vRock, vHeight;
void main(){
	vec2 p = iRoot.xy - uTerrOff;
	vec3 base = vec3(p.x, WATER + iRoot.z * .001 - groundCurve(p), p.y);
	float d = distance(base,uCamPos), size = iRoot.w, seed = iInfo.x, t = aLeaf.y;
	bool rock = aLeaf.z > 2.5, head = aLeaf.z > 1.5;
	float fade = 1.0 - smoothstep(1.02, 1.42, d);
	gl_Position = vec4(2.0,2.0,2.0,1.0);
	if (fade <= 0.0 || clearBank(p)) return;
	vec3 pos;
	vRock = rock ? 1.0 : 0.0;
	if (rock){
		float a = seed * 31.0;
		mat2 r = mat2(cos(a),sin(a),-sin(a),cos(a));
		vec2 q = r * (aPoint.xz * vec2(1.0, .62 + seed * .37) + vec2(.17,-.09) * t);
		pos.xz = q * size;
		pos.y = aPoint.y * iInfo.y;
		vN = normalize(vec3(q.x, t * 1.12, q.y));
		vAlb = mix(vec3(.068,.064,.058), vec3(.24,.2,.15), fract(seed * 4.6));
		fade *= 1.0 - smoothstep(.5,1.3,d / size);
	}else{
		float detail = 1.0 - smoothstep(.039, .082, d), a = seed * 77.0 + aPoint.w;
		mat2 r = mat2(cos(a),sin(a),-sin(a),cos(a));
		float straw = smoothstep(.78, .97, fract(seed * 3.0 + aLeaf.x));
		float age = saturate(.58 * iInfo.y + .25 * aLeaf.x + .27 * seed);
		vec3 green = mix(vec3(.009,.032,.009),vec3(.095,.134,.022),age);
		vAlb = mix(green, vec3(.225,.158,.058), straw) * (.3 + t * .86);
		if (head){
			if (seed > .46) return;
			float h = (.87 + seed * .5) * size;
			pos.xz = r * vec2(aPoint.x * cos(aPoint.w) + aPoint.z * sin(aPoint.w), 0.0) + vec2(-.11,.05) * t;
			pos.y = t * h;
			vN = vec3(r[0].x,.12,r[0].y);
			vAlb = aLeaf.w > 5.5 ? vec3(.31,.19,.054) : aLeaf.w > 1.5 ? mix(vec3(.025,.008,.003),vec3(.071,.019,.006),seed * 2.0) : vec3(.095,.125,.024);
		}else{
			float width = aPoint.z;
			if (aLeaf.z < .5) width *= 1.0 + (1.0-detail) * 4.3 + 12.0 * smoothstep(.07,.55,d);
			pos.xz = r * vec2(aPoint.x * size, width);
			pos.y = aPoint.y * size;
			vN = normalize(vec3(r[0].x, .14 + t * aPoint.x * 2.0, r[0].y));
		}
		if (aLeaf.z > .5) fade *= detail;
		float wind = gustAt(iRoot.xy,uTime) + .22 * sin(uTime * 2.2 + dot(p,vec2(430.0,190.0)) + seed * 2.0);
		pos.xz += (.084 * iInfo.zw + uWindDir.xz * (.04 + .18 * uWindAmt * wind)) * pos.y * pos.y;
	}
	vHeight = iRoot.z + pos.y * fade;
	vW = base + pos * (.001 * fade);
	gl_Position = uViewProj * vec4(vW,1.0);
}`, `#HEAD#
in vec3 vN, vAlb, vW;
in float vRock, vHeight;
${BEDROCK}
layout(location = 0) out vec4 oC;
void main(){
	vec3 eye = uCamPos - vW, view = normalize(eye), n = normalize(vN), alb = vAlb;
	float damp = uWet, back = 0.0;
	vec3 facet = normalize(cross(dFdx(vW), dFdy(vW)));
	if (vRock > .5){
		vec2 q = (vW.xz + vHeight * vec2(.00048,.00061)) * 1000.0;
		float px = length(eye) * uPix * 1000.0;
		vec3 m = noised(q * 3.1) + .37 * noised(q * 11.7), grit = noised(q * 37.0) * (1.0 - smoothstep(.009,.042,px));
		n = normalize(mix(n,facet,.56) + vec3(m.y,0.0,m.z) * .061 + vec3(grit.y,0.0,grit.z) * .05);
		// The same fractures at boulder scale. Keep each stone's own mineral tint.
		vec3 p = vec3(vW.x + uTerrOff.x, vHeight * .001, vW.z + uTerrOff.y);
		alb = bedrock(p * 4000.0, n, px * 4.0) * (0.61 + 3.6 * alb);
		float wet = 1.0 - smoothstep(.025,.155,vHeight + .07 * m.x);
		float moss = smoothstep(.18,.68,m.x + .23 * grit.x + n.y * .5 - .22) * (1.0 - wet);
		damp = max(wet, damp);
		alb = mix(alb,vec3(.045,.069,.014),moss) * (.78 + .19 * m.x + .29 * grit.x) * (1.0 - .62 * damp);
	}else{
		back = .28 * pow(saturate(-dot(view,uSunDir)),3.0);
		alb *= 1.0 - .33 * uWet;
	}
	vec3 sun = uSunIllum * uSunBright * transmittanceToSun(vW + vec3(0.0,Rg,0.0),uSunDir)
		* cloudShadowAt(vW,-1.0) * cascadeShadow(vW,vec3(0.0,1.0,0.0),1.5,true);
	float lit = mix(.13 + .7 * abs(dot(n,uSunDir)),saturate(dot(n,uSunDir)),vRock);
	vec3 col = alb * (skyFill() * (.74 + .26 * n.y) + sun * (lit / PI + back));
	col += sun * (.003 + damp * .066) * pow(saturate(dot(reflect(-uSunDir,n),view)),36.0);
	oC = vec4(col,length(eye));
}`, "riverbank");

	const wake = program(roots(1) + `
layout(location = 0) in vec2 aCorner;
out vec2 vP;
out float vRadius, vForce;
void main(){
	vec2 p = iRoot.xy - uTerrOff;
	if (clearBank(p)){ gl_Position = vec4(2.0,2.0,2.0,1.0); return; }
	vec2 d = iInfo.zw;
	// Only the part of the rock above water parts the current. Still shallows barely froth.
	vRadius = iRoot.w * mix(.51,1.0,smoothstep(.0,.85,1.0 + iRoot.z / iInfo.y));
	vForce = smoothstep(.0,.6,-iRoot.z) * smoothstep(.0,.22,iRoot.z + iInfo.y);
	vP = vec2(aCorner.y * 8.0 - 1.6,aCorner.x * 3.4);
	p += (d * vP.x + vec2(-d.y,d.x) * vP.y) * vRadius * .001;
	vW = vec3(p.x,WATER - groundCurve(p),p.y);
	gl_Position = uViewProj * vec4(vW,1.0);
}`, `#HEAD#
in vec3 vW;
in vec2 vP;
in float vRadius, vForce;
uniform sampler2D uSceneDepth;
uniform float uTime;
out vec4 o;
void main(){
	float d = length(vW - uCamPos);
	float gap = texelFetch(uSceneDepth,ivec2(gl_FragCoord.xy),0).a - d;
	float px = max(fwidth(vP.y),fwidth(vP.x));
	if (gap <= 0.0 || px > 1.4) discard;
	float x = vP.x, y = abs(vP.y), t = uTime * 1.75 / (.4 + vRadius);
	vec2 q = vec2(x - t,vP.y);
	float ripple = noised(q * vec2(1.35,3.8)).x, flecks = noised(q * 12.0).x * (1.0 - smoothstep(.03,.15,px));
	float trail = max(x,0.0), curl = noised(q * vec2(.48,1.9)).x;
	float edge = length(vec2(min(0.0,x),y)) - .83 - trail * (.31 + .055 * curl) + .14 * ripple + .073 * flecks;
	float rim = 1.0 - smoothstep(.012,.22 + px + .04 * trail,abs(edge));
	float boil = (1.0 - smoothstep(.75,1.54,length(vP))) * .67;
	float broken = smoothstep(-.57,.6,.82 * ripple + .87 * flecks + .32 * curl);
	float opacity = (.09 + .46 * broken) * (rim + boil) * (1.0 - smoothstep(.27,5.9,x));
	opacity *= (.065 + .935 * vForce) * smoothstep(0.0,.00024,gap) * (1.0 - smoothstep(.16,1.12,px)) * (1.0 - smoothstep(.25,.48,d / min(vRadius,1.0)));
	vec3 sunlight = uSunIllum * uSunBright * transmittanceToSun(vW + vec3(0.0,Rg,0.0),uSunDir) * cloudShadowAt(vW,-1.0) * terrainShadowAt(vW,.002);
	vec3 white = skyFill() + sunlight * max(.18,uSunDir.y) / PI;
	o = vec4(white,1.0) * saturate(opacity);
}`, "rockFoam");

	const fans = rushes(false), close = rushes(true), rocks = stones(), foamQuad = vao([[R.quad.bufs[0],[2]], [null,[4,4]]]);
	const shade = program(solid.vs, FS_SHADOWDEPTH, "bankShadow");
	buildProgram(shade);
	buildProgram(solid);
	buildProgram(wake);
	let ready = false, previous, pending = [], active = [], dirty = true, live = false;
	function add(m, data) {
		const end = m.n * 8 + data.length;
		if (!m.data || m.data.length < end) {
			const buffer = new Float32Array(end * 2);
			if (m.data) buffer.set(m.data);
			m.data = buffer;
		}
		m.data.set(data, m.n * 8);
		m.n = end / 8;
	}
	function upload(m) {
		if (!m.n) return;
		gl.bindBuffer(gl.ARRAY_BUFFER,m.bufs[1]);
		gl.bufferData(gl.ARRAY_BUFFER,m.data,gl.DYNAMIC_DRAW,0,m.n * 8);
	}
	// Survey nearby banks first. Keep terrain samples and instance lists across frames.
	function collect(at) {
		const x = at.eye[0] + TOFF[0], z = at.eye[2] + TOFF[1], y = at.eye[1] - WATER, [dx,dy,dz] = at.fw;
		if (!previous || Math.hypot(previous.x-x, previous.y-y, previous.z-z) > .018 || previous.dx*dx + previous.dy*dy + previous.dz*dz < .997 || previous.tan !== at.tan * at.aspect) {
			previous = {x,y,z,dx,dy,dz,tan:at.tan * at.aspect};
			active = []; pending = []; dirty = true;
			const reach = Math.sqrt(Math.max(0,1.48 ** 2 - y*y)), spread = Math.hypot(at.tan,at.tan * at.aspect) + .23;
			for (let i = Math.floor((x-reach)/cell); i <= (x+reach)/cell; i++) for (let j = Math.floor((z-reach)/cell); j <= (z+reach)/cell; j++) {
				const u = (i+.5)*cell-x, v = (j+.5)*cell-z, depth = dx*u + dz*v - dy*y;
				if (depth < -.16 || u*u+v*v > (reach+.1)**2 || u*u+v*v+y*y-depth*depth > (.17 + Math.max(depth,0)*spread)**2) continue;
				const groups = tiles.get(i * 65536 + j);
				if (!groups) pending.push({i,j,d:u*u+v*v});
				else if (groups.length) active.push(...groups);
			}
			pending.sort((a,b)=>b.d-a.d);
		}
		if (pending.length) {
			const until = performance.now()+.28;
			do {
				const {i,j} = pending.pop(), groups = bank(i,j);
				if (groups.length) { active.push(...groups); dirty = true; }
			} while (pending.length && performance.now() < until);
		}
		if (!dirty) return;
		dirty = false;
		fans.n = close.n = rocks.n = foamQuad.n = 0;
		for (const g of active) {
			const d = Math.hypot(g.x-x,g.z-z,y);
			if (d > 1.48) continue;
			if (g.reed) {
				add(fans,g.items);
				if (d < .12) add(close,g.items);
			} else for (const a of g.items) {
				if (d > 1.3 * a[3]+.05) continue;
				add(rocks,a);
				if (a[2] <= .02 && a[2]+a[5] > .02 && d < .53) add(foamQuad,a);
			}
		}
		for (const m of [fans, close, rocks, foamQuad]) upload(m);
	}
	function prepare(at) {
		live = false;
		if (at.eye[1] > WATER + 1.46) return;
		if (!ready) {
			if (!programReady(solid) || !programReady(wake) || !programReady(shade)) return;
			finishProgram(solid); finishProgram(wake); finishProgram(shade); ready = true;
		}
		const loading = pending.length;
		collect(at);
		if (loading && !pending.length) shadowKeys[0] = shadowKeys[1] = null;
		if (!fans.n && !rocks.n) return;
		live = true;
	}
	function draw(vp, prog = solid) {
		if (!live) return;
		use(prog,{ uViewProj:vp, uWindAmt:.25 + P.wind/22 });
		for (const m of [rocks, close, fans]) if (m.n) {
			gl.bindVertexArray(m.vao);
			gl.drawElementsInstanced(gl.TRIANGLES,m.count,gl.UNSIGNED_SHORT,0,m.n);
		}
	}
	function foam(vp) {
		if (!live || !foamQuad.n) return;
		use(wake,{uViewProj:vp, uSceneDepth:R.tDepth});
		gl.bindVertexArray(foamQuad.vao);
		gl.enable(gl.BLEND);
		gl.blendFuncSeparate(gl.ONE,gl.ONE_MINUS_SRC_ALPHA,gl.ZERO,gl.ONE);
		gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,foamQuad.n);
		gl.disable(gl.BLEND);
	}
	return { prepare, draw, shadow: vp => draw(vp, shade), foam, reeds };
})();
