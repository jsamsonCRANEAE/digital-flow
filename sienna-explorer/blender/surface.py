"""The page's surface formulas (web/js/detail.js), carried over to other renderers by rule, never by hand: hlsl() for Unreal's materials, osl() for Blender's ray tracer.

The page stays the only place where grain, dust, wear and rust are written down. What only the other two need (pearl paint, the walls of the garage, dirt on glass) stands in EXTRA, in the same language.
tests/surface.test.js runs page and Unreal version side by side and compares the numbers."""
import json
import re
from pathlib import Path

JS = Path(__file__).resolve().parents[1] / 'web' / 'js'

EXTRA = '''
// Pearl paint under its clear coat: mica flakes lie almost flat, each a little differently. Returns the slope of the flakes; at a distance they melt into the plain color
vec3 cell(vec3 p){vec3 q=floor(p);return vec3(h31(q),h31(q+17.3),h31(q+41.7))-.5;}
vec3 flakeSlope(vec3 p,float px){return cell(p*4200.)*.30*smoothstep(.00030,.00008,px)+cell(p*1150.+3.)*.075*smoothstep(.0013,.0003,px);}
// Pearl looks bright where you face it and deep where you look along it. d: how much the surface faces the eye
float pearl(float d){return mix(.70,1.05,smoothstep(.05,.85,d));}
// Dirt on glass, as on the page
float glassDirt(vec3 p,float w){return clamp((smoothstep(.95,.18,p.z+(fb(p*5.)-.5)*.9)*w*.75+smoothstep(.45,.8,fb(p*5.))*w*.18)*(.65+fb(p*23.+7.)*.7),0.,.92);}
// Walls, benches, cabinets, hoist and floor. q: place in the garage as the page counts it (y up). a: grain per meter, depth, blotches, change of shine; a grain of 0 is the floor
void roomDetail(vec4 a,vec3 q,inout vec3 col,inout float rough){
  if(a.x<.5){vec3 p=vec3(q.x,-q.z,q.y);rough*=.55+1.05*fb(p*vec3(1.1,1.1,1.)+3.);col*=(.90+.20*fb(p*.7+5.))*(.965+.07*fb(p*9.));
    float jx=(.5-abs(fract(p.x/3.05+.31)-.5))*3.05,jy=(.5-abs(fract(p.y/3.05+.5)-.5))*3.05,joint=1.-smoothstep(.0022,.0050,min(jx,jy));              // saw cuts every ten feet
    float track=(1.-smoothstep(.055,.125,abs(abs(p.y)-.782)+.05*fb(p*vec3(.9,5.,1.))))*smoothstep(.30,.70,fb(p*vec3(.8,14.,1.)+4.));                  // where the wheels roll in: the published track of 1,565 mm
    float oil=smoothstep(.52,.66,fb(p*vec3(3.1,3.1,1.)+9.))*(1.-smoothstep(.25,1.05,length(p.xy-vec2(.10,.05))));                                     // old drips under the engine
    col*=(1.-.72*joint)*(1.-.16*track)*(1.-.42*oil);rough=clamp(mix(rough*(1.+.35*track),.17,oil*.8)+.5*joint,.10,1.);return;}
  float rA=fb(q*1.3+2.),rB=fb(q*14.);
  rough=clamp(rough*(1.+a.w*(rB*.7+rA*.6-.65)*2.),.12,1.);
  col*=(1.-a.z*.5+a.z*(rA*.6+rB*.4))*mix(.80,1.,smoothstep(0.,.45,q.y+rA*.4-.12));
}
vec3 roomSlope(vec4 a,vec3 q,float px){
  if(a.x<.5){vec3 p=vec3(q.x,-q.z,q.y);vec3 g=vg(p*.9)*.004+vg(p*38.)*.006*smoothstep(.02,.004,px);return vec3(g.x,g.z,-g.y);}
  return vg(q*a.x)*a.y*smoothstep(.9,.2,px*a.x)+vg(q*a.x*.13)*a.y*.5*smoothstep(.9,.2,px*a.x*.13);
}
'''


def glsl():
    """The formulas as the page runs them on a computer, with every grain size"""
    s = re.search(r'export const DETAIL = `(.*?)`;', (JS / 'detail.js').read_text(), re.S)[1]
    s = re.sub(r'#ifdef LOW.*?#else\n(.*?)#endif\n', r'\1', s, flags=re.S)
    return re.sub(r'[ \t]*//[^\n]*', '', s + EXTRA)


def kinds():
    """{material: kind of surface}"""
    return {k: int(n) for n, names in re.findall(r"^set\((\d+), '([^']*)'\)", (JS / 'detail.js').read_text(), re.M) for k in names.split()}


def table(file, name):
    """A small table of the page: {name: number or list of numbers}"""
    t = re.search(rf'const {name} = \{{(.*?)\}};', (JS / file).read_text(), re.S)[1]
    return {k: [float(x) for x in v.strip('[]').split(',')] if v[0] == '[' else float(v) for k, v in re.findall(r"(\w+):\s*(\[[^\]]*\]|[\d.]+)", t)}


def calls(s, name, f):
    """Replace every name(...) by f(list of its arguments)"""
    out, i = '', 0
    for m in re.finditer(rf'\b{name}\(', s):
        if m.start() < i:
            continue
        d, j, a, k = 1, m.end(), [], m.end()
        while d:
            c = s[j]
            d += (c == '(') - (c == ')')
            if (c == ',' and d == 1) or not d:
                a.append(s[k:j])
                k = j + 1
            j += 1
        out += s[i:m.start()] + f([calls(x, name, f) for x in a])
        i = j
    return out + s[i:]


def hlsl():
    s = glsl()
    s, n = re.subn(r'transpose\(mat3\(([^()]*)\)\)\*(\w+)', r'mul(float3x3(\1),\2)', s)
    s, m = re.subn(r'mat3\(([^()]*)\)\*(\w+)', r'mul(\2,float3x3(\1))', s)
    assert (n, m) == (1, 1)
    for k in '234':
        s = calls(s, 'vec' + k, lambda a: f'((float{k})({a[0]}))' if len(a) == 1 else f"float{k}({','.join(a)})")
        s = re.sub(rf'\bvec{k}\b', 'float' + k, s)
    s = re.sub(r'\bfract\(', 'frac(', re.sub(r'\bmix\(', 'lerp(', s))
    return re.sub(r'\n\s*', '\n', s).strip()


def osl():
    s = glsl()
    s = re.sub(r'transpose\(mat3\(([^()]*)\)\)\*(\w+)', r'unturn(\2)', s)
    s = re.sub(r'mat3\(([^()]*)\)\*(\w+)', r'turn(\2)', s)
    at = lambda v, c: f"{v}[{'xyzw'.index(c)}]"
    s = re.sub(r'\ba\.w\b', 'a4', s)                                                         # the only four-part value is the table of the walls
    s = re.sub(r'vec4 a,', 'vec3 a,float a4,', s)
    s = re.sub(r'\b([A-Za-z_]\w*)\.([xyz]{1,3})\b', lambda m: at(m[1], m[2]) if len(m[2]) == 1 else f"vector({','.join([at(m[1], c) for c in m[2]] + ['0'] * (3 - len(m[2])))})", s)
    s = calls(s, 'vec2', lambda a: f'vector({a[0]},{a[1]},0)')
    s = re.sub(r'\bvec3\(', 'vector(', s)
    s = re.sub(r'\bvec[23]\b', 'vector', s)
    s = re.sub(r'\binout\b', 'output', re.sub(r'\bbool\b', 'int', re.sub(r'\bsmoothstep\(', 'ramp(', s)))
    s = re.sub(r'^(\w+ \w+\([^)]*?\bvector )p(\b[^)]*\)\{)', r'\1p0\2vector p=p0;', s, flags=re.M)     # there a function may not change what it was given
    return '''float fract(float x){return x-floor(x);}
vector fract(vector v){return v-floor(v);}
float ramp(float a,float b,float x){float t=clamp((x-a)/(b-a),0.,1.);return t*t*(3.-2.*t);}
vector turn(vector p){return vector(.36,.48,-.8)*p[0]+vector(-.8,.6,0.)*p[1]+vector(.48,.64,.6)*p[2];}
vector unturn(vector p){return vector(dot(vector(.36,.48,-.8),p),dot(vector(-.8,.6,0.),p),dot(vector(.48,.64,.6),p));}
''' + re.sub(r'\n\s*', '\n', s).strip()


def nodes():
    """The code of every Custom node in Unreal's materials: {name: inputs, type of the result, further results, code}. Inputs are single numbers unless their name is in WIDE"""
    kit = 'struct Twin{\n' + hlsl() + '\n};\nTwin t;\n'
    row = lambda i: f'R{i}*L.x+R{i + 1}*L.y+R{i + 2}*L.z+R{i + 3}'
    n = lambda inputs, size, code, *more: dict(inputs=inputs.split(), size=size, more=list(more), code=code)
    R = ' '.join(f'R{i}' for i in range(12))
    return dict(
        Place=n('L ' + R, 3, f'return float3({row(0)},{row(4)},{row(8)});'),                                          # centimeters in the part's own axes to meters on the van at rest
        Back=n('G ' + R, 3, 'return 100*float3(R0*G.x+R4*G.y+R8*G.z,R1*G.x+R5*G.y+R9*G.z,R2*G.x+R6*G.y+R10*G.z);'),      # a slope on the van to the part's own axes
        Facing=n('N E', 1, 'return saturate(abs(dot(N,E)));'),
        Pixel=n('Z T V D', 1, 'return Z*.02*T.x/max(V.x,1)*sqrt(.5+.5/max(D*D,.01));'),                                  # how many meters of surface one pixel covers
        Bend=n('N G', 3, 'return normalize(N-(G-dot(G,N)*N));'),
        Surface=n('K P N W C R M', 3, kit + 'float3 c=C;float r=R,m=M,o=1;t.surfaceDetail(K,P,N.z,W,c,r,m,o);oRough=r;oMetal=m;return c;', 'oRough', 'oMetal'),
        Paint=n('K P N W C R M D', 3, kit + 'float3 c=C*t.pearl(D);float r=R,m=M,o=1;t.surfaceDetail(K,P,N.z,W,c,r,m,o);oRough=r;oMetal=m;oCoat=o;return c;', 'oRough', 'oMetal', 'oCoat'),
        Slope=n('K P S', 3, kit + 'return t.surfaceSlope(K,P,S);'),
        Flakes=n('K P S', 3, kit + 'return t.surfaceSlope(K,P,S)+t.flakeSlope(P,S);'),
        Glass=n('P W C R A', 3, kit + 'float d=t.glassDirt(P,W);oRough=lerp(R,.9,d);oAlpha=max(A,d*.8);return lerp(C,float3(.115,.088,.062),d);', 'oRough', 'oAlpha'),
        Room=n('A B F Q P C R', 3, kit + 'float3 c=C;float r=R;t.roomDetail(float4(A,B,F,Q),float3(P.x,P.z,-P.y),c,r);oRough=r;return c;', 'oRough'),
        RoomSlope=n('A B F Q P S', 3, kit + 'float3 g=t.roomSlope(float4(A,B,F,Q),float3(P.x,P.z,-P.y),S);return float3(g.x,-g.z,g.y);'))


WIDE = dict(L=3, G=3, N=3, E=3, P=3, C=3, T=2, V=2)


if __name__ == '__main__':
    import sys
    print({'hlsl': hlsl, 'osl': osl, 'glsl': glsl, 'nodes': lambda: json.dumps(dict(nodes=nodes(), wide=WIDE, kinds=kinds(), room=table('world.js', 'ROOM')))}[sys.argv[1]]())
