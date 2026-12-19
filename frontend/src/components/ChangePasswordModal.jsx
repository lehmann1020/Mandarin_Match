import { useEffect, useState } from "react";
import { updateAccount } from "../api";
import { extractError } from "../utilities";
import PasswordInput from "./PasswordInput";

export default function ChangePasswordModal({ onChanged, onClose }) {
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {                                              // Escape closes the dialog
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const submit = async (e) => {
    e.preventDefault();
    if (password !== confirm) return setError("Passwords do not match.");
    setBusy(true);
    setError("");
    try {
      await updateAccount({ password });
      onChanged();
      onClose();
    } catch (err) {
      setError(extractError(err));
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" onClick={onClose}>
      <form role="dialog" aria-modal="true" aria-labelledby="change-password-title" onSubmit={submit}
        onClick={(e) => e.stopPropagation()} className="flex w-full max-w-md flex-col gap-3 rounded bg-white p-6">
        <h2 id="change-password-title" className="text-xl font-bold">Change password</h2>
        <div className="flex flex-col gap-1 text-sm">
          <label htmlFor="new-password">New password</label>
          <PasswordInput id="new-password" label="new password" autoFocus required minLength={8} autoComplete="new-password"
            value={password} onChange={(e) => { setPassword(e.target.value); setError(""); }} />
        </div>
        <div className="flex flex-col gap-1 text-sm">
          <label htmlFor="confirm-new-password">Confirm new password</label>
          <PasswordInput id="confirm-new-password" label="confirm new password" required autoComplete="new-password"
            value={confirm} onChange={(e) => { setConfirm(e.target.value); setError(""); }} />
        </div>
        {error && <p role="alert" className="text-red-600">{error}</p>}
        <div className="flex gap-3">
          <button disabled={busy} className="rounded bg-red-700 px-4 py-2 text-white">{busy ? "Saving…" : "Save password"}</button>
          <button type="button" onClick={onClose} className="rounded border px-4 py-2">Cancel</button>
        </div>
      </form>
    </div>
  );
}
