import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { Handbook, Plan, Course } from "./components";
import "./style.css";

async function api(employee, path, method = "GET", body) {
  const res = await fetch(
    "/api/" + path + "?employee=" + encodeURIComponent(employee),
    {
      method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    },
  );
  if (!res.ok) {
    const details = await res.json().catch(() => ({}));
    throw Error(
      typeof details.detail === "string"
        ? details.detail
        : "Request failed (" + res.status + "). Please retry.",
    );
  }
  return res.json();
}

const prompts = [
  ["HR policy", "When can I work from home?"],
  ["Career", "Which skills am I missing?"],
  ["Learning", "Recommend courses and explain the learning budget."],
];
function App() {
  const [data, set] = useState(),
    [role, target] = useState("AI Engineer"),
    [weekly, pace] = useState(4);
  const [q, type] = useState(""),
    [result, show] = useState(null),
    [tab, open] = useState("Assistant");
  const [busy, wait] = useState(false),
    [error, report] = useState(""),
    [notice, tell] = useState("");
  async function run(task) {
    wait(true);
    report("");
    tell("");
    try {
      await task();
    } catch (e) {
      report(e.message);
    } finally {
      wait(false);
    }
  }
  function switchTo(id) {
    run(async () => {
      const d = await api(id, "context");
      set(d);
      show(null);
      type("");
      localStorage.setItem("grove-user", id);
    });
  }
  useEffect(() => {
    switchTo(localStorage.getItem("grove-user") || "mira");
  }, []);
  if (!data)
    return (
      <main>
        {error ? (
          <button onClick={() => switchTo("mira")}>Retry with Mira</button>
        ) : (
          "Opening Grove…"
        )}
      </main>
    );
  const employee = data.employee;
  function ask(question) {
    if (!question.trim() || busy) return;
    open("Assistant");
    run(async () => {
      const answer = await api(employee, "ask", "POST", {
        question,
        role,
        weekly,
      });
      target(answer.role);
      show(answer);
      type("");
    });
  }
  function mutate(path, method) {
    run(async () => {
      await api(employee, "plan/" + path, method);
      set(await api(employee, "context"));
      if (path.endsWith("/complete")) {
        show(null);
        tell("Completion recorded. Your skill coverage has been updated.");
      } else
        tell(method === "PUT" ? "Course added to My plan." : "Course removed.");
    });
  }
  const known = [
    ...new Set([
      ...data.person.skills,
      ...data.completed.map((k) => data.courses[k][1]),
    ]),
  ];
  const required = data.roles[role],
    count = required.filter((s) => known.includes(s)).length;
  const course = (id) => (
    <Course key={id} {...{ id, data, mutate, busy, known }} />
  );
  return (
    <>
      <header>
        <b>✳ Grove</b>
        <span>Workforce assistant</span>
        <small>● {data.mode}</small>
      </header>
      <div className="layout">
        <main>
          <label>EMPLOYEE WORKSPACE &nbsp; / &nbsp; HYDERABAD</label>
          <h1>Welcome, {data.person.name.split(" ")[0]}.</h1>
          <nav>
            {["Assistant", "Handbook", "My plan"].map((t) => (
              <button
                key={t}
                disabled={busy}
                aria-pressed={tab === t}
                onClick={() => {
                  open(t);
                  tell("");
                  report("");
                }}
              >
                {t}
                {t === "My plan" ? " · " + data.saved.length : ""}
              </button>
            ))}
          </nav>
          {error && <p role="alert">{error}</p>}
          <div role="status">{busy ? "Working…" : notice}</div>
          {tab === "Handbook" ? (
            <Handbook book={data.handbook} />
          ) : tab === "My plan" ? (
            <Plan {...{ data, course, weekly, ask, busy }} />
          ) : (
            <>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  ask(q);
                }}
              >
                <textarea
                  aria-label="Question"
                  maxLength={800}
                  placeholder="Ask about leave, skills or training…"
                  value={q}
                  disabled={busy}
                  onChange={(e) => type(e.target.value)}
                  onKeyDown={(e) => {
                    if (
                      e.key === "Enter" &&
                      !e.shiftKey &&
                      !e.nativeEvent.isComposing
                    ) {
                      e.preventDefault();
                      ask(q);
                    }
                  }}
                />
                <div className="row">
                  <small>Fictional company data</small>
                  <button disabled={busy || !q.trim()}>Ask Grove ↗</button>
                </div>
              </form>
              <div className="cards">
                {prompts.map(([name, text]) => (
                  <button key={name} disabled={busy} onClick={() => ask(text)}>
                    <label>{name}</label>
                    {text}
                  </button>
                ))}
              </div>
              <section aria-live="polite">
                {result && (
                  <article>
                    <small>
                      {["Planner", ...result.route, "Answer"].join(" → ")}
                    </small>
                    <h2>{result.question}</h2>
                    {result.summary && (
                      <details>
                        <summary>
                          AI summary · verify against the results
                        </summary>
                        {result.summary}
                      </details>
                    )}
                    <div className="answer">{result.answer}</div>
                    {result.notes.map((n) => (
                      <small key={n}>{n}</small>
                    ))}
                    {result.sources?.map(([id, title, body]) => (
                      <details key={id}>
                        <summary>
                          {id} · {title} · v{data.handbook.version}
                        </summary>
                        {body}
                      </details>
                    ))}
                    {result.courses?.map(course)}
                  </article>
                )}
              </section>
            </>
          )}
        </main>
        <aside>
          <label htmlFor="profile">DEMO PROFILE</label>
          <select
            id="profile"
            disabled={busy}
            value={employee}
            onChange={(e) => switchTo(e.target.value)}
          >
            {Object.entries(data.profiles).map(([id, name]) => (
              <option key={id} value={id}>
                {name}
              </option>
            ))}
          </select>
          <strong>{data.person.role}</strong>
          <p>
            {known.map((s) => (
              <span key={s}>{s}</span>
            ))}
          </p>
          <label htmlFor="role">TARGET ROLE</label>
          <select
            id="role"
            disabled={busy}
            value={role}
            onChange={(e) => {
              target(e.target.value);
              show(null);
            }}
          >
            {Object.keys(data.roles).map((r) => (
              <option key={r}>{r}</option>
            ))}
          </select>
          <strong>
            Skill coverage · {count}/{required.length}
          </strong>
          <progress
            aria-label="Skill coverage"
            value={count}
            max={required.length}
          />
          {required.map((s) => (
            <div key={s}>
              {known.includes(s) ? "✓  " : "○  "}
              {s}
            </div>
          ))}
          <label htmlFor="pace">STUDY TIME</label>
          <select
            id="pace"
            disabled={busy}
            value={weekly}
            onChange={(e) => {
              pace(Number(e.target.value));
              show(null);
            }}
          >
            {[2, 4, 6, 8, 10].map((n) => (
              <option key={n} value={n}>
                {n} hours per week
              </option>
            ))}
          </select>
          <button
            disabled={busy}
            onClick={() => ask("Build a learning path for my target role")}
          >
            Build learning path →
          </button>
          <small>Local demo · No external enrollment</small>
        </aside>
      </div>
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
