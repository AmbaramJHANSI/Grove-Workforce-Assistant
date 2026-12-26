import React, { useState } from "react";

export function Handbook({ book }) {
  const [value, change] = useState("");
  const rows = book.entries.filter((d) =>
    Object.values(d)
      .join(" ")
      .toLowerCase()
      .includes(value.trim().toLowerCase()),
  );
  return (
    <article>
      <label>
        {book.scope} · v{book.version}
      </label>
      <h2>Employee handbook</h2>
      <input
        placeholder="Filter by title, keyword or ID"
        aria-label="Filter handbook"
        value={value}
        onChange={(e) => change(e.target.value)}
      />
      {rows.map((d) => (
        <details key={d.id}>
          <summary>
            {d.id} · {d.title}
          </summary>
          {d.text}
        </details>
      ))}
      {!rows.length && <p>No matching entries.</p>}
    </article>
  );
}

export function Course({ id, data, mutate, busy, known }) {
  const [title, skill, hours] = data.courses[id],
    saved = data.saved.includes(id);
  const needs = (data.requires[id] || []).filter((s) => !known.includes(s));
  return (
    <div className="course">
      <strong>{title}</strong>
      <small>
        {skill} · {hours} hours
      </small>
      {needs.length > 0 && <small>First complete {needs.join(", ")}</small>}
      {saved && !needs.length && (
        <button
          disabled={busy}
          onClick={() => {
            if (
              window.confirm(
                "Record completion of " +
                  title +
                  "? This adds " +
                  skill +
                  " to your demo skills and cannot be undone in the app.",
              )
            )
              mutate(id + "/complete", "PUT");
          }}
        >
          Mark complete
        </button>
      )}
      <button
        disabled={busy}
        className={saved ? "quiet" : ""}
        onClick={() => mutate(id, saved ? "DELETE" : "PUT")}
      >
        {saved ? "Remove from plan" : "+ Add to plan"}
      </button>
    </div>
  );
}

export function Plan({ data, course, weekly, ask, busy }) {
  const hours = data.saved.reduce((h, k) => h + data.courses[k][2], 0);
  return (
    <article>
      <label>LEARNING PLAN</label>
      <h2>My plan · {data.saved.length}</h2>
      {hours ? (
        <p>
          {hours} hours remaining · {Math.ceil(hours / weekly)} week(s) at your
          pace
        </p>
      ) : (
        <p>No pending courses. Ask for a learning path to get started.</p>
      )}
      <button
        disabled={busy}
        onClick={() => ask("Recommend courses for my target role")}
      >
        Find courses
      </button>
      {data.saved.map(course)}
      <h2>Completed · {data.completed.length}</h2>
      {data.completed.map((k) => (
        <div key={k}>✓ {data.courses[k][0]}</div>
      ))}
      <details>
        <summary>Recent activity</summary>
        {data.history.length ? (
          data.history.map(([id, action, time], i) => (
            <p key={i}>
              {data.courses[id][0]} · {action}
              <small>{time} UTC</small>
            </p>
          ))
        ) : (
          <p>No changes yet.</p>
        )}
      </details>
    </article>
  );
}
