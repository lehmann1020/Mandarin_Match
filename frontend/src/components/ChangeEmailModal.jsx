import { useEffect, useState } from "react";
import { updateAccount } from "../api";
import { extractError } from "../utilities";

export default function ChangeEmailModal({ currentEmail, onChanged, onClose }) {
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {                                              // Escape closes the dialog
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      onChanged(await updateAccount({ email }));                  // only the email is sent
      onClose();
    } catch (err) {
      setError(extractError(err));
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" onClick={onClose}>
      <form role="dialog" aria-modal="true" aria-labelledby="change-email-title" onSubmit={submit}
        onClick={(e) => e.stopPropagation()} className="flex w-full max-w-md flex-col gap-3 rounded bg-white p-6">
        <h2 id="change-email-title" className="text-xl font-bold">Change email</h2>
        <p className="text-sm text-gray-600">Current email: {currentEmail}. You will use the new one to log in.</p>
        <label className="flex flex-col gap-1 text-sm">New email
          <input className="rounded border p-2" type="email" autoFocus required autoComplete="email" value={email}
            onChange={(e) => { setEmail(e.target.value); setError(""); }} />
        </label>
        {error && <p role="alert" className="text-red-600">{error}</p>}
        <div className="flex gap-3">
          <button disabled={busy} className="rounded bg-red-700 px-4 py-2 text-white">{busy ? "Saving…" : "Save email"}</button>
          <button type="button" onClick={onClose} className="rounded border px-4 py-2">Cancel</button>
        </div>
      </form>
    </div>
  );
}
