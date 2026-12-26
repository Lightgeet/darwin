import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  ArrowUpRight,
  BookOpen,
  ChartColumn,
  Check,
  ChevronRight,
  FlaskConical,
  History,
  Plus,
  Square,
  X,
  Shuffle,
  BrainCircuit,
  Footprints,
} from "lucide-react";
import Lab, { methods, terrain } from "./Lab";
import Experiments from "./Experiments.jsx";
import { validRun } from "./validate.js";
import "@fontsource-variable/inter";
import "./style.css";
const repo = "https://github.com/Lightgeet/darwin";
const tabs = [
  ["Simulation", FlaskConical],
  ["Experiments", ChartColumn],
  ["How it works", BookOpen],
];
async function read(path) {
  const res = await fetch(path);
  if (!res.ok) throw Error("Unable to open the saved run.");
  return res.json();
}
function Settings({ config, start }) {
  const [method, set] = useState(config.method);
  function submit(e) {
    e.preventDefault();
    const cfg = Object.fromEntries(new FormData(e.target));
    for (const k of [
      "population",
      "seed",
      "generations",
      "seconds",
      "friction",
      "slip_weight",
    ])
      cfg[k] = Number(cfg[k]);
    cfg.mutation = Number(cfg.mutation ?? 10) / 100;
    cfg.crossover_rate = Number(cfg.crossover_rate ?? 100) / 100;
    cfg.clock = cfg.clock === "on";
    start(cfg);
  }
  return (
    <form onSubmit={submit}>
      <label>
        Search method
        <select
          name="method"
          value={method}
          onChange={(e) => set(e.target.value)}
        >
          {Object.entries(methods).map(([v, name]) => (
            <option key={v} value={v}>
              {name}
            </option>
          ))}
        </select>
      </label>
      <div className="fields">
        <label>
          Terrain
          <select name="terrain" defaultValue={config.terrain}>
            {Object.entries(terrain).map(([v, name]) => (
              <option key={v} value={v}>
                {name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Clock input
          <select
            name="clock"
            defaultValue={config.clock === false ? "off" : "on"}
          >
            <option value="on">On · 1 Hz</option>
            <option value="off">Off</option>
          </select>
        </label>
        {[
          ["population", "Population", 4, 100],
          ["generations", "Generations", 1, 100],
          ["seconds", "Trial seconds", 1, 30],
          ["mutation", "Mutation (%)", 0, 100],
        ].map(([key, label, min, max]) => (
          <label key={key}>
            {label}
            <input
              type="number"
              name={key}
              min={min}
              max={max}
              required
              step={key === "mutation" ? "any" : "1"}
              defaultValue={
                key === "mutation" ? config.mutation * 100 : config[key]
              }
              disabled={key === "mutation" && method === "random"}
            />
          </label>
        ))}
        <label>
          Random seed
          <input
            type="number"
            name="seed"
            min="0"
            max="4294967295"
            required
            defaultValue={config.seed}
          />
        </label>
        <label>
          Crossover (%)
          <input
            name="crossover_rate"
            type="number"
            min="0"
            max="100"
            step="any"
            defaultValue={100 * (config.crossover_rate ?? 1)}
            disabled={method !== "crossover"}
            required
          />
        </label>
        <label>
          Floor friction
          <input
            name="friction"
            type="number"
            min="0.1"
            max="2"
            step="any"
            list="friction-choices"
            defaultValue={config.friction ?? 1.15}
            required
          />
          <datalist id="friction-choices">
            <option value="0.75">Lower grip</option>
            <option value="1.15">Standard</option>
            <option value="1.55">Higher grip</option>
          </datalist>
        </label>
        <label>
          Slip weight
          <input
            name="slip_weight"
            type="number"
            min="0"
            max="1"
            step="any"
            list="slip-choices"
            defaultValue={config.slip_weight ?? 0}
            required
          />
          <datalist id="slip-choices">
            <option value="0">No penalty</option>
            <option value="0.5">Study penalty</option>
          </datalist>
        </label>
      </div>
      <p>
        Friction changes grip. Slip weight changes scoring. Compare 0 and 0.5
        with the same seed and floor friction of 1.15.
      </p>
      <button className="btn primary">
        Start training <ChevronRight />
      </button>
    </form>
  );
}
function HistoryList({ open }) {
  const [list, set] = useState(null);
  useEffect(() => {
    read("/api/runs")
      .then(set)
      .catch(() => set(false));
  }, []);
  return (
    <div className="history">
      <button onClick={() => open("example")}>
        <div>
          Example run<small>Crossover + mutation · Seed 104</small>
        </div>
        <ChevronRight />
      </button>
      {list === null ? (
        <p>Loading history…</p>
      ) : !list ? (
        <p>Connect to the local Python server for saved runs.</p>
      ) : !list.length ? (
        <p>Your training runs will appear here.</p>
      ) : (
        list.map(({ id, config: c, count }) => (
          <button key={id} onClick={() => open(id)}>
            <div>
              {methods[c.method]} · Seed {c.seed}
              <small>
                {count}/{c.generations} generations · {terrain[c.terrain]} ·{" "}
                {id.slice(0, 7)}
              </small>
              <small>
                Friction {c.friction ?? 1.15} · Slip weight {c.slip_weight ?? 0}
              </small>
            </div>
            <ChevronRight />
          </button>
        ))
      )}
    </div>
  );
}
function Modal({ close, title, children }) {
  const d = useRef();
  useEffect(() => {
    d.current.showModal();
  }, []);
  return (
    <dialog
      ref={d}
      onCancel={close}
      onClick={(e) => {
        if (e.target === d.current) close();
      }}
    >
      <div className="dialogbody">
        <div className="line">
          <h2>{title}</h2>
          <button title="Close" onClick={close}>
            <X />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  );
}
function Guide() {
  return (
    <article>
      <h1>How it works</h1>
      <p>
        Can a robot figure out how to move when we give it a goal and no
        sequence of steps?
      </p>
      {[
        [
          Footprints,
          "Build the world",
          "Two motorized legs push against the ground. Gravity, friction and joint limits determine what actually moves. Distance is measured in simulation units (u). The body is 1.12 units wide.",
        ],
        [
          BrainCircuit,
          "Make a decision",
          "Every 50 milliseconds, eight inputs describe the body, hips, clock and ground contacts. A neural network with 12 hidden neurons turns them into two motor speeds. Its 134 weights and biases form one genome.",
        ],
        [
          ChartColumn,
          "Score a trial",
          "Fitness starts with horizontal distance. Each second survived adds 0.05 points. A fall costs 1 point and motor activity carries a small penalty. An optional slip cost reduces the reward for sliding. Compare contact slip with second-half distance to see whether the robot kept moving.",
        ],
        [
          Shuffle,
          "Breed a generation",
          "Keep the top 10%. Choose parents through three-way tournaments, optionally mix their parameters, then randomly perturb some of the offspring’s values. Repeat in a fresh world. Select any bar in the lab to replay that generation’s champion.",
        ],
      ].map(([Icon, title, copy], i) => (
        <section className="panel article" key={i}>
          <h2>
            <Icon />
            {i + 1}. {title}
          </h2>
          <p>{copy}</p>
        </section>
      ))}
      <a
        target="_blank"
        rel="noreferrer"
        href={repo + "/blob/main/docs/guide.md"}
      >
        Open the lab notebook <ArrowUpRight />
      </a>
    </article>
  );
}
function App() {
  const [tab, show] = useState(() => (location.hash === "#friction" ? 1 : 0)),
    [modal, toggle] = useState(null),
    [run, set] = useState(null),
    [idx, select] = useState(null),
    [status, label] = useState("Example run"),
    [error, fail] = useState("");
  const socket = useRef(null),
    request = useRef(0);
  async function open(id) {
    const pending = ++request.current;
    toggle(null);
    fail("");
    try {
      const data = await read(
        id === "example" ? "/example.json" : "/api/runs/" + id,
      );
      if (request.current !== pending) return;
      if (!validRun(data))
        throw Error(
          "This log is incomplete or has invalid replay data. Choose another run.",
        );
      set(data);
      select(null);
      label(id === "example" ? "Example run" : "Saved run");
    } catch (e) {
      if (pending === request.current) fail(e.message);
    }
  }
  useEffect(() => {
    open("example");
    return () => socket.current?.close();
  }, []);
  const live = ["Starting", "Training"].includes(status);
  function stop() {
    socket.current?.close();
    socket.current = null;
    label(status === "Starting" ? "Replay" : "Stopped");
  }
  function start(config) {
    ++request.current;
    toggle(null);
    fail("");
    label("Starting");
    const ws = new WebSocket(
      (location.protocol === "https:" ? "wss://" : "ws://") +
        location.host +
        "/api/train",
    );
    socket.current = ws;
    ws.onopen = () => ws.send(JSON.stringify(config));
    ws.onmessage = (e) => {
      if (ws !== socket.current) return;
      const m = JSON.parse(e.data);
      if (m.type === "started") {
        set({ rows: [], config, id: m.id });
        select(null);
        label("Training");
      }
      if (m.type === "generation")
        set((current) => ({ ...current, rows: [...current.rows, m.row] }));
      if (m.type === "finished" || m.type === "error") {
        socket.current = null;
        label(m.type === "error" ? "Replay" : "Completed");
        fail(m.message || "");
        ws.close();
      }
    };
    ws.onclose = () => {
      if (socket.current === ws) {
        socket.current = null;
        label("Interrupted");
        fail(
          "Training disconnected. Check that the local Python server is running.",
        );
      }
    };
  }
  return (
    <>
      <header>
        <div className="wrap">
          <button className="brand" onClick={() => show(0)}>
            <img src="/icon.svg" />
            DARWIN
          </button>
          <nav>
            {tabs.map(([s, Icon], i) => (
              <button
                key={s}
                aria-current={tab === i ? "page" : undefined}
                onClick={() => show(i)}
              >
                <Icon />
                {s}
              </button>
            ))}
          </nav>
          <a className="github" href={repo} target="_blank" rel="noreferrer">
            GitHub <ArrowUpRight />
          </a>
        </div>
      </header>
      <main className="wrap">
        {tab === 1 ? (
          <Experiments repo={repo} />
        ) : tab === 2 ? (
          <Guide />
        ) : (
          <>
            <div className="line title">
              <div className="heading">
                <h1>Evolution lab</h1>
                <span className={"status " + (live ? "live" : "")}>
                  {status === "Completed" ? <Check /> : <i />}
                  {status}
                </span>
              </div>
              <div className="actions">
                <button
                  className="btn"
                  disabled={live}
                  onClick={() => toggle("Run history")}
                >
                  <History />
                  History
                </button>
                {live ? (
                  <button className="btn" onClick={stop}>
                    <Square />
                    Stop run
                  </button>
                ) : (
                  <button
                    className="btn primary"
                    onClick={() => toggle("New run")}
                  >
                    <Plus />
                    New run
                  </button>
                )}
              </div>
            </div>
            {error && <p role="alert">{error}</p>}
            {run?.rows.length ? (
              <Lab
                key={run.id ?? "example"}
                run={run}
                index={idx ?? run.rows.length - 1}
                live={live}
                choose={(i) => select(i === run.rows.length - 1 ? null : i)}
              />
            ) : (
              <section className="panel empty">
                {live
                  ? "Evaluating the first generation…"
                  : run
                    ? "No completed generations. Start a new run or open History."
                    : "Loading the example…"}
              </section>
            )}
            <footer>
              <span>Neuroevolution · 8 inputs → 12 hidden → 2 motors</span>
              <button onClick={() => show(2)}>
                How it works <ChevronRight />
              </button>
            </footer>
          </>
        )}
      </main>
      {modal && (
        <Modal title={modal} close={() => toggle(null)}>
          {modal === "New run" ? (
            <Settings
              config={
                run?.config ?? {
                  population: 40,
                  seed: 104,
                  seconds: 15,
                  generations: 20,
                  method: "crossover",
                  terrain: "flat",
                  mutation: 0.1,
                }
              }
              start={start}
            />
          ) : (
            <HistoryList open={open} />
          )}
        </Modal>
      )}
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
