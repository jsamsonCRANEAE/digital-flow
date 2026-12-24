package Proof
  model TConveyor DryRun.Conveyor m(tau = if time < 2 then 1.2 else 0.35, kd = 0.02, wr = 150, load = 10, jam = 0); end TConveyor;
  model TPumpTank DryRun.PumpTank m(tau = 2.2, kd = 0.05, wr = 180, valve = if time < 5 then 1 else 0.4, drain = if time < 7 then 0 else 1, jam = 0); end TPumpTank;
  model TCylinder DryRun.Cylinder m(sol = if time > 0.1 and time < 0.7 then 1 else 0, push = 50, jam = 0); end TCylinder;
  model TVessel DryRun.Vessel m(fill = if time < 3 then 1 else 0, vent = if time > 6 then 1 else 0, leak = 0); end TVessel;
  model TBlock DryRun.Block m(watts = if time < 40 then 100 else 0, Ta = 298.15, soak = 0); end TBlock;
end Proof;
