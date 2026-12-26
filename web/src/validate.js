const finiteVector = (v, n) =>
  Array.isArray(v) && v.length === n && v.every(Number.isFinite);

export function validRun(data) {
  const cfg = data?.config;
  if (
    !cfg ||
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
          (m.slip_speed === null || Number.isFinite(m.slip_speed))))
    );
  });
}
