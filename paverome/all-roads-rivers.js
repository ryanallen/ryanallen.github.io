"use strict";
// Loaded after the first full landscape. All positions are world km, dimensions in metres.
riverLife = (() => {
	const tiles = new Map(), cell = .12;
	// The mapped rivers lie at sea level. A high bank can carry a tributary
	// down rock shelves to the main channel without cutting the saved terrain.
	function tributary(i,j,river) {
		const seed = hash2i(i,j);
		if (seed > .35) return;
		for (let u = -1; u <= 1; u++) for (let v = -1; v <= 1; v++)
			if (u*v === 0 && hash2i(i+u,j+v) < seed) return;
		const X = i*cell, Z = j*cell, c = landCode(X,Z);
		if (Math.abs(c) > 26 || X*X+Z*Z < .76) return;
		for (const side of [0,1]) {
			const ex = side ? cell : 0, ez = side ? 0 : cell, b = landCode(X+ex,Z+ez);
			if ((c < 0) === (b < 0) || Math.abs(b-c) < 7) continue;
			let l = 0, r = 1;
			for (let k = 0; k < 11; k++) {
				const t = (l+r)*.5;
				if ((landCode(X+ex*t,Z+ez*t) < 0) === (c < 0)) l=t; else r=t;
			}
			const x = X+ex*l, z = Z+ez*l, gx = landCode(x+.006,z)-landCode(x-.006,z), gz = landCode(x,z+.006)-landCode(x,z-.006);
			const slope = Math.hypot(gx,gz);
			if (slope < 1.05) continue;
			const nx = gx/slope, nz = gz/slope;
			if (landCode(x-.018*nx,z-.018*nz) > -1.5) continue;
			const rise = m => (rawHeight(x+m*nx*.001,z+m*nz*.001)-WATER)*1000;
			const h = rise(54);
			if (h < (river > .24 ? 5.55 : 7.2) || rise(94) < h+1 || rise(24) > h*.82) continue;
			const brush = noised(x*.35+11.3,z*.35-2.7)[0]*.5 + noised(x*1.9+3.1,z*1.9+5.9)[0]*.18;
			if (brush > .11 && h < 15) continue;
			const rng = rand(i*61379 ^ j*41927), rapid = h < 10 && rng() < .43;
			const width = 3.8 + rng()*2.7 + Math.min(h,24)*.133, phase = rng();
			// Favor a sustained rise. Thin the smaller ledges on the gentler banks.
			if ((h<8 && phase>.12 && phase<.8) || rise(80)<h+1.4) continue;
			const steep = rise(36)>35;
			let back = Math.min(9,h*.32);
			if (steep) {
				// Find the shoulder where the cliff levels into the upper slope.
				back = 36;
				while (back<88 && rise(back+4)-rise(back)>4.2) back+=2;
			}
			const height = steep ? rise(back)+3.7 : Math.min(15,h*.69);
			const length = steep ? 72 : 86 + 12*phase;
			if (rise(back+length) < height+.6) continue;
			return {x,z,rapid,back,length,site:new Float32Array([x,z,height,width,nx,nz,phase,rapid ? 1 : 0])};
		}
	}
	const streams = new Map();
	function siteAt(i,j,river) {
		const key = i*65536+j;
		if (!streams.has(key)) {
			if (streams.size > 2400) streams.delete(streams.keys().next().value);
			streams.set(key,tributary(i,j,river ?? riverAt((i+.5)*cell,(j+.5)*cell)[2]));
		}
		return streams.get(key);
	}
	function openSite(g) {
		if (g.rev !== cityRev) {
			g.visible = true;
			for (let d = 0; d < g.back+g.length+12; d+=24) {
				const x = g.x + d*.001*g.site[4], z = g.z + d*.001*g.site[5];
				if (levelAt(x,z) || [...nearEdges(x,z,.049)].some(e => gapTo(e,x,z) < .031 + HW[e.kind])) {
					g.visible = false;
					break;
				}
			}
			g.rev = cityRev;
		}
		return g.visible;
	}
	function waterfall(x,z) {
		let falls = 0, rapids = 0;
		for (let i = Math.floor((x-.21)/cell); i <= (x+.21)/cell; i++)
			for (let j = Math.floor((z-.21)/cell); j <= (z+.21)/cell; j++) {
				const g = siteAt(i,j);
				if (g && openSite(g)) {
					const d = dist2(x,z,g.x,g.z), gain = 1-smoothstep(.012,.14 + Math.min(37,g.site[2])*.0018,d);
					if (!g.rapid) falls = Math.max(falls,gain);
					rapids = Math.max(rapids,gain*(g.rapid ? 1 : .32));
				}
			}
		return {falls,rapids};
	}
	// The sidecar can arrive before a cached page has the shared climate
	// lookup. Use the older city's dry belts in that case.
	function bankClimate(x,z) {
		if (typeof landClimate === "function") return landClimate(x,z,WATER);
		const [lon,lat]=toLonLat(x,z);
		const nile=lat>13 && lat<31.8 && Math.abs(lon-(lat>24 ? 33-.31*(lat-24) : 32))<(lat>29 ? 2.3 : 1.5);
		return {nile,dry:typeof isDry==="function" && isDry(x,z)};
	}
	// Root fans on a patch of bank. Thin them from the outside in. The
	// scattered first layer remains when the fine stems close up at a distance.
	function stand(x,z,nx,nz,fx,fz,seed) {
		const random = rand(seed), tone = random(), span = 11 + 13*random(), width = 4 + 12*random();
		const climate=bankClimate(x,z), nile=climate.nile>.2;
		const lift = width * (.08 + .58*random()), count = Math.ceil(span*width*3.4);
		const items = [], fine = [], iris = [], wood = [], trees = [], umbels = [];
		for (let k = 0; k < count; k++) {
			const angle = 6.283*random(), radius = Math.sqrt(random());
			const u = span*Math.cos(angle)*radius, v = width*Math.sin(angle)*radius + lift + 1.65*Math.sin(u*.43+tone*9);
			const X = x+.001*(nz*u+nx*v), Z = z+.001*(nz*v-nx*u);
			const c = landCode(X,Z);
			if (c < -1.22 || c > 3.3) continue;
			const h = c <= 2 ? c*(c < 0 ? .8 : .6) : (rawHeight(X,Z)-WATER)*1000;
			const age = random(), edge = smoothstep(.55,1,radius), dry = smoothstep(.48,1.45,h);
			if (random() < edge*.75 + .23*dry) continue;
			const pocket = noised(X*153,Z*153)[0];
			if (pocket < -.54) continue;
			const size = (3.17 + .76*tone + .96*(random()-.5)) * (1-.49*edge) * (1-.69*dry) * (1+.32*pocket);
			const bed = k < .25*count ? items : fine;
			if (nile && bed===items && h>-.73 && h<.74 && size>1.85 && age<.16)
				umbels.push(X,Z,h,Math.min(4.65,size*1.25),age,tone,fx,fz);
			bed.push(X,Z,h,Math.min(4.25,size)*(nile ? .57 : 1),age,tone+(bed===fine ? 1 : 0),fx,fz);
			if (!nile && h > -.1 && h < 1.12 && edge > .3 && age < .069 && tone > .38)
				iris.push(X,Z,h,1.1+random()*.46,random(),1+tone,fx,fz);
		}
		if (!items.length) return;
		// Wet timber lies parallel to the strand. Trees take root on the land side.
		const place = (out,u,v,size,yaw) => {
			const X=x+.001*(nz*u+nx*v), Z=z+.001*(nz*v-nx*u);
			if (out===trees && (nile ? landCode(X,Z)<0 : climate.dry>.45)) return;
			out.push(X,Z,(rawHeight(X,Z)-WATER)*1000,size,yaw/77,tone,0,0);
		};
		const yaw=Math.atan2(-nz,-nx);
		if (random()<.21) place(wood,span*(random()-.5)*2,random()*3,.7+random(),yaw+1.35+random()*.45);
		if (random()<(nile ? .64 : .34)) place(trees,span*(random()-.5),4+random()*12,.8+random()*.98,yaw+random()-.5);
		// Clumps of short sedge and young willows bridge the sand and the meadow.
		const patches = Math.floor(random()*4);
		for (let k=0;k<patches;k++) {
			const u=(random()-.5)*span*2, v=8+random()*24, scale=.6+random()*.85;
			if (random()<.36) place(trees,u,v,(nile ? .51 : .19)+random()*.31,random()*6.28);
			for (let m=0;m<56;m++) {
				const a=random()*6.28, r=scale*Math.sqrt(random()), U=u+Math.cos(a)*r*7, V=v+Math.sin(a)*r*4;
				const X=x+.001*(nz*U+nx*V), Z=z+.001*(nz*V-nx*U);
				const h=(rawHeight(X,Z)-WATER)*1000;
				if (h>.3 && h<3.8) items.push(X,Z,h,(.6+random()*.94)*scale,random(),tone*.62,0,0);
			}
		}
		return {x,z,reed:true,items:new Float32Array(items),fine:new Float32Array(fine),iris,wood,trees,nile,umbels};
	}
	function bank(i, j) {
		const key = i * 65536 + j;
		if (tiles.has(key)) return tiles.get(key);
		if (tiles.size >= 1800) tiles.delete(tiles.keys().next().value);
		const groups = [], roll = rand(i * 62141 ^ j * 81929 ^ 19791);
		tiles.set(key, groups);
		const river = riverAt((i + .5) * cell, (j + .5) * cell)[2];
		const site = siteAt(i,j,river);
		if (site) groups.push(site);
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
			const seed = i * 359 ^ j * 691 ^ n * 997 ^ d;
			if (patch > -.22 && slope < 1.62 && r > .19) {
				const bed = stand(x,z,nx,nz,fx,fz,seed);
				if (bed) groups.push(bed);
				if (r > .32) continue;
			} else if (patch < -.6 && r < .76) continue;
			const size = 1.35 + roll()*3.3, items = [], count = 9 + roll()*17;
			const run = Math.hypot(fx, fz), shift = roll()**2 * 23;
			for (let k = 0; k < count; k++) {
				const angle = roll()*6.283, rad = Math.sqrt(roll()), along = Math.cos(angle)*rad*size*1.6, deep = Math.sin(angle)*rad*size*.71 + shift;
				const X = x + (nz*along - nx*deep)*.001, Z = z - (nx*along + nz*deep)*.001, c = landCode(X,Z);
				if (c < -2.45 || c > 1.15) continue;
				const h = c*(c < 0 ? .8 : .6), tint = roll();
				const radius = k < 5 ? size*(.28 + roll()*.27 + shift*.025) : .08 + roll()**3*size*.45;
				const height = radius * (.45 + tint*.52);
				if (h + height < -.15) continue;
				items.push([X,Z,h,radius,tint,height,run ? fx/run : 0,run ? fz/run : 0]);
			}
			// A ribbon of smaller, flatter stones runs along the bank round exposed rocks.
			if (shift < 4 && items.length) {
				const gravel = rand(seed);
				for (let k = 0; k < 68; k++) {
					const s = (gravel() - .5) * size * .005, h = (gravel() - .19) * .009;
					const X = x + nz*s + nx*h, Z = z - nx*s + nz*h, c = landCode(X,Z);
					if (c < -.09 || c > .9) continue;
					const radius = .045 + gravel() ** 2 * .34;
					items.push([X, Z, c * (c < 0 ? .8 : .6), radius, gravel(), radius * .28, fx, fz]);
				}
			}
			if (items.length) groups.push({x,z,items});
		}
		// Use a separate seed so adding litter never moves an established stand.
		const drift = [], toss = rand(i * 47911 ^ j * 38933 ^ 2743);
		for (let b = 1; b < 8; b += 2) for (let a = 1; a < 8; a += 2) {
			if (codes[b*9+a] > -.18) continue;
			const x = i * cell + a * step, z = j * cell + b * step;
			const [u, v] = riverAt(x,z), len = Math.hypot(u,v);
			if (len < .46) continue;
			const dx = u / len, dz = v / len;
			for (let k = 0; k < 7; k++) {
				const X = x + (toss() - .5)*.03, Z = z + (toss() - .5)*.03;
				const depth = -.8 * landCode(X,Z);
				if (depth < .14) continue;
				const speed = (.72 + 3.1*smoothstep(.28,3.4,depth)) * (.82 + .25*toss());
				const size = toss() < .17 ? -.21 - toss()*.25 : .085 + toss()*.085;
				drift.push(X,Z,speed,size,toss(),toss(),dx,dz);
			}
		}
		if (drift.length) groups.push({x:(i+.5)*cell,z:(j+.5)*cell,drift:new Float32Array(drift)});
		return groups;
	}
	// The ends of adjacent spans share one pier. Match the pointed cutwaters
	// in the arch and timber models, skipping the clear span over a canal.
	let piers;
	function pierWakes(x,z) {
		if (!edges.size) return;
		if (piers && piers.rev === cityRev && dist2(x,z,piers.x,piers.z) < .16) {
			add(foamQuad,piers.data);
			return;
		}
		const data = [], seen = new Set();
		for (const e of nearEdges(x,z,.71)) {
			if (isCanal(e) || !e.form) continue;
			const st = e.len / e.n, mid = (x-e.a.x)*e.dx + (z-e.a.z)*e.dz;
			for (let i = Math.max(0,Math.ceil((mid-.71)/st)); i <= Math.min(e.n,(mid+.71)/st); i++) {
				const s = i*st, f = e.form[i], last = e.form[i-1];
				if (f !== ARCH && f !== TIMBER && last !== ARCH && last !== TIMBER) continue;
				if (e.g[i] >= WATER || e.cross?.some(c => Math.abs(s-c[0]) < c[3]*1.12)) continue;
				const X = e.a.x + s*e.dx, Z = e.a.z + s*e.dz;
				// End piers stand on sand in slow, shallow water.
				if (dist2(x,z,X,Z) > .71 || landCode(X,Z) > -1.6) continue;
				const node = i === 0 ? e.a : i === e.n ? e.b : null;
				if (node && seen.has(node)) continue;
				if (node) seen.add(node);
				const [u,v] = riverAt(X,Z), len = Math.hypot(u,v);
				if (len < .4) continue;
				const tip = (HW[e.kind]*2 + .001) * .61 * Math.sign(e.dx*v - e.dz*u);
				const birth = e.birth + Math.max(0,s - st*.5)/.9 - .3;
				data.push(X-e.dz*tip,Z+e.dx*tip,-1,st*100,birth,-1,u/len,v/len);
			}
		}
		piers = {x,z,rev:cityRev,data};
		add(foamQuad,data);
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
		for (let i = 0; i < 12; i++) {
			const a = i * 2.4, len = .58 + .45 * roll(), arc = (1.25 - len) * (.42 + roll() * .43), hue = roll();
			if ((i >= 3) !== detail) continue;
			const start = vertices.length / 8, steps = detail ? 3 : 2;
			for (let k = 0; k <= steps; k++) {
				const f = k / steps, spread = .024 + arc * f * f;
				for (const side of [-1, 1]) vertices.push(spread, len * f - .09 - .15 * arc * f ** 4, side * (.025 + .018 * f) * (1 - f ** 3), a, hue, f, detail ? 1 : 0, i);
				const n = start + 2 * k;
				if (k) indices.push(n - 2, n - 1, n);
				if (k && k < steps) indices.push(n, n - 1, n + 1);
			}
		}
		if (detail) {
			// Round brown spike, pale tip and a slim stalk sharing a single bending axis.
			const rings = [[-.06,.008],[.838,.007],[.842,.016],[.853,.019],[.948,.017],[.956,.014],[.961,.004],[1.014,.001]];
			for (let k = 0; k < rings.length; k++) {
				const [y, w] = rings[k], base = vertices.length / 8;
				for (let j = 0; j < 6; j++) {
					const a = j * Math.PI / 3, p = base + j, q = base + (j + 1) % 6;
					vertices.push(w, y, 0, a, .5, y, 2, k);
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
				vertices.push(Math.cos(a) * w, y + r * (roll() - .5) * .23, Math.sin(a) * w, 0, r, y, 3, k);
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
	bool sown = iInfo.x >= 2.0; // a farm's own plants stand on its painted ground
	vec3 base = vec3(p.x, WATER + iRoot.z * .001 - groundCurve(p), p.y);
	float d = distance(base,uCamPos), size = iRoot.w, seed = sown ? iInfo.x - 2.0 : iInfo.x, t = aLeaf.y, kind = aLeaf.z;
	float fade = 1.0-smoothstep(1.05,1.42,d);
	gl_Position = vec4(2,2,2,1);
	if (fade<=0.0 || !sown && clearBank(p)) return;
	vec3 pos;
	vRock = step(2.5,kind);
	float a = seed*77.0+aPoint.w;
	mat2 r = mat2(cos(a),sin(a),-sin(a),cos(a));
	if (kind==3.0){
		vec2 q = r*(aPoint.xz*vec2(1,.62+seed*.37)+vec2(.17,-.09)*t);
		pos.xz = q*size;
		pos.y = aPoint.y*iInfo.y;
		vN = vec3(q.x,t*1.12,q.y);
		vAlb = mix(vec3(.068,.064,.058),vec3(.24,.2,.15),fract(seed*4.6));
		fade *= 1.0-smoothstep(.5,1.3,d/size);
	}else{
		float detail = 1.0-smoothstep(.036,.078,d);
		vec2 axis = r[0];
		vN = vec3(axis.x,.15+t*aPoint.x,axis.y);
		pos.y = aPoint.y*size;
		if (kind< -1.5){
			vAlb = aLeaf.xyw;
			pos.xz = axis*aPoint.x*size;
		}else if (kind==2.0){
			if (seed>.39 || size<2.05) return;
			pos.xz = axis*aPoint.x+vec2(-.11,.05)*t;
			vAlb = aLeaf.w>5.5 ? vec3(.15,.106,.042) : aLeaf.w<1.5 ? vec3(.08,.115,.019) : seed<.05 ? vec3(.32,.26,.16) : vec3(.034,.021,.012);
		}else{
			float width = aPoint.z;
			if (sown && size<1.2) width *= .5;
			if(kind==0.0) width *= 1.0+5.0*(1.0-detail)+38.0*smoothstep(.08,.5,d);
			pos.xz = r*vec2(aPoint.x*size,width);
			vec3 green = mix(vec3(.011,.043,.008),vec3(.127,.173,.026),.8*fract(iInfo.y)+seed*.2);
			vAlb = mix(green,vec3(.29,.212,.074),iInfo.y<0.0 ? .8 : smoothstep(sown ? .93 : .72,.99,fract(seed*3.0+aLeaf.x)))*(.29+t*.91);
			if (sown) vAlb *= 1.45;
		}
		if (kind>.5) fade *= detail;
		if (iInfo.y>=1.0) fade *= 1.0-smoothstep(.1,.24,d);
		pos.xz += (.056*iInfo.zw + uWindDir.xz*(.021+.14*uWindAmt*gustAt(iRoot.xy,uTime)))*pos.y*min(kind< -1.5 ? .47 : 2.5,pos.y);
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
		float moss = smoothstep(.09,.62,m.x + .23 * grit.x + n.y * .57 - .19) * (1.0 - wet);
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

	// Use the composite's water intersection and the actual scene depth.
	// Distance along a grazing ray can be large even on barely wet sand.
	const wetDepth = `
uniform sampler2D uSceneDepth;
float submerged(float sd,vec3 rd){
	float t = raySphere2(uCamPos + vec3(0.0,Rg,0.0),rd,Rg+WATER).x;
	if (sd >= 6e4 || t <= 0.0 || t >= sd) discard;
	vec3 p = uCamPos+rd*sd;
	return smoothstep(.000055,.00036,WATER-p.y-groundCurve(p.xz));
}`;
	const wake = program(roots(1) + `
layout(location = 0) in vec2 aCorner;
uniform float uTime;
out vec2 vP;
out float vRadius, vForce;
void main(){
	vec2 p = iRoot.xy - uTerrOff;
	bool pier = iInfo.y < 0.0;
	if (!pier && clearBank(p)){ gl_Position = vec4(2.0,2.0,2.0,1.0); return; }
	vec2 d = iInfo.zw;
	// Only the part of the rock above water parts the current. Still shallows barely froth.
	vRadius = iInfo.y <= 0.0 ? iRoot.w : iRoot.w * mix(.51,1.0,smoothstep(.0,.85,1.0 + iRoot.z / iInfo.y));
	vForce = pier ? smoothstep(.02,.54,uTime-iInfo.x) : .065 + .935 * smoothstep(.0,.6,-iRoot.z) * smoothstep(.0,.22,iRoot.z + iInfo.y);
	vP = vec2(aCorner.y * 8.0 - 1.6,aCorner.x * 3.4);
	if (iInfo.y < -1.5){
		float t = fract(iRoot.z*.618+uTime*.12);
		p += d*t*.033;
		vForce = -sin(t*PI);
	}
	p += (d * vP.x + vec2(-d.y,d.x) * vP.y) * vRadius * .001;
	vW = vec3(p.x,WATER - groundCurve(p),p.y);
	gl_Position = uViewProj * vec4(vW,1.0);
}`, `#HEAD#
in vec3 vW;
in vec2 vP;
in float vRadius, vForce;
${wetDepth}
uniform float uTime;
out vec4 o;
void main(){
	float d = length(vW-uCamPos), px = max(fwidth(vP.y),fwidth(vP.x));
	float wet = submerged(texelFetch(uSceneDepth, ivec2(gl_FragCoord.xy),0).a,(vW-uCamPos)/d);
	if (wet<=0.0 || px>1.12) discard;
	float x = vP.x, trail = max(x,0.0), t = uTime*1.75/(.4+vRadius);
	vec2 q = vec2(x-t,vP.y);
	float ripple = noised(q*vec2(1.35,3.8)).x, curl = noised(q*vec2(.48,1.9)).x;
	float bits = noised(q*vec2(9.0,13.0)).x*(1.0-smoothstep(.03,.15,px));
	float edge = length(vec2(min(x,0.0),vP.y))-.82-trail*(.27+.07*curl)+.21*ripple+.12*bits;
	float rim = 1.0-smoothstep(.01,.23+px+.045*trail,abs(edge));
	float boil = 1.0-smoothstep(.38,2.45,length((vP-vec2(.64,0.0))*vec2(.76,1.24)));
	float lace = smoothstep(-.3,.72,.71*ripple+.9*bits+.48*curl);
	float opacity = (.045+.56*lace)*(rim+.87*boil)*(1.0-smoothstep(.1,5.9,x));
	if (vForce<.0) opacity = (.057+.56*lace)*(1.0-smoothstep(.0,1.0,length(vP*vec2(.42,1.5))));
	opacity *= wet*abs(vForce)*(1.0-smoothstep(.16,1.12,px))*(1.0-smoothstep(.29,.52,d/min(vRadius,1.0)));
	if (opacity < .001) discard;
	vec3 sunlight = uSunIllum * uSunBright * transmittanceToSun(vW + vec3(0.0,Rg,0.0),uSunDir) * cloudShadowAt(vW,-1.0) * terrainShadowAt(vW,.002);
	vec3 white = skyFill() + sunlight * max(.18,uSunDir.y) / PI;
	o = vec4(white,1.0) * saturate(opacity);
}`, "rockFoam");

	// A drifting leaf turns as the water carries it. Overlapping short journeys
	// fade at both ends so nothing teleports upstream or beaches itself.
	const litter = program(roots(1) + `
layout(location = 0) in vec2 aCorner;
uniform float uTime;
out vec2 vP;
flat out vec3 vLeaf;
void main(){
	float u = fract(iInfo.x + uTime * iRoot.z / 24.0);
	vec2 d = iInfo.zw, side = vec2(-d.y,d.x);
	float a = iInfo.y*18.0 + u*3.0 + .46*sin(uTime*1.32 + iInfo.x*75.0);
	vec2 p = iRoot.xy - uTerrOff + d * ((u-.5)*.024) + side * (.00038*sin(a + u*7.0));
	float alpha = smoothstep(.0,.12,min(u,1.0-u)) * (1.0-smoothstep(.08,.19,length(vec3(p-uCamPos.xz,WATER-uCamPos.y))));
	if (alpha < .001 || clearBank(p)){ gl_Position = vec4(2.0,2.0,2.0,1.0); return; }
	vP = vec2(aCorner.x,aCorner.y*2.0-1.0);
	vLeaf = vec3(iRoot.w,iInfo.y,alpha);
	p += mat2(cos(a),sin(a),-sin(a),cos(a)) * vP * vec2(1.04,.58) * abs(iRoot.w)*.001;
	vW = vec3(p.x,WATER-groundCurve(p),p.y);
	gl_Position = uViewProj*vec4(vW,1.0);
}`, `#HEAD#
in vec3 vW;
in vec2 vP;
flat in vec3 vLeaf;
${wetDepth}
out vec4 o;
void main(){
	float wet = submerged(texelFetch(uSceneDepth, ivec2(gl_FragCoord.xy),0).a,normalize(vW-uCamPos));
	float x = vP.x, y = vP.y + .1*sin(3.0*x), px = max(fwidth(x),fwidth(y));
	float edge = abs(y) - .82*(1.0-abs(x)*abs(x));
	vec3 alb = mix(vec3(.19,.067,.009),vec3(.49,.32,.039),vLeaf.y);
	alb *= .68 + .32*smoothstep(-.08,.08,y) + .31*(1.0-smoothstep(.0,.08,abs(y)));
	if (vLeaf.x < 0.0){
		edge = min(max(abs(y)-.086,abs(x)-.92),max(abs(y-x*.84)-.05,abs(x-.26)-.28));
		alb = vec3(.085,.039,.012);
	}
	float opacity = (1.0-smoothstep(-px*.53,px*.53,edge)) * vLeaf.z * wet;
	if (opacity < .005) discard;
	vec3 sun = uSunIllum * uSunBright * transmittanceToSun(vW+vec3(0.0,Rg,0.0),uSunDir)
		* cloudShadowAt(vW,-1.0) * terrainShadowAt(vW,.002);
	o = vec4(alb * (skyFill() + sun * max(.11,uSunDir.y)/PI),1.0) * opacity;
}`, "drift");

	// Each instance joins two surveyed cross sections. The same strips
	// draw the short cliffs and the winding bed farther up the valley.
	function channel() {
		const v = [], ix = [];
		for (const rock of [1,0]) {
			const across = rock ? 28 : 44;
			for (let k = 0; k <= across; k++) {
				const n = v.length/3;
				for (const row of [0,1]) v.push(2*k/across-1,row,rock);
				if (k) ix.push(n-2,n,n+1,n+1,n-1,n-2);
			}
		}
		const strip = vao([[new Float32Array(v),[3]], [null,[4,4,4,4,4]]],new Uint16Array(ix));
		strip.stride = 20;
		return strip;
	}
	const cascade = program(roots(1) + `
layout(location = 0) in vec3 aPoint;
layout(location = 3) in vec4 iLower;
layout(location = 4) in vec4 iUpper;
layout(location = 5) in vec4 iSpan;
uniform float uTime;
out vec4 vRun;
flat out vec3 vSite;
void main(){
	vec4 row = aPoint.y==0.0 ? iLower : iUpper;
	float rock = aPoint.z, f = row.w, t = max(-f,0.0);
	float h = iRoot.z, seed = iInfo.z*16.0, rapid = iInfo.w;
	float lip = h * mix(1.0,.24,rapid), flight = sqrt(2.0*lip/9.81);
	vec2 uphill = iInfo.xy, side = vec2(-uphill.y,uphill.x);
	float x = aPoint.x*mix(1.0,2.35,rock), a = abs(x);
	float dx = x*mix(iSpan.x,iSpan.y,aPoint.y);
	float z = row.z, y = row.y;
	float span = noised(vec2(dx*.44,seed+f*.4)).x;
	float bank = noised(vec2(row.x+dx,z-t*lip)*.43+seed).x;
	if (rock > .5){
		float wall = smoothstep(.74,1.1,a+.13*span);
		z -= .12 + wall*(bank+.91*span)*.62 + t*(h>45.0 ? -5.0 : .65);
		y -= .34 + (lip+1.7)*t;
		y += wall*(.64+.73*bank+.58*span+.08*min(lip,12.0)) + bank*.29;
		y -= smoothstep(1.08,2.26,a+.16*bank)*iSpan.z;
		y += smoothstep(.92,.96,f)*1.34 - smoothstep(.96,1.0,f)*iSpan.z;
	}else{
		y -= (lip+.46)*t*t;
		z -= t*(row.z*(.68+.32*t)+3.1+.67*sqrt(lip));
		z += (.45*span + t*flight*(span+.38*bank))*(1.0-smoothstep(.0,.12,f));
		y += .065*noised(vec2(dx,uTime*3.6+f*28.0)).x;
		y -= smoothstep(.92,1.0,f)*iSpan.z;
		dx += t*(.38*span+.14*bank);
	}
	vec2 p = iRoot.xy-uTerrOff + .001*(uphill*z + side*(row.x+dx));
	float fade = 1.0-smoothstep(1.08,1.42,length(vec3(p-uCamPos.xz,WATER-uCamPos.y)));
	vW = vec3(p.x,WATER-groundCurve(p)+.001*(y-(1.0-fade)*iSpan.w),p.y);
	vRun = vec4(x,f,y,dx + seed*5.0);
	vSite = vec3(rock,rapid,lip);
	gl_Position = uViewProj*vec4(vW,1.0);
}`, `#HEAD#
${BEDROCK}
uniform float uTime;
in vec3 vW;
in vec4 vRun;
flat in vec3 vSite;
layout(location = 0) out vec4 oC;
void main(){
	vec3 eye = uCamPos-vW, view = normalize(eye);
	float d = length(eye), px = d*uPix*1000.0, x = vRun.x, f = vRun.y, y = vRun.z, dx = vRun.w;
	vec3 n = normalize(cross(dFdx(vW),dFdy(vW)));
	if (dot(n,view)<0.0) n = -n;
	vec3 sun = uSunIllum*uSunBright*transmittanceToSun(vW+vec3(0.0,Rg,0.0),uSunDir)*cloudShadowAt(vW,-1.0)
		* cascadeShadow(vW,vec3(0.0,1.0,0.0),1.6,true);
	vec3 sky = skyFill(), col;
	if (vSite.x > .5){
		vec3 p = vec3((vW.x+uTerrOff.x)*1000.0,y,(vW.z+uTerrOff.y)*1000.0);
		vec3 stone = bedrock(p*2.75,n,px*2.75);
		if (vSite.z>45.0){
			float dip = vW.y*34.0+noised(p.xz*.0017).x*1.6;
			stone = vec3(.226,.139,.084)*(.89+.24*noised(vec2(dip,p.x*.0007)).x);
		}
		float moss = noised(p.xz*.65 + .17*y).x + .38*noised(p.xz*3.3 + y).x;
		float wet = 1.0 - smoothstep(.67,1.38,abs(x)+moss*.17);
		wet = max(wet,1.0-smoothstep(.1,.82,y));
		stone = mix(stone,vec3(.042,.067,.012),smoothstep(.0,.74,moss + .42*n.y)*.94);
		col = stone*(sky*.82 + sun*max(dot(n,uSunDir),0.0)/PI)*(.82-.57*wet);
		col += sun*wet*.035*pow(saturate(dot(reflect(-uSunDir,n),view)),32.0);
	}else{
		float drop = max(-f,0.0), s = max(0.0,f), flight = sqrt(2.0*vSite.z/9.81);
		float clock = uTime + s*18.0 - drop*flight, edge = 1.0-abs(x);
		float rolling = noised(vec2(dx*.84,clock*1.9)).x;
		float twist = dx + .17*rolling + .18*sin(dx*.62+clock*1.7);
		float vein = noised(vec2(twist*2.8,clock*3.1)).x;
		float fine = noised(vec2(twist*13.0,clock*11.0)).x * (1.0-smoothstep(.025,.13,px));
		float stream = noised(vec2(dx*.5,8.3+s*6.0-drop*flight*.5)).x + .18*vein;
		float spray = noised(vec2(twist*6.5,clock*6.0)).x;
		float gaps = stream+.18*rolling+.16*spray+.1*fine;
		if (edge+.09*gaps+.046*rolling < .054 || gaps < mix(-.85,-.43,smoothstep(.0,.36,drop))) discard;
		float ledge = smoothstep(.04,.48,1.0-abs(2.0*fract(4.0*s+.11)-1.0)) * vSite.y;
		float tumble = max(1.0-smoothstep(.0,.07,f),ledge*.88);
		float air = saturate(.12+.46*tumble+.16*drop+.28*vein+.25*rolling+.19*spray+.23*fine+.26*stream);
		vec3 top = vec3(.017,.078,.085)*(sky+sun*.17) + sky*.14;
		vec3 white = (sky*.68+sun*(.041+.17*abs(dot(n,uSunDir))))*vec3(.77,.89,.91);
		col = mix(top*(1.0-.82*drop),white,air*air);
		col += sun*.045*pow(saturate(dot(reflect(-uSunDir,normalize(n+vec3(vein*.3,0.0,rolling*.29))),view)),22.0);
	}
	oC = vec4(col,d);
}`,"cascades");

	// One surface patch for the pool. The rest face the eye and rise from
	// the impact in slow veils of mist or in short ballistic arcs.
	function sprayMesh() {
		const v = [], ix = [], rng = rand(867);
		for (let i = 0; i < 184; i++) {
			const n = i*4, a = rng(), b = rng(), c = rng(), e = rng();
			for (let k = 0; k < 4; k++) v.push((k%2)*2-1,(k>>1)*2-1,i===0 ? 0 : i<28 ? 1 : 2,0,a,b,c,e);
			ix.push(n,n+1,n+2,n+1,n+2,n+3);
		}
		return mesh(v,ix);
	}
	const spray = program(roots(2)+`
layout(location = 0) in vec4 aPoint;
layout(location = 1) in vec4 aRand;
uniform float uTime;
out vec2 vP;
flat out vec3 vMist;
void main(){
	float h = iRoot.z*mix(1.0,.24,iInfo.w), w = iRoot.w, radius = sqrt(h);
	vec2 up = iInfo.xy, side = vec2(-up.y,up.x);
	vec2 pool = iRoot.xy-uTerrOff - up * (.0031+.00067*radius);
	float d = length(vec3(pool-uCamPos.xz,WATER-uCamPos.y));
	vP = aPoint.xy;
	vW = vec3(pool.x,WATER-groundCurve(pool),pool.y);
	radius = min(radius,6.2);
	float opacity = 1.0-smoothstep(.66,1.13,d);
	if (aPoint.z < .5){
		vW.xz += .001*(vP.x*side*(w+radius*3.35) + vP.y*up*(6.7+radius*3.5));
	}else{
		bool mist = aPoint.z<1.5;
		float duration = mist ? 1.5+1.8*aRand.w : .41+.66*aRand.w;
		float age = fract(uTime/duration+aRand.x), t = age*duration;
		float y = mist ? radius*(.16+age*(.55+.55*aRand.y)) : 4.9*t*(duration-t);
		vec2 p = side*(aRand.y-.5)*w*1.92 + up*(aRand.z-.87)*t*3.8;
		if (mist) p += uWindDir.xz*t*.79;
		float size = mist ? radius*(.45+.78*age) : .016+.047*aRand.z;
		opacity *= sin(PI*age)*(mist ? .21 : .78)*(1.0-smoothstep(mist ? .29 : .03,mist ? .83 : .14,d));
		vW += .001*(vec3(p.x,y,p.y) + size*(uCamRight*vP.x + uCamUp*vP.y*(mist ? .85 : 1.82)));
	}
	vMist = vec3(aPoint.z,opacity,aRand.x);
	gl_Position = uViewProj*vec4(vW,1.0);
}`,`#HEAD#
in vec3 vW;
in vec2 vP;
flat in vec3 vMist;
uniform float uTime;
${wetDepth}
out vec4 o;
void main(){
	vec3 eye = uCamPos-vW;
	float sd = texelFetch(uSceneDepth, ivec2(gl_FragCoord.xy),0).a, gap = sd - length(eye);
	if (gap<=0.0 || vMist.y<.001) discard;
	vec3 sun = uSunIllum*uSunBright*transmittanceToSun(vW+vec3(0.0,Rg,0.0),uSunDir)*cloudShadowAt(vW,-1.0);
	sun *= cascadeShadow(vW,vec3(0.0,1.0,0.0),1.6,true);
	vec3 white = skyFill()*.78+sun*.115;
	float alpha = vMist.y;
	if (vMist.x < .5){
		vec2 q = vP*vec2(1.0,1.27);
		float r = length(vec2(max(abs(q.x)-.45,0.0)*1.7,q.y)), t = uTime;
		if (r>1.0) discard;
		vec2 uv = q*vec2(14.0,8.0);
		float noise = noised(uv + vec2(.16,-.6)*t).x, fine = noised(uv*4.0 + t*.41).x;
		float crest = .5+.5*sin(r*32.0-t*4.0+noise*2.4);
		float foam = smoothstep(.23,.96,.63-.96*r+.48*noise+.54*fine+.4*crest);
		alpha *= (1.0-smoothstep(.48,1.0,r)) * (.62+.34*foam);
		white = mix(vec3(.007,.049,.046)*(skyFill()+sun*.13),white,foam);
		alpha *= submerged(sd,-normalize(eye));
	}else{
		float m = dot(vP,vP);
		if (m>=1.0) discard;
		alpha *= (1.0-m)*(1.0-m) * smoothstep(.0,vMist.x<1.5 ? .002 : .00007,gap);
		if (vMist.x < 1.5){
			alpha *= 1.0+.58*noised(vP*3.8+vMist.z*15.0).x;
			// The droplets return sunlight to the observer in a cone of about 42 degrees.
			float theta = acos(clamp(dot(normalize(eye),uSunDir),-1.0,1.0));
			vec3 band = (theta-vec3(.741,.724,.704))/.016;
			white += exp(-band*band)*vec3(1.0,1.35,2.3)*(1.0-smoothstep(.25,.53,uSunDir.y))*(1.0-uNight)*dot(sun,vec3(.12));
		}
	}
	o = vec4(white,1.0)*alpha;
}`,"plungePool");

	const shelf = channel(), sprayCloud = sprayMesh();
	const cliffShadow = program(cascade.vs, FS_SHADOWDEPTH, "cliffShadow");
	// A feeder is a ribbon following the actual grade. Survey the ground
	// under both edges, then enforce a downhill path all the way to the lip.
	function* course(g) {
		const [x,z,h,w,nx,nz,seed,rapid] = g.site;
		const rng = rand(seed*1e7|0), blocks = [], herbs = [], trail = [], sections = [];
		const lip = rapid ? .24*h : h, back = g.back, length = g.length;
		const ground = (u,v) => 1000*(rawHeight(x+.001*(nx*v-nz*u),z+.001*(nz*v+nx*u))-WATER);
		function stone(u,v,y,r,t) {
			blocks.push(x+.001*(nx*v-nz*u),z+.001*(nz*v+nx*u),y,r,rng(),t,-nx,-nz);
		}
		function tuft(u,v,y,size) {
			for (let k = 0; k < 5; k++) {
				const a = u+(rng()-.5)*size, b = v+(rng()-.5)*size;
				herbs.push(x+.001*(nx*b-nz*a),z+.001*(nz*b+nx*a),y-.08,size*(.6+.65*rng()),rng(),rng()*.5,-nx*.25,-nz*.25);
			}
		}
		const impact = 3.1 + Math.sqrt(lip)*.67;
		const rows = [], steps = 80, down = lip>45 ? 51 : 22;
		for (let j = -down; j < 0; j++) {
			const t = -j/down;
			rows.push([0,lip,back,-t,w*(1+.18*t*t)]);
		}
		let y = lip;
		for (let j = 0; j <= steps; j++) {
			if (j%10 === 9) yield;
			const s = j/steps, v = back+s*length;
			const u = smoothstep(.02,.37,s)*(4.8*Math.sin(s*10+seed*12)+1.4*Math.sin(s*21+seed*7));
			const width = w*(1-.61*smoothstep(.0,.43,s)-.16*s+.084*Math.sin(24*s));
			const bed = Math.max(ground(u,v),ground(u-width,v),ground(u+width,v));
			const terrace = rapid ? .74*(1-smoothstep(.25,.75,s*6%1))*(1-smoothstep(.33,.69,s)) : 0;
			if (j) y = Math.max(y+.018,bed+1.08+terrace);
			rows.push([u,y,v,s,width]);
			if (j>0 && (h<45 || s>.11)) {
				for (const sign of [-1,1]) {
					const a = u+sign*(width*(1.04+rng()*.21)+.14);
					const r = .21+rng()**2*(s<.12 ? 1.88 : .85);
					stone(a,v,y-.32,r,r*(.55+.74*rng()));
					if (rng()<.78) tuft(a+sign*.37,v,y+.06,.66+rng()*.96);
					const b = a+sign*(1+rng()*4.5), soil = ground(b,v);
					if (rng()<.68) tuft(b,v,soil,.52+rng()*.74);
					else stone(b,v,soil-.09,r*.72,r*.49);
				}
				if (j%6===0 && rapid) stone(u+(rng()-.5)*width*1.6,v,y-.36,.61+rng(),.58+rng()*.43);
			}
		}
		for (let j = 1; j < rows.length; j++) {
			const a = rows[j-1], b = rows[j];
			sections.push(...g.site,...a.slice(0,4),...b.slice(0,4),a[4],b[4],h>45 ? 26 : Math.max(lip+2,5),y+8);
		}
		yield;
		// Embed blocks in the slope. Scatter shingle out to the water,
		// leaving the steepest cliffs exposed behind the falling sheet.
		for (let i = 0; i < 181; i++) {
			if (i%60===59) yield;
			const sign = i%2 ? 1 : -1, edge = rng()**1.55;
			const u = sign*(w*(.8+.47*rng())+edge*13), v = rng()*17-7;
			const soil = ground(u,v), radius = .1+rng()**2*(1-edge)*(h>45 ? 1.2 : 2.25);
			if (soil+radius<-.2) continue;
			stone(u,v,soil-.19*radius,radius,radius*(.44+.49*rng()));
			if (soil>-.13 && h<45 && rng()<.64) tuft(u,v,soil,.5+.87*rng());
		}
		const [fx,fz,speed] = riverAt(x,z);
		const px = x-nx*impact*.001, pz = z-nz*impact*.001;
		if (speed>.25) {
			const run = Math.hypot(fx,fz);
			for (let j=0; j<24; j++) {
				const off = -(rng()*.95+.1)*w*.001;
				trail.push(px+nx*off,pz+nz*off,seed+j,1.7+rng()*1.3,1.2+rng(),-2,fx/run,fz/run);
			}
		}
		g.sections = new Float32Array(sections);
		g.blocks = new Float32Array(blocks);
		g.herbs = new Float32Array(herbs);
		g.trail = new Float32Array(trail);
	}
	function ledge(g,d) {
		add(shelf,g.sections);
		add(sprayCloud,g.site);
		add(rocks,g.blocks);
		add(fronds,g.herbs);
		if (d<.56) add(foamQuad,g.trail);
	}


	// Paired leaflets on arching fronds, using the bank foliage shader.
	function fernMesh() {
		const v = [], ix = [];
		for (let j=0; j<5; j++) {
			const angle = j*2.4, length = .48+.1*j;
			for (let k=0; k<6; k++) {
				const t=k/6, base=v.length/8;
				for (const u of [t,t+.24]) {
					const y = length*(1.52*u-u*u)-.07;
					v.push(length*u*.72,y,0,angle,.36,u,-1,0);
				}
				for (const dir of [-1,1]) {
					v.push(length*(t+.21)*.72,length*(1.52*t-t*t),dir*(.119-.09*t),angle,.72,t+.13,-1,0);
				}
				ix.push(base,base+1,base+2,base+1,base,base+3);
			}
		}
		return mesh(v,ix);
	}
	// A curved trunk, branches and root toes share the same tapered tubes
	// as washed-up timber. Polar coordinates let the bank shader turn each
	// crown toward the river without a second lighting or shadow program.
	function shorePlant(type) {
		// A willow for further off: the same tree with a third of its sprays, three times as wide, and no twigs.
		const thin = type==="willowThin";
		const v = [], ix = [], rng = rand(735), bark = [.069,.044,.026];
		function point(x,y,z,color,light=1) {
			v.push(Math.hypot(x,z),y,0,Math.atan2(z,x),color[0]*light,color[1]*light,-2,color[2]*light);
			return v.length/8-1;
		}
		function stem(path,color=bark,N=6) {
			const [x,y,z] = path[0], end = path[path.length-1];
			const dx=end[0]-x, dz=end[2]-z, a=Math.atan2(dz,dx), b=Math.atan2(Math.hypot(dx,dz),end[1]-y);
			const c=Math.cos(a), s=Math.sin(a);
			for (let k=0;k<path.length;k++) {
				const [X,Y,Z,r] = path[k], base=v.length/8;
				for (let j=0;j<N;j++) {
					const u=Math.cos(j*6.283/N)*r, w=Math.sin(j*6.283/N)*r, h=u*Math.cos(b);
					const shade=.48+rng()*.79, M=thin ? 3 : N;
					if (thin && (N<6 || j%(N/3))) continue;
					const p=point(X+c*h-s*w,Y-u*Math.sin(b),Z+s*h+c*w,color,shade), q=base+(p-base+1)%M;
					if (k) ix.push(p-M,q-M,p,p,q-M,q);
				}
			}
		}
		if (type==="iris") {
			for (let k=0;k<4;k++) {
				const x=rng()*.45, z=rng()*.55, h=.74+.49*rng();
				stem([[0,0,0,.009],[x*.76,h*.73,z,.007],[x,h,z,.006]],[.09,.17,.011],4);
				for (let j=0;j<6;j++) {
					const a=j*2.4, c=Math.cos(a), s=Math.sin(a);
					const petal=(u,y,w)=>point(x+c*u-s*w,h+y,z+s*u+c*w,[.73,.46,.008]);
					const i=petal(0,0,0);
					petal(.046,.042,.029); petal(.046,.042,-.029); petal(.077,j%2 ? .109 : -.028,0);
					ix.push(i,i+1,i+2,i+1,i+2,i+3);
				}
			}
		} else if (type==="papyrus" || type==="papyrusClose") {
			// A tall triangular culm, bracts below the crown, then a loose
			// globe of threadlike rays. The two younger shoots stay lower.
			const near=type==="papyrusClose";
			for (const [x,h,z] of near ? [[-.091,.78,.076],[.065,.86,-.075],[.03,1,.016]] : [[.03,1,.016]]) {
				const fill=near && h===1;
				if (!fill) stem([[0,-.058,0,.008],[x*.35,h*.59,z*.32,.006],[x,h,z,.004]],[.09,.155,.019],3);
				const n=near ? 53 : 24;
				for(let j=0;j<n;j++) {
					const a=j*2.4+z*35+(fill ? .97 : 0), c=Math.cos(a), s=Math.sin(a);
					const bract=!fill && j<4, t=j/n;
					const r=(.072+.064*rng())*Math.sqrt(1-t*t), y=bract ? -.058 : .129*t-.022+.022*rng();
					const col=bract ? [.027,.088,.008] : [.058+rng()*.069,.116+rng()*.08,.014];
					const p=(u,v,w,color=col)=>point(x+c*u-s*w,h+v,z+s*u+c*w,color);
					const k=p(0,0,0), b=bract ? .009 : near ? .0019 : .003;
					const m=.56*y+.018*(1-t);
					p(.59*r,m,b); p(.59*r,m-.0016,-b); p(r,y,0);
					ix.push(k,k+1,k+2,k+1,k+2,k+3);
					if (!bract && j%2===0) {
						const straw=[.196+.14*rng(),.154+.084*rng(),.019];
						for (const side of [-1,1]) {
							const q=p(r+.01,y+.005,side*.006,straw);
							p(r+.006,y+.008,side*.004,straw);
							p(r+.019,y+.016*rng(),side*.016,straw);
							ix.push(k+3,q,q+1,q,q+1,q+2);
						}
					}
				}
			}
		} else if (type==="palm") {
			// Date palms: rings of old leaf bases on a slender leaning
			// trunk and a high crown of feathered, arching fronds.
			const trunk=[[0,-.56,0,.46]];
			for(let i=0;i<=22;i++) {
				const f=i/22, x=1.54*f*f, y=f*10.6;
				trunk.push([x,y,0,.223+.1*(1-f)**3],[x+.012,y+.115,0,.286+.035*f]);
			}
			stem(trunk,[.134,.083,.036],8);
			for (let j=0;j<29;j++) {
				const tier=j/29, a=j*2.4, c=Math.cos(a), s=Math.sin(a);
				const reach=(3.54+1.34*rng())*Math.sin(.8+2.14*tier);
				const lift=2.3+tier*3, sag=5.35-4.65*tier;
				const tint=j<4 ? [.21,.136,.038] : [.034+.052*tier,.081+.09*tier,.022+.035*tier];
				const p=(u,w,drop,l)=>point(1.55+c*reach*u-s*w,10.52+lift*u-sag*u*u-drop,s*reach*u+c*w,tint,l);
				for(let i=0;i<15;i++) {
					const t=i/15, b=(.46+.19*rng())*(1-t**3)*Math.min(1,t*7+.22);
					const k=p(t,0,0,.76);
					p(t+1/15,0,0,1.17);
					for (const d of [-1,1]) {
						const rise=.14+.28*rng(), l=.53+rng()*.49;
						const tip=p(t+.103,d*b,rise,l);
						p(t+.139,d*b*.93,rise*.85,l+.22);
						ix.push(k,k+1,tip,tip,k+1,tip+1);
					}
				}
			}
		} else if (type==="log") {
			stem([[-1.9,-.14,0,.02],[-1.45,.08,0,.16],[.4,.19,.11,.115],[1.55,.06,.18,.074],[1.68,.04,.18,.01]]);
			stem([[-1.4,.08,0,.106],[-1.9,.37,.14,.067],[-2.21,.43,.28,.009]]);
			stem([[.31,.18,.11,.081],[.75,.45,-.32,.047],[1.21,.54,-.54,.008]]);
		} else {
			// A low fork supports spreading limbs, with higher, shorter branches
			// filling the top. Bend the trunk and the lower limbs over the water.
			stem([[0,-.5,0,.8],[.28,1,0,.51],[.93,2.77,-.22,.4],[.82,4,.08,.33],[1.4,6.5,0,.17],[1.28,8.4,.12,.07]],bark,9);
			const fine = rand(829), detail = [], faces = [];
			const leaf = (x,y,z,color,l) => {
				detail.push(Math.hypot(x,z),y,0,Math.atan2(z,x),color[0]*l,color[1]*l,-2,color[2]*l);
				return detail.length/8-1;
			};
			for (let i=0;i<16;i++) {
				const a=i*2.4+.27*rng(), x=Math.cos(a), z=Math.sin(a), tier=i/15;
				if (i<9) stem([[.3,.84,0,.25],[x*.92,.17,z*.92,.19],[x*2.26,-.29,z*2.26,.021]]);
				const h=5.1+tier*4.5+rng()*1.37, w=(4.6+1.5*rng())*Math.sqrt(1-tier*tier);
				const X=1.78+x*w, Z=z*w, Y=2.24+tier*4.6;
				const base=.86+.52*Math.max(0,(Y-4)/2.5);
				stem([[base,Y,0,.24],[base+x*w*.46,Y+1.41,z*w*.54,.18],[1.42+x*w*.76,h-.53,z*w*.7,.105],[X,h,Z,.054]]);
				for (let k=0;k<6;k++) {
					const t=a+2.4*k, u=Math.cos(t), b=Math.sin(t), r=.54+1.53*rng();
					const U=X+u*r, V=Z+b*r, H=h+.32+rng()*1.62;
					stem([[X,h,Z,.054],[X+u*r*.58,H-.15,Z+b*r*.58,.037],[U,H,V,.019]],bark,4);
					const tint=[.064+rng()*.055,.114+rng()*.067,.029+rng()*.034];
					// Each spray arches out before it falls. Its individual,
					// lance-shaped leaves and finer twigs appear close to the eye.
					for (let l=0;l<6;l++) {
						const az=t+l*2.4, c=Math.cos(az), s=Math.sin(az);
						const reach=.66+rng()*1.37, drop=Math.min(H-.64,1.42+rng()*5.9);
						const at = f => {
							const d=reach*(1-Math.exp(-f*5)), bend=.19*Math.sin(9*f+az)*f;
							return [U+c*d-s*bend,H+.53*Math.sin(f*3.5)-drop*f*f,V+s*d+c*bend];
						};
						let prev;
						for (let j=0;j<=8;j++) {
							const f=j/8, [A,B,C]=at(f), width=(.076+.23*rng())*(1-.96*f*f);
							if (thin) {
								const lit=.79+.48*rng()-.29*f, dim=.36+.48*rng();
								if (j<7) { rng(); rng(); }
								if (l%3 || j%2) continue;
								const p=point(A-s*width*3,B,C+c*width*3,tint,lit);
								point(A+s*width*3,B-.09,C-c*width*3,tint,dim);
								if (j) ix.push(prev,prev+1,p,p,prev+1,p+1);
								prev=p;
								continue;
							}
							const p=point(A-s*width,B,C+c*width,tint,.79+.48*rng()-.29*f);
							point(A+s*width,B-.09,C-c*width,tint,.36+.48*rng());
							if (j) ix.push(prev,prev+1,p,p,prev+1,p+1);
							prev=p;
							if (j<7) {
								const d=(j%2 ? 1 : -1)*width*1.85;
								const tip=point(A+s*d+.12*c,B-.22-.59*rng(),C-c*d+.12*s,tint,.59+.65*rng());
								ix.push(p,p+1,tip);
							}
						}
						if (thin || l>2) continue;
						const strand=.54+fine()*1.33, side=fine()<.5 ? 1 : -1;
						for (let j=0;j<=14;j++) {
							const f=j/14, [A,B,C]=at(.25+f*.75), skew=side*(.04+.34*f);
							const px=A-s*skew, py=B-f*strand*.62, pz=C+c*skew;
							const p=leaf(px-.013*c,py,pz-.013*s,tint,.49);
							leaf(px+.013*c,py,pz+.013*s,tint,.88);
							if (j) faces.push(p-3,p-2,p,p,p-2,p+1);
							const d=(j%2 ? 1 : -1)*(.09+.18*fine());
							leaf(px-s*d,py-.16-.28*fine(),pz+c*d,tint,.92+fine()*.48);
							faces.push(p,p+1,p+2);
						}
					}
				}
			}
			const tree = mesh(v,ix);
			if (thin) return tree;
			tree.tips = mesh(detail,faces);
			return tree;
		}
		return mesh(v,ix);
	}
	const iris = shorePlant("iris"), logs = shorePlant("log"), willow = shorePlant("willow"), thin = shorePlant("willowThin");
	// The near willows again as thin ones, from the same list, for the wide shadow map.
	const thinNear = Object.assign(vao([[thin.bufs[0],[4,4]],[willow.bufs[1],[4,4]]]),{count:thin.count}); gl.bindVertexArray(thinNear.vao); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,thin.index); gl.bindVertexArray(null);
	// Keep the Nile geometry out of the initial Rome view.
	let palm, papyrus, shoots;
	const fronds = fernMesh();
	const quad = () => vao([[R.quad.bufs[0],[2]], [null,[4,4]]]);
	const fans = rushes(false), close = rushes(true), rocks = stones(), foamQuad = quad(), leaves = quad();
	const shade = program(solid.vs, FS_SHADOWDEPTH, "bankShadow");
	// Queue only the programs with visible instances. Keep banks live while
	// a first waterfall links on the driver's background thread.
	function linked(p) {
		if (!p.p) { buildProgram(p); return false; }
		if (!p.ready && programReady(p)) { finishProgram(p); p.ready = true; }
		return p.ready;
	}
	let previous, pending = [], active = [], dirty = true, live = false, revision = -1;
	function add(m, data) {
		const stride = m.stride || 8, end = m.n * stride + data.length;
		if (!m.data || m.data.length < end) {
			const buffer = new Float32Array(end * 2);
			if (m.data) buffer.set(m.data);
			m.data = buffer;
		}
		m.data.set(data, m.n * stride);
		m.n = end / stride;
	}
	function upload(m) {
		if (!m.n) return;
		gl.bindBuffer(gl.ARRAY_BUFFER,m.bufs[1]);
		gl.bufferData(gl.ARRAY_BUFFER,m.data,gl.DYNAMIC_DRAW,0,m.n * (m.stride || 8));
	}
	// Survey nearby banks first. Keep terrain samples and instance lists across frames.
	function collect(at) {
		const x = at.eye[0] + TOFF[0], z = at.eye[2] + TOFF[1], y = at.eye[1] - WATER, [dx,dy,dz] = at.fw;
		// Lists include 48 m of travel beyond the shader fades, plus the group radius.
		if (!previous || Math.hypot(previous.x-x, previous.y-y, previous.z-z) > .048 || previous.dx*dx + previous.dy*dy + previous.dz*dz < .997 || previous.tan !== at.tan * at.aspect) {
			previous = {x,y,z,dx,dy,dz,tan:at.tan * at.aspect};
			active = []; pending = []; dirty = true;
			const reach = Math.sqrt(Math.max(0,1.51 ** 2 - y*y)), spread = Math.hypot(at.tan,at.tan * at.aspect) + .23;
			for (let i = Math.floor((x-reach)/cell); i <= (x+reach)/cell; i++) for (let j = Math.floor((z-reach)/cell); j <= (z+reach)/cell; j++) {
				const u = (i+.5)*cell-x, v = (j+.5)*cell-z, depth = dx*u + dz*v - dy*y;
				if (depth < -.16 || u*u+v*v > (reach+.1)**2 || u*u+v*v+y*y-depth*depth > (.17 + Math.max(depth,0)*spread)**2) continue;
				const groups = tiles.get(i * 65536 + j);
				if (!groups || (groups[0]?.site && !groups[0].sections)) pending.push({i,j,d:u*u+v*v,groups});
				else if (groups.length) active.push(...groups);
			}
			pending.sort((a,b)=>b.d-a.d);
		}
		if (pending.length) {
			const until = performance.now()+.18;
			do {
				const task = pending.pop(), groups = task.groups ??= bank(task.i,task.j);
				// Fit a long source to its hill over several frames, nearest first.
				const g = groups[0];
				if (g?.site && !g.sections) {
					g.fit ??= course(g);
					if (!g.fit.next().done) { pending.push(task); continue; }
					g.fit = null;
				}
				if (groups.length) { active.push(...groups); dirty = true; }
			} while (pending.length && performance.now() < until);
		}
		const plain = P.quality === "Low", tall = S.H, rev = `${cityRev} ${plain} ${tall}`, full = Math.max(.25,Math.min(.9,.3*tall/828)); // the lowest quality draws fewer of a farm's plants
		if (!dirty && revision === rev) return;
		revision = rev;
		dirty = false;
		fans.n = close.n = rocks.n = foamQuad.n = leaves.n = shelf.n = sprayCloud.n = fronds.n = willow.n = thin.n = iris.n = logs.n = willow.tips.n = 0;
		if (palm) palm.n = papyrus.n = shoots.n = 0;
		if (y < .54) pierWakes(x,z);
		const sown = typeof farmPlants === "function" ? [...farmPlants(x,z,1.45)] : [];
		if (sown.includes(null)) dirty = true; // some plots are still being laid
		for (const g of [...active, ...sown]) {
			if (!g) continue;
			const d = Math.hypot(g.x-x,g.z-z,g.crop ? 0 : y);
			if (d > 1.51) continue;
			if (g.site) {
				if (openSite(g)) ledge(g,d);
			} else if (g.drift) {
				if (d < .34) add(leaves,g.drift);
			} else if (g.crop) {
				add(fans,plain && d > .22 ? g.half : g.items);
				if (d < (plain ? .1 : .3)) add(fans,g.fine);
				if (d < (plain ? .03 : .1)) { add(close,g.items); add(close,g.fine); }
				if (d < (plain ? .018 : .05)) { add(fans,g.thick); add(close,g.thick); }
				if (g.trees.length) add(d < full ? willow : thin,g.trees);
				if (g.umbels.length) {
					if (!palm) { palm=shorePlant("palm"); papyrus=shorePlant("papyrus"); shoots=shorePlant("papyrusClose"); palm.n=papyrus.n=shoots.n=0; }
					add(papyrus,g.umbels);
					if (d < .27) add(shoots,g.umbels);
				}
			} else if (g.reed) {
				add(fans,g.items);
				if (d < .32) add(fans,g.fine);
				if (!g.nile && d < .16) { add(close,g.items); add(close,g.fine); }
				if (d < .32 && g.iris.length) add(iris,g.iris);
				if (g.nile) {
					if (!palm) {
						palm=shorePlant("palm"); papyrus=shorePlant("papyrus"); shoots=shorePlant("papyrusClose");
						palm.n=papyrus.n=shoots.n=0;
					}
					if (g.trees.length) add(palm,g.trees);
					if (g.umbels.length) {
						add(papyrus,g.umbels);
						if (d<.27) {
							g.shoots ??= g.umbels.map((v,i) => i%8===5 ? 1+v : v);
							add(shoots,g.shoots);
						}
					}
				} else if (g.trees.length) {
					add(d < Math.max(full,.32) ? willow : thin,g.trees);
					if (d < .32) {
						// Use the bank pass's existing near-detail fade.
						g.tips ??= g.trees.map((v,i) => i%8 === 5 ? 1+v : v);
						add(willow.tips,g.tips);
					}
				}
				if (g.wood.length) add(logs,g.wood);
			} else for (const a of g.items) {
				if (d > 1.3 * a[3]+.08) continue;
				add(rocks,a);
				if (a[2] <= .02 && a[2]+a[5] > .02 && d < .56) add(foamQuad,a);
			}
		}
		for (const m of [fans, close, rocks, foamQuad, leaves, shelf, sprayCloud, fronds, iris, willow, willow.tips, thin, logs]) upload(m);
		thinNear.n = willow.n;
		if (palm) { upload(palm); upload(papyrus); upload(shoots); }
	}
	function prepare(at) {
		live = false;
		if (at.eye[1] > WATER + 1.46) return;
		const loading = pending.length;
		collect(at);
		let refresh = loading && !pending.length;
		if (fans.n || rocks.n) {
			linked(solid);
			if (!shade.ready && linked(shade)) refresh = true;
		}
		if (foamQuad.n) linked(wake);
		if (leaves.n) linked(litter);
		if (shelf.n) {
			linked(cascade);
			if (!cliffShadow.ready && linked(cliffShadow)) refresh = true;
			linked(spray);
		}
		if (refresh) shadowKeys[0] = shadowKeys[1] = null;
		live = true;
	}
	// The list is sent up to the last plant that can show. A willow is the tallest, at under 20 m.
	function reaching(S, m) {
		const a = (m === thinNear ? willow : m).data;
		if (!a) return m.n;
		for (let i = m.n - 1; i >= 0; i--) { const x = a[i*8] - TOFF[0], z = a[i*8+1] - TOFF[1]; if (ballSeen(S, x, WATER + a[i*8+2] * .001 + .008 - curv(x,z), z, .03)) return i + 1; }
		return 0;
	}
	function draw(vp, prog = solid, wide) {
		const cliff = prog===shade ? cliffShadow : cascade;
		if (live && shelf.n && cliff.ready) {
			use(cliff,{uViewProj:vp});
			gl.bindVertexArray(shelf.vao);
			gl.drawElementsInstanced(gl.TRIANGLES,shelf.count,gl.UNSIGNED_SHORT,0,shelf.n);
		}
		if (!live || !prog.ready || (!fans.n && !rocks.n)) return;
		use(prog,{ uViewProj:vp, uWindAmt:.25 + P.wind/22 });
		const S = sides(vp).slice(0, prog===shade ? 4 : 5);
		for (const m of [rocks, logs, wide ? thinNear : willow, wide ? null : willow.tips, thin, palm, papyrus, shoots, close, fans, fronds, iris]) if (m?.n) {
			gl.bindVertexArray(m.vao);
			const n = reaching(S, m);
			if (n) gl.drawElementsInstanced(gl.TRIANGLES,m.count,gl.UNSIGNED_SHORT,0,n);
		}
	}
	function foam(vp) {
		if (!live || (!foamQuad.n && !leaves.n && !shelf.n)) return;
		gl.enable(gl.BLEND);
		gl.blendFuncSeparate(gl.ONE,gl.ONE_MINUS_SRC_ALPHA,gl.ZERO,gl.ONE);
		for (const [prog, m] of [[wake,foamQuad],[litter,leaves]]) if (m.n && prog.ready) {
			use(prog,{uViewProj:vp, uSceneDepth:R.tDepth});
			gl.bindVertexArray(m.vao);
			gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,m.n);
		}
		if (shelf.n && cascade.ready && spray.ready) {
			use(spray,{uViewProj:vp,uSceneDepth:R.tDepth});
			gl.bindVertexArray(sprayCloud.vao);
			gl.drawElementsInstanced(gl.TRIANGLES,sprayCloud.count,gl.UNSIGNED_SHORT,0,sprayCloud.n);
		}
		gl.disable(gl.BLEND);
	}
	return { prepare, draw, shadow: (vp, wide) => draw(vp, shade, wide), foam, reeds, waterfall };
})();
