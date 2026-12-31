import { createContext, useContext, useEffect, useState } from "react";
import { Layers, LockKeyhole, LogOut, ShieldCheck } from "lucide-react";
import { request, setCsrf } from "./api";
import { Loading, ErrorBox } from "./ui";
import "./auth.css";

const AuthContext = createContext(null);
export const useAuth = () => useContext(AuthContext);
export const roles = { ADMIN: "Admin", QA_LEAD: "QA Lead", TESTER: "Tester" };

export function AuthProvider({ children }) {
  const [session, setSession] = useState(null);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  function clear(reason) {
    setCsrf("");
    setSession(null);
    setMessage(reason);
    localStorage.removeItem("project");
  }
  function accept(data) {
    setCsrf(data.csrf_token);
    setSession({ user: data.user, expires: data.expires_at });
    setMessage("");
  }
  useEffect(() => {
    let active = true;
    request("auth/me")
      .then((data) => {
        if (active) accept(data);
      })
      .catch((e) => {
        if (active && e.status !== 401) setError(e.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);
  useEffect(() => {
    if (!session) return;
    const expired = () => clear("Your session has ended. Sign in again.");
    const timer = setTimeout(
      expired,
      Math.max(0, session.expires * 1000 - Date.now()),
    );
    window.addEventListener("session-ended", expired);
    return () => {
      clearTimeout(timer);
      window.removeEventListener("session-ended", expired);
    };
  }, [session]);
  async function login(data) {
    const challenge = await request("auth/csrf");
    const result = await request(
      "auth/login",
      "POST",
      data,
      challenge.csrf_token,
    );
    accept(result);
  }
  async function logout() {
    await request("auth/logout", "POST");
    clear("Signed out.");
    location.hash = "";
  }
  if (loading) return <Loading />;
  if (error)
    return <ErrorBox message={error} retry={() => location.reload()} />;
  return (
    <AuthContext.Provider
      value={{ user: session?.user, login, logout, message }}
    >
      {children}
    </AuthContext.Provider>
  );
}

function AuthCard({ children }) {
  return (
    <div className="auth-page">
      <section className="auth-card">
        <div className="brand">
          <span>
            <Layers />
          </span>
          TestFlow <b>AI</b>
        </div>
        {children}
      </section>
    </div>
  );
}

function Login() {
  const { login, message } = useAuth();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(e) {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      await login(Object.fromEntries(new FormData(e.currentTarget)));
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <AuthCard>
      <h1>Sign in</h1>
      <p>{message || "Use your TestFlow AI account to continue."}</p>
      <form onSubmit={submit}>
        <fieldset disabled={busy}>
          <label>
            Username
            <input
              autoComplete="username"
              autoFocus
              name="username"
              maxLength={64}
              required
            />
          </label>
          <label>
            Password
            <input
              autoComplete="current-password"
              type="password"
              name="password"
              maxLength={128}
              required
            />
          </label>
          {error && <ErrorBox message={error} />}
          <button className="primary">
            <LockKeyhole />
            {busy ? "Signing in…" : "Sign in"}
          </button>
        </fieldset>
      </form>
      <p className="text-xs">Contact your administrator for account access.</p>
    </AuthCard>
  );
}

export function AccountMenu() {
  const { user, logout } = useAuth();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function signOut() {
    setBusy(true);
    try {
      await logout();
    } catch (e) {
      setError(e.message);
      setBusy(false);
    }
  }
  return (
    <div className="account-menu">
      <div>
        <ShieldCheck />
        <strong>{user.username}</strong>
      </div>
      <small>{roles[user.role]}</small>
      <button onClick={signOut} disabled={busy}>
        <LogOut />
        Sign out
      </button>
      {error && <p role="alert">{error}</p>}
    </div>
  );
}

export function ProtectedRoute({ children }) {
  const { user } = useAuth();
  if (!user) return <Login />;
  return children;
}
