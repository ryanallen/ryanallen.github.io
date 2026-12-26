import { scene } from './scene.js';

scene((gl,pass) => {
  // Each frame travels around the same three-dimensional figure eight.
  const path = `
    vec3 ribbon(float u, float v) {
      float t=time*.24;
      float bend=sin(t+u*2.)*.13;
      vec3 p=vec3(1.16*cos(u), (.35+.05*cos(t))*sin(2.*u)+bend*.42, .46*sin(u));
      vec2 across=normalize(vec2(-.76*cos(2.*u),-1.16*sin(u)));
      float twist=1.12*sin(2.*u-t*.8+.8)+.32;
      p+=vec3(across*cos(twist),sin(twist))*.135*v;
      p.xz=rotate(.32*sin(t*.72)+mouse.x*.72)*p.xz;
      p.yz=rotate(.16+.14*sin(t)+mouse.y*.32)*p.yz;
      p.xy=rotate(.038+.05*cos(t*.77))*p.xy;
      p.xy*=min(.86,aspect*.67)*3.9/(3.9-p.z);
      p.y+=.225;
      p.x/=aspect;
      return p;
    }
  `;
  pass(path+`
    out vec2 uv;
    out float depth;
    void main(){
      float u=float(gl_VertexID/2)/960.;
      float v=float(gl_VertexID%2)*2.-1.;
      vec3 p=ribbon(u*tau,v);
      uv=vec2(u,v);
      depth=p.z;
      gl_Position=vec4(p.xy,0.,1.);
    }`,`
    in vec2 uv;
    in float depth;
    float line(float d,float w){
      return 1.-smoothstep(w,w+max(.001,fwidth(d)),abs(d));
    }
    void main(){
      float a=uv.x*tau, b=abs(uv.y);
      float u=uv.x*32.-time*.92;
      float frame=abs(fract(u)-.5);
      float sprocket=abs(fract(u*6.)-.5);
      float holes=(1.-smoothstep(.18,.29,sprocket))*line(b-.82,.046);
      float edge=line(b-.976,.007)+line(b-.666,.003)*.65;
      float arc=sin(a*3.-time*.53+uv.y*.57);
      float light=.21+.79*pow(abs(arc),5.);
      float thin=.5+.5*cos(uv.y*101.+a*13.-time*2.);
      float strand=pow(thin,5.)*(1.-smoothstep(.04,.17,fwidth(uv.y)));
      float gate=line(frame-.493,.002)*step(b,.666);
      float beam=pow(.5+.5*cos(a-time*.49+uv.y*.16),55.);
      float amount=(.068+.15*strand+.14*gate+.23*pow(b,5.))*(1.-holes)
                    +.65*holes+edge+beam*(.22+.5*strand);
      float exposure=amount*(.4+light*1.3+beam)*(.8+depth*.65);
      vec3 gold=mix(vec3(1.,.46,.14),vec3(1.,.88,.68),light*.8+beam*.2);
      color=vec4(gold*exposure,1.);
    }`,()=>{
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE,gl.ONE);
    gl.drawArrays(gl.TRIANGLE_STRIP,0,1922);
  });
  pass(path+`
    out vec3 tint;
    void main(){
      float i=float(gl_VertexID);
      float seed=hash(i+22.), r=hash(i+678.), b=hash(i*1.37);
      float u=seed*tau+time*(.12+r*.05);
      float spread=pow(b,4.);
      vec3 p=ribbon(u,sign(r-.5)*(1.+spread*2.+.05*sin(i)));
      float light=pow(.5+.5*cos(3.*u-time*.62),3.);
      float lum=(.14+.44*light)*(.9+p.z*.5)*(1.-spread)*(.4+hash(i+61.));
      if(i<2400.){
        p.xy=vec2(seed*2.-1.,r*1.6-.48)+mouse*.065*b;
        p.y+=.035*sin(time*.5+i);
        lum=.33*b*b*(.72+.28*sin(i+time))*smoothstep(-.47,.04,p.y);
      }
      gl_PointSize=density*(.85+pow(hash(i+71.),5.)*2.);
      tint=vec3(1.,.71,.41)*lum;
      gl_Position=vec4(p.xy,0.,1.);
    }`,`
    in vec3 tint;
    void main(){
      float d=length(gl_PointCoord-.5);
      color=vec4(tint*(1.-smoothstep(.0,.5,d)),1.);
    }`,()=>gl.drawArrays(gl.POINTS,0,25600));
});
