import { useEffect, useRef } from "react";
import { AlertCircle, LoaderCircle, X, ArrowRight } from "lucide-react";

export const names = [
  "Project",
  "Requirement",
  "Test case",
  "Execution",
  "Bug",
];
export const prefixes = ["PRJ", "REQ", "TC", "EX", "BUG"];
export const code = (i, id) => prefixes[i] + "-" + String(id).padStart(3, "0");
export const label = (s) =>
  s
    .replaceAll("_", " ")
    .toLowerCase()
    .replace(/^./, (x) => x.toUpperCase());
export const date = (s) =>
  new Date(s).toLocaleString("en-US", {
    dateStyle: "medium",
    timeStyle: "short",
  });
export const priority = ["LOW", "MEDIUM", "HIGH"];
export const severity = [...priority, "CRITICAL"];
export const transitions = {
  OPEN: ["IN_PROGRESS"],
  IN_PROGRESS: ["RESOLVED"],
  RESOLVED: ["CLOSED", "REOPENED"],
  CLOSED: ["REOPENED"],
  REOPENED: ["IN_PROGRESS"],
};

export function Badge({ value }) {
  return (
    <span className={"badge " + value}>
      {value === "AI" ? "AI" : label(value)}
    </span>
  );
}

export function Loading() {
  return (
    <div role="status" className="center">
      <LoaderCircle className="animate-spin" />
      Loading workspace…
    </div>
  );
}
export function ErrorBox({ message, retry }) {
  return (
    <div role="alert" className="error">
      <AlertCircle />
      {message}
      {retry && <button onClick={retry}>Retry</button>}
    </div>
  );
}

export function Empty({ title, description, action, onClick }) {
  return (
    <div className="center empty">
      <svg
        aria-hidden="true"
        width="160"
        height="112"
        viewBox="0 0 160 112"
        fill="none"
      >
        <defs>
          <pattern id="dots" width="9" height="9" patternUnits="userSpaceOnUse">
            <circle cx="2" cy="2" r="1" fill="#bfd1fa" />
          </pattern>
          <linearGradient id="paper" x2="0" y2="1">
            <stop stopColor="#eff6ff" />
            <stop offset="1" stopColor="#bdd6ff" />
          </linearGradient>
        </defs>
        <ellipse cx="80" cy="54" rx="79" ry="53" fill="url(#dots)" />
        <ellipse cx="80" cy="97" rx="53" ry="5" fill="#e5edff" />
        <g stroke="#4477e5" strokeWidth="1.7" strokeLinejoin="round">
          <path
            d="M36 86V34Q36 28 42 28H64L73 36H112Q118 36 118 42V86Z"
            fill="#88afff"
          />
          <g transform="rotate(-8 80 55)">
            <rect x="52" y="16" width="56" height="65" rx="5" fill="white" />
            <path
              d="M62 28H85M62 36H97M62 44H91"
              stroke="#a3bff4"
              strokeLinecap="round"
              strokeWidth="3"
            />
          </g>
          <path
            d="M42 95Q36 95 36 88L43 56Q44 51 50 51H122Q128 51 126 58L119 89Q118 95 112 95Z"
            fill="url(#paper)"
          />
          <path
            d="M19 45H29M24 40V50M127 20H141M134 13V27"
            strokeLinecap="round"
          />
        </g>
        <circle cx="83" cy="73" r="11" fill="#4779ea" />
        <path
          d="m78 73 3 3 7-7"
          stroke="white"
          strokeWidth="2.5"
          strokeLinecap="round"
        />
      </svg>
      <h2>{title}</h2>
      <p>{description}</p>
      {action && (
        <button className="primary" onClick={onClick}>
          {action}
          <ArrowRight />
        </button>
      )}
    </div>
  );
}

export function Table({ headers, rows, render }) {
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {headers.map((h) => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id}>
              {render(r).map((cell, i) => (
                <td key={i}>{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function Modal({ title, busy, close, children }) {
  const ref = useRef(null);
  useEffect(() => {
    const d = ref.current;
    d.showModal();
    return () => d.close();
  }, []);
  return (
    <dialog
      aria-label={title}
      ref={ref}
      onCancel={(e) => {
        e.preventDefault();
        if (!busy) close();
      }}
    >
      <header>
        <h2>{title}</h2>
        <button aria-label="Close" disabled={busy} onClick={close}>
          <X />
        </button>
      </header>
      {children}
    </dialog>
  );
}
