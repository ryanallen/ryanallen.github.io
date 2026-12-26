// A shared clock keeps the projection, pointer and motion controls in sync.
export function scene(build) {
  const canvas = document.querySelector('canvas');
  const hero = canvas.closest('.hero');
  const button = hero.querySelector('button');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const gl = canvas.getContext('webgl2', { alpha: false, antialias: true });
  if (!gl) return;
  const common = `#version 300 es
    precision highp float;
    uniform float time, aspect, density;
    uniform vec2 mouse;
    const float tau = 6.2831853;
    float hash(float x) { return fract(sin(x*12.783)*4375.5453); }
    mat2 rotate(float a) { return mat2(cos(a),sin(a),-sin(a),cos(a)); }
  `;
  const programs = [];
  function shader(type, source) {
    const s = gl.createShader(type);
    gl.shaderSource(s, common + source);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s));
    return s;
  }
  function pass(vertex, fragment, draw) {
    const program = gl.createProgram();
    gl.attachShader(program,shader(gl.VERTEX_SHADER,vertex));
    gl.attachShader(program,shader(gl.FRAGMENT_SHADER, 'out vec4 color;\n'+fragment));
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
    const [clock, ratio, pixel, pointer] = ['time','aspect','density','mouse'].map(k=>gl.getUniformLocation(program,k));
    programs.push(() => {
      gl.useProgram(program);
      gl.uniform1f(clock, time);
      gl.uniform1f(ratio, canvas.width / canvas.height);
      gl.uniform1f(pixel, canvas.width / canvas.clientWidth);
      gl.uniform2f(pointer,x,y);
      draw();
    });
  }
  let time = 0, last, raf, visible = true, paused = reduced.matches;
  let x = 0, y = 0, tx = 0, ty = 0;
  try {
    build(gl,pass);
  } catch (error) {
    console.warn('Using still artwork',error);
    return;
  }
  gl.clearColor(6/255,6/255,6/255,1);
  function render(now) {
    const dt = last ? Math.min(.06,(now-last)/1000) : 0;
    last = now;
    if (!paused) {
      time += dt;
      const step = 1 - Math.exp(-dt*4);
      x += (tx-x)*step;
      y += (ty-y)*step;
    }
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    for (const draw of programs) draw();
    canvas.classList.add('ready');
    if (visible && !paused && !document.hidden) raf = requestAnimationFrame(render);
  }
  function sync() {
    cancelAnimationFrame(raf);
    if (gl.isContextLost()) return;
    last = 0;
    button.classList.toggle('paused',paused);
    button.setAttribute('aria-label',paused ? 'Play animation' : 'Pause animation');
    if (visible && !document.hidden) raf = requestAnimationFrame(render);
  }
  new ResizeObserver(() => {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    const dpr = Math.min(devicePixelRatio,2,Math.sqrt(2300000/(w*h)));
    canvas.width = Math.round(w*dpr);
    canvas.height = Math.round(h*dpr);
    gl.viewport(0,0,canvas.width,canvas.height);
    sync();
  }).observe(canvas);
  new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; sync(); }).observe(hero);
  document.addEventListener('visibilitychange',sync);
  hero.addEventListener('pointermove',e => {
    const rect = hero.getBoundingClientRect();
    tx = (e.clientX-rect.left)/rect.width - .5;
    ty = .5 - (e.clientY-rect.top)/rect.height;
  });
  hero.addEventListener('pointerleave',() => { tx = ty = 0; });
  button.onclick = () => { paused = !paused; sync(); };
  reduced.onchange = () => { paused = reduced.matches; sync(); };
  button.hidden = false;
  canvas.addEventListener('webglcontextlost', () => {
    cancelAnimationFrame(raf);
    canvas.classList.remove('ready');
    button.hidden = true;
  });
}
