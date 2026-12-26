import { scene } from './scene.js';

scene((gl,pass) => {
  // The outer layers turn in opposite directions and lock back together every quarter turn.
  pass(`
    out vec3 local;
    vec3 normal;
    out vec3 tint;
    out float rim;
    const vec2 quad[6]=vec2[6](vec2(-1,-1),vec2(1,-1),vec2(1,1),vec2(1,1),vec2(-1,1),vec2(-1,-1));
    void main(){
      int face=gl_VertexID/6;
      float side=face%2==0 ? -1. : 1.;
      vec3 v=vec3(quad[gl_VertexID%6],side);
      local=face<2?v:face<4?v.zxy:v.yzx;
      normal=face<2?vec3(0,0,side):face<4?vec3(side,0,0):vec3(0,side,0);
      int i=gl_InstanceID;
      float t=time*.54;
      vec3 p;
      if(i<27){
        vec3 cell=vec3(i%3,(i/3)%3,i/9)-1.;
        float phase=t*.52;
        float turn=smoothstep(.06,.91,fract(phase));
        float gap=pow(sin(turn*3.14159),2.);
        float beat=sin(t*1.4+cell.y*.6+cell.x*.5);
        p=.085*local+cell*(.19+(.014*beat+.077)*gap);
        float twist=cell.y*1.5707963*turn;
        p.xz=rotate(twist)*p.xz;
        normal.xz=rotate(twist)*normal.xz;
        float yaw=.57+t*.37+mouse.x*1.06;
        float tilt=.49+.14*sin(t*.7)-mouse.y*.55;
        p.xz=rotate(yaw)*p.xz;
        normal.xz=rotate(yaw)*normal.xz;
        p.yz=rotate(tilt)*p.yz;
        normal.yz=rotate(tilt)*normal.yz;
        p.xy*=min(.965,aspect*1.07)*3.9/(3.9-p.z);
        p.y+=.222+.024*sin(t*2.);
        p.z+=.5;
        float q=dot(normal,normalize(vec3(-.55,.86,.45)));
        float sweep=pow(.5+.5*cos((p.x+p.y)*7.-time*1.7),5.);
        tint=vec3(.058,.35,.55)*(.04+.34*max(0.,q)+.16*sweep);
        rim=.5+.26*q+.43*sweep;
      } else {
        // Perspective columns rise into two banks, with a wave traveling out from the center.
        int n=i-27;
        vec2 cell=vec2(n%104,n/104)-vec2(51.5,20.);
        float radius=length(cell);
        float wave=sin(radius*.49-time*1.6);
        float crest=sin(cell.x*.21+cell.y*.22+t)+cos(cell.x*.11-cell.y*.39-t);
        float bank=smoothstep(3.,21.,abs(cell.x));
        float height=bank*(.24+.122*crest+.095*wave+.052*hash(float(n)));
        p=vec3(cell.x*.061,-.25+height,cell.y*.061)+vec3(.029,.19,.029)*local;
        p.y-=.19;
        p.xz=rotate(.09*sin(t*.38)+mouse.x*.19)*p.xz;
        p.yz=rotate(.24-mouse.y*.12)*p.yz;
        p.xy*=3.2/(3.9-p.z);
        float fade=bank*smoothstep(0.,8.,float(n/104))*smoothstep(-.52,-.03,p.y);
        float ray=pow(max(0.,wave),8.);
        tint=vec3(.026,.21,.34)*(.32+.32*crest+.24*ray+.25*normal.y)*fade;
        rim=(.09+.21*ray+.12*height)*fade;
        p.z=p.z*.22-.55;
        p.x*=min(1.,aspect*.86);
      }
      gl_Position=vec4(p.x/aspect,p.y,-p.z*.85,1.);
    }`,`
    in vec3 local;
    in vec3 tint;
    in float rim;
    void main() {
      vec3 v=abs(local);
      float edge=1.-max(min(v.x,v.y),min(max(v.x,v.y),v.z));
      float aa=max(fwidth(edge),.0001);
      float wire=1.-smoothstep(0.,max(.032,aa*1.14),edge);
      float light=wire+.39*exp(-edge*7.);
      vec3 ice=mix(vec3(.08,.62,1.),vec3(.94,.99,1.),smoothstep(.55,1.25,rim*light));
      color=vec4(vec3(.0235)+max(tint,vec3(0.))+ice*light*rim,1.);
    }`,()=>{
    gl.enable(gl.DEPTH_TEST);
    gl.drawArraysInstanced(gl.TRIANGLES,0,36,27+104*40);
    gl.disable(gl.DEPTH_TEST);
  });
  pass(`
    out float brightness;
    void main(){
      float i=float(gl_VertexID);
      float a=hash(i+35.);
      vec2 p=vec2(hash(i*1.86)*2.-1.,fract(hash(i+98.)+time*.024*a)*1.4-.38);
      p+=mouse*a*.07;
      float h=smoothstep(-.3,.2,p.y)*(1.-smoothstep(.48,.89,p.y));
      brightness=h*(.16+.72*pow(a,4.))*(.6+.4*sin(i+time));
      gl_PointSize=density*(1.+3.*pow(hash(i+87.),6.));
      gl_Position=vec4(p,0.,1.);
    }`,`
    in float brightness;
    void main(){color=vec4(vec3(.39,.79,1.)*brightness,1.);}
    `,()=>{
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.ONE,gl.ONE);
      gl.drawArrays(gl.POINTS,0,1600);
      gl.disable(gl.BLEND);
    });
});
