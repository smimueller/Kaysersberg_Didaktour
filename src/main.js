
import * as THREE from 'three';
import {mergeGeometries} from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import KKDATA from './kaykit.json';
import KKPNG from './kaykit.png';
{
const $=id=>document.getElementById(id);
const isTouch=matchMedia('(pointer: coarse)').matches||('ontouchstart' in window&&navigator.maxTouchPoints>0);
if(isTouch){$('keysDesk').hidden=true;$('keysTouch').hidden=false}
const setLoad=t=>{$('load').textContent=t};

/* ---------- Zufall, Gelände ---------- */
let seed=1500;
const rnd=()=>{seed|=0;seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const R=(a,b)=>a+(b-a)*rnd();
const pick=a=>a[Math.floor(rnd()*a.length)];
const sstep=(a,b,x)=>{const t=Math.min(1,Math.max(0,(x-a)/(b-a)));return t*t*(3-2*t)};
const riverZ=x=>41+3*Math.sin(x*0.018+0.6);
const CASTLE={x:10,z:-114};
function groundH(x,z){
 let h=0;
 const n=sstep(-56,-74,z);
 if(n>0){
  const c=34*Math.exp(-((x-CASTLE.x)**2+(z-CASTLE.z)**2)/(2*30*30));
  const side=Math.min(42,(-z-58)*0.32)+3*Math.sin(x*0.05)+2*Math.sin(x*0.13+z*0.07);
  h+=n*Math.max(c,side*0.75);
 }
 const s=sstep(92,122,z);
 if(s>0)h+=s*(Math.min(40,(z-92)*0.35)+2*Math.sin(x*0.07));
 const d=Math.abs(z-riverZ(x));
 h-=2.4*(1-sstep(4.5,7.5,d));
 return h;
}
const BR={x:-55,zc:riverZ(-55),half:9};
const onBridge=(x,z)=>Math.abs(x-BR.x)<2.5&&Math.abs(z-BR.zc)<BR.half;
const bridgeY=z=>0.35+0.9*(1-((z-BR.zc)/BR.half)**2);
const floorH=(x,z)=>onBridge(x,z)?Math.max(groundH(x,z),bridgeY(z)):groundH(x,z);

/* ---------- Renderer ---------- */
const canvas=$('c');
let renderer;
try{renderer=new THREE.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'})}
catch(e){setLoad('');$('load').insertAdjacentHTML('afterend','<p style="margin:10px 0 0;color:#b3262f;font-weight:700">Diese Ansicht erlaubt keine 3D-Grafik (WebGL). Bitte öffne die Datei kaysersberg.html direkt im Browser (Chrome, Edge, Firefox oder Safari).</p>');throw e}
renderer.setPixelRatio(Math.min(devicePixelRatio,isTouch?1.25:1.5));
renderer.setSize(innerWidth,innerHeight);
renderer.outputColorSpace=THREE.SRGBColorSpace;
renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.15;
const scene=new THREE.Scene();
scene.fog=new THREE.FogExp2(0x3d4768,0.0095);
const camera=new THREE.PerspectiveCamera(70,innerWidth/innerHeight,0.1,1500);
camera.rotation.order='YXZ';
addEventListener('resize',()=>{camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();renderer.setSize(innerWidth,innerHeight)});

/* ---------- Texturen ---------- */
function ctex(w,h,draw,rep=true){const c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d');draw(x,w,h);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;if(rep){t.wrapS=t.wrapT=THREE.RepeatWrapping}t.anisotropy=4;return t}
function noise(x,w,h,n,a,col){x.fillStyle=col;for(let i=0;i<n;i++){x.globalAlpha=a*rnd();x.fillRect(rnd()*w,rnd()*h,1+rnd()*2,1+rnd()*2)}x.globalAlpha=1}
const BEAM='#4a3324';
function fachwerk(col,mode){ // mode: 'c' Farbe, 'L' leuchtend, 'D' dunkel
 return ctex(256,192,(x,w,h)=>{
  if(mode==='c'){x.fillStyle=col;x.fillRect(0,0,w,h);noise(x,w,h,900,.12,'#000');noise(x,w,h,500,.18,'#fff')}else{x.fillStyle='#000';x.fillRect(0,0,w,h)}
  const glass=mode==='c'?'#2b3150':mode==='L'?'#ffb253':'#140c04';
  x.fillStyle=glass;x.fillRect(94,72,68,58);
  if(mode==='L'){const g=x.createRadialGradient(128,100,4,128,100,46);g.addColorStop(0,'#ffe2a6');g.addColorStop(1,'#e0862e');x.fillStyle=g;x.fillRect(94,72,68,58)}
  const bc=mode==='c'?BEAM:'#000';x.fillStyle=bc;x.strokeStyle=bc;
  x.fillRect(0,0,13,h);x.fillRect(w-13,0,13,h);x.fillRect(0,0,w,12);x.fillRect(0,h-13,w,13);
  x.fillRect(0,62,w,10);x.fillRect(0,130,w,9);x.fillRect(86,62,8,77);x.fillRect(162,62,8,77);
  x.fillRect(125,72,6,58);x.fillRect(94,98,68,5);
  x.lineWidth=10;x.lineCap='butt';
  [[13,179,62,139],[243,179,194,139],[13,12,58,62],[243,12,198,62],[94,139,162,179],[162,139,94,179]].forEach(([a,b,c,d])=>{x.beginPath();x.moveTo(a,b);x.lineTo(c,d);x.stroke()});
 });
}
function erdgeschoss(col,mode){
 return ctex(256,204,(x,w,h)=>{
  if(mode==='c'){x.fillStyle=col;x.fillRect(0,0,w,h);noise(x,w,h,1400,.15,'#000');x.fillStyle='#8f877c';x.fillRect(0,h-26,w,26);noise(x,w,26,300,.3,'#000')}else{x.fillStyle='#000';x.fillRect(0,0,w,h)}
  x.fillStyle=mode==='c'?'#6d6458':'#000';x.fillRect(96,58,64,72);
  x.fillStyle=mode==='c'?'#2b3150':mode==='L'?'#ffae4c':'#120a03';x.fillRect(104,66,48,58);
  x.fillStyle=mode==='c'?'#3b2a1e':'#000';x.fillRect(126,66,5,58);x.fillRect(104,92,48,4);
 });
}
const roofTex=ctex(256,256,(x,w,h)=>{
 x.fillStyle='#7a3628';x.fillRect(0,0,w,h);
 for(let y=0;y<h;y+=14){x.fillStyle='#5a241a';x.fillRect(0,y,w,3);for(let i=(y/14%2)*10;i<w;i+=20){x.fillRect(i,y,2,14)}}
 noise(x,w,h,1200,.2,'#000');
 x.fillStyle='#eef3f9';x.beginPath();x.moveTo(0,0);x.lineTo(w,0);
 for(let i=w;i>=0;i-=8)x.lineTo(i,150+Math.sin(i*0.09)*14+rnd()*10);x.closePath();x.fill();
 noise(x,w,160,900,.25,'#b9c6da');
});
const slateTex=ctex(128,256,(x,w,h)=>{x.fillStyle='#3a4150';x.fillRect(0,0,w,h);for(let y=0;y<h;y+=10){x.fillStyle='#2b313d';x.fillRect(0,y,w,2)}x.fillStyle='#e6edf6';x.beginPath();x.moveTo(0,0);x.lineTo(w,0);for(let i=w;i>=0;i-=6)x.lineTo(i,120+Math.sin(i*.2)*12+rnd()*12);x.fill();noise(x,w,h,500,.25,'#9fb0c8')});
function stoneTex(base,j){return ctex(256,256,(x,w,h)=>{x.fillStyle='#6f675e';x.fillRect(0,0,w,h);for(let y=0;y<h;y+=32){let i=-(rnd()*40);while(i<w){const bw=40+rnd()*44;const c=new THREE.Color(base);c.offsetHSL(0,0,(rnd()-.5)*j);x.fillStyle='#'+c.getHexString();x.fillRect(i+2,y+2,bw-3,28);i+=bw}}noise(x,w,h,2500,.15,'#000');x.fillStyle='rgba(236,242,250,.85)';for(let y=0;y<h;y+=32){x.fillRect(0,y+1,w,3)}})}
const wallStone=stoneTex('#a9a094',.14),sandStone=stoneTex('#b98676',.12);
const snowTex=ctex(256,256,(x,w,h)=>{x.fillStyle='#e8eef6';x.fillRect(0,0,w,h);noise(x,w,h,3000,.18,'#9fb2cc');noise(x,w,h,1500,.5,'#fff')});
const streetTex=ctex(256,256,(x,w,h)=>{x.fillStyle='#c9ced8';x.fillRect(0,0,w,h);for(let i=0;i<260;i++){x.fillStyle=`rgba(${110+rnd()*30|0},${100+rnd()*25|0},${92+rnd()*20|0},${.25+rnd()*.35})`;x.beginPath();x.ellipse(rnd()*w,rnd()*h,6+rnd()*6,5+rnd()*4,rnd()*3,0,7);x.fill()}noise(x,w,h,2000,.5,'#f3f6fb');x.fillStyle='rgba(120,105,95,.18)';x.fillRect(w*.28,0,w*.12,h);x.fillRect(w*.6,0,w*.12,h)});
const cobbleTex=ctex(256,256,(x,w,h)=>{x.fillStyle='#b9b4ad';x.fillRect(0,0,w,h);for(let y=0;y<h;y+=16)for(let i=(y/16%2)*8;i<w;i+=16){const v=120+rnd()*50|0;x.fillStyle=`rgb(${v},${v-6},${v-12})`;x.beginPath();x.ellipse(i+8,y+8,7,6.5,0,0,7);x.fill()}noise(x,w,h,2600,.55,'#f2f5fa')});
const glowTex=ctex(128,128,(x,w,h)=>{const g=x.createRadialGradient(64,64,0,64,64,64);g.addColorStop(0,'rgba(255,214,150,1)');g.addColorStop(.25,'rgba(255,170,80,.55)');g.addColorStop(1,'rgba(255,140,40,0)');x.fillStyle=g;x.fillRect(0,0,w,h)},false);
const flakeTex=ctex(32,32,(x)=>{const g=x.createRadialGradient(16,16,0,16,16,16);g.addColorStop(0,'rgba(255,255,255,1)');g.addColorStop(1,'rgba(255,255,255,0)');x.fillStyle=g;x.fillRect(0,0,32,32)},false);
const smokeTex=ctex(64,64,(x)=>{const g=x.createRadialGradient(32,32,0,32,32,32);g.addColorStop(0,'rgba(200,205,215,.8)');g.addColorStop(1,'rgba(200,205,215,0)');x.fillStyle=g;x.fillRect(0,0,64,64)},false);
const doorTex=ctex(64,128,(x,w,h)=>{x.fillStyle='#4b2f1e';x.fillRect(0,0,w,h);x.fillStyle='#3a2416';for(let i=0;i<w;i+=13)x.fillRect(i,0,2,h);x.fillStyle='#22160d';x.fillRect(0,30,w,5);x.fillRect(0,96,w,5);x.fillStyle='#9a9a9a';x.fillRect(44,64,6,6)},false);

/* ---------- Materialien ---------- */
const lam=o=>new THREE.MeshLambertMaterial(o);
const WARM=new THREE.Color(1,.78,.5);
const COLS=['#e7c47a','#d9958c','#a5bccd','#bccb92','#efe7d6','#e2aa6e'];
const MAT={};
COLS.forEach((c,i)=>{const map=fachwerk(c,'c');MAT['u'+i+'L']=lam({map,emissive:WARM,emissiveMap:fachwerk(c,'L'),side:THREE.DoubleSide});MAT['u'+i+'D']=lam({map,emissive:WARM,emissiveMap:fachwerk(c,'D'),side:THREE.DoubleSide})});
['#d8d0c3','#c7b9a4'].forEach((c,i)=>{const map=erdgeschoss(c,'c');MAT['g'+i+'L']=lam({map,emissive:WARM,emissiveMap:erdgeschoss(c,'L')});MAT['g'+i+'D']=lam({map,emissive:WARM,emissiveMap:erdgeschoss(c,'D')})});
MAT.roof=lam({map:roofTex,side:THREE.DoubleSide});
MAT.slate=lam({map:slateTex,side:THREE.DoubleSide});
MAT.stone=lam({map:wallStone});
MAT.sand=lam({map:sandStone});
MAT.door=lam({map:doorTex});
MAT.wood=lam({color:0x5a3e2b});
MAT.iron=lam({color:0x23232a});
MAT.ice=lam({color:0xdbe6f2});
const colMat={};const cm=c=>colMat[c]??=lam({color:c});

/* ---------- Geometrie-Helfer ---------- */
const TILE=3.6,tiles=l=>Math.max(1,Math.round(l/TILE));
const BUCK={};
function addGeo(key,geo,m){geo=geo.index?geo.toNonIndexed():geo;if(m)geo.applyMatrix4(m);(BUCK[key]??=[]).push(geo)}
function boxUV(w,h,d,vScale=1){const g=new THREE.BoxGeometry(w,h,d);const uv=g.attributes.uv;const nu=[tiles(d),tiles(d),tiles(w),tiles(w),tiles(w),tiles(w)],nv=[vScale,vScale,tiles(d),tiles(d),vScale,vScale];for(let f=0;f<6;f++)for(let k=0;k<4;k++){const i=f*4+k;uv.setXY(i,uv.getX(i)*nu[f],uv.getY(i)*nv[f])}return g}
function poly(pts,uvs){const g=new THREE.BufferGeometry();const p=[],u=[];const tri=[];for(let i=1;i<pts.length-1;i++)tri.push(0,i,i+1);tri.forEach(i=>{p.push(...pts[i]);u.push(...uvs[i])});g.setAttribute('position',new THREE.Float32BufferAttribute(p,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(u,2));g.computeVertexNormals();return g}
const mtx=(x,y,z,a=0,s=1)=>new THREE.Matrix4().compose(new THREE.Vector3(x,y,z),new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0,1,0),a),new THREE.Vector3(s,s,s));
const tr=(g,x,y,z)=>g.translate(x,y,z);
function gableRoof(W,D,yTop,m,wallKey,pitch=1.24){
 const rh=W/2*pitch,eo=.55,ez=.45,ye=yTop-eo*pitch,n=(D+2*ez)/3;
 for(const s of[-1,1]){addGeo('roof',poly([[s*(W/2+eo),ye,-D/2-ez],[s*(W/2+eo),ye,D/2+ez],[0,yTop+rh,D/2+ez],[0,yTop+rh,-D/2-ez]],[[0,0],[n,0],[n,1],[0,1]]),m)}
 const tw=tiles(W);
 for(const s of[-1,1]){const z=s*D/2;const P=[[-W/2,yTop,z],[W/2,yTop,z],[0,yTop+rh,z]];addGeo(wallKey,poly(s>0?P:[P[1],P[0],P[2]],(s>0?P:[P[1],P[0],P[2]]).map(q=>[(q[0]+W/2)/W*tw,(q[1]-yTop)/2.8])),m)}
 return rh;
}

const PLACE={};function PL(n,x,z,a,s,y){(PLACE[n]??=[]).push([x,y??floorH(x,z),z,a,s])}
/* ---------- Kollision ---------- */
const BOX=[],CIRC=[];
function addBox(x,z,a,hx,hz){BOX.push({x,z,a,c:Math.cos(a),s:Math.sin(a),hx,hz,r:Math.hypot(hx,hz)})}
function resolve(p,r){
 for(const b of BOX){const dx=p.x-b.x,dz=p.z-b.z;if(Math.abs(dx)>b.r+r||Math.abs(dz)>b.r+r)continue;
  let lx=dx*b.c-dz*b.s,lz=dx*b.s+dz*b.c;const cx=Math.max(-b.hx,Math.min(b.hx,lx)),cz=Math.max(-b.hz,Math.min(b.hz,lz));
  let ex=lx-cx,ez=lz-cz,d=Math.hypot(ex,ez);
  if(d<r){if(d>1e-4){lx=cx+ex/d*r;lz=cz+ez/d*r}else{const px=b.hx-Math.abs(lx),pz=b.hz-Math.abs(lz);if(px<pz)lx=Math.sign(lx||1)*(b.hx+r);else lz=Math.sign(lz||1)*(b.hz+r)}
   p.x=b.x+lx*b.c+lz*b.s;p.z=b.z-lx*b.s+lz*b.c}}
 for(const c of CIRC){const dx=p.x-c.x,dz=p.z-c.z,d=Math.hypot(dx,dz),m=c.r+r;if(d<m&&d>1e-4){p.x=c.x+dx/d*m;p.z=c.z+dz/d*m}}
}
function corners(o){const c=Math.cos(o.a),s=Math.sin(o.a);return[[-1,-1],[1,-1],[1,1],[-1,1]].map(([i,j])=>{const lx=i*o.hx,lz=j*o.hz;return[o.x+lx*c+lz*s,o.z-lx*s+lz*c]})}
function obbHit(a,b){const A=corners(a),B=corners(b);for(const o of[a,b]){const c=Math.cos(o.a),s=Math.sin(o.a);for(const ax of[[c,-s],[s,c]]){let a1=1e9,a2=-1e9,b1=1e9,b2=-1e9;for(const p of A){const v=p[0]*ax[0]+p[1]*ax[1];a1=Math.min(a1,v);a2=Math.max(a2,v)}for(const p of B){const v=p[0]*ax[0]+p[1]*ax[1];b1=Math.min(b1,v);b2=Math.max(b2,v)}if(a2<=b1||b2<=a1)return false}}return true}

let HEMI,MOONL;
/* ---------- Himmel, Licht ---------- */
{
 const sky=new THREE.Mesh(new THREE.SphereGeometry(1000,32,16),new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,fog:false,uniforms:{},
  vertexShader:'varying vec3 v;void main(){v=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader:'varying vec3 v;void main(){float y=v.y;vec3 top=vec3(.05,.08,.18),mid=vec3(.20,.25,.42),hor=vec3(.47,.42,.52);vec3 c=mix(hor,mid,smoothstep(0.,.18,y));c=mix(c,top,smoothstep(.18,.7,y));if(y<0.)c=vec3(.2,.24,.36);gl_FragColor=vec4(c,1.);}'}));
 scene.add(sky);
 const sp=[];for(let i=0;i<500;i++){const u=rnd()*Math.PI*2,y=.12+rnd()*.88,r=Math.sqrt(1-y*y);sp.push(Math.cos(u)*r*900,y*900,Math.sin(u)*r*900)}
 const sg=new THREE.BufferGeometry();sg.setAttribute('position',new THREE.Float32BufferAttribute(sp,3));
 scene.add(new THREE.Points(sg,new THREE.PointsMaterial({size:1.6,sizeAttenuation:false,color:0xdfe6ff,transparent:true,opacity:.75,fog:false})));
 const moon=new THREE.Sprite(new THREE.SpriteMaterial({map:ctex(128,128,(x)=>{const g=x.createRadialGradient(64,64,10,64,64,64);g.addColorStop(0,'rgba(245,248,255,1)');g.addColorStop(.28,'rgba(230,238,255,.95)');g.addColorStop(.32,'rgba(180,200,255,.25)');g.addColorStop(1,'rgba(150,170,255,0)');x.fillStyle=g;x.fillRect(0,0,128,128)},false),fog:false,depthWrite:false}));
 moon.position.set(-380,330,-560);moon.scale.set(110,110,1);scene.add(moon);
 // Vogesen-Silhouette
 const ring=[],idx=[];const N=96;for(let i=0;i<=N;i++){const a=i/N*Math.PI*2,r=520;const h=45+38*Math.sin(a*3+1)+22*Math.sin(a*7)+12*Math.sin(a*17);ring.push(Math.cos(a)*r,-20,Math.sin(a)*r,Math.cos(a)*r,h,Math.sin(a)*r)}
 for(let i=0;i<N;i++){const k=i*2;idx.push(k,k+2,k+1,k+1,k+2,k+3)}
 const rg=new THREE.BufferGeometry();rg.setAttribute('position',new THREE.Float32BufferAttribute(ring,3));rg.setIndex(idx);
 scene.add(new THREE.Mesh(rg,new THREE.MeshBasicMaterial({color:0x27304d,side:THREE.DoubleSide,fog:false})));
 HEMI=new THREE.HemisphereLight(0x9aaee0,0x3b3650,1.25);scene.add(HEMI);
 MOONL=new THREE.DirectionalLight(0xb8c8f0,.55);MOONL.position.set(-380,330,-560);scene.add(MOONL);
}

/* ---------- Gelände & Fluss ---------- */
{
 const S=520,N=200,g=new THREE.PlaneGeometry(S,S,N,N);g.rotateX(-Math.PI/2);
 const p=g.attributes.position,col=[];
 for(let i=0;i<p.count;i++){const x=p.getX(i),z=p.getZ(i),h=groundH(x,z);p.setY(i,h);const t=Math.min(1,Math.max(0,h/40));const c=new THREE.Color().setRGB(.92-.08*t,.95-.06*t,1);if(h<-1.2)c.setRGB(.55,.6,.7);col.push(c.r,c.g,c.b)}
 g.setAttribute('color',new THREE.Float32BufferAttribute(col,3));g.computeVertexNormals();
 const uv=g.attributes.uv;for(let i=0;i<uv.count;i++)uv.setXY(i,uv.getX(i)*70,uv.getY(i)*70);
 scene.add(new THREE.Mesh(g,lam({map:snowTex,vertexColors:true})));
 const ribbon=(off,w,y,mat)=>{const pos=[],ix=[];let k=0;for(let x=-260;x<=260;x+=4){const z=riverZ(x)+off;pos.push(x,y,z-w/2,x,y,z+w/2);if(x>-260){ix.push(k-2,k,k-1,k-1,k,k+1)}k+=2}const gg=new THREE.BufferGeometry();gg.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));gg.setIndex(ix);gg.computeVertexNormals();scene.add(new THREE.Mesh(gg,mat))};
 ribbon(0,13,-1.15,new THREE.MeshStandardMaterial({color:0x1b2638,roughness:.18,metalness:.1}));
 const iceM=lam({color:0xd6e2f0,transparent:true,opacity:.92});
 ribbon(-5.2,2.6,-1.05,iceM);ribbon(5.2,2.6,-1.05,iceM);
}

/* ---------- Straßen ---------- */
const STREETS=[
 {n:'Hauptstraße',w:6,p:[[-175,14],[-86,12],[-55,13],[-20,11],[20,8]]},
 {n:'Hauptstraße',w:6,p:[[46,9],[92,9],[178,6]]},
 {n:'Brückengasse',w:5,p:[[-55,13],[-55,BR.zc-9]]},
 {n:'Burgweg',w:4,p:[[20,-13],[16,-35],[16,-56],[15,-70],[26,-84],[14,-96],[10,-102]],f:1},
 {n:'Winzergasse',w:4.5,p:[[16,-31],[88,-33]]},
 {n:'Obere Gasse',w:4.5,p:[[-83,-27],[16,-31]]},
 {n:'Schmiedgasse',w:4,p:[[-70,12],[-70,-27]]},
 {n:'Mittelgasse',w:4,p:[[-20,11],[-21,-29]]},
 {n:'Vorstadtgasse',w:5,p:[[-55,BR.zc+9],[-55,88],[-58,160]],f:1},
 {n:'Oberhofgasse',w:4.5,p:[[-90,64],[-26,64]]},
];
function distSeg(px,pz,a,b){const dx=b[0]-a[0],dz=b[1]-a[1],l=dx*dx+dz*dz;let t=((px-a[0])*dx+(pz-a[1])*dz)/l;t=Math.max(0,Math.min(1,t));return Math.hypot(px-a[0]-t*dx,pz-a[1]-t*dz)}
function streetClear(x,z,m=0.3){for(const s of STREETS)for(let i=0;i<s.p.length-1;i++)if(distSeg(x,z,s.p[i],s.p[i+1])<s.w/2+m)return false;return true}
{
 for(const s of STREETS){const pts=[];for(let i=0;i<s.p.length-1;i++){const a=s.p[i],b=s.p[i+1],L=Math.hypot(b[0]-a[0],b[1]-a[1]),n=Math.ceil(L/2);for(let k=0;k<n;k++)pts.push([a[0]+(b[0]-a[0])*k/n,a[1]+(b[1]-a[1])*k/n])}pts.push(s.p.at(-1));
  const pos=[],uv=[],ix=[];let v=0;
  pts.forEach((p,i)=>{const q=pts[Math.min(i+1,pts.length-1)],o=pts[Math.max(i-1,0)];let dx=q[0]-o[0],dz=q[1]-o[1];const l=Math.hypot(dx,dz)||1;dx/=l;dz/=l;const nx=-dz,nz=dx;
   for(const sd of[-1,1]){const x=p[0]+nx*sd*s.w/2,z=p[1]+nz*sd*s.w/2;const y=(s.f?groundH(x,z):Math.max(0,groundH(x,z)))+0.05;pos.push(x,y,z);uv.push((sd+1)/2*s.w/4,v/4)}
   if(i>0){const k=i*2;ix.push(k-2,k,k-1,k-1,k,k+1)}if(i<pts.length-1)v+=Math.hypot(pts[i+1][0]-p[0],pts[i+1][1]-p[1])});
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));g.setIndex(ix);g.computeVertexNormals();
  const m=new THREE.Mesh(g,lam({map:streetTex,polygonOffset:true,polygonOffsetFactor:-2}));scene.add(m)}
 const mk=new THREE.Mesh(new THREE.PlaneGeometry(28,35),lam({map:cobbleTex,polygonOffset:true,polygonOffsetFactor:-3}));
 mk.material.map=cobbleTex.clone();mk.material.map.repeat.set(7,9);mk.material.map.needsUpdate=true;
 mk.rotation.x=-Math.PI/2;mk.position.set(33,0.06,3.5);scene.add(mk);
}

/* ---------- Leuchten ---------- */
const GLOWS=[],LAMPPOS=[];
function glow(x,y,z,s=2.2){const sp=new THREE.Sprite(new THREE.SpriteMaterial({map:glowTex,blending:THREE.AdditiveBlending,depthWrite:false,transparent:true}));sp.position.set(x,y,z);sp.scale.set(s,s,1);scene.add(sp);GLOWS.push(sp);return sp}
function lamp(x,y,z,noPost){if(!noPost)LAMPPOS.push([x,z]);glow(x,y+(noPost?0:3.1),z,2.4)}
const PLIGHTS=[];
function plight(x,y,z,col=0xffa654,int=14,dist=22){const l=new THREE.PointLight(col,int,dist,1.6);l.position.set(x,y,z);scene.add(l);PLIGHTS.push({l,base:int,ph:rnd()*9});return l}

/* ---------- Stadtmauer, Tore, Türme ---------- */
const WALLS=[];// für Karte: Liste von Linien
const GATES=[{n:'Obertor',x:-86,z:12},{n:'Untertor',x:91.4,z:9},{n:'Burgtor',x:16,z:-56},{n:'Brückentor',x:-55,z:riverZ(-55)-6.5},{n:'Brückentor Süd',x:-55,z:riverZ(-55)+6.5},{n:'Vorstadttor',x:-55,z:88}];
const MERLONS=[];
function wallSeg(a,b){const dx=b[0]-a[0],dz=b[1]-a[1],L=Math.hypot(dx,dz);if(L<0.5)return;const ang=Math.atan2(dx,dz);const cx=(a[0]+b[0])/2,cz=(a[1]+b[1])/2;
 const base=Math.min(groundH(a[0],a[1]),groundH(b[0],b[1]),0)-1.5,top=7;const h=top-base;
 const g=new THREE.BoxGeometry(1.6,h,L);const uv=g.attributes.uv;for(let i=0;i<uv.count;i++)uv.setXY(i,uv.getX(i)*(i<8?L/4:i>=16?.4:.4),uv.getY(i)*h/4);
 addGeo('stone',g,mtx(cx,base+h/2,cz,ang));addBox(cx,cz,ang,0.8,L/2);
 for(let t=0.8;t<L-0.4;t+=1.7){MERLONS.push([a[0]+dx*t/L,top+0.5,a[1]+dz*t/L,ang])}
 WALLS.push([a,b])}
function wallLine(pts,gates){for(let i=0;i<pts.length-1;i++){let segs=[[pts[i],pts[i+1]]];for(const g of gates){const out=[];for(const[a,b]of segs){const dx=b[0]-a[0],dz=b[1]-a[1],L=Math.hypot(dx,dz);const t=((g.x-a[0])*dx+(g.z-a[1])*dz)/L;const d=distSeg(g.x,g.z,a,b);if(d<1.6&&t>0&&t<L){const u=Math.max(0,t-3.6),v=Math.min(L,t+3.6);out.push([a,[a[0]+dx*u/L,a[1]+dz*u/L]],[[a[0]+dx*v/L,a[1]+dz*v/L],b])}else out.push([a,b])}segs=out}segs.forEach(([a,b])=>wallSeg(a,b))}}
function roundTower(x,z,r=3.4,h=12){const b=Math.min(groundH(x,z),0)-1;const g=new THREE.CylinderGeometry(r,r*1.05,h-b,14);const uv=g.attributes.uv;for(let i=0;i<uv.count;i++)uv.setXY(i,uv.getX(i)*5,uv.getY(i)*(h-b)/4);addGeo('stone',g,mtx(x,b+(h-b)/2,z));addGeo('slate',new THREE.ConeGeometry(r+0.7,r*1.8,14),mtx(x,h+r*0.9,z));CIRC.push({x,z,r})}
function gateTower(g,ang,label){const W=4.4,P=2.6,D=7,H=13;const c=Math.cos(ang),s=Math.sin(ang);
 for(const sd of[-1,1]){const lx=sd*(W/2+P/2);const x=g.x+lx*c,z=g.z-lx*s;const geo=boxUV(P,H+2,D,(H+2)/4);addGeo('stone',geo,mtx(x,H/2-1,z,ang));addBox(x,z,ang,P/2,D/2)}
 const lin=boxUV(W,H-4.8,D,2);addGeo('stone',lin,mtx(g.x,4.8+(H-4.8)/2,g.z,ang));
 const roof=new THREE.ConeGeometry((W+2*P)*0.78,6,4);roof.rotateY(Math.PI/4);addGeo('slate',roof,mtx(g.x,H+3,g.z,ang));
 lamp(g.x+(W/2+P+0.3)*c*0,3.6,g.z,true);
}
{
 const north=[[-86,riverZ(-86)-6.5],[-86,-56],[90,-56],[92,riverZ(92)-6.5]];
 for(let x=92;x>=-86;x-=8){north.push([Math.max(x,-86),riverZ(Math.max(x,-86))-6.5])}
 north.push([-86,riverZ(-86)-6.5]);
 const south=[[-92,riverZ(-92)+6.5],[-92,88],[-24,88],[-24,riverZ(-24)+6.5]];
 for(let x=-24;x>=-92;x-=8)south.push([Math.max(x,-92),riverZ(Math.max(x,-92))+6.5]);
 wallLine(north,GATES);wallLine(south,GATES);
 [[-86,-56],[90,-56],[-86,riverZ(-86)-6.5],[92,riverZ(92)-6.5],[-30,-56],[50,-56],[-86,-22],[91,-24],[-92,88],[-24,88],[-92,riverZ(-92)+6.5],[-24,riverZ(-24)+6.5]].forEach(([x,z],i)=>roundTower(x,z,i===4?3.8:3.3,i===4?15:12));
 const ga={Obertor:Math.PI/2,Untertor:Math.PI/2,Burgtor:0,'Brückentor':0,'Brückentor Süd':0,Vorstadttor:0};
 GATES.forEach(g=>gateTower(g,ga[g.n]+(g.n==='Untertor'?0.02:0),g.n));
}

/* ---------- Häuser ---------- */
const HOUSES=[],CHIMNEYS=[],SIGNS=[],FORCESMOKE=[];
function house(H){
 const {x,z,a,w,d}=H;const fl=H.fl??(rnd()<.55?2:1);const ci=H.ci??Math.floor(rnd()*COLS.length);const lit=H.lit??(rnd()<.72);
 const m=mtx(x,0,z,a);const gk='g'+(H.gi??Math.floor(rnd()*2))+(lit?'L':'D');const uk='u'+ci+(rnd()<.8||lit?'L':'D');
 addGeo(gk,tr(boxUV(w,3.2,d),0,1.6,0),m);
 let y=3.2,cw=w,cd=d;
 for(let f=0;f<fl;f++){cw+=.5;cd+=.3;addGeo(f===fl-1?uk:'u'+ci+(rnd()<.6?'L':'D'),tr(boxUV(cw,2.8,cd),0,y+1.4,0),m);y+=2.8}
 const rh=gableRoof(cw,cd,y,m,uk,H.pitch??1.24);
 const n=tiles(w),dx=-w/2+w/(2*n);
 addGeo('door',tr(new THREE.BoxGeometry(1.2,2.3,.14),dx,1.15,d/2+.04),m);
 const chx=cw*.22,chy=y+rh*.55,chz=-cd*.15;addGeo('stone',tr(boxUV(.75,2.6,.75,.6),chx,chy,chz),m);
 const cp=new THREE.Vector3(chx,chy+1.3,chz).applyMatrix4(m);CHIMNEYS.push(cp);
 addBox(x,z,a,w/2,d/2);
 HOUSES.push({x,z,a,hx:w/2,hz:d/2,q:H.q});
 return {m,y,rh,w,d,front:d/2,doorX:dx};
}
// Zunftzeichen & Schilder
function iconTex(kind){return ctex(256,256,(x)=>{
 x.fillStyle='#d9a63c';x.beginPath();x.arc(128,128,124,0,7);x.fill();x.fillStyle='#f6e9c8';x.beginPath();x.arc(128,128,106,0,7);x.fill();
 x.strokeStyle='#2b2018';x.fillStyle='#2b2018';x.lineWidth=16;x.lineCap='round';x.lineJoin='round';
 if(kind==='brezel'){x.strokeStyle='#8a4b1e';x.lineWidth=20;x.beginPath();x.moveTo(70,180);x.bezierCurveTo(10,120,60,50,120,80);x.bezierCurveTo(150,100,110,170,128,190);x.bezierCurveTo(146,170,106,100,136,80);x.bezierCurveTo(196,50,246,120,186,180);x.stroke();x.beginPath();x.moveTo(70,180);x.lineTo(150,150);x.moveTo(186,180);x.lineTo(106,150);x.stroke()}
 if(kind==='schmiede'){x.lineWidth=22;x.beginPath();x.arc(128,140,52,Math.PI*0.1,Math.PI*0.9,true);x.stroke();x.fillRect(80,52,96,20);x.fillRect(118,52,20,40)}
 if(kind==='traube'){x.fillStyle='#5d2a5e';[[128,90],[104,104],[152,104],[116,128],[140,128],[92,128],[164,128],[104,152],[152,152],[128,152],[116,176],[140,176],[128,198]].forEach(([a,b])=>{x.beginPath();x.arc(a,b,15,0,7);x.fill()});x.fillStyle='#4f7a2a';x.beginPath();x.ellipse(160,64,30,16,-.5,0,7);x.fill();x.strokeStyle='#4f3a20';x.lineWidth=8;x.beginPath();x.moveTo(128,76);x.lineTo(136,52);x.stroke()}
 if(kind==='fass'){x.fillStyle='#8a5a2e';x.beginPath();x.ellipse(128,128,58,76,0,0,7);x.fill();x.fillStyle='#2b2018';[78,118,170].forEach(y=>x.fillRect(74,y,108,10));x.lineWidth=6;x.strokeStyle='#5c3a1c';x.beginPath();x.moveTo(110,56);x.lineTo(104,200);x.moveTo(146,56);x.lineTo(152,200);x.stroke()}
 if(kind==='gerber'){x.fillStyle='#9a6a3c';x.beginPath();x.moveTo(84,60);x.lineTo(110,78);x.lineTo(146,78);x.lineTo(172,60);x.lineTo(176,104);x.lineTo(200,128);x.lineTo(170,150);x.lineTo(176,196);x.lineTo(146,178);x.lineTo(110,178);x.lineTo(80,196);x.lineTo(86,150);x.lineTo(56,128);x.lineTo(80,104);x.closePath();x.fill()}
 if(kind==='faerber'){[['#b3262f',72],['#2f4fa0',112],['#d6a12a',152]].forEach(([c,xx])=>{x.fillStyle=c;x.fillRect(xx,64,32,130)});x.fillRect(60,54,136,12)}
 if(kind==='waage'){x.lineWidth=10;x.beginPath();x.moveTo(128,50);x.lineTo(128,200);x.moveTo(60,82);x.lineTo(196,82);x.moveTo(96,200);x.lineTo(160,200);x.stroke();x.lineWidth=6;x.beginPath();x.moveTo(70,82);x.lineTo(50,140);x.moveTo(70,82);x.lineTo(90,140);x.moveTo(186,82);x.lineTo(166,140);x.moveTo(186,82);x.lineTo(206,140);x.stroke();x.beginPath();x.arc(70,140,26,0,Math.PI);x.fill();x.beginPath();x.arc(186,140,26,0,Math.PI);x.fill()}
},false)}
function guildSign(info,kind){const {m,front,w}=info;const g=new THREE.Group();
 const arm=new THREE.Mesh(new THREE.BoxGeometry(.08,.08,1.5),MAT.iron);arm.position.set(0,0,.75);g.add(arm);
 const disc=new THREE.Mesh(new THREE.CircleGeometry(.6,28),new THREE.MeshLambertMaterial({map:iconTex(kind),side:THREE.DoubleSide,emissive:0x3a2a14}));disc.position.set(0,-.72,1.15);disc.rotation.y=Math.PI/2;g.add(disc);
 g.position.set(w/2-.6,4.2,front+.05);g.applyMatrix4(m);scene.add(g)}
function plaque(info,text,yy=2.75){const {m,front,doorX}=info;const t=ctex(512,128,(x,w,h)=>{x.fillStyle='#3d2817';x.fillRect(0,0,w,h);x.strokeStyle='#c99a4c';x.lineWidth=6;x.strokeRect(8,8,w-16,h-16);x.fillStyle='#f3e3bf';x.font='700 54px Alegreya, Georgia, serif';x.textAlign='center';x.textBaseline='middle';x.fillText(text,w/2,h/2+3)},false);
 const p=new THREE.Mesh(new THREE.PlaneGeometry(2.4,.6),new THREE.MeshLambertMaterial({map:t,emissive:0x2a1a0a}));p.position.set(doorX+.0,yy,front+.09);p.applyMatrix4(m);scene.add(p)}

/* ---------- Viertel (Karte) ---------- */
const QUARTERS=[
 {id:'markt',n:'Marktplatz & Rathaus',c:'#e0a43a',r:[[18,48,-26,22]],d:'Mitte der Stadt: Handel, Rat und Verwaltung. Hier kreuzen sich die Wege, Kirche und Gildenhaus liegen gleich daneben.'},
 {id:'kirche',n:'Kirchbezirk',c:'#8f6fb8',r:[[48,92,-14,7]],d:'Die Heilig-Kreuz-Kirche: ältester Kern, um den die Stadt gewachsen ist.'},
 {id:'gerber',n:'Gerber & Färber',c:'#7d8f2f',r:[[48,92,7,38]],d:'Am Fluss und flussabwärts am Stadtrand: Sie brauchen viel Wasser, es stinkt und das Schmutzwasser fließt aus der Stadt hinaus.'},
 {id:'winzer',n:'Winzer & Küfer',c:'#9b2f4a',r:[[16,92,-57,-14]],d:'Nah am Tor zu den Rebhängen, mit Kellern unter den Häusern. Die Küfer für die Fässer wohnen gleich nebenan.'},
 {id:'schmiede',n:'Schmiede am Obertor',c:'#d0612a',r:[[-87,-48,-8,31]],d:'Am Stadtrand beim Tor: Fuhrleute brauchen Hufeisen und Reparaturen, Feuer und Lärm bleiben fern vom Zentrum.'},
 {id:'wohnen',n:'Bürgerhäuser',c:'#5d87b0',r:[[-48,18,-57,31],[-87,-48,-57,-8]],d:'Wohnhäuser der Bürger, im Erdgeschoss oft eine Werkstatt oder ein Laden.'},
 {id:'vorstadt',n:'Vorstadt am Oberhof',c:'#3f9a78',r:[[-96,-20,47,92]],d:'Später gewachsen, am anderen Ufer: Hier baute man, als in der Altstadt kein Platz mehr war.'},
 {id:'burg',n:'Reichsburg',c:'#5d6878',r:[[-30,40,-150,-62]],d:'Hoch über der Stadt: Schutz und Kontrolle des Weisstals.'},
 {id:'reben',n:'Rebhänge',c:'#6b8f2a',r:[[40,180,-150,-57]],d:'Vor der Mauer am Hang: Weinbau, der Reichtum der Stadt.'},
 {id:'fluss',n:'Weiss & Wehrbrücke',c:'#2f7f9e',r:[[-180,180,31,47]],d:'Der Fluss liefert Wasser und Schutz. Die befestigte Brücke verbindet die Altstadt mit der Vorstadt.'},
];
const quarterAt=(x,z)=>QUARTERS.find(q=>q.r.some(([a,b,c,d])=>x>=a&&x<=b&&z>=c&&z<=d));

/* ---------- Besondere Gebäude ---------- */
const RES=[[17,48,-14,21.5],[23,43,-26,-13],[45,82,-10,6],[27,43,22,32],[55,91,23,40],[-61,-49,24,52],[-47,-31,50,64],[-90,-80,6,18],[85,96,3,15],[10,22,-62,-50],[-62,-48,40,52],[-62,-48,82,94],[46,56.5,12,37]];
const resHit=o=>{const c=corners(o);const xs=c.map(p=>p[0]),zs=c.map(p=>p[1]);const x1=Math.min(...xs),x2=Math.max(...xs),z1=Math.min(...zs),z2=Math.max(...zs);return RES.some(([a,b,cc,d])=>x2>a&&x1<b&&z2>cc&&z1<d)};
const INTER=[];// ansprechbare Dinge
const SP={};
{
 // Bäckerei (am Markt, Westseite)
 SP.baeck=house({x:13.5,z:-4,a:Math.PI/2,w:8,d:9,fl:2,ci:0,lit:true,gi:0});guildSign(SP.baeck,'brezel');plaque(SP.baeck,'Bäckerei');
 plight(19.5,2.6,-4,0xffa040,10,16);
 // Trinkstube der Kaufleute
 SP.gilde=house({x:35,z:27,a:Math.PI,w:14,d:8,fl:2,ci:4,lit:true,gi:1});guildSign(SP.gilde,'waage');plaque(SP.gilde,'Stube der Kaufleute');
 plight(35,3,21.5,0xffb060,12,18);
 // Schmieden am Obertor
 SP.schm=house({x:-72,z:20.5,a:Math.PI,w:9,d:8,fl:1,ci:5,lit:true,gi:1});guildSign(SP.schm,'schmiede');plaque(SP.schm,'Schmiede');
 house({x:-62.5,z:4,a:0,w:8,d:8,fl:1,ci:1,lit:true});
 // Esse vor der Schmiede
 addGeo('stone',tr(boxUV(1.8,1,1.4,.3),0,.5,0),mtx(-75.5,0,15.6,0));const forge=glow(-75.5,1.3,15.6,3.2);forge.material.color.set(0xff7a30);
 plight(-75.5,1.8,15,0xff6a1e,16,16);
 // Winzer & Küfer
 SP.win1=house({x:34,z:-39.5,a:0,w:9,d:9,fl:2,ci:2,lit:true});guildSign(SP.win1,'traube');plaque(SP.win1,'Winzerhof');
 SP.win2=house({x:48,z:-39.8,a:0,w:8,d:9,fl:1,ci:3,lit:true});guildSign(SP.win2,'traube');
 SP.kuef=house({x:64,z:-40,a:0,w:9,d:9,fl:1,ci:0,lit:true});guildSign(SP.kuef,'fass');plaque(SP.kuef,'Küferei');
 // Gerber & Färber
 SP.ger1=house({x:62,z:18.5,a:Math.PI,w:9,d:10,fl:2,ci:5,lit:true});guildSign(SP.ger1,'gerber');plaque(SP.ger1,'Gerberei');
 SP.ger2=house({x:73,z:18.5,a:Math.PI,w:9,d:10,fl:2,ci:1,lit:false});guildSign(SP.ger2,'gerber');
 SP.faer=house({x:84,z:18.5,a:Math.PI,w:8,d:10,fl:1,ci:2,lit:true});guildSign(SP.faer,'faerber');plaque(SP.faer,'Färberei');
 plight(70,3,29,0xffa050,10,20);
 SP.spital=house({x:-30,z:-38,a:0,w:14,d:10,fl:2,ci:4,lit:true,gi:1,pitch:1.35});plaque(SP.spital,'Spital');
 plight(-30,3,-31.5,0xffb060,9,16);
 SP.bad=house({x:-45,z:22,a:-Math.PI/2,w:8,d:8,fl:1,ci:2,lit:true,gi:0});plaque(SP.bad,'Badstube');FORCESMOKE.push(CHIMNEYS.at(-1));
 plight(-50,2.8,22,0xffa040,9,14);
 SP.korn=house({x:6,z:22,a:Math.PI,w:16,d:10,fl:2,ci:0,lit:false,gi:1,pitch:1.3});plaque(SP.korn,'Kornhaus');
}
/* Rathaus */
{
 const x=33,z=-19.5,w=16,d=10,m=mtx(x,0,z,0);
 const rk='rh';
 MAT.rhG=lam({map:ctex(256,204,(c,W,H)=>{c.fillStyle='#b8ab98';c.fillRect(0,0,W,H);noise(c,W,H,1500,.15,'#000');c.fillStyle='#2a2230';c.beginPath();c.moveTo(70,H);c.lineTo(70,90);c.arc(128,90,58,Math.PI,0);c.lineTo(186,H);c.fill()},true),emissive:WARM,emissiveMap:ctex(256,204,(c,W,H)=>{c.fillStyle='#000';c.fillRect(0,0,W,H);c.fillStyle='#3a2410';c.beginPath();c.moveTo(70,H);c.lineTo(70,90);c.arc(128,90,58,Math.PI,0);c.lineTo(186,H);c.fill()},true)});
 const up=(mode)=>ctex(256,192,(c,W,H)=>{if(mode==='c'){c.fillStyle='#e0b25a';c.fillRect(0,0,W,H);noise(c,W,H,900,.12,'#000');c.fillStyle='#a8742c';c.fillRect(0,0,14,H);c.fillRect(W-14,0,14,H)}else{c.fillStyle='#000';c.fillRect(0,0,W,H)}[[52,40],[150,40]].forEach(([a,b])=>{if(mode==='c'){c.fillStyle='#8b6a44';c.fillRect(a-6,b-6,66,104)}c.fillStyle=mode==='c'?'#2b3150':'#ffb04a';c.fillRect(a,b,54,92);c.fillStyle=mode==='c'?'#5a4128':'#000';c.fillRect(a+24,b,6,92);c.fillRect(a,b+40,54,6)})});
 MAT.rhU=lam({map:up('c'),emissive:WARM,emissiveMap:up('L'),side:THREE.DoubleSide});
 addGeo('rhG',tr(boxUV(w,3.6,d,1),0,1.8,0),m);addGeo('rhU',tr(boxUV(w,3,d),0,5.1,0),m);addGeo('rhU',tr(boxUV(w,3,d),0,8.1,0),m);
 // Dach, First parallel zum Markt
 const rm=m.clone().multiply(mtx(0,0,0,Math.PI/2));gableRoof(d,w,9.6,rm,'rhU',1.2);
 // Treppengiebel
 for(const sd of[-1,1])for(let i=0;i<5;i++){const bw=d-i*2;addGeo('rhU',tr(boxUV(.7,1.25,bw+.2,.4),sd*(w/2+.1),9.6+i*1.2+.6,0),m)}
 // Erker
 addGeo('rhU',tr(boxUV(2.8,3.2,1.4),0,6.4,d/2+.7),m);const er=new THREE.ConeGeometry(2.1,1.6,4);er.rotateY(Math.PI/4);addGeo('slate',er,m.clone().multiply(mtx(0,8.8,d/2+.7)));
 addBox(x,z,0,w/2,d/2);HOUSES.push({x,z,a:0,hx:w/2,hz:d/2});
 SP.rat={m,front:d/2,doorX:0,w};plaque(SP.rat,'Rathaus',4.1);
 plight(x,3.2,z+d/2+2,0xffb060,12,18);glow(x-3,3,z+d/2+.4,2);glow(x+3,3,z+d/2+.4,2);
}
/* Kirche Heilig-Kreuz */
{
 const cx=67,cz=-2,L=26,W=12,H=12;
 const g=new THREE.BoxGeometry(L,H,W);const uv=g.attributes.uv;for(let i=0;i<uv.count;i++)uv.setXY(i,uv.getX(i)*(i<8?W/4:L/4),uv.getY(i)*H/4);
 addGeo('sand',tr(g,0,H/2,0),mtx(cx,0,cz));
 gableRoof(W,L,H,mtx(cx,0,cz,Math.PI/2),'sand',1.3);
 // Chor
 const ap=new THREE.CylinderGeometry(5.6,5.6,H-1,12,1,false,0,Math.PI);addGeo('sand',ap,mtx(cx+L/2,(H-1)/2,cz,0));
 const apr=new THREE.ConeGeometry(6.2,6,12,1,false,0,Math.PI);addGeo('roof',apr,mtx(cx+L/2,H-1+3,cz,0));
 // Turm
 const tx=cx-L/2-3.2,tw=7,th=26;addGeo('sand',tr(boxUV(tw,th,tw,th/4),0,th/2,0),mtx(tx,0,cz));
 const sp=new THREE.ConeGeometry(5.2,14,8);sp.rotateY(Math.PI/8);addGeo('slate',sp,mtx(tx,th+7,cz));
 addBox(cx,cz,0,L/2,W/2);addBox(tx,cz,0,tw/2,tw/2);CIRC.push({x:cx+L/2,z:cz,r:5.6});
 HOUSES.push({x:cx,z:cz,a:0,hx:L/2,hz:W/2,k:'kirche'},{x:tx,z:cz,a:0,hx:tw/2,hz:tw/2,k:'kirche'});
 // Fenster
 const wt=ctex(64,160,(x,w,h)=>{x.clearRect(0,0,w,h);x.beginPath();x.moveTo(6,h);x.lineTo(6,40);x.quadraticCurveTo(6,4,32,2);x.quadraticCurveTo(58,4,58,40);x.lineTo(58,h);x.closePath();x.fillStyle='#ffb85e';x.fill();x.save();x.clip();['#c7463b','#3f6fb5','#e8c35a','#5d9a4a'].forEach((c,i)=>{x.fillStyle=c;x.globalAlpha=.55;for(let k=0;k<6;k++)x.fillRect((k%2)*32,20+k*24+i*5,30,12)});x.restore();x.strokeStyle='#2a2018';x.lineWidth=4;x.beginPath();x.moveTo(32,10);x.lineTo(32,h);x.stroke()},false);
 const wm=new THREE.MeshBasicMaterial({map:wt,transparent:true,side:THREE.DoubleSide});
 for(let i=0;i<5;i++)for(const s of[-1,1]){const p=new THREE.Mesh(new THREE.PlaneGeometry(1.5,4.4),wm);p.position.set(cx-L/2+3.5+i*4.8,6,cz+s*(W/2+.03));scene.add(p)}
 const dr=new THREE.Mesh(new THREE.PlaneGeometry(2.4,3.6),MAT.door);dr.position.set(tx-tw/2-.03,1.8,cz);dr.rotation.y=-Math.PI/2;scene.add(dr);
 glow(tx-tw/2-.6,4,cz,2.6);plight(tx-tw/2-2.5,3,cz,0xffb060,10,18);
 for(let k=0;k<3;k++){const p=new THREE.Mesh(new THREE.PlaneGeometry(1.4,3),wm);p.position.set(tx-tw/2-.03,14+k*0,cz);p.rotation.y=-Math.PI/2;scene.add(p);break}
}
/* Brunnen */
{
 const x=40,z=1;addGeo('stone',new THREE.CylinderGeometry(3,3.2,.95,8),mtx(x,.48,z));
 const ice=new THREE.Mesh(new THREE.CylinderGeometry(2.7,2.7,.1,8),MAT.ice);ice.position.set(x,.9,z);scene.add(ice);
 addGeo('stone',new THREE.CylinderGeometry(.35,.45,3.4,10),mtx(x,1.7,z));
 CIRC.push({x,z,r:3.2});SP.brunnen={x,z};
}
/* Brücke */
{
 const x=BR.x,z0=BR.zc;
 for(let k=-9;k<9;k+=.5){const z=z0+k+.25,y=bridgeY(z);addGeo('stone',tr(boxUV(5.6,3.2,.56,.6),0,y-1.6,0),mtx(x,0,z));
  for(const s of[-1,1])addGeo('stone',tr(boxUV(.5,1.1,.56,.3),s*2.75,y+.55,0),mtx(x,0,z))}
 for(const s of[-1,1])addBox(x+s*2.75,z0,0,.3,BR.half);
 addGeo('stone',tr(boxUV(3,3,2.4,.6),0,-1,0),mtx(x+3.8,0,z0));
 const hut=house({x:x+3.9,z:z0,a:-Math.PI/2,w:2.6,d:2.4,fl:0,ci:4,lit:true});
 SP.bruecke={x,z:z0};plight(x,2.5,z0,0xffb060,9,16);
}
/* Kapelle am Oberhof */
{
 const x=-38,z=57;const g=boxUV(6,6,10,1.5);addGeo('sand',tr(g,0,3,0),mtx(x,0,z));gableRoof(6,10,6,mtx(x,0,z),'sand',1.4);
 addGeo('slate',new THREE.ConeGeometry(.9,3.4,6),mtx(x,6+4.2+1.7,z-3));addBox(x,z,0,3,5);HOUSES.push({x,z,a:0,hx:3,hz:5,k:'kapelle'});
 const dr=new THREE.Mesh(new THREE.PlaneGeometry(1.6,2.6),MAT.door);dr.position.set(x,1.3,z-5.03);dr.rotation.y=Math.PI;scene.add(dr);glow(x,3.2,z-5.4,2);
 SP.kapelle={x,z};
}
/* Burg */
{
 const {x,z}=CASTLE;const b=groundH(x,z);
 const g=new THREE.CylinderGeometry(5,5.4,26,16);const uv=g.attributes.uv;for(let i=0;i<uv.count;i++)uv.setXY(i,uv.getX(i)*8,uv.getY(i)*6);
 addGeo('stone',g,mtx(x,b+11,z));const ct=new THREE.CylinderGeometry(5.6,5.6,1.2,16);addGeo('stone',ct,mtx(x,b+24.6,z));
 CIRC.push({x,z,r:5.4});
 const N=12,Rr=15;let prev=null;
 for(let i=0;i<=N;i++){const a=i/N*Math.PI*2+Math.PI/2+.26;const p=[x+Math.cos(a)*Rr,z+Math.sin(a)*Rr*1.25];if(prev&&i!==12){const[a1,b1]=prev,[a2,b2]=p;const dx=a2-a1,dz=b2-b1,L=Math.hypot(dx,dz),ang=Math.atan2(dx,dz),mx=(a1+a2)/2,mz=(b1+b2)/2,base=Math.min(groundH(a1,b1),groundH(a2,b2))-3,top=Math.max(groundH(a1,b1),groundH(a2,b2))+5;addGeo('stone',tr(boxUV(1.6,top-base,L,(top-base)/4),0,(top+base)/2,0),mtx(mx,0,mz,ang));addBox(mx,mz,ang,.8,L/2)}prev=p}
 const pb=groundH(x+7,z-6);addGeo('stone',tr(boxUV(10,7,6,1.5),0,pb+3.5-1,0),mtx(x+7,0,z-7,.3));addBox(x+7,z-7,.3,5,3);
 gableRoof(6,10,pb+6,mtx(x+7,0,z-7,.3+Math.PI/2),'stone');
 glow(x+1,groundH(x,z+13)+3.5,z+14.5,3);plight(x+1,groundH(x,z+13)+4,z+15,0xffa040,10,20);
 SP.burg={x,z};
}

/* ---------- Bürgerhäuser auffüllen ---------- */
const inWalls=(x,z)=>(x>-84.3&&x<89&&z>-54.3&&z<riverZ(x)-8.3)||(x>-90.3&&x<-25.7&&z>riverZ(x)+8.6&&z<86.3);
function validHouse(o){
 const c=corners(o);if(!c.every(p=>inWalls(p[0],p[1])))return false;
 if(resHit(o))return false;
 for(const h of HOUSES)if(Math.abs(h.x-o.x)<20&&Math.abs(h.z-o.z)<20&&obbHit(o,h))return false;
 const ca=Math.cos(o.a),sa=Math.sin(o.a);
 for(const[i,j]of[[-1,-1],[1,-1],[1,1],[-1,1],[0,1],[0,-1],[1,0],[-1,0],[0,0]]){const lx=i*o.hx,lz=j*o.hz;if(!streetClear(o.x+lx*ca+lz*sa,o.z-lx*sa+lz*ca,0.25))return false}
 return true;
}
{
 for(const s of STREETS)for(let i=0;i<s.p.length-1;i++){
  const A=s.p[i],Bp=s.p[i+1];const dx=Bp[0]-A[0],dz=Bp[1]-A[1],len=Math.hypot(dx,dz),ux=dx/len,uz=dz/len,nx=-uz,nz=ux;
  for(const sd of[1,-1]){let t=1.5;let guard=0;
   while(t<len-3&&guard++<200){const w=R(6,8.6),d=R(8,10.5),al=t+w/2;if(al+w/2>len)break;
    const off=s.w/2+.6+d/2;const o={x:A[0]+ux*al+nx*sd*off,z:A[1]+uz*al+nz*sd*off,a:Math.atan2(-nx*sd,-nz*sd),hx:w/2+.12,hz:d/2+.12};
    if(validHouse(o)){const q=quarterAt(o.x,o.z);const hh=house({x:o.x,z:o.z,a:o.a,w,d,q:q&&q.id});if(q&&q.id==='winzer'&&rnd()<.5)PL('barrel',o.x+Math.sin(o.a)*(d/2+.8)+Math.cos(o.a)*(w/2-1),o.z+Math.cos(o.a)*(d/2+.8)-Math.sin(o.a)*(w/2-1),rnd()*6,5);t+=w+R(0,.3)}else t+=1.4}
  }}
}

/* ---------- Gebäude zusammenfügen ---------- */
for(const k in BUCK){const g=mergeGeometries(BUCK[k],false);if(!g){console.warn('merge',k);continue}const me=new THREE.Mesh(g,MAT[k]);scene.add(me)}
{
 const mg=new THREE.BoxGeometry(.85,1,1.7);const im=new THREE.InstancedMesh(mg,MAT.stone,MERLONS.length);
 MERLONS.forEach(([x,y,z,a],i)=>im.setMatrixAt(i,mtx(x,y,z,a)));scene.add(im);
}

/* ---------- Straßenlaternen ---------- */
{
 for(const s of STREETS){if(s.f)continue;for(let i=0;i<s.p.length-1;i++){const a=s.p[i],b=s.p[i+1],L=Math.hypot(b[0]-a[0],b[1]-a[1]);const nx=-(b[1]-a[1])/L,nz=(b[0]-a[0])/L;
  for(let t=8;t<L-4;t+=19){const sd=(Math.floor(t/19)%2)?1:-1;const x=a[0]+(b[0]-a[0])*t/L+nx*sd*(s.w/2+.25),z=a[1]+(b[1]-a[1])*t/L+nz*sd*(s.w/2+.25);if(!inWalls(x,z)&&Math.abs(x)<100)continue;if(Math.abs(x)>110)continue;lamp(x,0,z)}}}
 [[-82,9],[-82,15],[88,6],[88,12],[22,-11],[22,19],[46,-11],[46,19],[-58.5,28.3],[-51.5,28.3],[-58.5,51.2],[-51.5,51.2],[13,-52],[19,-52]].forEach(([x,z])=>lamp(x,0,z));
 const post=new THREE.InstancedMesh(new THREE.CylinderGeometry(.07,.09,3,6),MAT.iron,LAMPPOS.length);
 const box=new THREE.InstancedMesh(new THREE.BoxGeometry(.24,.34,.24),lam({color:0x332211,emissive:0xff9a3a,emissiveIntensity:.9}),LAMPPOS.length);
 LAMPPOS.forEach(([x,z],i)=>{const y=floorH(x,z);post.setMatrixAt(i,mtx(x,y+1.5,z));box.setMatrixAt(i,mtx(x,y+3.1,z));CIRC.push({x,z,r:.2})});
 scene.add(post,box);
 plight(26,3.5,-8,0xffb060,12,20);plight(26,3.5,14,0xffb060,12,20);plight(-82,3.5,12,0xffa050,10,18);
}

/* ---------- Marktstände ---------- */
const stripeTex=ctex(128,64,(x,w,h)=>{for(let i=0;i<w;i+=16){x.fillStyle=(i/16)%2?'#f4efe6':'#b3262f';x.fillRect(i,0,16,h)}x.fillStyle='rgba(240,245,252,.9)';x.fillRect(0,0,w,18)},false);
function stall(x,z,a){const m=mtx(x,0,z,a);const g=new THREE.Group();
 const t=new THREE.Mesh(new THREE.BoxGeometry(2.8,.9,1.2),MAT.wood);t.position.y=.45;g.add(t);
 for(const[i,j]of[[-1.3,-.7],[1.3,-.7],[-1.3,.7],[1.3,.7]]){const p=new THREE.Mesh(new THREE.BoxGeometry(.1,j<0?2.6:2.2,.1),MAT.wood);p.position.set(i,j<0?1.3:1.1,j);g.add(p)}
 const c=new THREE.Mesh(new THREE.PlaneGeometry(3.2,1.8),lam({map:stripeTex,side:THREE.DoubleSide}));c.position.set(0,2.45,0);c.rotation.x=-Math.PI/2+.22;g.add(c);
 g.applyMatrix4(m);scene.add(g);addBox(x,z,a,1.45,.65);
 PL('crate_A_big',x+Math.cos(a)*1.9,z-Math.sin(a)*1.9,a,4.5);PL('sack',x-Math.cos(a)*1.9+Math.sin(a)*.3,z+Math.sin(a)*1.9,a+.4,5);PL('barrel',x-Math.cos(a)*2.1-Math.sin(a)*.9,z+Math.sin(a)*2.1-Math.cos(a)*.9,0,5);
}
stall(26.5,-5,Math.PI/2);stall(26.5,6,Math.PI/2);stall(32,14.5,0);stall(42,14.5,-.15);
// Requisiten
[[60,-35.5],[61,-35.2],[66.5,-35.3],[67.6,-35.6],[30,-35],[69,-35.4]].forEach(([x,z])=>PL('barrel',x,z,rnd()*6,5));
PL('resource_lumber',71,-35.6,.2,3.5);PL('wheelbarrow',-68,15.4,1,4.5);PL('crate_B_small',10,1.2,0,4.5);PL('sack',18.6,-7.4,0,5);PL('sack',18.8,-6.6,1,5);
[[60,28],[63,30],[66,28],[76,31],[79,28]].forEach(([x,z])=>PL('bucket_water',x,z,0,13));[[60,28],[63,30],[66,28],[76,31],[79,28]].forEach(([x,z])=>CIRC.push({x,z,r:.9}));
PL('pallet',37,24.6,0,5);[[2,15.6],[3,15.9],[11.5,15.7],[12.5,16]].forEach(([x,z])=>PL('sack',x,z,rnd()*6,5));PL('wheelbarrow',-0.5,15,.4,4.5);PL('crate_A_big',13.6,15.8,.2,4.5);PL('bucket_water',-50,25.5,0,6);PL('resource_lumber',-41,16.4,0,3.5);PL('crate_A_big',31,24.2,.3,4.5);PL('wheelbarrow',-93,18,2,4.5);
// Trockengestelle Gerber/Färber
{
 const hide=lam({color:0x8a5a32,side:THREE.DoubleSide});const cloth=['#b3262f','#2f4fa0','#d6a12a','#2f4fa0'];
 for(const[x,z,f]of[[68,33,0],[74,34,0],[83,33.5,1],[86.5,31,1]]){
  for(const s of[-1,1]){const p=new THREE.Mesh(new THREE.CylinderGeometry(.08,.08,3,6),MAT.wood);p.position.set(x+s*1.8,1.5,z);scene.add(p)}
  const bar=new THREE.Mesh(new THREE.CylinderGeometry(.06,.06,3.8,6),MAT.wood);bar.rotation.z=Math.PI/2;bar.position.set(x,2.9,z);scene.add(bar);
  for(let k=0;k<3;k++){const h=new THREE.Mesh(new THREE.PlaneGeometry(1,f?2.2:1.6),f?lam({color:cloth[(k+z|0)%4],side:THREE.DoubleSide}):hide);h.position.set(x-1.2+k*1.2,f?1.8:2.05,z);scene.add(h)}
  addBox(x,z,0,2,.3)}
}

/* ---------- Pranger ---------- */
{
 const x=23,z=15.5;const pm=lam({color:0x9a9288});[[new THREE.CylinderGeometry(1.1,1.2,.35,8),.18],[new THREE.CylinderGeometry(.85,.9,.3,8),.5],[new THREE.CylinderGeometry(.24,.3,3.2,8),2.2],[new THREE.ConeGeometry(.4,.5,8),4.05]].forEach(([g,y])=>{const m=new THREE.Mesh(g,pm);m.position.set(x,y,z);scene.add(m)});
 const ring=new THREE.Mesh(new THREE.TorusGeometry(.2,.04,6,14),MAT.iron);ring.position.set(x,1.75,z+.28);scene.add(ring);
 const ch=new THREE.Mesh(new THREE.CylinderGeometry(.02,.02,.5,4),MAT.iron);ch.position.set(x,1.95,z+.25);scene.add(ch);
 CIRC.push({x,z,r:1.1});SP.pranger={x,z};
}
/* ---------- Infotafeln ---------- */
function infoBoard(id,x,z,a,title){const g=new THREE.Group();
 for(const s of[-1,1]){const p=new THREE.Mesh(new THREE.BoxGeometry(.12,2,.12),MAT.wood);p.position.set(s*.75,1,0);g.add(p)}
 const t=ctex(512,320,(c,w,h)=>{c.fillStyle='#5b3d26';c.fillRect(0,0,w,h);c.fillStyle='#efe2c4';c.fillRect(18,18,w-36,h-36);c.fillStyle='#b3262f';c.font='700 58px Alegreya, Georgia, serif';c.textAlign='center';c.fillText(title,w/2,130,w-60);c.fillStyle='#3a2a1c';c.font='500 34px "Alegreya Sans", sans-serif';c.fillText('Infotafel',w/2,220)},false);
 const b=new THREE.Mesh(new THREE.BoxGeometry(1.8,1.1,.08),[MAT.wood,MAT.wood,MAT.wood,MAT.wood,lam({map:t,emissive:0x1a120a}),MAT.wood]);b.position.y=1.75;g.add(b);
 const roof=new THREE.Mesh(new THREE.BoxGeometry(2.1,.08,.5),MAT.ice);roof.position.y=2.35;g.add(roof);
 g.position.set(x,floorH(x,z),z);g.rotation.y=a;scene.add(g);addBox(x,z,a,.95,.15);
 INTER.push({kind:'sign',id,x,z,obj:g,name:title});
}

/* ---------- Personen ---------- */
const SKIN='#e6b08a';
function person(L){
 const g=new THREE.Group();const add=(geo,c,x,y,z,rx=0,rz=0)=>{const m=new THREE.Mesh(geo,typeof c==='string'?cm(c):c);m.position.set(x,y,z);m.rotation.set(rx,0,rz);g.add(m);return m};
 if(L.cloak)add(new THREE.CylinderGeometry(.34,.56,1.45,14,1,true),lam({color:L.cloak,side:THREE.DoubleSide}),0,1.02,-.02);
 add(new THREE.CylinderGeometry(.27,.44,1.1,14),L.robe,0,.55,0);
 add(new THREE.CylinderGeometry(.23,.27,.52,14),L.tunic||L.robe,0,1.34,0);
 add(new THREE.CylinderGeometry(.278,.278,.07,14),'#3a2a1e',0,1.1,0);
 if(L.apron)add(new THREE.BoxGeometry(.36,.72,.03),L.apron,0,.8,.33,-.16);
 for(const s of[-1,1]){add(new THREE.CylinderGeometry(.075,.085,.62,8),L.tunic||L.robe,s*.31,1.22,.02,0,s*.18);add(new THREE.SphereGeometry(.072,8,6),SKIN,s*.37,.92,.05)}
 add(new THREE.SphereGeometry(.19,16,12),SKIN,0,1.78,0);
 for(const s of[-1,1])add(new THREE.SphereGeometry(.026,6,4),'#1e1a18',s*.068,1.8,.17);
 add(new THREE.SphereGeometry(.032,6,4),'#e3aa88',0,1.76,.19);
 if(L.beard)add(new THREE.SphereGeometry(.15,10,8),L.hair||'#5a3a22',0,1.67,.1).scale.set(1,.8,.7);
 const h=L.hat;
 if(h==='cap'){add(new THREE.SphereGeometry(.24,14,8),L.hc||'#7a2a2a',0,1.93,-.02).scale.set(1,.38,1)}
 if(h==='hood'){add(new THREE.ConeGeometry(.25,.46,14),L.hc||'#5a4632',0,2.02,-.03)}
 if(h==='kerchief'){add(new THREE.SphereGeometry(.21,14,10,0,Math.PI*2,0,Math.PI/2.3),L.hc||'#f2efe6',0,1.8,-.03);add(new THREE.CylinderGeometry(.2,.24,.3,14,1,true,Math.PI*.75,Math.PI*1.5),lam({color:L.hc||'#f2efe6',side:THREE.DoubleSide}),0,1.7,-.02)}
 if(h==='helmet'){add(new THREE.SphereGeometry(.21,14,8,0,Math.PI*2,0,Math.PI/2),'#8b9099',0,1.83,0);add(new THREE.CylinderGeometry(.34,.34,.03,16),'#7d828b',0,1.84,0)}
 if(h==='tall'){add(new THREE.CylinderGeometry(.17,.2,.32,14),L.hc||'#1f1f26',0,2.05,0);add(new THREE.CylinderGeometry(.3,.3,.03,16),L.hc||'#1f1f26',0,1.9,0)}
 if(h==='toque'){add(new THREE.CylinderGeometry(.19,.18,.22,14),'#f6f4ee',0,1.98,0);add(new THREE.SphereGeometry(.22,12,8),'#f6f4ee',0,2.12,0).scale.set(1,.6,1)}
 if(h==='tonsure'){add(new THREE.TorusGeometry(.17,.05,6,16),L.hair||'#6b4a2e',0,1.86,0,Math.PI/2)}
 if(h==='hair'){add(new THREE.SphereGeometry(.2,12,8,0,Math.PI*2,0,Math.PI/2.2),L.hair||'#4a3020',0,1.8,-.02)}
 if(L.cloak&&L.fur)add(new THREE.TorusGeometry(.27,.07,8,16),L.fur,0,1.58,0,Math.PI/2);
 return g;
}
const NPCS=[
 {id:'wache',name:'Jörg',role:'Torwächter am Obertor',x:-81.5,z:8.6,a:0,L:{robe:'#4a5568',tunic:'#7b2d2d',hat:'helmet',beard:true},
  hi:'Halt! … Ach, du bist es. Geh nur hinein, aber sei vor dem Läuten der Abendglocke wieder zu Hause.',
  t:[['Warum hat die Stadt eine Mauer?','Zum Schutz vor Feinden und Räubern. Die Mauer zeigt auch: Hier drinnen gilt Stadtrecht. Wer hier wohnt und das Bürgerrecht hat, ist Bürger – mit Rechten und Pflichten, zum Beispiel dem Wachdienst auf der Mauer.'],
     ['Was machst du hier am Tor?','Ich passe auf, wer hereinkommt, und verlange Zoll für Waren, die in die Stadt gebracht werden. Bei Einbruch der Nacht schließe ich das Tor. Wer zu spät kommt, muss bis zum Morgen draußen warten.'],
     ['Wohin führt diese Straße?','Nach Westen ins Weisstal und über die Vogesen nach Lothringen. In die andere Richtung, durch das Untertor, geht es hinaus in die Rheinebene und nach Colmar. Kaysersberg liegt genau dazwischen, am Ausgang des Tals.']]},
 {id:'schmied',name:'Matthis',role:'Schmiedemeister',x:-72,z:15.4,a:Math.PI,L:{robe:'#3d3a36',tunic:'#6b5a48',apron:'#4a3020',hat:'hair',hair:'#2a1c12',beard:true},
  hi:'Vorsicht, Funken! Komm nicht zu nah an die Esse.',
  t:[['Warum ist deine Schmiede gleich am Stadttor?','Hier kommen die Fuhrleute und Reiter in die Stadt. Ein Pferd hat ein Hufeisen verloren, ein Wagenrad ist gebrochen – schon bin ich da. Und hier am Rand stört mein Hämmern weniger Leute.'],
     ['Ist so ein Feuer nicht gefährlich?','Sehr! Die meisten Häuser sind aus Holz und Lehm. Ein einziger Funke kann einen Stadtbrand auslösen, der ganze Straßen vernichtet. Deshalb sieht der Rat Feuerhandwerker lieber dort, wo nicht so dicht gebaut ist.'],
     ['Was stellst du her?','Hufeisen und Nägel, Werkzeug für die Winzer, Beschläge für Türen, Reifen für Wagenräder, Messer. Ohne Schmied läuft in der Stadt fast nichts.']]},
 {id:'bruecke',name:'Hensel',role:'Nachtwächter an der Brücke',x:-49.5,z:28.3,a:-Math.PI/2,L:{robe:'#2f3a4a',tunic:'#4b5a6a',hat:'hood',hc:'#3a3328',cloak:'#2a2f3a',beard:true},
  hi:'Bald beginnt meine Runde durch die Gassen. Was gibt’s?',
  t:[['Warum ist die Brücke befestigt?','Die Brücke ist ein Weg in die Stadt – also auch für Feinde. Deshalb ist sie gut gesichert, mit Toren an beiden Enden. Früher war sie aus Holz, die neue Brücke wird aus Stein gebaut.'],
     ['Was gibt es auf der anderen Seite?','Die Vorstadt. Als es in der Altstadt zu eng wurde, baute man am anderen Ufer weiter. Dort steht auch die Kapelle am Oberhof.'],
     ['Was macht ein Nachtwächter?','Ich gehe nachts durch die Gassen, rufe die Stunden aus und achte auf Feuer und Diebe. Wenn ich Rauch sehe, wecke ich die ganze Stadt.']]},
 {id:'baecker',name:'Ulrich',role:'Bäckermeister',x:19.3,z:-1.8,a:Math.PI/2,L:{robe:'#d8d0c0',tunic:'#ece6d8',apron:'#f6f4ee',hat:'toque'},
  hi:'Riechst du das? Frisches Brot aus meinem Ofen!',
  t:[['Warum backst du hier am Markt?','Brot braucht jeder, jeden Tag. Am Markt kommen die meisten Leute vorbei. Mein Ofen ist gemauert, trotzdem passe ich gut auf das Feuer auf.'],
     ['Was macht deine Zunft?','Die Bäckerzunft achtet darauf, dass jedes Brot das richtige Gewicht hat. Ist ein Brot zu leicht, gibt es Strafe. Dafür schützt uns die Zunft vor fremder Konkurrenz: In der Stadt darf nur backen, wer in der Zunft ist.'],
     ['Wie wird man Bäcker?','Zuerst bist du einige Jahre Lehrling bei einem Meister. Dann wirst du Geselle, und viele wandern durch andere Städte, um dazuzulernen. Wer genug kann und Geld hat, legt ein Meisterstück vor und darf eine eigene Backstube führen.']]},
 {id:'markt',name:'Gret',role:'Marktfrau',x:24.8,z:6,a:Math.PI/2,L:{robe:'#6b3a4a',tunic:'#8a5a3a',apron:'#e8e0cc',hat:'kerchief'},
  hi:'Äpfel, Nüsse, Sauerkraut! Komm näher, junger Mensch.',
  t:[['Warum liegt der Markt hier in der Mitte?','Hier treffen sich die Wege: die Straße durchs Tal, der Weg von der Brücke und der Weg hinauf zur Burg. Wer in die Stadt kommt, landet früher oder später hier. Rathaus und Kirche sind gleich nebenan.'],
     ['Darf hier jeder verkaufen?','Nur an Markttagen und nach den Regeln des Rates. Ein Marktaufseher prüft Maße und Gewichte. Wer betrügt, zahlt Strafe. Fremde Händler müssen eine Gebühr zahlen.'],
     ['Was gibt es im Winter zu kaufen?','Was sich lagern lässt: Äpfel, Nüsse, Sauerkraut, Rüben, Schmalz und Speck. Frisches Gemüse gibt es jetzt nicht – jeder Haushalt lebt von seinen Vorräten.']]},
 {id:'rat',name:'Konrad',role:'Ratsherr',x:29.5,z:-12.8,a:0,L:{robe:'#2a2438',tunic:'#4a2a3a',hat:'tall',cloak:'#3a1f2a',fur:'#e8e4dc',beard:true,hair:'#888078'},
  hi:'Gott zum Gruße! Ich sitze im Rat dieser Stadt. Was willst du wissen?',
  t:[['Wer regiert Kaysersberg?','Kaysersberg ist eine Reichsstadt: Über uns steht kein Graf, sondern direkt der Kaiser. Den Alltag regelt der Rat, also angesehene Bürger wie ich. Auch die Zünfte haben in den Städten am Oberrhein ihre Vertreter im Rat – so reden die Handwerker mit.'],
     ['Was geschieht im Rathaus?','Hier tagt der Rat, hier wird Recht gesprochen, und hier liegen Urkunden und Stadtsiegel. Auch Steuern und Zölle werden hier verwaltet. Das Rathaus steht nicht zufällig am Markt: Wo gehandelt wird, braucht es Aufsicht.'],
     ['Was ist der Zehnstädtebund?','Im Jahr 1354 haben sich zehn Reichsstädte im Elsass verbündet, darunter Colmar, Hagenau, Schlettstadt und wir. Gemeinsam verteidigen wir unsere Rechte, denn eine kleine Stadt allein hätte gegen mächtige Fürsten wenig Chancen.']]},
 {id:'kaufmann',name:'Lienhart',role:'Kaufmann der Gilde',x:37.5,z:21.7,a:Math.PI,L:{robe:'#1f4a3a',tunic:'#2f6a5a',hat:'cap',hc:'#7a1f2a',cloak:'#264035',fur:'#d8cfc0'},
  hi:'Ah, ein neugieriges Gesicht! Komm aus der Kälte, unsere Stube ist geheizt.',
  t:[['Was ist eine Gilde?','Eine Gilde ist eine Vereinigung von Kaufleuten. Wir stellen nichts selbst her, sondern handeln mit Waren – hier vor allem mit Wein. Gemeinsam reisen wir sicherer, teilen Wissen über Preise und Wege und helfen einander in Not.'],
     ['Und was ist dann eine Zunft?','Eine Zunft ist der Zusammenschluss der Handwerker eines Gewerbes, zum Beispiel der Bäcker oder der Gerber. Die Zunft bestimmt, wer Meister werden darf, wie gut die Ware sein muss und was sie kostet. Kurz gesagt: Zunft = Handwerker, Gilde = Kaufleute.'],
     ['Was ist eine Stube?','Jede Zunft und auch unsere Gilde hat ein eigenes Haus mit einem großen, geheizten Raum, der Stube. Dort halten wir Versammlungen ab, feiern Feste und essen zusammen. Wer in der Stube sitzt, gehört dazu.'],
     ['Wohin handelt ihr?','Durch das Weisstal führt ein alter Weg über die Vogesen nach Lothringen. In die andere Richtung geht es hinunter in die Rheinebene. Kaysersberg liegt genau am Talausgang – ein guter Platz für Händler.']]},
 {id:'pfarrer',name:'Pater Johannes',role:'Pfarrer',x:44.6,z:-.5,a:-Math.PI/2,L:{robe:'#2a2220',tunic:'#2a2220',hat:'tonsure',hair:'#6b4a2e'},
  hi:'Friede sei mit dir.',
  t:[['Wie alt ist die Kirche?','Um 1230 hat man mit dem Bau begonnen. Seitdem wird immer wieder an- und umgebaut. Sie heißt Heilig-Kreuz-Kirche.'],
     ['Warum steht sie hier, am Markt?','Die Kirche ist der älteste Kern der Stadt. Um sie herum ist Kaysersberg gewachsen. Darum liegt sie mitten im Leben der Stadt, gleich neben Markt und Rathaus.'],
     ['Wozu läuten die Glocken?','Sie rufen zum Gottesdienst, aber sie geben der ganzen Stadt den Takt: Morgens öffnen die Tore, abends schließen sie. Bei Feuer oder Gefahr wird Sturm geläutet.']]},
 {id:'winzerin',name:'Bärbel',role:'Winzerin',x:36.5,z:-34.3,a:0,L:{robe:'#5a3a5a',tunic:'#7a5a3a',apron:'#a08a6a',hat:'kerchief',hc:'#c9b48a'},
  hi:'Siehst du die Hänge dort oben, hinter der Mauer? Das sind unsere Reben.',
  t:[['Warum wohnt ihr Winzer hier oben?','Von hier sind es nur ein paar Schritte durchs Burgtor zu den Reben am Hang. Und unter unseren Häusern liegen die Keller – dort lagert der Wein kühl und dunkel.'],
     ['Warum ist Wein so wichtig?','Wein ist der Reichtum der Stadt. Er wird weit über das Elsass hinaus verkauft. Viele Familien leben davon: Winzer, Küfer, Fuhrleute und Händler.'],
     ['Was tut ihr im Winter?','Die Lese ist vorbei, der neue Wein gärt im Keller. Jetzt schneiden wir die Reben, flicken Pfähle und Körbe. Im Frühjahr geht die Arbeit am Hang wieder los.']]},
 {id:'kuefer',name:'Peter',role:'Küfer',x:64,z:-34.4,a:0,L:{robe:'#4a3a2a',tunic:'#6a5a3a',apron:'#5a3a20',hat:'cap',hc:'#3a4a2a',beard:true},
  hi:'Ein gutes Fass muss dicht sein wie eine Nussschale!',
  t:[['Warum arbeitest du neben den Winzern?','Wer Wein macht, braucht Fässer – viele Fässer! Kurze Wege sparen Zeit und Kraft, denn so ein volles Fass ist schwer.'],
     ['Wie baut man ein Fass?','Aus Eichenbrettern, den Dauben. Sie werden über dem Feuer gebogen und mit Reifen zusammengepresst – ganz ohne Leim. Das Holz quillt auf und wird dicht.']]},
 {id:'gerber',name:'Klaus',role:'Gerber',x:58.5,z:26.5,a:-Math.PI/2,L:{robe:'#4a3a28',tunic:'#5a4a30',apron:'#3a2a18',hat:'hood',hc:'#4a3a28',beard:true},
  hi:'Puh, hier riecht’s, ich weiß. Daran gewöhnt man sich.',
  t:[['Warum arbeitet ihr am Fluss?','Wir brauchen Unmengen an Wasser, um die Tierhäute zu waschen und einzuweichen. Ohne die Weiss ginge gar nichts.'],
     ['Warum gerade hier am Stadtrand, flussabwärts?','Gerben stinkt, und unser Abwasser ist schmutzig. Würden wir flussaufwärts arbeiten, müssten alle anderen unser Schmutzwasser nutzen. Deshalb liegt unser Viertel dort, wo die Weiss die Stadt verlässt.'],
     ['Was wird aus den Häuten?','Leder! Daraus machen Schuster Schuhe, Sattler Sättel und Zaumzeug, andere Taschen und Gürtel. Leder ist teuer und hält viele Jahre.']]},
 {id:'faerberin',name:'Els',role:'Färberin',x:81,z:28.6,a:-Math.PI/2,L:{robe:'#2f4fa0',tunic:'#7a2a2f',apron:'#5a6a8a',hat:'kerchief',hc:'#d6a12a'},
  hi:'Siehst du die Tücher? Rot, Blau, Gelb – alles aus Pflanzen.',
  t:[['Woher kommen die Farben?','Blau aus Färberwaid, Rot aus der Wurzel des Krapps, Gelb aus der Färberwau. Die Pflanzen werden gekocht, dann tauchen wir die Stoffe in die Brühe.'],
     ['Warum seid ihr neben den Gerbern?','Auch wir brauchen viel Wasser, und unsere Farbbrühe färbt den Fluss. Darum gehören wir mit den Gerbern an den Fluss und an den Rand der Stadt.']]},
 {id:'burgwache',name:'Wolf',role:'Wache auf der Reichsburg',x:15.5,z:-99.5,a:0,L:{robe:'#3a4250',tunic:'#5a2a2a',hat:'helmet',cloak:'#2a3040',beard:true},
  hi:'Von hier oben siehst du das ganze Tal!',
  t:[['Warum steht hier eine Burg?','Im Jahr 1227 kaufte der Stauferkönig Heinrich, der Sohn Kaiser Friedrichs II., hier eine kleine Burg, um das Weisstal zu kontrollieren. Wer die Burg hält, überwacht den Weg zwischen Rheinebene und Lothringen.'],
     ['Was hat die Burg mit der Stadt zu tun?','Unterhalb der Burg wuchs die Stadt. Die Stadtmauer wurde später sogar an die Burgmauer angeschlossen. Burg und Stadt gehörten zusammen: Die Burg schützte, die Stadt lieferte Menschen, Waren und Abgaben.'],
     ['Was siehst du von hier oben?','Unten die Stadt mit Kirche und Markt in der Mitte, die Weiss mittendurch. Am Hang die Reben, am Fluss die Gerber, an den Toren die Schmiede. Von hier oben erkennt man gut, wie die Stadt geordnet ist.']]},
 {id:'spital',name:'Meister Burkhard',role:'Spitalmeister',x:-26.5,z:-31.6,a:0,L:{robe:'#3a3a4a',tunic:'#5a5a6a',hat:'cap',hc:'#2a2a3a',beard:true,hair:'#8a8078'},
  hi:'Willkommen im Spital. Hier ist Platz für alle, die Hilfe brauchen.',
  t:[['Wer lebt im Spital?','Alte Menschen, die nicht mehr für sich sorgen können, Kranke, Arme und Waisen. Auch Pilger und Reisende finden hier für eine Nacht ein Bett. Wohlhabende Bürger können sich einen Platz für ihr Alter kaufen.'],
     ['Wer bezahlt das alles?','Bürger schenken oder vererben dem Spital Geld, Äcker und Weinberge – dafür wird für ihr Seelenheil gebetet. Von diesen Einnahmen lebt das Spital. Der Rat der Stadt passt auf, dass alles richtig verwaltet wird.'],
     ['Warum steht das Spital hier hinten an der Mauer?','Hier ist es ruhiger als am Markt, und es gibt Platz für Garten, Ställe und Vorratskeller. Kranke brauchen Ruhe. Und wenn eine Seuche umgeht, soll sie sich nicht gleich in der ganzen Stadt verbreiten.']]},
 {id:'bader',name:'Hans',role:'Bader',x:-50.4,z:21.2,a:-Math.PI/2,L:{robe:'#5a4a3a',tunic:'#e8e0d0',apron:'#c8c0b0',hat:'hair',hair:'#6a4a2a'},
  hi:'Heute ist Badetag! Das Wasser ist schon heiß.',
  t:[['Was macht man in der Badstube?','Man wäscht sich, schwitzt im heißen Dampf und lässt sich die Haare schneiden. Ich ziehe auch Zähne, lasse zur Ader und verbinde Wunden. Für viele bin ich der einzige „Arzt“, den sie bezahlen können.'],
     ['Warum ist die Badstube hier unten beim Fluss?','Ich brauche viel Wasser und viel Holz für das Feuer. Der Fluss ist gleich da, und das Feuerholz kommt über die Brücke und durchs Tor herein.'],
     ['Wer geht denn baden?','Viele kommen jede Woche, Männer und Frauen. In der Badstube erfährt man auch alle Neuigkeiten aus der Stadt.']]},
 {id:'korn',name:'Veit',role:'Kornmesser',x:8,z:15.8,a:Math.PI,L:{robe:'#5a4a2a',tunic:'#8a7a4a',hat:'hood',hc:'#6a5a3a',beard:true},
  hi:'Jeder Sack wird gemessen – ich passe auf, dass niemand betrogen wird.',
  t:[['Was ist ein Kornhaus?','Hier lagert das Getreide der Stadt. Bauern aus dem Umland verkaufen hier ihr Korn, und die Stadt legt Vorräte für schlechte Zeiten an.'],
     ['Warum braucht die Stadt Vorräte?','Nach einer Missernte wird das Brot teuer, und die Armen hungern. Dann verkauft der Rat Korn aus dem Vorrat zu einem gerechten Preis. So bleibt die Stadt satt und ruhig.'],
     ['Warum liegt das Kornhaus gleich beim Markt?','Die Bauern bringen ihr Korn mit Wagen zum Markt, die Bäcker kaufen gleich hier ein, und der Rat im Rathaus hat alles im Blick. Kurze Wege für alle!']]},
 {id:'buergerin',name:'Agnes',role:'Bürgersfrau',x:-20.3,z:-12,a:Math.PI/2,L:{robe:'#4a5a3a',tunic:'#7a3a3a',apron:'#d8d0c0',hat:'kerchief'},
  hi:'Grüß dich! Ich muss noch Wasser holen, und das Herdfeuer braucht Holz.',
  t:[['Wie wohnt ihr?','Unten im Haus ist die Werkstatt meines Mannes, er ist Schuster. Oben wohnen wir mit den Kindern, dem Gesellen und der Magd. Wohnen und arbeiten – alles unter einem Dach.'],
     ['Was heißt es, Bürger zu sein?','Mein Mann hat das Bürgerrecht. Dafür zahlt er Steuern, hält Wache auf der Mauer und muss beim Löschen helfen, wenn es brennt. Dafür darf er ein Handwerk treiben und steht unter dem Schutz der Stadt.'],
     ['Woher bekommt ihr euer Wasser?','Trinkwasser holen wir am Brunnen. Das Flusswasser nehmen wir höchstens zum Putzen – flussabwärts von den Gerbern würde ich es nicht einmal dafür nehmen!']]},
 {id:'kind',name:'Lene',role:'Tochter des Bäckers',x:36.3,z:5.4,a:Math.PI*.8,L:{robe:'#7a3a4a',tunic:'#a05a4a',hat:'kerchief',hc:'#e8c070'},kid:true,
  hi:'Psst! Ich soll eigentlich Wasser holen.',
  t:[['Gehst du zur Schule?','Nein. Ich helfe meinem Vater in der Backstube und meiner Mutter im Haus. Mein Bruder lernt ein wenig lesen und rechnen, weil er später die Bäckerei übernehmen soll.'],
     ['Was spielt ihr im Winter?','Wir schlittern auf dem Eis am Brunnen und machen Schneeballschlachten. Aber nur, wenn die Arbeit getan ist!'],
     ['Was willst du später werden?','Lehrlinge in den Zünften sind fast immer Jungen. Aber die Frauen der Meister arbeiten überall mit – und eine Witwe darf die Werkstatt manchmal sogar weiterführen.']]},
 {id:'gildenmeister',name:'Ruprecht',role:'Stubenmeister der Kaufleute',x:2003.6,z:.9,a:-Math.PI/2,L:{robe:'#24463a',tunic:'#7a1f2a',hat:'cap',hc:'#1f2a24',cloak:'#2a4a3a',fur:'#e0d6c4',beard:true,hair:'#7a6a5a'},
  hi:'Setz dich! Hier in der Stube ist es warm.',
  t:[['Was geschieht hier in der Stube?','Wir halten Versammlungen ab, wählen unsere Vorsteher, schlichten Streit und feiern Feste. Auch Gäste aus anderen Städten werden hier bewirtet. Die Stube ist der Mittelpunkt unserer Gemeinschaft.'],
     ['Gibt es Regeln in der Stube?','Oh ja! Wer flucht, streitet oder zu viel trinkt, zahlt eine Strafe in die gemeinsame Kasse. Das steht alles in unserer Ordnung, und die wird in der Lade verwahrt.'],
     ['Wofür braucht ihr eine gemeinsame Kasse?','Damit helfen wir Mitgliedern in Not: wenn einer krank wird, wenn ein Wagen überfallen wird oder wenn eine Witwe mit ihren Kindern allein bleibt. Wer zur Gemeinschaft gehört, wird nicht vergessen.']]},
 {id:'schreiber',name:'Thomas',role:'Stadtschreiber',x:2055.2,z:1.4,a:Math.PI/2,L:{robe:'#2a2a3a',tunic:'#3a3a5a',hat:'cap',hc:'#14141c'},
  hi:'Leise, bitte – ich schreibe gerade das Protokoll der letzten Ratssitzung.',
  t:[['Was macht ein Stadtschreiber?','Ich schreibe auf, was der Rat beschließt, und setze Briefe und Urkunden auf. Ich kann Latein und Deutsch lesen und schreiben – das können in der Stadt nur wenige.'],
     ['Wie trifft der Rat Entscheidungen?','Die Ratsherren beraten an diesem Tisch und stimmen ab. Den Vorsitz hat der Bürgermeister. Was beschlossen ist, wird auf dem Markt verkündet, damit es alle hören.'],
     ['Welche Regeln gelten in der Stadt?','Das Stadtrecht regelt fast alles: wer Bürger werden darf, wie hoch die Steuern sind, wann die Tore schließen, was auf dem Markt erlaubt ist und welche Strafen es gibt. Jeder neue Bürger schwört, es zu halten.']]},
 {id:'geselle',name:'Kaspar',role:'Schmiedegeselle',x:2121.6,z:-1.4,a:0,L:{robe:'#3a3430',tunic:'#7a6a58',apron:'#4a3020',hat:'hair',hair:'#a06a3a'},
  hi:'Der Meister ist draußen – ich halte das Feuer am Leben.',
  t:[['Bist du kein Meister?','Noch nicht. Als Lehrling habe ich mit zwölf Jahren angefangen. Jetzt bin ich Geselle: Ich bekomme Lohn und wohne beim Meister im Haus.'],
     ['Wie wirst du Meister?','Viele Gesellen wandern ein paar Jahre von Stadt zu Stadt und lernen bei anderen Meistern. Dann muss ich ein Meisterstück schmieden, die Zunft muss mich aufnehmen – und ich brauche Geld für eine eigene Werkstatt.'],
     ['Wie lange arbeitet ihr?','Von Sonnenaufgang bis Sonnenuntergang. Nachts schmieden wir nicht, das Feuer wäre zu gefährlich. Sonntags und an Feiertagen ruht die Arbeit.']]},
 {id:'keller',name:'Michel',role:'Winzer',x:2180,z:-4.6,a:0,L:{robe:'#4a3a4a',tunic:'#6a4a5a',apron:'#7a6a50',hat:'hood',hc:'#4a3a2a',beard:true},
  hi:'Vorsicht auf der Treppe! Hier unten ist es dunkel.',
  t:[['Warum lagert der Wein im Keller?','Hier unten ist es das ganze Jahr über kühl und gleich warm. In der Hitze des Sommers würde der Wein verderben. Darum hat fast jedes Winzerhaus einen tiefen Keller.'],
     ['Wohin verkauft ihr den Wein?','Händler fahren ihn in Fässern auf Wagen und Schiffen hinaus – den Rhein hinauf und hinunter. Der Wein aus dem Elsass ist weit bekannt.'],
     ['Gehört der ganze Wein euch?','Nein. Einen Teil müssen wir abgeben: den Zehnten an die Kirche und Abgaben an die Herren, denen Land gehört. Und die Stadt verlangt eine Steuer, wenn Wein verkauft wird.']]},
];
const LABELS=[];
for(const n of NPCS){const g=person(n.L);if(n.kid)g.scale.setScalar(.72);g.position.set(n.x,floorH(n.x,n.z),n.z);g.rotation.y=n.a;scene.add(g);n.obj=g;n.base=n.a;CIRC.push({x:n.x,z:n.z,r:.45});INTER.push({kind:'npc',id:n.id,x:n.x,z:n.z,obj:g,name:n.name,npc:n});
 const el=document.createElement('div');el.className='tag';el.innerHTML=`${n.name}<i>${n.role}</i>`;el.hidden=true;$('tags').appendChild(el);LABELS.push({el,n})}

const INFOS={
 willkommen:{t:'Willkommen in Kaysersberg',b:['Du stehst vor dem Obertor der Reichsstadt Kaysersberg im Elsass. Die Stadt liegt dort, wo das Tal der Weiss aus den Vogesen in die Rheinebene tritt. Über der Stadt wacht die Burg.','<b>Deine Aufgabe:</b> Finde heraus, wer in welchem Teil der Stadt wohnt und arbeitet – und warum gerade dort. Sprich mit den Menschen und öffne deinen Stadtplan mit <b>M</b> (oder „Karte“). Jedes Viertel, das du betrittst, wird dort eingetragen.'],a:'Im 15. Jahrhundert war die ummauerte Stadt etwa 9,65 Hektar groß – ungefähr so viel wie 13 Fußballfelder.'},
 mauer:{t:'Stadtmauer und Tore',b:['Die Mauer umschließt die Stadt und schützt sie. Durch die Tore führen die Straßen hinein – dort wird kontrolliert und Zoll erhoben.','Die Mauer trennt auch zwei Welten: Drinnen gilt das Stadtrecht, draußen das Land. Von der Mauer aus führte eine Verbindung hinauf zur Burg.'],a:'Von der Stadtmauer sind heute nur noch wenige Türme erhalten, zum Beispiel der Kesslerturm von 1372.'},
 markt:{t:'Der Marktplatz',b:['Der Markt ist das Herz der Stadt. Hier wird gehandelt, hier trifft man sich, hier werden Bekanntmachungen ausgerufen und Strafen vollstreckt.','Rund um den Markt liegen die wichtigsten Gebäude: das Rathaus, die Kirche, die Stube der Kaufleute und Läden wie die Bäckerei. Handel, Verwaltung und Kirche bilden zusammen das Zentrum.'],a:'Der Brunnen erinnert an den Konstantinbrunnen vor der Kirche. Der echte Brunnen stammt erst aus der Zeit kurz nach 1500.'},
 zunft:{t:'Zunft oder Gilde?',b:['<b>Zunft:</b> Zusammenschluss der Handwerker eines Gewerbes, etwa der Bäcker, Schmiede, Gerber oder Küfer. Die Zunft regelt Ausbildung (Lehrling – Geselle – Meister), Qualität und Preise. Nur wer Mitglied ist, darf das Handwerk in der Stadt ausüben.','<b>Gilde:</b> Zusammenschluss von Kaufleuten, die mit Waren handeln, statt sie herzustellen.','Beide haben ein eigenes Haus mit einer geheizten <b>Stube</b> für Versammlungen und Feste. Erkennst du die Zunftzeichen an den Häusern? Brezel, Hufeisen, Traube, Fass, Tierhaut, Tücher und Waage zeigen, wer dort arbeitet.']},
 rathaus:{t:'Das Rathaus',b:['Im Rathaus tagt der Rat der Reichsstadt. Hier wird über Steuern, Zölle, Marktregeln und Streitfälle entschieden, hier liegen Urkunden und das Stadtsiegel.','Kaysersberg gehörte seit 1354 zum Zehnstädtebund, einem Bündnis elsässischer Reichsstädte wie Colmar, Hagenau und Schlettstadt.'],a:'Das hier gezeigte Rathaus ist dem heutigen Bau von 1604 nachempfunden. Es ist also etwas jünger als unsere Zeit um 1500.'},
 kirche:{t:'Heilig-Kreuz-Kirche',b:['Mit dem Bau der Kirche wurde um 1230 begonnen, bis ins 16. Jahrhundert wurde an ihr weitergebaut. Die Stadt wuchs von einem älteren Kern rund um die Kirche aus.','Die Kirche liegt im Zentrum, nah am Markt: Glaube und Alltag gehörten im Mittelalter eng zusammen. Die Glocken gaben der Stadt den Takt.']},
 bruecke:{t:'Die Wehrbrücke',b:['Die Weiss fließt mitten durch Kaysersberg. Eine Brücke verbindet die Altstadt mit der Vorstadt auf der anderen Seite.','1514 wurde die alte Holzbrücke durch eine steinerne Brücke ersetzt, mit einem kleinen Bau in der Mitte. Ihre Brüstung war für die Verteidigung eingerichtet.'],a:'Der Fluss ist Lebensader und Grenze zugleich: Er liefert Wasser für die Handwerker und schützt die Stadt von Süden.'},
 kapelle:{t:'Kapelle am Oberhof',b:['Am anderen Ufer, gegenüber der Brücke, steht die Kapelle am Oberhof. Sie wurde 1391 erbaut.','Die Stadt ist über den Fluss hinausgewachsen: Erst lag die Siedlung zwischen Burg und Fluss, später entstanden Häuser auch am Südufer.']},
spital:{t:'Das Spital',b:['Im Spital wurden alte Menschen, Kranke, Arme, Waisen und Reisende versorgt. Wer genug Geld hatte, konnte sich dort auch einen Platz für das Alter kaufen.','Das Spital lebte von Stiftungen: Bürger schenkten oder vererbten Geld, Äcker und Weinberge. Der Rat der Stadt führte die Aufsicht. Es lag ruhiger, abseits vom Markt, mit Platz für Garten, Ställe und Vorräte.'],a:'In Kaysersberg erinnert die Straße „Rue de l’Ancien Hôpital“ (Straße des alten Spitals) an das Spital. Dahinter steht in der Stadtmauer der Spitalturm aus der Zeit um 1430.'},
 badstube:{t:'Die Badstube',b:['In der Badstube wusch man sich, schwitzte im heißen Dampf und ließ sich die Haare schneiden. Viele gingen jede Woche hin – sie war auch ein Treffpunkt für Neuigkeiten.','Der Bader war Bademeister, Friseur und Wundarzt zugleich: Er zog Zähne, ließ zur Ader und verband Wunden. Die Badstube braucht viel Wasser und viel Feuerholz – deshalb liegt sie nah am Fluss.'],a:'Ein altes Badehaus steht in Kaysersberg tatsächlich nahe der Brücke, bei der Schmiedgasse.'},
 kornhaus:{t:'Das Kornhaus',b:['Im Kornhaus lagert die Stadt Getreide. Bauern aus dem Umland verkaufen hier ihr Korn, Bäcker und Bürger kaufen ein. Ein Kornmesser prüft jedes Maß.','Für schlechte Jahre legt der Rat Vorräte an. Nach einer Missernte verkauft er Korn zu einem gerechten Preis, damit niemand hungern muss. Darum liegt das Kornhaus nah am Markt und am Rathaus.']},
 pranger:{t:'Der Pranger',b:['Wer auf dem Markt betrogen hatte – zum Beispiel mit falschen Gewichten – oder andere kleine Vergehen begangen hatte, wurde hier an den Pranger gestellt. Mit einem Eisenring am Hals musste er stundenlang vor allen Leuten stehen.','Die Strafe sollte beschämen. Deshalb steht der Pranger dort, wo die meisten Menschen vorbeikommen: mitten auf dem Markt.']},
 burg:{t:'Die Reichsburg',b:['1227 kaufte der Stauferkönig Heinrich hier eine kleine Burg, um das Tal der Weiss zu kontrollieren. Sie wurde zu einer mächtigen Festung ausgebaut.','Der runde Bergfried steht auf dem höchsten Punkt. Von hier aus lässt sich der Weg flussaufwärts und flussabwärts überwachen. Unterhalb der Burg entstand die Stadt.'],a:'Schau von hier hinunter: Erkennst du Markt, Kirche, Fluss, Gerberviertel und Rebhänge wieder?'},
};
infoBoard('willkommen',-95,17.3,-Math.PI/2,'Willkommen');
infoBoard('mauer',-80.5,17,-Math.PI/2+.0,'Mauer & Tore');
infoBoard('markt',23.5,-10.5,Math.PI/2,'Marktplatz');
infoBoard('zunft',30.5,19.5,Math.PI,'Zunft oder Gilde?');
infoBoard('rathaus',38.5,-12.7,0,'Rathaus');
infoBoard('kirche',45.2,-7.5,-Math.PI/2,'Heilig-Kreuz');
infoBoard('bruecke',-60,27.3,Math.PI/2,'Wehrbrücke');
infoBoard('kapelle',-44,51.5,Math.PI,'Oberhof-Kapelle');
infoBoard('burg',7,-98,0,'Reichsburg');
infoBoard('spital',-38.8,-32.2,0,'Spital');
infoBoard('badstube',-50.2,17.6,-Math.PI/2,'Badstube');
infoBoard('kornhaus',-4,15.2,Math.PI,'Kornhaus');
INTER.push({kind:'sign',id:'pranger',x:23,z:15.5,name:'Pranger'});

/* ---------- Innenräume ---------- */
const woodTex=ctex(256,256,(x,w,h)=>{for(let i=0;i<w;i+=32){const v=70+rnd()*30|0;x.fillStyle=`rgb(${v+40},${v+12},${v-12})`;x.fillRect(i,0,32,h);x.fillStyle='rgba(30,15,5,.55)';x.fillRect(i,0,2,h)}noise(x,w,h,2500,.12,'#2a1508')});
const boardTex=ctex(256,256,(x,w,h)=>{for(let j=0;j<h;j+=24){const v=80+rnd()*30|0;x.fillStyle=`rgb(${v+50},${v+20},${v-10})`;x.fillRect(0,j,w,24);x.fillStyle='rgba(30,15,5,.5)';x.fillRect(0,j,w,2);x.fillRect(rnd()*w,j,2,24)}noise(x,w,h,2500,.12,'#2a1508')});
const panelTex=ctex(256,256,(x,w,h)=>{x.fillStyle='#e8dfcc';x.fillRect(0,0,w,h);noise(x,w,h,1500,.12,'#6a5a40');x.fillStyle='#6a4428';x.fillRect(0,h*.6,w,h*.4);x.fillStyle='#4a2c18';for(let i=0;i<w;i+=64){x.fillRect(i,h*.6,4,h*.4)}x.fillRect(0,h*.6,w,6)});
const tileTex=ctex(128,128,(x,w,h)=>{x.fillStyle='#1f3a2a';x.fillRect(0,0,w,h);for(let j=0;j<h;j+=32)for(let i=0;i<w;i+=32){const g=x.createRadialGradient(i+12,j+12,2,i+16,j+16,20);g.addColorStop(0,'#5f9a6a');g.addColorStop(1,'#2a5a3a');x.fillStyle=g;x.fillRect(i+2,j+2,28,28)}});
const winTex=ctex(64,96,(x,w,h)=>{x.fillStyle='#2a2a30';x.fillRect(0,0,w,h);x.fillStyle='#1c2848';x.fillRect(4,4,w-8,h-8);x.strokeStyle='#4a4a50';x.lineWidth=2;for(let i=-96;i<96;i+=14){x.beginPath();x.moveTo(i,0);x.lineTo(i+96,96);x.moveTo(i+96,0);x.lineTo(i,96);x.stroke()}},false);
const eagleTex=ctex(256,320,(x,w,h)=>{x.fillStyle='#d8a838';x.fillRect(0,0,w,h);x.fillStyle='#1a1a1a';x.beginPath();x.ellipse(128,170,26,62,0,0,7);x.fill();
 for(const s of[-1,1]){x.beginPath();x.moveTo(128,140);for(let k=0;k<6;k++){x.lineTo(128+s*(40+k*15),110+k*14);x.lineTo(128+s*(34+k*15),126+k*14)}x.lineTo(128,190);x.fill();x.beginPath();x.arc(128+s*22,82,15,0,7);x.fill();x.beginPath();x.moveTo(128+s*28,78);x.lineTo(128+s*46,86);x.lineTo(128+s*30,90);x.fill()}
 x.beginPath();x.moveTo(110,226);x.lineTo(128,270);x.lineTo(146,226);x.fill();x.strokeStyle='#7a1f1f';x.lineWidth=5;x.strokeRect(10,10,w-20,h-20)},false);
const ROOMS={},ITEMS={};
const roomL=new THREE.PointLight(0xffc98a,0,30,1.4);scene.add(roomL);
const fireL=new THREE.PointLight(0xff7a2a,0,18,1.6);scene.add(fireL);
function rt(t,u,v){const c=t.clone();c.needsUpdate=true;c.repeat.set(u,v);return c}
function buildRoom(R){
 const g=new THREE.Group();g.position.set(R.x,0,R.z);scene.add(g);R.g=g;ROOMS[R.id]=R;
 const {w,d,h}=R;const wm=lam({map:rt(R.wall,w/3,h/3),side:THREE.DoubleSide}),wm2=lam({map:rt(R.wall,d/3,h/3),side:THREE.DoubleSide});
 const fl=new THREE.Mesh(new THREE.PlaneGeometry(w,d),lam({map:rt(R.floor,w/3,d/3)}));fl.rotation.x=-Math.PI/2;g.add(fl);
 const wall=(W,m,x,z,ry)=>{const p=new THREE.Mesh(new THREE.PlaneGeometry(W,h),m);p.position.set(x,h/2,z);p.rotation.y=ry;g.add(p)};
 wall(w,wm,0,-d/2,0);wall(w,wm,0,d/2,Math.PI);wall(d,wm2,-w/2,0,Math.PI/2);wall(d,wm2,w/2,0,-Math.PI/2);
 if(R.vault){const v=new THREE.Mesh(new THREE.CylinderGeometry(w/2,w/2,d,20,1,true,-Math.PI/2,Math.PI),lam({map:rt(R.wall,4,d/3),side:THREE.DoubleSide}));v.rotation.x=Math.PI/2;v.position.y=h;g.add(v);
  for(const s of[-1,1]){const e=new THREE.Mesh(new THREE.CircleGeometry(w/2,20,0,Math.PI),wm);e.position.set(0,h,s*d/2);if(s>0)e.rotation.y=Math.PI;g.add(e)}}
 else{const c=new THREE.Mesh(new THREE.PlaneGeometry(w,d),lam({map:rt(R.ceil||boardTex,w/3,d/3),side:THREE.DoubleSide}));c.rotation.x=Math.PI/2;c.position.y=h;g.add(c);
  for(let i=-w/2+1;i<w/2;i+=2){const b=new THREE.Mesh(new THREE.BoxGeometry(.25,.25,d),MAT.wood);b.position.set(i,h-.12,0);g.add(b)}}
 addBox(R.x,R.z-d/2-.3,0,w/2+1,.3);addBox(R.x,R.z+d/2+.3,0,w/2+1,.3);addBox(R.x-w/2-.3,R.z,0,.3,d/2+1);addBox(R.x+w/2+.3,R.z,0,.3,d/2+1);
 const dr=new THREE.Mesh(new THREE.PlaneGeometry(1.3,2.3),MAT.door);dr.position.set(0,1.15,d/2-.02);dr.rotation.y=Math.PI;g.add(dr);
 INTER.push({kind:'exit',id:R.id,x:R.x,z:R.z+d/2-.4,name:'Hinausgehen'});
 return g;
}
const put=(g,geo,mat,x,y,z,ry=0,col)=>{const m=new THREE.Mesh(geo,mat);m.position.set(x,y,z);m.rotation.y=ry;g.add(m);if(col)addBox(g.position.x+x,g.position.z+z,ry,col[0],col[1]);return m};
const roomGlow=(g,x,y,z,s=1)=>{const sp=new THREE.Sprite(new THREE.SpriteMaterial({map:glowTex,blending:THREE.AdditiveBlending,depthWrite:false,transparent:true}));sp.position.set(x,y,z);sp.scale.set(s,s,1);g.add(sp)};
const candle=(g,x,y,z)=>{put(g,new THREE.CylinderGeometry(.04,.04,.22,6),cm('#efe6d0'),x,y+.11,z);roomGlow(g,x,y+.3,z,.7)};
function item(R,id,lx,lz,name,t,b){ITEMS[id]={t,b};INTER.push({kind:'item',id,x:R.x+lx,z:R.z+lz,name})}
function doorTo(R,x,z,name){INTER.push({kind:'door',id:R.id,x,z,name});R.door={x,z}}
{
 // Stube der Kaufleute
 const R={id:'stube',name:'Stube der Kaufleute',x:2000,z:0,w:12,d:8,h:3.4,wall:woodTex,floor:boardTex,light:[0,3,0,26],fire:[4.4,1.2,-2.6,8],desc:'Hier versammeln sich die Kaufleute der Gilde – im Warmen.'};
 const g=buildRoom(R);
 put(g,new THREE.BoxGeometry(1.6,2.2,1.3),lam({map:tileTex}),4.6,1.1,-3.2,0,[.8,.65]);put(g,new THREE.BoxGeometry(1.8,.2,1.5),MAT.wood,4.6,2.3,-3.2);roomGlow(g,4.6,.5,-2.5,1.2);
 put(g,new THREE.BoxGeometry(6,.12,1.2),MAT.wood,-.8,.8,-.6,0,[3,.6]);for(const[i,j]of[[-3.6,-1.1],[2,-1.1],[-3.6,-.1],[2,-.1]])put(g,new THREE.BoxGeometry(.12,.8,.12),MAT.wood,i,.4,j);
 for(const j of[-1.6,.4])put(g,new THREE.BoxGeometry(6,.45,.38),MAT.wood,-.8,.23,j,0,[3,.19]);
 for(let k=0;k<6;k++)put(g,new THREE.CylinderGeometry(.07,.08,.2,8),cm('#8a8a90'),-3.2+k*1,.96,-.6+(k%2?.3:-.3));
 candle(g,-2.2,.86,-.6);candle(g,.6,.86,-.6);
 put(g,new THREE.BoxGeometry(1.3,.7,.65),cm('#3a2414'),-4.9,.35,-3.3,0,[.65,.33]);put(g,new THREE.BoxGeometry(1.34,.06,.69),MAT.iron,-4.9,.55,-3.3);put(g,new THREE.BoxGeometry(.08,.72,.69),MAT.iron,-4.5,.36,-3.3);put(g,new THREE.BoxGeometry(.08,.72,.69),MAT.iron,-5.3,.36,-3.3);
 const disc=new THREE.Mesh(new THREE.CircleGeometry(.75,28),lam({map:iconTex('waage'),emissive:0x2a1a0a}));disc.position.set(0,2.2,-3.97);g.add(disc);
 for(const z of[-2,1.2]){const wdw=new THREE.Mesh(new THREE.PlaneGeometry(.9,1.3),lam({map:winTex}));wdw.position.set(-5.97,1.8,z);wdw.rotation.y=Math.PI/2;g.add(wdw)}
 item(R,'ofen',4.6,-2.2,'Kachelofen','Der Kachelofen',['Der Ofen wird von außen beheizt – aus der Küche oder vom Flur. So bleibt die Stube rauchfrei und trotzdem warm. Die Kacheln speichern die Wärme lange.','Von solchen beheizten Räumen hat die „Stube“ ihren Namen. Eine warme Stube war im Winter etwas Besonderes – hier traf man sich gern.']);
 item(R,'lade',-4.9,-2.6,'Lade','Die Lade',['In dieser verschlossenen Truhe, der Lade, bewahrt die Gemeinschaft ihre wichtigsten Dinge auf: die Ordnung mit allen Regeln, Urkunden, das Siegel und die gemeinsame Kasse.','Bei Versammlungen wird die Lade feierlich geöffnet. Solange sie offen ist, gelten strenge Regeln – wer flucht oder streitet, zahlt Strafe. Man sagte: Die Versammlung tagt „vor offener Lade“.']);
 doorTo(R,40.25,22.3,'Stube der Kaufleute');
}
{
 // Ratssaal
 const R={id:'rat',name:'Ratssaal',x:2060,z:0,w:14,d:9,h:3.8,wall:panelTex,floor:boardTex,light:[0,3.4,0,30],fire:[0,1.2,-.6,3],desc:'Hier tagt der Rat der Reichsstadt.'};
 const g=buildRoom(R);
 put(g,new THREE.BoxGeometry(7,.12,1.6),cm('#4a2c18'),0,.82,-.6,0,[3.5,.8]);put(g,new THREE.BoxGeometry(6.6,.76,1.2),cm('#3a2210'),0,.38,-.6);
 for(let k=0;k<4;k++)for(const s of[-1,1]){const c=put(g,new THREE.BoxGeometry(.5,.5,.5),MAT.wood,-2.6+k*1.75,.25,-.6+s*1.25);put(g,new THREE.BoxGeometry(.5,.8,.08),MAT.wood,-2.6+k*1.75,.9,-.6+s*1.5)}
 put(g,new THREE.BoxGeometry(.8,.6,.7),cm('#5a1f1f'),0,.3,-2.6);put(g,new THREE.BoxGeometry(.9,1.9,.12),cm('#3a1a10'),0,1.25,-3.0);
 const ban=new THREE.Mesh(new THREE.PlaneGeometry(1.6,2),lam({map:eagleTex,emissive:0x2a1e08}));ban.position.set(0,2.4,-4.47);g.add(ban);
 put(g,new THREE.BoxGeometry(1.4,.8,.7),cm('#3a2414'),5.6,.4,-3.7,0,[.7,.35]);for(const dx of[-.4,0,.4])put(g,new THREE.BoxGeometry(.12,.18,.06),MAT.iron,5.6+dx,.55,-3.33);
 put(g,new THREE.CylinderGeometry(.09,.09,.04,14),cm('#a0201c'),.9,.9,-.4);put(g,new THREE.CylinderGeometry(.05,.07,.22,8),cm('#8a7a3a'),1.15,.99,-.5);
 put(g,new THREE.BoxGeometry(.4,.02,.3),cm('#e8e0c8'),-.6,.89,-.8);put(g,new THREE.BoxGeometry(.4,.02,.3),cm('#e8e0c8'),-1.8,.89,-.3);
 candle(g,-1.2,.88,-.6);candle(g,1.6,.88,-.6);
 for(const x of[-4.5,4.5]){const wdw=new THREE.Mesh(new THREE.PlaneGeometry(1,1.6),lam({map:winTex}));wdw.position.set(x,2,4.47);wdw.rotation.y=Math.PI;g.add(wdw)}
 item(R,'siegel',1,-.1,'Stadtsiegel','Das Stadtsiegel',['Mit dem Siegel aus Wachs beglaubigt der Rat Urkunden und Briefe. Ein Brief mit dem Stadtsiegel gilt als echt und verbindlich.','Das Siegel wird sorgfältig verwahrt – wer ein Siegel fälscht, wird hart bestraft.']);
 item(R,'truhe',5.6,-2.9,'Urkundentruhe','Die Urkundentruhe',['In der Truhe liegen die wichtigsten Urkunden der Stadt: die Rechte und Freiheiten, die Kaiser und Könige verliehen haben, das Stadtrecht und Verträge mit anderen Städten.','Mit diesen Urkunden kann die Stadt ihre Rechte beweisen. Darum ist die Truhe mit mehreren Schlössern gesichert.']);
 item(R,'adler',0,-3.4,'Reichsadler','Der Reichsadler',['Der Adler ist das Zeichen des Kaisers. Er hängt im Ratssaal, weil Kaysersberg eine Reichsstadt ist: Über der Stadt steht kein Fürst, sondern der Kaiser selbst.']);
 doorTo(R,33,-13.6,'Rathaus');
}
{
 // Schmiede
 const R={id:'schmiede',name:'Schmiede-Werkstatt',x:2120,z:0,w:9,d:8,h:3.6,wall:wallStone,floor:wallStone,ceil:boardTex,light:[0,3,1,10],fire:[-2.8,1.2,-2.8,30],desc:'Esse, Amboss und Hammer – hier wird Eisen geformt.'};
 const g=buildRoom(R);
 put(g,new THREE.BoxGeometry(2.2,1,1.6),MAT.stone,-2.8,.5,-3.1,0,[1.1,.8]);const hood=new THREE.ConeGeometry(1.7,1.8,4);hood.rotateY(Math.PI/4);put(g,hood,MAT.stone,-2.8,2.3,-3.1);put(g,new THREE.BoxGeometry(.7,1.2,.7),MAT.stone,-2.8,3.4,-3.1);
 const em=new THREE.Mesh(new THREE.BoxGeometry(1.4,.06,.9),lam({color:0x401000,emissive:0xff5010,emissiveIntensity:1.2}));em.position.set(-2.8,1.03,-3);g.add(em);roomGlow(g,-2.8,1.3,-2.9,2.4);
 put(g,new THREE.BoxGeometry(.6,.35,1.1),cm('#6a4a2a'),-1.3,.9,-3.2);
 put(g,new THREE.BoxGeometry(.5,.55,.45),cm('#5a3a22'),-.4,.28,-1,0,[.4,.4]);put(g,new THREE.BoxGeometry(.32,.3,.28),MAT.iron,-.4,.7,-1);put(g,new THREE.BoxGeometry(.8,.18,.3),MAT.iron,-.4,.94,-1);const horn=new THREE.ConeGeometry(.12,.45,8);horn.rotateZ(Math.PI/2);put(g,horn,MAT.iron,.18,.94,-1);
 put(g,new THREE.BoxGeometry(1.4,.7,.7),MAT.wood,-3.6,.35,-.6,0,[.7,.35]);put(g,new THREE.BoxGeometry(1.3,.02,.6),lam({color:0x203040,emissive:0x101820}),-3.6,.69,-.6);
 for(let k=0;k<5;k++){put(g,new THREE.BoxGeometry(.06,.6,.05),MAT.iron,4.45,1.6,-2.4+k*.6);put(g,new THREE.BoxGeometry(.06,.14,.22),MAT.iron,4.45,1.95,-2.4+k*.6)}
 for(let k=0;k<4;k++){const hs=new THREE.Mesh(new THREE.TorusGeometry(.12,.025,6,12,Math.PI*1.4),MAT.iron);hs.position.set(4.46,2.5,-2.2+k*.5);hs.rotation.y=Math.PI/2;g.add(hs)}
 item(R,'esse',-2.8,-2,'Esse und Blasebalg','Esse und Blasebalg',['In der Esse glüht Holzkohle. Mit dem Blasebalg bläst der Schmied Luft hinein – dann wird das Feuer so heiß, dass das Eisen rot glüht und sich formen lässt.','Der Rauchfang darüber leitet Rauch und Funken nach oben. Trotzdem bleibt eine Schmiede gefährlich für die Nachbarhäuser.']);
 item(R,'amboss',-.4,-.3,'Amboss','Der Amboss',['Auf dem Amboss formt der Schmied das glühende Eisen mit dem Hammer. Über die Spitze, das Horn, biegt er zum Beispiel Hufeisen rund.']);
 item(R,'trog',-3.6,.2,'Löschtrog','Der Löschtrog',['Im Wassertrog wird das heiße Eisen abgekühlt und dadurch hart. Das Wasser ist auch wichtig, falls ein Funke ein Feuer entfacht.']);
 doorTo(R,-69,15.8,'Schmiede');
}
{
 // Weinkeller
 const R={id:'keller',name:'Weinkeller',x:2180,z:0,w:8,d:14,h:2.2,vault:true,wall:wallStone,floor:wallStone,light:[0,3,-1,9],fire:[0,1.4,2,3],desc:'Kühl, dunkel, gleichmäßig temperiert – hier reift der Wein.'};
 const g=buildRoom(R);
 const cask=new THREE.CylinderGeometry(1.05,1.05,1.8,18);cask.rotateZ(Math.PI/2);const cm1=cm('#7a4a26'),hoop=new THREE.CylinderGeometry(1.08,1.08,.08,18);hoop.rotateZ(Math.PI/2);
 for(const s of[-1,1])for(const z of[-4.6,-2.2,.2,2.6]){put(g,cask,cm1,s*2.8,1.15,z,0,[1.2,.95]);for(const o of[-.6,.6])put(g,hoop,MAT.iron,s*2.8+o,1.15,z);put(g,new THREE.BoxGeometry(1.6,.25,1.8),MAT.wood,s*2.8,.12,z)}
 put(g,new THREE.BoxGeometry(.9,.75,.9),MAT.wood,0,.38,2.4,0,[.45,.45]);put(g,new THREE.CylinderGeometry(.05,.04,.12,8),cm('#c9c0a0'),.2,.81,2.3);put(g,new THREE.CylinderGeometry(.05,.04,.12,8),cm('#c9c0a0'),-.15,.81,2.5);candle(g,0,.75,2.6);
 for(let k=0;k<4;k++)put(g,new THREE.BoxGeometry(2,.2,.5),MAT.stone,0,.1+k*.2,6.2-k*.5);
 item(R,'fass',-2.8,-1.3,'Lagerfass','Die Lagerfässer',['In den großen Fässern gärt und reift der Wein. Ein solches Fass fasst so viel wie viele hundert Krüge.','Im Keller ist es das ganze Jahr über kühl und gleichmäßig – im Sommer wie im Winter. So verdirbt der Wein nicht.']);
 item(R,'kerze',0,1.7,'Kerze','Die Kerze',['Beim Gären entsteht ein Gas, das man weder sieht noch riecht. Es sammelt sich unten im Keller und kann Menschen ersticken lassen.','Darum trägt der Winzer eine Kerze mit sich: Geht die Flamme aus, ist zu viel Gas in der Luft – dann schnell hinaus!']);
 doorTo(R,31,-34.3,'Weinkeller des Winzerhofs');
}
function fadeTo(fn){const f=$('fade');f.style.opacity=1;setTimeout(()=>{fn();setTimeout(()=>f.style.opacity=0,60)},300)}
function enterRoom(id){const R=ROOMS[id];st.outside={x:P.x,z:P.z,yaw:P.yaw};st.inside=id;P.x=R.x;P.z=R.z+R.d/2-1.5;P.y=1.7;P.yaw=0;P.pitch=0;
 snow.visible=false;HEMI.intensity=.32;MOONL.intensity=0;
 roomL.position.set(R.x+R.light[0],R.light[1],R.z+R.light[2]);roomL.intensity=R.light[3];fireL.position.set(R.x+R.fire[0],R.fire[1],R.z+R.fire[2]);fireL.intensity=R.fire[3];fireL.userData.base=R.fire[3];
 $('where').textContent=R.name;$('mini').hidden=true;
 if(!st.rSeen.has(id)){st.rSeen.add(id);hud();toast('Neuer Raum: '+R.name,R.desc)}}
function exitRoom(){const o=st.outside;st.inside=null;const R={x:o.x,z:o.z};P.x=o.x-Math.sin(o.yaw)*-.6;P.z=o.z-Math.cos(o.yaw)*-.6;P.yaw=o.yaw+Math.PI;P.pitch=0;
 snow.visible=true;HEMI.intensity=1.25;MOONL.intensity=.55;roomL.intensity=0;fireL.intensity=0;$('mini').hidden=false;qTimer=0}
function openItem(id){const I=ITEMS[id];st.panel='info';$('iTitle').textContent=I.t;$('iBody').innerHTML=I.b.map(p=>`<p>${p}</p>`).join('');$('info').hidden=false;updHint();checkTask('item',id);setTimeout(()=>$('iClose').focus({preventScroll:true}),0)}

/* ---------- KayKit-Modelle (CC0) ---------- */
async function loadKK(){
 const names=Object.keys(PLACE).concat(['tree_single_A','tree_single_B','trees_B_medium']);const uniq=[...new Set(names)];
 const KK={};
 try{
  const data=KKDATA;
  const map=await new THREE.TextureLoader().loadAsync(KKPNG);map.flipY=false;map.colorSpace=THREE.SRGBColorSpace;const mat=lam({map});
  for(const nm in data){const d=data[nm];const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(d.p,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(d.n,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(d.uv,2));g.setIndex(d.i);KK[nm]={geo:g,mat}}
 }catch(e){console.warn('KayKit',e)}
 // Bäume
 const T={tree_single_A:[],tree_single_B:[],trees_B_medium:[]};
 for(let i=0;i<900&&T.tree_single_A.length+T.tree_single_B.length+T.trees_B_medium.length<260;i++){const x=R(-230,230),z=rnd()<.6?R(-230,-64):R(98,230);
  if(x>38&&z>-150&&z<-60)continue;if(x>-25&&x<55&&z>-96)continue;if(Math.hypot(x-CASTLE.x,z-CASTLE.z)<22)continue;if(!streetClear(x,z,3))continue;const k=pick(['tree_single_A','tree_single_B','trees_B_medium','tree_single_A']);T[k].push([x,groundH(x,z)-.2,z,rnd()*6,k==='trees_B_medium'?R(4.5,6):R(5.5,8)])}
 for(const[x,z]of[[-120,0],[-110,25],[-130,-20],[-100,-40],[120,-10],[135,18],[110,-30],[-118,60],[-130,80],[-10,95],[20,100]])T.tree_single_A.push([x,groundH(x,z),z,rnd()*6,R(6,8)]);
 for(const k in T)(PLACE[k]??=[]).push(...T[k]);
 for(const nm in PLACE){const K=KK[nm];if(!K)continue;const arr=PLACE[nm];const im=new THREE.InstancedMesh(K.geo,K.mat,arr.length);arr.forEach(([x,y,z,a,s],i)=>im.setMatrixAt(i,mtx(x,y,z,a,s)));scene.add(im)}
}
/* Reben */
{
 const P=[];for(let z=-66;z>-140;z-=3.2)for(let x=44;x<165;x+=2.3){if(Math.hypot(x-CASTLE.x,z-CASTLE.z)<30)continue;if(rnd()<.08)continue;P.push([x,groundH(x,z),z])}
 const im=new THREE.InstancedMesh(new THREE.CylinderGeometry(.05,.06,1.5,5),MAT.wood,P.length);P.forEach(([x,y,z],i)=>im.setMatrixAt(i,mtx(x,y+.6,z)));scene.add(im);
 const vm=new THREE.InstancedMesh(new THREE.BoxGeometry(2.1,.5,.3),lam({color:0x4a3a2e}),P.length);P.forEach(([x,y,z],i)=>vm.setMatrixAt(i,mtx(x+1.1,y+.75,z)));scene.add(vm);
}

/* ---------- Schnee & Rauch ---------- */
const SNOW=2600,sp=new Float32Array(SNOW*3),sv=new Float32Array(SNOW);
for(let i=0;i<SNOW;i++){sp[i*3]=-100+R(-35,35);sp[i*3+1]=R(-5,25);sp[i*3+2]=13+R(-35,35);sv[i]=R(.6,1.4)}
const sg=new THREE.BufferGeometry();sg.setAttribute('position',new THREE.BufferAttribute(sp,3));
const snow=new THREE.Points(sg,new THREE.PointsMaterial({map:flakeTex,size:.13,transparent:true,depthWrite:false,color:0xffffff,opacity:.9}));snow.frustumCulled=false;scene.add(snow);
const SMOKE=[];{const ch=[...FORCESMOKE,...CHIMNEYS.filter(c=>!FORCESMOKE.includes(c)&&rnd()<.22).slice(0,26)];for(const c of ch)for(let k=0;k<5;k++){const s=new THREE.Sprite(new THREE.SpriteMaterial({map:smokeTex,transparent:true,depthWrite:false,opacity:.3}));s.position.copy(c);scene.add(s);SMOKE.push({s,o:c,t:k/5,dr:R(.2,.6)})}}

/* ---------- Spielzustand ---------- */
const P={x:-100,z:13,yaw:-Math.PI/2,pitch:.02,y:1.7};
const st={started:false,locked:false,panel:null,keys:{},target:null,qSeen:new Set(),pSeen:new Set(),sSeen:new Set(),rSeen:new Set(),inside:null,outside:null,joy:{x:0,y:0},cur:null};
const nQ=QUARTERS.length,nP=NPCS.length,nS=INTER.filter(i=>i.kind==='sign').length;
function hud(){$('cR').textContent=`Räume ${st.rSeen.size}/4`;$('cA').textContent=`Aufträge ${TASKS.filter(t=>t.done).length}/${TASKS.length}`;$('cQ').textContent=`Viertel ${st.qSeen.size}/${nQ}`;$('cP').textContent=`Gespräche ${st.pSeen.size}/${nP}`;$('cS').textContent=`Tafeln ${st.sSeen.size}/${nS}`}
let toastT=0;function toast(t,s){$('tT').textContent=t;$('tS').textContent=s||'';$('toast').classList.add('on');clearTimeout(toastT);toastT=setTimeout(()=>$('toast').classList.remove('on'),4800)}

/* Steuerung */
const lock=()=>{if(isTouch||st.panel)return;try{const r=canvas.requestPointerLock();if(r&&r.catch)r.catch(()=>{})}catch(e){}};
document.addEventListener('pointerlockchange',()=>{st.locked=document.pointerLockElement===canvas;updHint()});
function updHint(){$('hint').hidden=!(st.started&&!isTouch&&!st.locked&&!st.panel);$('help').hidden=isTouch||!st.started||!!st.panel}
let drag=null;
canvas.addEventListener('mousedown',e=>{if(!st.started||st.panel||isTouch)return;if(st.locked){if(st.target)interact();return}drag={x:e.clientX,y:e.clientY,moved:0};lock()});
addEventListener('mouseup',()=>{drag=null});
addEventListener('mousemove',e=>{if(st.panel)return;if(st.locked){look(e.movementX,e.movementY)}else if(drag){look(e.clientX-drag.x,e.clientY-drag.y);drag.x=e.clientX;drag.y=e.clientY}});
function look(dx,dy){P.yaw-=dx*.0024;P.pitch=Math.max(-1.3,Math.min(1.3,P.pitch-dy*.0024))}
addEventListener('keydown',e=>{st.keys[e.code]=true;
 if(e.code==='KeyM'&&st.started){st.panel==='map'?closePanel():(st.panel||openMap())}
 if(e.code==='KeyB'&&st.started){st.panel==='book'?closePanel():(st.panel||openBook())}
 if(e.code==='KeyE'&&st.started&&!st.panel&&st.target)interact();
 if(e.code==='Escape'&&st.panel)closePanel();});
addEventListener('keyup',e=>{st.keys[e.code]=false});
addEventListener('blur',()=>{st.keys={}});
// Touch
if(isTouch){
 const joy=$('joy'),knob=$('knob');let jid=null,jc=null;
 joy.addEventListener('touchstart',e=>{const t=e.changedTouches[0];jid=t.identifier;const r=joy.getBoundingClientRect();jc={x:r.left+r.width/2,y:r.top+r.height/2};e.preventDefault()},{passive:false});
 const jm=e=>{for(const t of e.changedTouches)if(t.identifier===jid){let dx=t.clientX-jc.x,dy=t.clientY-jc.y;const d=Math.hypot(dx,dy),m=55;if(d>m){dx*=m/d;dy*=m/d}knob.style.transform=`translate(${dx}px,${dy}px)`;st.joy={x:dx/m,y:dy/m}}e.preventDefault()};
 const je=e=>{for(const t of e.changedTouches)if(t.identifier===jid){jid=null;st.joy={x:0,y:0};knob.style.transform=''}};
 joy.addEventListener('touchmove',jm,{passive:false});joy.addEventListener('touchend',je);joy.addEventListener('touchcancel',je);
 const lk={};
 canvas.addEventListener('touchstart',e=>{for(const t of e.changedTouches)lk[t.identifier]={x:t.clientX,y:t.clientY};e.preventDefault()},{passive:false});
 canvas.addEventListener('touchmove',e=>{for(const t of e.changedTouches){const o=lk[t.identifier];if(!o||st.panel)continue;look((t.clientX-o.x)*1.6,(t.clientY-o.y)*1.6);o.x=t.clientX;o.y=t.clientY}e.preventDefault()},{passive:false});
 canvas.addEventListener('touchend',e=>{for(const t of e.changedTouches)delete lk[t.identifier]});
 $('bTalk').addEventListener('click',()=>{if(st.target)interact()});
 $('bBook').addEventListener('click',()=>{st.panel==='book'?closePanel():openBook()});
 $('bMap').addEventListener('click',()=>{st.panel==='map'?closePanel():openMap()});
}
$('mini').addEventListener('click',()=>{if(!st.panel)openMap()});

/* Dialoge */
function interact(){const t=st.target;if(!t)return;
 if(t.kind==='door'){fadeTo(()=>enterRoom(t.id));return}if(t.kind==='exit'){fadeTo(exitRoom);return}
 if(document.pointerLockElement)document.exitPointerLock();
 if(t.kind==='npc')openTalk(t.npc);else if(t.kind==='item')openItem(t.id);else openInfo(t.id)}
function openTalk(n){st.panel='dlg';st.cur=n;n.talking=true;$('dName').textContent=n.name;$('dRole').textContent=n.role;$('dText').textContent=n.hi;n.asked??=new Set();renderOpts(n);$('dlg').hidden=false;updHint();
 if(!st.pSeen.has(n.id)){st.pSeen.add(n.id);hud()}}
function renderOpts(n){const o=$('dOpts');o.innerHTML='';n.t.forEach(([q,a],i)=>{const b=document.createElement('button');b.textContent=q;if(n.asked.has(i))b.className='done';b.onclick=()=>{n.asked.add(i);$('dText').textContent=a;renderOpts(n);checkTask('npc',n.id,i)};o.appendChild(b)});
 const by=document.createElement('button');by.className='bye';by.textContent='Auf Wiedersehen';by.onclick=closePanel;o.appendChild(by);setTimeout(()=>o.querySelector('button')?.focus({preventScroll:true}),0)}
function openInfo(id){const I=INFOS[id];st.panel='info';$('iTitle').textContent=I.t;$('iBody').innerHTML=I.b.map(p=>`<p>${p}</p>`).join('')+(I.a?`<p class="aside">${I.a}</p>`:'');$('info').hidden=false;updHint();if(!st.sSeen.has(id)){st.sSeen.add(id);hud()}checkTask('sign',id);setTimeout(()=>$('iClose').focus({preventScroll:true}),0)}
$('iClose').onclick=closePanel;$('mapClose').onclick=closePanel;
$('map').addEventListener('click',e=>{if(e.target.id==='map')closePanel()});
function closePanel(){if(st.cur){st.cur.talking=false;st.cur=null}$('dlg').hidden=$('info').hidden=$('map').hidden=$('book').hidden=true;st.panel=null;st.keys={};updHint();if(!isTouch&&st.started)lock()}

/* Auftragsbuch */
const TASKS=[
 {q:'Warum liegt der Markt mitten in der Stadt?',tip:'Frag die Marktfrau auf dem Marktplatz.',by:[['npc','markt',0],['sign','markt']],m:'Am Markt kreuzen sich die Wege. Handel, Rathaus und Kirche bilden das Zentrum.'},
 {q:'Wer regiert die Stadt – und wo?',tip:'Vor dem Rathaus am Markt steht ein Ratsherr.',by:[['npc','rat',0],['npc','rat',1],['sign','rathaus']],m:'Der Rat der Reichsstadt tagt im Rathaus am Markt. Wo gehandelt wird, braucht es Aufsicht.'},
 {q:'Was unterscheidet eine Zunft von einer Gilde?',tip:'Vor der Stube der Kaufleute am Markt steht ein Kaufmann. Es gibt auch eine Tafel dazu.',by:[['npc','kaufmann',1],['sign','zunft']],m:'Zunft = Handwerker eines Gewerbes, Gilde = Kaufleute. Beide treffen sich in ihrer Stube.'},
 {q:'Warum arbeiten die Gerber am Fluss – und warum flussabwärts?',tip:'Geh am Fluss entlang nach Osten, hinter die Häuser an der Hauptstraße.',by:[['npc','gerber',1]],m:'Gerber brauchen viel Wasser. Gestank und Schmutzwasser sollen die Stadt verlassen – also an den Rand, flussabwärts.'},
 {q:'Warum steht die Schmiede gleich am Stadttor?',tip:'Die Schmiede ist beim Obertor im Westen, wo du hereingekommen bist.',by:[['npc','schmied',0],['npc','schmied',1]],m:'Am Tor kommen Fuhrleute mit Pferden und Wagen an. Feuer und Lärm bleiben am Rand.'},
 {q:'Warum wohnen die Winzer im Norden der Stadt?',tip:'Folge dem Weg vom Markt Richtung Burg und bieg in die Winzergasse ein.',by:[['npc','winzerin',0]],m:'Vom Burgtor ist es nicht weit zu den Reben am Hang. Unter den Häusern liegen die Weinkeller.'},
 {q:'Wozu braucht die Stadt eine Mauer?',tip:'Sprich mit dem Torwächter am Obertor oder lies die Tafel dort.',by:[['npc','wache',0],['sign','mauer']],m:'Die Mauer schützt die Stadt und zeigt: Hier drinnen gilt Stadtrecht.'},
 {q:'Wer kümmert sich um Alte, Kranke und Arme?',tip:'Folge der Oberen Gasse nach Westen, bis zum großen Haus an der Mauer.',by:[['npc','spital',0],['npc','spital',1],['sign','spital']],m:'Das Spital an der ruhigen Mauer versorgt Alte, Kranke, Arme und Reisende. Es lebt von Stiftungen der Bürger.'},
 {q:'Warum liegt das Kornhaus gleich beim Markt?',tip:'Das große Lagerhaus steht an der Hauptstraße, westlich vom Markt.',by:[['npc','korn',2],['sign','kornhaus']],m:'Bauern liefern, Bäcker kaufen, der Rat wacht – alles am Markt. Vorräte schützen vor Hunger.'},
 {q:'Was bewahrt eine Gemeinschaft in ihrer Lade auf?',tip:'Geh in die Stube der Kaufleute am Markt (Tür links neben dem Kaufmann) und sieh dich um.',by:[['item','lade'],['npc','gildenmeister',1]],m:'In der Lade liegen Ordnung, Urkunden, Siegel und Kasse. Versammlungen tagen „vor offener Lade“.'},
 {q:'Warum hat ein Winzerhaus einen tiefen Keller?',tip:'Steig im Winzerhof in der Winzergasse in den Keller hinab.',by:[['npc','keller',0],['item','fass']],m:'Im Keller ist es das ganze Jahr kühl und gleichmäßig – so verdirbt der Wein nicht.'},
 {q:'Warum steht über der Stadt eine Burg?',tip:'Nimm den Burgweg durch das Burgtor im Norden den Hang hinauf.',by:[['npc','burgwache',0],['sign','burg']],m:'Die Burg kontrolliert das Weisstal, den Weg zwischen Rheinebene und Lothringen. Unter ihr wuchs die Stadt.'},
];
TASKS.forEach(t=>{t.done=false;t.showTip=false});
function checkTask(kind,id,idx){for(const t of TASKS){if(t.done)continue;if(t.by.some(b=>b[0]===kind&&b[1]===id&&(b[2]===undefined||b[2]===idx))){t.done=true;hud();const n=TASKS.filter(x=>x.done).length;
  if(n===TASKS.length)toast('Alle Aufträge erledigt!','Öffne dein Auftragsbuch'+(isTouch?'':' (B)')+' und sieh dir an, was du herausgefunden hast.');else toast('Auftrag erledigt ('+n+'/'+TASKS.length+')',t.q);
  if(kind==='npc')$('dText').insertAdjacentHTML('beforeend','<br><small style="color:#b3262f;font-weight:700">✔ Auftrag erledigt – steht jetzt in deinem Auftragsbuch.</small>')}}}
function renderBook(){
 const all=TASKS.every(t=>t.done);$('bSum').hidden=!all;
 if(all)$('bSum').innerHTML='<h3>Das hast du herausgefunden</h3><table><tr><td>In der Mitte</td><td>Markt, Rathaus, Kirche, Kaufleute, Kornhaus und Pranger: Handel, Verwaltung, Vorräte und Glaube brauchen viele Menschen und kurze Wege.</td></tr><tr><td>Am Stadtrand</td><td>Schmiede, Gerber und Färber: Feuer, Lärm und Gestank sollen die Stadt nicht stören.</td></tr><tr><td>Am Fluss</td><td>Gerber und Färber brauchen viel Wasser – flussabwärts, damit ihr Schmutzwasser die Stadt verlässt. Auch die Badstube braucht Wasser und Feuerholz.</td></tr><tr><td>Am Tor und Hang</td><td>Schmiede bei den Fuhrleuten, Winzer nah an ihren Reben: kurze Wege zu Kunden und Rohstoffen.</td></tr><tr><td>Ruhig an der Mauer</td><td>Das Spital: Kranke brauchen Ruhe und Platz für Garten und Vorräte.</td></tr><tr><td>Oben und außen</td><td>Burg und Mauer schützen die Stadt und kontrollieren das Tal.</td></tr></table><p style="margin:10px 0 0"><b>Merke:</b> Jedes Gewerbe liegt dort, wo es das findet, was es braucht – und wo es andere am wenigsten stört. So entsteht die funktionsräumliche Gliederung der Stadt.</p>';
 $('bList').innerHTML=TASKS.map((t,i)=>`<li class="${t.done?'ok':''}"><span class="box"></span><div><b>${t.q}</b>${t.done?`<div class="merk">${t.m}</div>`:`<div class="tip">${t.showTip?t.tip:`<button data-i="${i}">Tipp zeigen</button>`}</div>`}</div></li>`).join('');
 $('bList').querySelectorAll('button[data-i]').forEach(b=>b.onclick=()=>{TASKS[b.dataset.i].showTip=true;renderBook()});
}
function openBook(){if(document.pointerLockElement)document.exitPointerLock();st.panel='book';renderBook();$('book').hidden=false;updHint();setTimeout(()=>$('bClose').focus({preventScroll:true}),0)}
$('bClose').onclick=()=>closePanel();

/* Karte */
const BOUNDS={x1:-115,x2:120,z1:-140,z2:98};
function drawMap(c,W,H,cx,cz,sc,full){
 c.save();c.fillStyle='#eef1f6';c.fillRect(0,0,W,H);
 const X=x=>W/2+(x-cx)*sc,Z=z=>H/2+(z-cz)*sc;
 // Hang
 const g=c.createRadialGradient(X(CASTLE.x),Z(CASTLE.z),0,X(CASTLE.x),Z(CASTLE.z),70*sc);g.addColorStop(0,'rgba(120,130,150,.35)');g.addColorStop(1,'rgba(120,130,150,0)');c.fillStyle=g;c.fillRect(0,0,W,H);
 c.fillStyle='rgba(140,150,170,.12)';c.fillRect(0,0,W,Z(-60));c.fillRect(0,Z(95),W,H);
 for(const q of QUARTERS){if(q.id==='fluss')continue;const s=st.qSeen.has(q.id);for(const[a,b,cc,d]of q.r){c.fillStyle=s?q.c+'66':'rgba(150,155,170,.16)';c.fillRect(X(a),Z(cc),(b-a)*sc,(d-cc)*sc)}}
 // Fluss
 c.strokeStyle='#4f86b8';c.lineWidth=11*sc;c.lineCap='round';c.beginPath();for(let x=-260;x<=260;x+=6){const z=riverZ(x);x===-260?c.moveTo(X(x),Z(z)):c.lineTo(X(x),Z(z))}c.stroke();
 // Straßen
 c.strokeStyle='#b8ab9a';c.lineJoin='round';for(const s of STREETS){c.lineWidth=s.w*sc;c.beginPath();s.p.forEach(([x,z],i)=>i?c.lineTo(X(x),Z(z)):c.moveTo(X(x),Z(z)));c.stroke()}
 c.fillStyle='#cbbfae';c.fillRect(X(20),Z(-14),26*sc,34*sc);
 // Häuser
 for(const h of HOUSES){const k=corners(h);c.fillStyle=h.k==='kirche'?'#6b5a80':'#6d6560';c.beginPath();k.forEach(([x,z],i)=>i?c.lineTo(X(x),Z(z)):c.moveTo(X(x),Z(z)));c.fill()}
 // Mauer
 c.strokeStyle='#3c3a3f';c.lineWidth=Math.max(1.5,1.6*sc);for(const[a,b]of WALLS){c.beginPath();c.moveTo(X(a[0]),Z(a[1]));c.lineTo(X(b[0]),Z(b[1]));c.stroke()}
 c.fillStyle='#3c3a3f';c.beginPath();c.arc(X(CASTLE.x),Z(CASTLE.z),5*sc,0,7);c.fill();
 if(full){
  c.font=`700 ${Math.max(12,Math.min(17,sc*6))}px "Alegreya Sans",sans-serif`;c.textAlign='center';
  for(const q of QUARTERS){if(!st.qSeen.has(q.id))continue;const[a,b,cc,d]=q.r[0];const lx=q.id==='fluss'?X(-10):X((a+b)/2),lz=q.id==='fluss'?Z(riverZ(-10)+1):Z((cc+d)/2);c.lineWidth=4;c.strokeStyle='rgba(255,255,255,.9)';c.strokeText(q.n,lx,lz);c.fillStyle='#1c1e28';c.fillText(q.n,lx,lz)}
  for(const i of INTER){c.beginPath();c.arc(X(i.x),Z(i.z),i.kind==='npc'?5:4,0,7);const seen=i.kind==='npc'?st.pSeen.has(i.id):st.sSeen.has(i.id);if(i.kind==='npc'){c.fillStyle=seen?'#b3262f':'#fff';c.strokeStyle='#b3262f'}else{c.fillStyle=seen?'#5b3d26':'#fff';c.strokeStyle='#5b3d26'}c.lineWidth=2;c.fill();c.stroke()}
 }
 // Spieler
 const pp=st.inside?st.outside:P;c.translate(X(pp.x),Z(pp.z));c.rotate(-pp.yaw);c.fillStyle='#b3262f';c.strokeStyle='#fff';c.lineWidth=2;c.beginPath();c.moveTo(0,-11);c.lineTo(7,8);c.lineTo(0,4);c.lineTo(-7,8);c.closePath();c.fill();c.stroke();
 c.restore();
}
function openMap(){if(document.pointerLockElement)document.exitPointerLock();st.panel='map';$('map').hidden=false;updHint();
 const cv=$('mapc'),r=cv.getBoundingClientRect(),d=Math.min(devicePixelRatio,2);cv.width=r.width*d;cv.height=r.height*d;const c=cv.getContext('2d');c.scale(d,d);
 const sc=Math.min(r.width/(BOUNDS.x2-BOUNDS.x1),r.height/(BOUNDS.z2-BOUNDS.z1));drawMap(c,r.width,r.height,(BOUNDS.x1+BOUNDS.x2)/2,(BOUNDS.z1+BOUNDS.z2)/2,sc,true);
 $('lg').innerHTML=QUARTERS.map(q=>{const s=st.qSeen.has(q.id);return `<li class="${s?'':'no'}"><i style="background:${s?q.c:'#c9ccd6'}"></i><span><b>${s?q.n:'Noch nicht entdeckt'}</b>${s?'<br>'+q.d:''}</span></li>`}).join('');
 setTimeout(()=>$('mapClose').focus({preventScroll:true}),0)}
const mini=$('mini').getContext('2d');

/* ---------- Schleife ---------- */
const clock=new THREE.Clock();const tmpV=new THREE.Vector3();let qTimer=0,lastQ=null;
function frame(){
 const dt=Math.min(.05,clock.getDelta()),T=clock.elapsedTime;
 if(st.started&&!st.panel){
  let f=0,s=0;const k=st.keys;if(k.KeyW||k.ArrowUp)f+=1;if(k.KeyS||k.ArrowDown)f-=1;if(k.KeyD||k.ArrowRight)s+=1;if(k.KeyA||k.ArrowLeft)s-=1;
  f-=st.joy.y;s+=st.joy.x;const l=Math.hypot(f,s);if(l>1){f/=l;s/=l}
  const sp=(k.ShiftLeft||k.ShiftRight||Math.hypot(st.joy.x,st.joy.y)>.95?7.5:4.2)*dt;
  const fx=-Math.sin(P.yaw),fz=-Math.cos(P.yaw),rx=Math.cos(P.yaw),rz=-Math.sin(P.yaw);
  const nx=P.x+(fx*f+rx*s)*sp,nz=P.z+(fz*f+rz*s)*sp;
  const ok=(x,z)=>!(groundH(x,z)<-.5&&!onBridge(x,z))&&(st.inside||(x>-200&&x<200&&z>-200&&z<180));
  const p={x:P.x,z:P.z};if(ok(nx,nz)){p.x=nx;p.z=nz}else if(ok(nx,P.z))p.x=nx;else if(ok(P.x,nz))p.z=nz;
  resolve(p,.42);if(ok(p.x,p.z)){P.x=p.x;P.z=p.z}
  const ty=floorH(P.x,P.z)+1.7;P.y+=(ty-P.y)*Math.min(1,dt*10);
  const bob=l>.1?Math.sin(T*9)*.04*Math.min(1,l):0;camera.position.set(P.x,P.y+bob,P.z);
 }else camera.position.set(P.x,P.y,P.z);
 camera.rotation.set(P.pitch,P.yaw,0);
 // Ziel suchen
 st.target=null;if(st.started&&!st.panel){let best=3.6;const fx=-Math.sin(P.yaw),fz=-Math.cos(P.yaw);for(const i of INTER){const dx=i.x-P.x,dz=i.z-P.z,d=Math.hypot(dx,dz);if(d<best&&(dx*fx+dz*fz)/d>.45){best=d;st.target=i}}}
 const pr=$('prompt');if(st.target){pr.hidden=false;const k=st.target.kind;pr.innerHTML=(isTouch?'':'<b>E</b> · ')+(k==='npc'?`Mit ${st.target.name} sprechen`:k==='door'?`Eintreten: ${st.target.name}`:k==='exit'?'Hinausgehen':k==='item'?`Ansehen: ${st.target.name}`:`Tafel lesen: ${st.target.name}`);if(isTouch)$('bTalk').textContent={npc:'Sprechen',door:'Eintreten',exit:'Hinaus',item:'Ansehen',sign:'Lesen'}[k]}else pr.hidden=true;
 if(isTouch)$('bTalk').hidden=!st.target;
 // NPCs
 for(const n of NPCS){const g=n.obj;let ta=n.base;const dx=P.x-n.x,dz=P.z-n.z,d=Math.hypot(dx,dz);if(n.talking||d<4.5)ta=Math.atan2(dx,dz);let da=((ta-g.rotation.y+Math.PI)%(Math.PI*2)+Math.PI*2)%(Math.PI*2)-Math.PI;g.rotation.y+=da*Math.min(1,dt*4);g.scale.y=(n.kid?.72:1)*(1+Math.sin(T*1.6+n.x)*.008)}
 // Namen
 for(const{el,n}of LABELS){const d=Math.hypot(n.x-P.x,n.z-P.z);if(d>14||st.panel==='map'){el.hidden=true;continue}tmpV.set(n.x,n.obj.position.y+2.35,n.z).project(camera);if(tmpV.z>1){el.hidden=true;continue}el.hidden=false;el.style.left=(tmpV.x*.5+.5)*innerWidth+'px';el.style.top=(-tmpV.y*.5+.5)*innerHeight+'px';el.style.opacity=Math.min(1,(14-d)/4)}
 // Schnee
 const a=sg.attributes.position.array;for(let i=0;i<SNOW;i++){const j=i*3;a[j+1]-=sv[i]*1.4*dt;a[j]+=Math.sin(T*.7+i)*.25*dt;if(a[j+1]<P.y-7)a[j+1]+=31;else if(a[j+1]>P.y+25)a[j+1]-=31;if(a[j]<P.x-35)a[j]+=70;else if(a[j]>P.x+35)a[j]-=70;if(a[j+2]<P.z-35)a[j+2]+=70;else if(a[j+2]>P.z+35)a[j+2]-=70}sg.attributes.position.needsUpdate=true;
 for(const m of SMOKE){m.t+=dt*.12;if(m.t>1)m.t-=1;m.s.position.set(m.o.x+m.t*m.dr*4,m.o.y+m.t*6,m.o.z+Math.sin(m.t*3)*.4);const sc=.8+m.t*2.6;m.s.scale.set(sc,sc,1);m.s.material.opacity=.32*(1-m.t)*Math.min(1,m.t*6)}
 if(st.inside&&fireL.userData.base)fireL.intensity=fireL.userData.base*(.8+.2*Math.sin(T*11)*Math.sin(T*4.3));
 for(const L of PLIGHTS)L.l.intensity=L.base*(.88+.12*Math.sin(T*7+L.ph)*Math.sin(T*3.1+L.ph*2));
 // Viertel
 qTimer-=dt;if(st.started&&!st.inside&&qTimer<=0){qTimer=.3;const q=quarterAt(P.x,P.z);const w=$('where');w.textContent=q?q.n:'Vor der Stadt';if(q&&!st.qSeen.has(q.id)){st.qSeen.add(q.id);hud();toast('Neues Viertel entdeckt: '+q.n,q.d)}}
 if(st.started&&!st.inside){mini.save();mini.clearRect(0,0,340,340);mini.beginPath();mini.arc(170,170,170,0,7);mini.clip();drawMap(mini,340,340,(st.inside?st.outside:P).x,(st.inside?st.outside:P).z,2.2,false);mini.restore()}
 renderer.render(scene,camera);requestAnimationFrame(frame);
}

/* ---------- Start ---------- */
camera.position.set(P.x,P.y,P.z);
(async()=>{
 try{await Promise.race([document.fonts.load('700 40px Alegreya'),new Promise(r=>setTimeout(r,2500))])}catch(e){}
 await loadKK();setLoad('Bereit.');$('go').disabled=false;$('go').focus();
})();
requestAnimationFrame(frame);
if(location.hash==='#dev')window.__k={P,st};
$('go').onclick=()=>{$('start').hidden=true;st.started=true;['hud','mini','where'].forEach(i=>$(i).hidden=false);if(isTouch)$('touch').hidden=false;else $('help').hidden=false;hud();lock();updHint();setTimeout(()=>toast('Willkommen vor dem Obertor','Dein Auftragsbuch'+(isTouch?' (Aufträge)':' (B)')+' sagt dir, was du herausfinden sollst. Die Tafel rechts erklärt den Anfang.'),600)};
}
