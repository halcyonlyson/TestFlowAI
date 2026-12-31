import { useState, useEffect } from "react";
import { Plus, Pencil } from "lucide-react";
import { useAuth, roles } from "./Auth";
import { Modal, Table, Loading, ErrorBox } from "./ui";
import { request } from "./api";

export default function Accounts() {
  const { user } = useAuth();
  const [rows, setRows] = useState(null);
  const [edit, setEdit] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function refresh() {
    setError("");
    try {
      setRows(await request("users"));
    } catch (e) {
      setError(e.message);
    }
  }
  useEffect(() => {
    refresh();
  }, []);
  function open(row) {
    setEdit(row);
    setError("");
  }
  async function submit(e) {
    e.preventDefault();
    if (busy) return;
    const data = Object.fromEntries(new FormData(e.currentTarget));
    if (!data.password) delete data.password;
    if (data.is_active) data.is_active = data.is_active === "true";
    if (!Object.keys(data).length)
      return setError("Enter a new password to change your account.");
    setBusy(true);
    setError("");
    try {
      if (edit.id) await request("users/" + edit.id, "PATCH", data);
      else await request("users", "POST", data);
      setEdit(null);
      if (edit.id === user.id && data.password)
        window.dispatchEvent(new Event("session-ended"));
      else await refresh();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  if (!rows)
    return error ? <ErrorBox message={error} retry={refresh} /> : <Loading />;
  return (
    <>
      <div className="heading">
        <div>
          <h1>Accounts</h1>
          <p>
            Roles apply globally. Assign projects separately under Project
            Members.
          </p>
        </div>
        <button className="primary" onClick={() => open({})}>
          <Plus />
          New account
        </button>
      </div>
      {!edit && error && <ErrorBox message={error} retry={refresh} />}
      <section>
        <Table
          headers={["Username", "Role", "Status", "Actions"]}
          rows={rows}
          render={(r) => [
            <strong>
              {r.username}
              {r.id === user.id ? " (you)" : ""}
            </strong>,
            roles[r.role],
            r.is_active ? "Active" : "Disabled",
            <div className="actions">
              <button onClick={() => open(r)}>
                <Pencil />
                Edit account
              </button>
            </div>,
          ]}
        />
      </section>
      {edit && (
        <Modal
          title={edit.id ? "Edit " + edit.username : "New account"}
          busy={busy}
          close={() => open(null)}
        >
          <form onSubmit={submit}>
            <fieldset disabled={busy}>
              {!edit.id && (
                <label>
                  Username
                  <input
                    name="username"
                    autoComplete="off"
                    required
                    minLength={3}
                    maxLength={64}
                    pattern="[A-Za-z0-9][A-Za-z0-9_.\-]{2,63}"
                    title="3–64 characters. Start with a letter or digit. Dots, underscores and hyphens are allowed."
                  />
                </label>
              )}
              {edit.id !== user.id && (
                <label>
                  Role
                  <select name="role" defaultValue={edit.role || "TESTER"}>
                    {Object.entries(roles).map(([k, v]) => (
                      <option key={k} value={k}>
                        {v}
                      </option>
                    ))}
                  </select>
                </label>
              )}
              {edit.id && edit.id !== user.id && (
                <label>
                  Status
                  <select
                    name="is_active"
                    defaultValue={String(edit.is_active)}
                  >
                    <option value="true">Active</option>
                    <option value="false">Disabled</option>
                  </select>
                </label>
              )}
              <label>
                {edit.id ? "New password (optional)" : "Password"}
                <input
                  type="password"
                  name="password"
                  autoComplete="new-password"
                  minLength={12}
                  maxLength={128}
                  required={!edit.id}
                />
              </label>
              <p>
                Use 12–128 characters. Changes to password, role or status end
                all sessions for this account.
              </p>
            </fieldset>
            {error && <ErrorBox message={error} />}
            <footer>
              <button type="button" disabled={busy} onClick={() => open(null)}>
                Cancel
              </button>
              <button className="primary" disabled={busy}>
                {busy ? "Saving…" : edit.id ? "Save changes" : "Create account"}
              </button>
            </footer>
          </form>
        </Modal>
      )}
    </>
  );
}
