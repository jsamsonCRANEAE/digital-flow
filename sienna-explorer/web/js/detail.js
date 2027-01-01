// Surface detail in one place: grain, dust, grime, rust and orange peel, driven by where a point sits on the van.
// The live view and the ray tracer run the same GLSL, so a part looks like the same material in both.
export const KIND = {};
const set = (n, s) => s.split(' ').forEach(k => { KIND[k] = n; });
set(1, 'paint');
set(2, 'alu_rough plenum shield l_steel');                                 // cast aluminum
set(3, 'clad black trim plastic panel loom undercoat trim_tan trim_dark white aged tank yellow blue green pale_green w_blue w_black w_orange w_brown w_gray w_pink purple orange red_plastic l_dark');
set(4, 'rubber belt l_rubber');
set(5, 'iron friction');                                                   // things that rust
set(12, 'rust');                                                           // hot or bare steel, long since rusted: gray-brown scale with orange where it is fresh
set(13, 'heat');                                                           // exhaust steel that runs hot: tan to copper with worn gray patches, straw where it leaves the engine, road rust further down
set(6, 'cloth cloth_dark cloth_light carpet filter');
set(7, 'steel machined copper brass');
set(8, 'alu cover_silver silver');                                                // smooth painted aluminum
set(9, 'g_floor');
set(10, 'oiled oiled_dark gasket');                                         // lives in oil inside the engine or gearbox, so it never rusts
set(11, 'dark_steel');                                                     // black painted steel: rust only where the paint is chipped

export const DETAIL = `
float h31(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float vn(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),
 mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z);}
#ifdef LOW
float fb(vec3 p){return vn(p)*.62+vn(p*3.1)*.38;}
#else
float fb(vec3 p){return vn(p)*.5+vn(p*2.1)*.25+vn(p*4.3)*.125+vn(p*8.7)*.0625+vn(p*17.)*.0625;}
#endif
vec3 vg(vec3 p){vec2 e=vec2(.35,0.);float c=vn(p);return vec3(vn(p+e.xyy)-c,vn(p+e.yxy)-c,vn(p+e.yyx)-c)/.35;}
// k: kind, p: place on the van in meters (z up), up: how much the surface faces the sky, w: age from 0 to 1
void surfaceDetail(float k,vec3 p,float up,float w,inout vec3 col,inout float rough,inout float metal,inout float coat){
  if(k<.5)return;
  float n1=fb(p*5.),n2=fb(p*23.+7.);
  if(k<1.5){
    float wA=min(abs(length(p.xz-vec2(0.,.334))-.385),abs(length(p.xz-vec2(2.9,.334))-.385));
    float dirt=clamp((smoothstep(.95,.18,p.z+(n1-.5)*.9)*w*.75+smoothstep(.45,.8,n1)*w*.18)*(.65+n2*.7),0.,.92);
    // sound paint does not rust in the middle of a panel: it starts at the wheel arches and along the lower edge. The bumper covers are plastic and never do
    float steel=smoothstep(-.40,-.36,p.x)*smoothstep(3.32,3.28,p.x);steel=max(steel,smoothstep(.70,.74,p.z));
    float rust=steel*smoothstep(.42,.80,w)*smoothstep(.50,.66,n2*.55+n1*.35-.13+.34*exp(-pow(wA/.040,2.))+.30*smoothstep(.38,.27,p.z)+(w-.8)*.2);
    float fade=smoothstep(.95,1.5,p.z)*w*(.35+.4*n1);
    col=mix(col,vec3(dot(col,vec3(.33)))*1.5+.06,fade*.7);
    col=mix(col,vec3(.115,.088,.062),dirt);
    col=mix(col,mix(vec3(.17,.058,.020),vec3(.07,.026,.013),n2),rust);
    float q=max(max(dirt,rust),fade*.9);
    rough=mix(rough,.9,q);metal*=1.-q;coat*=1.-q;
    return;
  }
  if(k>9.5&&k<10.5){
    float m=fb(p*29.),v=smoothstep(.42,.72,n1*.45+n2*.55);                    // brown varnish baked on by hot oil
    col=mix(col,col*vec3(.66,.52,.36),v*.55);rough=clamp(rough+(m-.5)*.24,.1,1.);return;
  }
  if(k>8.5&&k<9.5){rough*=.55+1.05*fb(p*vec3(1.1,1.1,1.)+3.);return;}
  float age=.32+.68*w,bay=smoothstep(1.02,.86,p.z)*smoothstep(-.98,-.85,p.x);
  float dust=smoothstep(.25,.95,up)*smoothstep(.30,.75,n1*.6+n2*.4)*age*.42;
  float grime=smoothstep(.50,.72,n1*.55+n2*.45+.10*smoothstep(.75,.25,p.z))*age*bay;
  if(k>12.5){
    float a=fb(p*14.+5.),b=fb(p*61.),c=fb(p*190.),off=-.9694*p.x-.2453*p.z-.1492;   // off: how far in front of the flange on the front head
    float eng=smoothstep(.44,.52,p.z),road=1.-eng;
    col=mix(vec3(.265,.135,.075),vec3(.395,.265,.170),smoothstep(.34,.62,a*.7+b*.3));
    col=mix(col,vec3(.62,.41,.20),eng*smoothstep(.052,.020,off)*smoothstep(.20,.12,p.y)*.85);          // the two runners toward the gearbox are straw colored
    col=mix(col,vec3(.40,.375,.360),smoothstep(.50,.64,fb(p*8.+11.)*.7+b*.3)*(.80-.25*road));        // worn gray
    col=mix(col,vec3(.52,.47,.43),smoothstep(.55,.95,up)*smoothstep(.36,.60,b)*.35*eng);             // rubbed bright on top
    float r=smoothstep(.60,.72,b*.5+c*.3+a*.2+.10*road*w)*(.35+.65*road);
    col=mix(col,mix(vec3(.16,.070,.032),vec3(.070,.036,.022),c),r);
    col*=.84+.32*c;rough=clamp(.33+.26*b+.10*road+.35*r,.25,.95);metal=.92-.80*r;
  }else if(k>11.5){
    float a=fb(p*17.+3.),b=fb(p*58.),c=fb(p*170.);
    col=mix(vec3(.074,.060,.052),vec3(.150,.082,.050),smoothstep(.38,.62,a*.6+b*.4));
    col=mix(col,vec3(.105,.098,.092),smoothstep(.50,.68,fb(p*11.+19.)*.6+b*.4)*(.85-.45*w));          // bare gray steel still showing
    col=mix(col,vec3(.265,.125,.060),smoothstep(.53,.70,b*.55+c*.25+a*.2)*(.35+.45*w));              // fresh orange
    col*=.72+.56*c;rough=clamp(.62+.30*b+.10*(c-.5),.45,.95);metal=.55*smoothstep(.60,.40,a*.5+b*.5);
  }else if(k>10.5){
    float m=fb(p*41.),r=smoothstep(.56,.68,m*.5+n1*.3+n2*.2+.12*w)*(.25+.75*w);
    rough=clamp(rough+(n2-.45)*.30,.2,1.);col*=.85+.3*n2;
    col=mix(col,mix(vec3(.21,.085,.035),vec3(.085,.036,.018),m),r*.85);rough=mix(rough,.92,r);metal*=1.-r*.85;
  }else if(k<2.5||k>7.5){
    float m=fb(p*31.),v=k>7.5?.35:1.;
    col*=1.+(.36*m-.20)*v;rough=clamp(rough+((m-.45)*.34+.05)*v,.12,1.);
    col=mix(col,vec3(.055,.045,.034),grime*.62);metal*=1.-grime*.7;
    col=mix(col,vec3(.42,.42,.39),smoothstep(.60,.78,n2)*age*.30*v);           // white bloom on old castings
  }else if(k<3.5){
    rough=clamp(rough+(n2-.45)*.35,.15,1.);col*=.86+.24*n2;dust*=.75;grime*=.25;
  }else if(k<4.5){
    rough=clamp(rough+(n2-.5)*.22,.3,1.);col=mix(col,col*1.9+.006,smoothstep(.40,.75,n1)*age*.55);
  }else if(k<5.5){
    float m=fb(p*41.),r=smoothstep(.36,.62,m*.45+n1*.35+n2*.2+.16*w)*(.60+.40*w);
    col=mix(col,mix(vec3(.21,.085,.035),vec3(.085,.036,.018),m),r*.82);rough=mix(rough,.92,r);metal*=1.-r*.85;
  }else if(k<6.5){
    col*=.84+.32*fb(p*60.);col=mix(col,col*.55,smoothstep(.55,.8,n1)*w*.8);return;
  }else{
    float m=fb(p*37.);rough=clamp(rough+(m-.45)*.4,.08,1.);
    float r=smoothstep(.56,.72,m*.6+n1*.4+.14*w)*(.12+.88*w);
    col=mix(col,vec3(.16,.075,.036),r*.75);metal*=1.-r*.8;rough=mix(rough,.85,r);
  }
  col=mix(col,vec3(.23,.205,.17),dust);rough=mix(rough,.95,dust);metal*=1.-dust;coat*=1.-max(dust,grime);
}
// Slope to subtract from the normal. px is the size of a pixel on the surface, in meters: grain finer than that fades out.
vec3 surfaceSlope(float k,vec3 p,float px){
  if(k<.5)return vec3(0.);
  p=mat3(.36,.48,-.8,-.8,.6,0.,.48,.64,.6)*p;                       // turn the grain so it never lines up with flat faces
  vec2 a;float f;                       // strength of two grain sizes
  if(k<1.5){f=130.;a=vec2(.0008,0.);}          // orange peel: just enough to feel like sprayed paint. More than this frays the edge of every reflection
  else if(k<2.5){f=900.;a=vec2(.10,.07);}          // the sandy skin of a casting: grains of about one millimeter and finer
  else if(k<3.5){f=620.;a=vec2(.07,.05);}
  else if(k<4.5){f=420.;a=vec2(.10,.06);}
  else if(k<5.5){f=260.;a=vec2(.26,.18);}
  else if(k<6.5){f=700.;a=vec2(.30,.20);}
  else if(k<7.5){f=760.;a=vec2(.012,.010);}
  else if(k<8.5){f=900.;a=vec2(.018,.010);}
  else if(k>12.5){f=420.;a=vec2(.045,.035);}
  else if(k>11.5){f=230.;a=vec2(.20,.16);}
  else if(k>10.5){f=420.;a=vec2(.07,.05);}
  else if(k>9.5){f=300.;a=vec2(.03,.02);}
  else return vg(p*.9)*.004+vg(p*38.)*.006*smoothstep(.02,.004,px);
  bool molded=k>2.5&&k<3.5,painted=k>10.5&&k<11.5;
  if(molded||painted)a*=mix(.16,1.,smoothstep(.00012,.00040,px));    // up close the coarse grain gives way to the fine texture of the mold
  a*=vec2(smoothstep(.9,.25,px*f),smoothstep(.9,.25,px*f*2.7));
  vec3 g=vec3(0.);
  if(molded&&px<.00026)g+=vg(p*3600.+4.)*.055*smoothstep(.9,.25,px*3600.);
  if(a.x>.0005)g+=vg(p*f)*a.x;
  if(a.y>.0005)g+=vg(p*f*2.7+9.)*a.y;
  return transpose(mat3(.36,.48,-.8,-.8,.6,0.,.48,.64,.6))*g;
}`;
