package DryRun "Electrical, mechanical, liquid, air and heat models for control panels. SI units inside: V, A, rad/s, N.m, m, Pa, kg/s, K"
  constant Real g = 9.80665 "m/s2";
  constant Real pi = 3.141592653589793;
  constant Real pAtm = 101325 "Pa";
  constant Real Rair = 287.05 "J/(kg.K), dry air";
  constant Real cvAir = 717.6 "J/(kg.K)";
  constant Real gam = 1.4 "Ratio of specific heats of air";
  constant Real sigma = 5.670374419e-8 "W/(m2.K4)";

  // ---------------------------------------------------------------- Connectors: one value is shared, the other sums to zero
  connector Pin "Electrical" Real v; flow Real i; end Pin;
  connector Flange "Turning shaft" Real phi; flow Real tau; end Flange;
  connector Rod "Straight-line motion" Real s; flow Real f; end Rod;
  connector Port "Liquid" Real p; flow Real q; end Port;
  connector Heat "Heat" Real T; flow Real Q; end Heat;

  // ---------------------------------------------------------------- Electrical
  model Ground Pin p; equation p.v = 0; end Ground;
  partial model Two Pin p, n; Real v; Real i; equation v = p.v - n.v; i = p.i; p.i + n.i = 0; end Two;
  model Resistor extends Two; parameter Real R = 1; equation v = R*i; end Resistor;
  model Inductor extends Two; parameter Real L = 1e-3; parameter Real i0 = 0; Real x(start = i0, fixed = true); equation x = i; L*der(x) = v; end Inductor;
  model Capacitor extends Two; parameter Real C = 1e-6; parameter Real v0 = 0; Real x(start = v0, fixed = true); equation x = v; C*der(x) = i; end Capacitor;
  model Volts "Voltage set from outside" extends Two; input Real u; equation v = u; end Volts;
  model Emf "Motor or generator: electrical power in is shaft power out" extends Two; Flange f; parameter Real k = 1; Real w; equation w = der(f.phi); v = k*w; f.tau = -k*i; end Emf;

  // ---------------------------------------------------------------- Mechanical
  model Torque Flange f; input Real u; equation f.tau = -u; end Torque;
  model Inertia Flange a, b; parameter Real J = 1; Real phi(start = 0, fixed = true); Real w(start = 0, fixed = true);
  equation a.phi = phi; b.phi = phi; der(phi) = w; J*der(w) = a.tau + b.tau; end Inertia;
  model Drag "Bearing: a dry part and a part that grows with speed" Flange f; parameter Real T0 = 0; parameter Real b = 0; Real w; equation w = der(f.phi); f.tau = T0*tanh(w/0.5) + b*w; end Drag;
  model Drum "Turning to straight line, through a gearbox. The loss is a share of whatever power goes through, either way" Flange f; Rod r; parameter Real R = 0.05; parameter Real ratio = 1; parameter Real eff = 1; Real way;
  equation r.s = R/ratio*f.phi; way = 0.5*(1 + tanh(f.tau*der(f.phi)/0.5)); 0 = r.f*R/ratio + f.tau*(way*eff + (1 - way)/eff); end Drum;
  model Stretch "Belt or rope: a stiff spring with damping" Rod a, b; parameter Real k = 1e5; parameter Real d = 200; Real f; equation f = k*(a.s - b.s) + d*(der(a.s) - der(b.s)); a.f = f; b.f = -f; end Stretch;
  model Mass Rod a; parameter Real m = 1; input Real drag "Force holding it back, N"; Real s(start = 0, fixed = true); Real v(start = 0, fixed = true); equation a.s = s; der(s) = v; m*der(v) = a.f - drag; end Mass;

  // ---------------------------------------------------------------- Liquid
  function pipeDrop "Pressure lost along a pipe, Pa. Slow flow: Hagen-Poiseuille. Turbulent: Darcy-Weisbach with the Swamee-Jain factor. Blended from Re 2000 to 4000"
    input Real v; input Real L; input Real D; input Real rough; input Real rho; input Real mu; output Real dp;
  protected Real Re; Real lam; Real tur; Real f; Real x;
  algorithm
    Re := rho*abs(v)*D/mu; lam := 32*mu*L*v/(D*D);
    f := 0.25/(log10(rough/(3.7*D) + 5.74/max(Re, 2000)^0.9))^2; tur := f*L/D*rho*v*abs(v)/2;
    x := min(1, max(0, (Re - 2000)/2000)); x := x*x*(3 - 2*x); dp := lam*(1 - x) + tur*x;
  end pipeDrop;
  model Still "Open water at a fixed height" Port a; parameter Real h = 0; parameter Real rho = 998.2; equation a.p = pAtm + rho*g*h; end Still;
  model Pump "Centrifugal: the maker's curve, moved to other speeds by the affinity laws" Port a, b; Flange f; parameter Real w0 = 180 "Curve speed, rad/s"; parameter Real H0 = 20 "Shut-off head, m"; parameter Real Hq = 1e6 "Head lost per flow squared, m/(m3/s)2"; parameter Real P0 = 200 "Shaft power at no flow, W"; parameter Real Pq = 1e5 "More per flow, W/(m3/s)"; parameter Real rho = 998.2; Real q; Real n; Real head; Real power;
  equation n = der(f.phi)/w0; q = a.q; a.q + b.q = 0; head = H0*n*abs(n) - Hq*q*abs(q); b.p - a.p = rho*g*head; f.tau = (P0*n*abs(n) + Pq*q*abs(n))/w0; power = f.tau*n*w0; end Pump;
  model Pipe "With the inertia of the water in it, and a check valve that shuts against backflow" Port a, b; parameter Real L = 10; parameter Real D = 0.0266; parameter Real rough = 4.5e-5; parameter Real K = 2 "Bends and fittings"; parameter Real rise = 0 "b above a, m"; parameter Real rho = 998.2; parameter Real mu = 1.002e-3; parameter Boolean check = false; parameter Real A = pi*D*D/4; Real q(start = 0, fixed = true); Real v; Real loss;
  equation q = a.q; a.q + b.q = 0; v = q/A; loss = pipeDrop(v, L, D, rough, rho, mu) + K*rho*v*abs(v)/2 + (if check then 1e7*min(0, v) else 0); rho*L/A*der(q) = a.p - b.p - loss - rho*g*rise; end Pipe;
  model Give "Water is squeezed and the pipe swells, so a sudden stop makes a surge and not an endless pressure. All of the pipe's give sits at its end: then an instant stop raises the pressure by rho*c*dv, as Joukowsky found, with the damping a few per cent less. The ringing is 2/pi of its real pitch"
    Port a, b; parameter Real L = 10; parameter Real D = 0.0266; parameter Real c = 1400 "Speed of a pressure wave in the pipe, m/s"; parameter Real rho = 998.2; parameter Real z = 0.02 "Damping ratio of the ringing"; parameter Real p0 = pAtm; parameter Real A = pi*D*D/4; Real p(start = p0, fixed = true);
  equation a.p = b.p; A*L/(rho*c^2)*der(p) = a.q + b.q; a.p = p + 2*z*rho*c/A*(a.q + b.q); end Give;
  model Valve "Flow factor Kv: m3/h of water at 1 bar" Port a, b; parameter Real Kv = 10; parameter Real rho = 998.2; input Real open; Real kv; equation kv = Kv*max(open, 5e-4); a.q + b.q = 0; a.p - b.p = rho/1000*1e5*(3600/kv)^2*a.q*sqrt(a.q*a.q + 1e-14); end Valve;
  model Tank Port a; parameter Real area = 0.1; parameter Real h0 = 0; parameter Real rho = 998.2; input Real out "Leaving, m3/s"; Real h(start = h0, fixed = true); equation area*der(h) = a.q - out; a.p = pAtm + rho*g*h; end Tank;

  // ---------------------------------------------------------------- Air
  function sonic "Mass flow through a valve or a hole, ISO 6358, kg/s, from its conductance C in m3/(s.Pa) and critical ratio b. A straight line for the last 1 %, so it does not chatter at rest"
    input Real p1; input Real T1; input Real p2; input Real T2; input Real C; input Real b; output Real m;
  protected Real up; Real r; Real y;
  algorithm
    up := max(p1, p2); r := min(p1, p2)/up;
    y := if r <= b then 1 else if r < 0.99 then sqrt(1 - ((r - b)/(1 - b))^2) else sqrt(1 - ((0.99 - b)/(1 - b))^2)*(1 - r)/0.01;
    m := (if p1 >= p2 then 1 else -1)*C*1.185*up*sqrt(293.15/(if p1 >= p2 then T1 else T2))*y;
  end sonic;
  model Chamber "Air in a space that may change size: mass and energy both kept, heat lost to the wall" parameter Real p0 = pAtm; parameter Real T0 = 293.15; parameter Real hA = 0.5 "Heat to the wall, W/K"; input Real V; input Real dV "m3/s"; input Real m "Mass going in, kg/s"; input Real mT "The same times the temperature it brings, kg.K/s"; Real p(start = p0, fixed = true, nominal = 1e5); Real T(start = T0, fixed = true, nominal = 300); Real M;
  equation M = p*V/(Rair*T); V*der(p) = gam*Rair*mT - gam*p*dV - Rair/cvAir*hA*(T - T0); der(T) = T*(der(p)/p + dV/V - m/M); end Chamber;

  // ---------------------------------------------------------------- Heat
  model HeatMass Heat a; parameter Real C = 100 "J/K"; parameter Real T0 = 298.15; Real T(start = T0, fixed = true, nominal = 300); equation a.T = T; C*der(T) = a.Q; end HeatMass;
  model Conduct Heat a, b; parameter Real G = 1 "W/K"; equation a.Q = G*(a.T - b.T); a.Q + b.Q = 0; end Conduct;
  model Source Heat a; input Real u "W"; equation a.Q = -u; end Source;
  model Surface "Still air (h grows with the fourth root of the difference) and radiation" Heat a; parameter Real area = 0.01; parameter Real side = 0.1 "Height of the hot face, m"; parameter Real eps = 0.8; input Real Ta; Real Q;
  equation Q = a.Q; Q = area*(1.42*(((a.T - Ta)^2 + 1e-4)^0.125/side^0.25)*(a.T - Ta) + eps*sigma*(a.T^4 - Ta^4)); end Surface;

  // ================================================================ Machines. Inputs come from the panel, outputs go to its sensors
  model Conveyor "Motor shaft, gearbox, drum, stretchy belt, and a box held only by friction"
    input Real tau "Motor torque at speed wr, N.m"; input Real kd "How fast it falls as speed rises, N.m.s/rad"; input Real wr; input Real load "Box, kg"; input Real jam;
    parameter Real J = 0.003 "Everything on the motor shaft, kg.m2"; parameter Real ratio = 20; parameter Real eff = 0.9; parameter Real R = 0.05; parameter Real belt = 8; parameter Real mu = 0.05; parameter Real grip = 0.4; parameter Real k = 8e4; parameter Real T0 = 0.05;
    Torque motor; Inertia rotor(J = J); Drag bearing(T0 = T0, b = 1e-4); Drum drum(R = R, ratio = ratio, eff = eff); Stretch side(k = k, d = 0.2*sqrt(k*belt)); Mass web(m = belt);
    Real x(start = 0, fixed = true) "Box, m"; Real vx(start = 0, fixed = true); Real fBox; Real fBed; Real w; Real v; Real pull; Real slip;
  equation
    motor.u = tau - kd*(rotor.w - wr) - 60*jam*tanh(rotor.w/0.2);
    connect(motor.f, rotor.a); connect(bearing.f, rotor.a); connect(rotor.b, drum.f); connect(drum.r, side.a); connect(side.b, web.a);
    w = rotor.w; v = web.v; pull = side.f; slip = v - vx;
    fBox = grip*load*g*tanh(slip/0.005); fBed = mu*(belt + load)*g*tanh(v/0.005); web.drag = fBox + fBed;
    der(x) = vx; (load + 0.01)*der(vx) = fBox + 0.02*slip;
  end Conveyor;

  model PumpTank "Motor shaft, centrifugal pump, check valve, pipe, control valve and a tank that drains"
    input Real tau "Motor torque at speed wr"; input Real kd; input Real wr; input Real valve "0 shut, 1 open"; input Real drain "0 shut, 1 open"; input Real jam;
    parameter Real J = 0.004; parameter Real T0 = 0.05; parameter Real w0 = 180; parameter Real H0 = 20; parameter Real Hq = 1e6; parameter Real P0 = 200; parameter Real Pq = 1e5;
    parameter Real L = 6; parameter Real D = 0.0266; parameter Real rough = 4.5e-5; parameter Real K = 4; parameter Real rise = 1.5; parameter Real Kv = 10; parameter Real area = 0.05; parameter Real hMax = 0.6; parameter Real h0 = 0.05; parameter Real hole = 1.2e-4 "Drain, m2 times its discharge coefficient"; parameter Real rho = 998.2; parameter Real mu = 1.002e-3; parameter Real c = 1400 "Speed of a pressure wave in the pipe, m/s";
    Torque motor; Inertia rotor(J = J); Drag bearing(T0 = T0, b = 1e-4); Still sump(rho = rho); Pump pump(w0 = w0, H0 = H0, Hq = Hq, P0 = P0, Pq = Pq, rho = rho); Pipe pipe(L = L, D = D, rough = rough, K = K, rise = rise, rho = rho, mu = mu, check = true); Give give(L = L, D = D, c = c, rho = rho, p0 = pAtm + rho*g*h0); Valve cv(Kv = Kv, rho = rho); Tank tank(area = area, h0 = h0, rho = rho);
    Real w; Real level "%"; Real lpm "Flow into the tank, L/min"; Real bar "At the pump outlet, gauge"; Real head; Real Re; Real out; Real spill; Real pv "At the valve, gauge, bar"; Real peak(start = 0, fixed = true) "The highest that has been, bar";
  equation
    motor.u = tau - kd*(rotor.w - wr) - 60*jam*tanh(rotor.w/0.2);
    connect(motor.f, rotor.a); connect(bearing.f, rotor.a); connect(rotor.b, pump.f); connect(sump.a, pump.a); connect(pump.b, pipe.a); connect(pipe.b, give.a); connect(give.b, cv.a); connect(cv.b, tank.a);
    cv.open = valve; out = drain*hole*sqrt(2*g*max(tank.h, 0)); spill = area*10*max(0, tank.h - hMax); tank.out = out + spill;
    w = rotor.w; level = 100*tank.h/hMax; lpm = pipe.q*6e4; bar = (pump.b.p - pAtm)/1e5; head = pump.head; Re = rho*abs(pipe.v)*D/mu;
    pv = (cv.a.p - pAtm)/1e5; der(peak) = 5000*max(0, pv - peak);
  end PumpTank;

  model Cylinder "Double-acting air cylinder on a 5/2 valve with speed controls on the exhaust"
    input Real sol "Valve spool: 0 rest, 1 shifted"; input Real push "Load against extending, N"; input Real jam;
    parameter Real bore = 0.032; parameter Real rod = 0.012; parameter Real stroke = 0.1; parameter Real ps = 6e5 + 101325 "Supply, absolute"; parameter Real C = 2e-8 "Valve, m3/(s.Pa)"; parameter Real cr = 0.3; parameter Real choke = 0.3 "Speed control: share of the exhaust path left open"; parameter Real mass = 2; parameter Real Fc = 25 "Seal friction, N"; parameter Real fv = 40 "N.s/m"; parameter Real Vd = 8e-6 "Tubing and end space, m3";
    parameter Real A1 = pi*bore^2/4; parameter Real A2 = pi*(bore^2 - rod^2)/4; parameter Real kEnd = 2e6;
    Chamber a(hA = 0.2); Chamber b(hA = 0.2, p0 = ps); Real x(start = 0, fixed = true, nominal = 0.1); Real v(start = 0, fixed = true); Real used(start = 0, fixed = true) "Free air used, L"; Real inA; Real outA; Real inB; Real outB; Real end0; Real end1; Real force; Real pA; Real pB; Real xs;
  equation
    xs = min(1, max(0, 2*sol - 0.5));
    inA = xs*sonic(ps, 293.15, a.p, a.T, C, cr); outA = (1 - xs)*sonic(a.p, a.T, pAtm, 293.15, C*choke, cr); inB = (1 - xs)*sonic(ps, 293.15, b.p, b.T, C, cr); outB = xs*sonic(b.p, b.T, pAtm, 293.15, C*choke, cr);
    a.V = Vd + A1*max(x, -1e-3); a.dV = A1*v; a.m = inA - outA; a.mT = (if inA > 0 then inA*293.15 else inA*a.T) - (if outA > 0 then outA*a.T else outA*293.15);
    b.V = Vd + A2*(stroke - min(x, stroke + 1e-3)); b.dV = -A2*v; b.m = inB - outB; b.mT = (if inB > 0 then inB*293.15 else inB*b.T) - (if outB > 0 then outB*b.T else outB*293.15);
    end0 = kEnd*max(0, -x)*max(0, 1 - 2*v); end1 = kEnd*max(0, x - stroke)*max(0, 1 + 2*v);
    force = a.p*A1 - b.p*A2 - pAtm*(A1 - A2); der(x) = v; mass*der(v) = force - Fc*tanh(v/0.005) - fv*v - push - 2e4*jam*v + end0 - end1;
    der(used) = (max(inA, 0) + max(inB, 0))/1.185*1000; pA = (a.p - pAtm)/1e5; pB = (b.p - pAtm)/1e5;
  end Cylinder;

  model Vessel "Test vessel: regulator, fill valve, vent valve and a leak. Air heats as it is squeezed in, then cools and drops"
    input Real fill; input Real vent; input Real leak "Extra leak, 0 to 1";
    parameter Real V = 0.004 "m3"; parameter Real ps = 7.9e5 "Supply, absolute"; parameter Real C1 = 3e-9; parameter Real C2 = 1e-8; parameter Real Cl = 2e-13; parameter Real cr = 0.3; parameter Real hA = 1.2 "Air to wall, W/K"; parameter Real Ta = 298.15; parameter Real p0 = pAtm "To begin with, absolute";
    Chamber gas(T0 = Ta, hA = hA, p0 = p0); Real mi; Real mo; Real psi "Gauge"; Real degC;
  equation
    gas.V = V; gas.dV = 0; mi = max(fill, 0)*sonic(ps, Ta, gas.p, gas.T, C1, cr); mo = (max(vent, 0)*C2 + Cl + leak*3e-10)*sonic(gas.p, gas.T, pAtm, Ta, 1, cr);
    gas.m = mi - mo; gas.mT = (if mi > 0 then mi*Ta else mi*gas.T) - (if mo > 0 then mo*gas.T else mo*Ta); psi = (gas.p - pAtm)/6894.757; degC = gas.T - 273.15;
  end Vessel;

  model Block "Heater element in a metal block, still air round it, and a probe that lags"
    input Real watts; input Real Ta "Room, K"; input Real soak "Extra heat taken away, W";
    parameter Real Cb = 320; parameter Real Ch = 15 "Element, J/K"; parameter Real Gh = 12 "Element to block, W/K"; parameter Real area = 0.03; parameter Real side = 0.06; parameter Real eps = 0.8; parameter Real tau = 3 "Probe, s"; parameter Real T0 = 298.15; parameter Real Gx = 0 "Bolted to something cold, W/K";
    Source elem; HeatMass sheath(C = Ch, T0 = T0); Conduct fit(G = Gh); HeatMass body(C = Cb, T0 = T0); Surface skin(area = area, side = side, eps = eps); Source take; Real probe(start = T0, fixed = true, nominal = 300); Real degC "What the probe reads"; Real bodyC; Real sheathC; Real lost;
  equation
    elem.u = watts; take.u = -soak - Gx*(body.T - Ta); skin.Ta = Ta; connect(elem.a, sheath.a); connect(sheath.a, fit.a); connect(fit.b, body.a); connect(body.a, skin.a); connect(take.a, body.a);
    tau*der(probe) = body.T - probe; degC = probe - 273.15; bodyC = body.T - 273.15; sheathC = sheath.T - 273.15; lost = skin.Q;
  end Block;

  // ================================================================ What a scope would show, inside one mains cycle
  model SsrWave "Two SCRs back to back with a snubber, feeding a load that may have inductance"
    parameter Real V = 120; parameter Real f = 60; parameter Real phase = 0; parameter Real R = 28.8; parameter Real L = 1e-5; parameter Real Rs = 47; parameter Real Cs = 1e-8; parameter Real Vt = 1.0; parameter Real rd = 0.02; parameter Real tOn = 0.02; parameter Real tOff = 0.07; parameter Boolean zero = true "Waits for the zero crossing"; parameter Real Roff = 1e7;
    Real vs; Real i(start = 0, fixed = true); Real vc(start = 0, fixed = true); Real is; Real v; Real load; Boolean cmd; Boolean on(start = false, fixed = true); Real made "1 while it conducts"; Boolean up; Boolean fwd;
  equation
    vs = V*sqrt(2)*sin(2*pi*f*time + phase); cmd = time >= tOn and time < tOff; up = vs > 0; fwd = is > 0; made = if on then 1 else 0;
    when {change(up), cmd and not zero, change(fwd) and not cmd} then on = if cmd then (pre(on) or not zero or change(up)) else (pre(on) and not change(fwd)); end when;
    v = if on then Vt*tanh(is/0.05) + rd*is else Roff*is; L*der(i) = vs - v - R*i; Cs*der(vc) = i - is; v = vc + Rs*(i - is); load = R*i + L*der(i);
  end SsrWave;

  model CoilWave "A DC coil switched off by a contact, bare, or with a diode, or with a clamp"
    parameter Real V = 24; parameter Real R = 100; parameter Real L = 1.0; parameter Real Cw = 3e-10 "Winding, F"; parameter Real tOff = 0.05; parameter Real clamp = 1e6 "Clamp or arc voltage, V"; parameter Real diode = 0 "1 with a diode across the coil"; parameter Real hold = 0.3 "Share of the current that still holds it in";
    Real i(start = 0, fixed = true); Real vk(start = 0, fixed = true) "Across the coil"; Real isw; Real id; Real contact "Across the open contact"; Boolean made; Boolean inn;
  equation
    made = time < tOff; isw = if made then (V - vk)/0.05 else max(0, (V - vk) - clamp)/10; id = diode*max(0, -vk - 0.7)/0.05;
    L*der(i) = vk - R*i; Cw*der(vk) = isw + id - i - vk/2e6; contact = V - vk; inn = i > hold*V/R;
  end CoilWave;

  model InrushWave "Rectifier supply switched on: mains, a warm-up resistor, a bridge and an empty capacitor"
    parameter Real V = 120; parameter Real f = 60; parameter Real phase = 1.5707963 "Where in the cycle the switch closes"; parameter Real Rl = 0.3 "Line and wiring, ohm"; parameter Real Rn = 5 "Inrush limiter, cold"; parameter Real C = 2e-4; parameter Real P = 60 "Load, W"; Real vs; Real vc(start = 0, fixed = true); Real i; Real idc; Real q(start = 0, fixed = true) "Current squared times time, A2.s";
  equation
    vs = V*sqrt(2)*sin(2*pi*f*time + phase); idc = max(0, abs(vs) - 1.6 - vc)/(Rl + Rn); i = if vs >= 0 then idc else -idc; C*der(vc) = idc - (if vc > 60 then P/max(vc, 60) else 0); der(q) = i*i;
  end InrushWave;

  model MotorWave "Three-phase induction motor switched straight on: every phase current, the first-cycle offset, and torque"
    parameter Real V = 208 "Line to line"; parameter Real f = 60; parameter Real phase = 0; parameter Real poles = 4; parameter Real Rs = 2; parameter Real Lls = 0.01; parameter Real Rr = 2; parameter Real Llr = 0.01; parameter Real Lm = 0.2; parameter Real J = 0.01; parameter Real TL = 2 "Load at full speed, N.m"; parameter Real w0 = 180;
    parameter Real Ls = Lls + Lm; parameter Real Lr = Llr + Lm; parameter Real D = Ls*Lr - Lm*Lm;
    Real va; Real vb; Real fsa(start = 0, fixed = true); Real fsb(start = 0, fixed = true); Real fra(start = 0, fixed = true); Real frb(start = 0, fixed = true); Real isa; Real isb; Real ira; Real irb; Real w(start = 0, fixed = true); Real te; Real ia; Real ib; Real ic; Real rpm;
  equation
    va = V*sqrt(2/3)*cos(2*pi*f*time + phase); vb = V*sqrt(2/3)*sin(2*pi*f*time + phase);
    isa = (Lr*fsa - Lm*fra)/D; isb = (Lr*fsb - Lm*frb)/D; ira = (Ls*fra - Lm*fsa)/D; irb = (Ls*frb - Lm*fsb)/D;
    der(fsa) = va - Rs*isa; der(fsb) = vb - Rs*isb; der(fra) = -Rr*ira - poles/2*w*frb; der(frb) = -Rr*irb + poles/2*w*fra;
    te = 1.5*poles/2*(fsa*isb - fsb*isa); J*der(w) = te - TL*(w/w0)*abs(w/w0);
    ia = isa; ib = -isa/2 + sqrt(3)/2*isb; ic = -isa/2 - sqrt(3)/2*isb; rpm = w*30/pi;
  end MotorWave;
end DryRun;
