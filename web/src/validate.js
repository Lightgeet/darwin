const finiteVector = (v, n) =>
  Array.isArray(v) && v.length === n && v.every(Number.isFinite);

function validBreakdown(r, best, friction, weight) {
  // Legacy runs always used the original objective and floor.
  if (
    weight === 0 &&
    friction === 1.15 &&
    [r.slip_cost, r.base_score, r.friction].every((v) => v === undefined)
  )
    return true;
  if (weight > 0 && !r.motion) return false;
  const slip = r.motion?.slip_speed;
  const cap = Math.max(0, r.distance);
  const proxy = slip == null ? cap : Math.min(cap, r.seconds * slip);
  return (
    r.friction === friction &&
    Number.isFinite(r.base_score) &&
    Number.isFinite(r.slip_cost) &&
    r.slip_cost >= 0 &&
    Math.abs(r.slip_cost - weight * proxy) < 1e-9 &&
    Math.abs(r.base_score - r.slip_cost - best) < 1e-9 &&
    r.score === best
  );
}

export function validRun(data) {
  const cfg = data?.config;
  const { friction = 1.15, slip_weight: weight = 0 } = cfg ?? {};
  if (
    !cfg ||
    !Number.isFinite(friction) ||
    friction < 0.1 ||
    friction > 2 ||
    !Number.isFinite(weight) ||
    weight < 0 ||
    weight > 1 ||
    !Number.isInteger(cfg.generations) ||
    cfg.generations < 1 ||
    cfg.generations > 100 ||
    !["mutation", "crossover", "random"].includes(cfg.method) ||
    !["flat", "slope"].includes(cfg.terrain) ||
    ![
      cfg.seconds,
      cfg.population,
      cfg.seed,
      cfg.mutation,
      cfg.crossover_rate ?? 1,
    ].every(Number.isFinite) ||
    !Array.isArray(data.rows) ||
    !data.rows.length ||
    data.rows.length > cfg.generations
  )
    return false;
  return data.rows.every((row, i) => {
    const r = row?.replay,
      m = r?.motion;
    return (
      row?.generation === i + 1 &&
      finiteVector(row.genome, 134) &&
      r &&
      validBreakdown(r, row.best, friction, weight) &&
      [row.best, row.mean, r.distance, r.seconds, r.grade].every(
        Number.isFinite,
      ) &&
      r.seconds > 0 &&
      r.seconds <= 30 &&
      r.fps === 20 &&
      Array.isArray(r.frames) &&
      r.frames.length === r.seconds * r.fps + 1 &&
      r.frames.every((f) => finiteVector(f, 7)) &&
      (!m ||
        ([
          m.support_switches,
          m.airborne_fraction,
          m.both_contact_fraction,
          m.late_distance,
        ].every(Number.isFinite) &&
          (m.slip_speed === null ||
            (Number.isFinite(m.slip_speed) && m.slip_speed >= 0))))
    );
  });
}
