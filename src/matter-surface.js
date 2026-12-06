// Programmable-matter interface surface.
// Physics = Hanakata's puckered sheet (sources/programmable-matter), same equations and
// lattice as automind/resonance/matter.py (forces verified against energy there and in tests).
// The app's pages are states of the matter: switching page sets the conditions and the
// units physically re-settle into that page's pattern. No app logic lives here.
let TOPO=null;
export async function startMatterSurface(){
  const raw=await (await fetch('/src/matter_square48.json')).json();
  TOPO={L:raw.L,ij:raw.ij,bonds:raw.bonds.flat(),dih:raw.dihedrals.flat()};
  boot();
}
function boot(){


// ---- Topology: exported verbatim from Hanakata's init_pbc_square48_sp2_checker.gsd ----


// ---- Parameters from planar-sheet/npt/puckers/afm/48/in.sheet_npt.py ----
const L = TOPO.L, N = TOPO.ij.length;
const kstretch = 100, frac = 0.1, height = 0.45, order = -1, spx = 2;
const r0 = [1.0, Math.SQRT2, 1.0*(1+frac), Math.sqrt(2+2*frac+frac*frac)]; // A,B,C,D
const P = { kT: 0.10, lam: 0, kappa: 2.0 };   // lam = 0  ->  the original two-state model
const dt = 0.005, gamma = 1.0, substeps = 12;

const bonds = Int32Array.from(TOPO.bonds), NB = bonds.length/3;
const dih = Int32Array.from(TOPO.dih), ND = dih.length/4;
const X = new Float64Array(3*N), V = new Float64Array(3*N), F = new Float64Array(3*N);
const isP = new Uint8Array(N);

// pucker sites: (i,j) both even, as in the original spin=0, spx=spy=2
for (let a=0;a<N;a++){ const [i,j]=TOPO.ij[a]; isP[a] = (i%spx===0 && j%spx===0)?1:0; }
// edge neighbours of each pucker site = its type-C bonds
const nbr = Array.from({length:N},()=>[]);
for (let k=0;k<NB;k++){ const a=bonds[3*k],b=bonds[3*k+1],t=bonds[3*k+2];
  if (t===2){ if(isP[a]) nbr[a].push(b); if(isP[b]) nbr[b].push(a); } }
const puck = []; for (let a=0;a<N;a++) if (isP[a]) puck.push(a);

// ---- 13 positions: centre + 12 icosahedron vertices, one vertex pair on the sheet normal ----
// so the original up/down puckers are exactly two of the twelve.
const ICO = [[0,0,1]];
const zr = 1/Math.sqrt(5), rr = 2/Math.sqrt(5);
for (let k=0;k<5;k++){ const t=2*Math.PI*k/5; ICO.push([rr*Math.cos(t), rr*Math.sin(t),  zr]); }
for (let k=0;k<5;k++){ const t=2*Math.PI*(k+.5)/5; ICO.push([rr*Math.cos(t), rr*Math.sin(t), -zr]); }
ICO.push([0,0,-1]);
const WELLS = [[0,0,0]].concat(ICO.map(e=>e.map(c=>c*height))); // index 0 = centre, 1..12 = directions

function mi(d){ return d - L*Math.round(d/L); } // periodic minimum image (box Lx=Ly=48)

function init(){
  for (let a=0;a<N;a++){
    const [i,j]=TOPO.ij[a];
    X[3*a]=i; X[3*a+1]=j; X[3*a+2]=0; V[3*a]=V[3*a+1]=V[3*a+2]=0;
    if (isP[a]) X[3*a+2] = height*Math.pow(order, i/spx + j/spx); // AFM checker start, as original
  }
}

const U = new Float64Array(3*N);           // pucker displacement relative to its 4 neighbours
const state = new Int8Array(N).fill(-1);
function puckerDisp(a){
  let ux=0,uy=0,uz=0; const n=nbr[a];
  for (const b of n){ ux+=mi(X[3*b]-X[3*a]); uy+=mi(X[3*b+1]-X[3*a+1]); uz+=X[3*b+2]-X[3*a+2]; }
  U[3*a]=-ux/n.length; U[3*a+1]=-uy/n.length; U[3*a+2]=-uz/n.length;
}
function nearestWell(a){
  let best=0,bd=1e9;
  for (let w=0;w<13;w++){ const dx=U[3*a]-WELLS[w][0],dy=U[3*a+1]-WELLS[w][1],dz=U[3*a+2]-WELLS[w][2];
    const d=dx*dx+dy*dy+dz*dz; if(d<bd){bd=d;best=w;} }
  return best;
}

let Epot=0;
function forces(){
  F.fill(0); Epot=0;
  // harmonic bonds: V = k/2 (r - r0)^2   (HOOMD md.bond.harmonic)
  for (let k=0;k<NB;k++){
    const a=bonds[3*k],b=bonds[3*k+1],t=bonds[3*k+2];
    const dx=mi(X[3*b]-X[3*a]),dy=mi(X[3*b+1]-X[3*a+1]),dz=X[3*b+2]-X[3*a+2];
    const r=Math.sqrt(dx*dx+dy*dy+dz*dz), dr=r-r0[t];
    Epot+=0.5*kstretch*dr*dr;
    const f=-kstretch*dr/r;
    F[3*b]+=f*dx;F[3*b+1]+=f*dy;F[3*b+2]+=f*dz; F[3*a]-=f*dx;F[3*a+1]-=f*dy;F[3*a+2]-=f*dz;
  }
  // dihedrals: V = k/2 (1 + d cos(n phi)), d=1, n=1  (HOOMD md.dihedral.harmonic), flat sheet = phi = pi
  const K=P.kappa;
  for (let k=0;k<ND;k++){
    const i1=dih[4*k],i2=dih[4*k+1],i3=dih[4*k+2],i4=dih[4*k+3];
    const b1x=mi(X[3*i2]-X[3*i1]),b1y=mi(X[3*i2+1]-X[3*i1+1]),b1z=X[3*i2+2]-X[3*i1+2];
    const b2x=mi(X[3*i3]-X[3*i2]),b2y=mi(X[3*i3+1]-X[3*i2+1]),b2z=X[3*i3+2]-X[3*i2+2];
    const b3x=mi(X[3*i4]-X[3*i3]),b3y=mi(X[3*i4+1]-X[3*i3+1]),b3z=X[3*i4+2]-X[3*i3+2];
    const mx=b1y*b2z-b1z*b2y,my=b1z*b2x-b1x*b2z,mz=b1x*b2y-b1y*b2x;
    const nx=b2y*b3z-b2z*b3y,ny=b2z*b3x-b2x*b3z,nz=b2x*b3y-b2y*b3x;
    const m2=mx*mx+my*my+mz*mz,n2=nx*nx+ny*ny+nz*nz; if(m2<1e-12||n2<1e-12) continue;
    const b2l=Math.sqrt(b2x*b2x+b2y*b2y+b2z*b2z);
    const phi=Math.atan2(b2l*(b1x*nx+b1y*ny+b1z*nz), mx*nx+my*ny+mz*nz);
    Epot+=0.5*K*(1+Math.cos(phi));
    const dV=-0.5*K*Math.sin(phi);
    const c1=dV*b2l/m2, c4=-dV*b2l/n2;
    const f1x=c1*mx,f1y=c1*my,f1z=c1*mz, f4x=c4*nx,f4y=c4*ny,f4z=c4*nz;
    const p=(b1x*b2x+b1y*b2y+b1z*b2z)/(b2l*b2l), q=(b3x*b2x+b3y*b2y+b3z*b2z)/(b2l*b2l);
    F[3*i1]+=f1x;F[3*i1+1]+=f1y;F[3*i1+2]+=f1z;
    F[3*i4]+=f4x;F[3*i4+1]+=f4y;F[3*i4+2]+=f4z;
    F[3*i2]+=(-p-1)*f1x+q*f4x; F[3*i2+1]+=(-p-1)*f1y+q*f4y; F[3*i2+2]+=(-p-1)*f1z+q*f4z;
    F[3*i3]+=(-q-1)*f4x+p*f1x; F[3*i3+1]+=(-q-1)*f4y+p*f1y; F[3*i3+2]+=(-q-1)*f4z+p*f1z;
  }
  // extension (not in the original): 13-well site term, V = lam |u - w|^2 to the nearest of the 13 positions
  for (const a of puck){
    puckerDisp(a); const w=nearestWell(a); state[a]=w;
    if (P.lam<=0) continue;
    const ex=U[3*a]-WELLS[w][0],ey=U[3*a+1]-WELLS[w][1],ez=U[3*a+2]-WELLS[w][2];
    Epot+=P.lam*(ex*ex+ey*ey+ez*ez);
    const fx=-2*P.lam*ex,fy=-2*P.lam*ey,fz=-2*P.lam*ez, n=nbr[a], s=1/n.length;
    F[3*a]+=fx;F[3*a+1]+=fy;F[3*a+2]+=fz;
    for (const b of n){ F[3*b]-=fx*s;F[3*b+1]-=fy*s;F[3*b+2]-=fz*s; }
  }
}

function gauss(){ let u=0,v=0; while(!u)u=Math.random(); v=Math.random(); return Math.sqrt(-2*Math.log(u))*Math.cos(2*Math.PI*v); }
function step(){ // Langevin dynamics, constant box (see notes: the original used NPT)
  const c=Math.sqrt(2*gamma*P.kT*dt);
  for (let k=0;k<3*N;k++){ V[k]+=dt*(F[k]-gamma*V[k])+c*gauss(); X[k]+=dt*V[k]; }
  for (let a=0;a<N;a++){ X[3*a]=((X[3*a]%L)+L)%L; X[3*a+1]=((X[3*a+1]%L)+L)%L; }
  forces();
}


// ---- page states: home keeps Hanakata's original order; each other page favours
// one of the twelve icosahedron directions; the last pages rest toward the centre.
const PAGES=['network','chart','jyotish','life','decide','library','coach','ideas','daily','cultivation','experiments','stellar','apps','settings'];
let FIELD=0, FDIR=ICO[0];
function pageConditions(name){
  const k=PAGES.indexOf(name);
  if(k<=0) return {kT:0.10,lam:0,field:0,dir:0};
  if(k>=13) return {kT:0.05,lam:120,field:0,dir:0};
  return {kT:0.22,lam:150,field:12,dir:k-1};
}
function setPage(name){ const c=pageConditions(name); P.kT=c.kT; P.lam=c.lam; FIELD=c.field; FDIR=ICO[c.dir]; }
// field term (same as matter.py): V = -field * (u . d)
const _forces=forces;
forces=function(){ _forces(); if(FIELD<=0) return;
  for(const a of puck){ const n=nbr[a],s=1/n.length;
    F[3*a]+=FIELD*FDIR[0];F[3*a+1]+=FIELD*FDIR[1];F[3*a+2]+=FIELD*FDIR[2];
    for(const b of n){F[3*b]-=FIELD*FDIR[0]*s;F[3*b+1]-=FIELD*FDIR[1]*s;F[3*b+2]-=FIELD*FDIR[2]*s;} } };
const cv=document.createElement('canvas'); cv.id='matterSurface'; cv.setAttribute('aria-hidden','true');
document.body.prepend(cv); const ctx=cv.getContext('2d');
const off=document.createElement('canvas'); off.width=L; off.height=L; const octx=off.getContext('2d'); const img=octx.createImageData(L,L);
function hsl(h,s,l){const a=s*Math.min(l,1-l),f=n=>{const k=(n+h/30)%12;return l-a*Math.max(-1,Math.min(k-3,9-k,1));};return [f(0)*255,f(8)*255,f(4)*255];}
const COL=[[90,90,96]].concat(Array.from({length:12},(_,k)=>hsl(k*30,0.8,0.5)));
function resize(){cv.width=Math.round(innerWidth*Math.min(devicePixelRatio||1,2));cv.height=Math.round(innerHeight*Math.min(devicePixelRatio||1,2));} addEventListener('resize',resize); resize();
function draw(){ const d=img.data;
  for(let a=0;a<N;a++){const [i,j]=TOPO.ij[a],o=4*((L-1-j)*L+i);let c;
    if(isP[a]) c=COL[state[a]<0?0:state[a]]; else {const g=20+Math.max(-15,Math.min(15,X[3*a+2]*60));c=[g,g,g+6];}
    d[o]=c[0];d[o+1]=c[1];d[o+2]=c[2];d[o+3]=255;}
  octx.putImageData(img,0,0); ctx.imageSmoothingEnabled=false;
  const cell=3*(window.devicePixelRatio>1?1:1), S=L*cell;
  for(let y=0;y<cv.height;y+=S) for(let x=0;x<cv.width;x+=S) ctx.drawImage(off,x,y,S,S); }
init(); forces();
window.matterSurface={setPage};
(function loop(){ if(!document.hidden){ for(let s=0;s<6;s++) step(); draw(); } requestAnimationFrame(loop); })();
}
