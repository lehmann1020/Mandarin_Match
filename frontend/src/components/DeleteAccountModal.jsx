import { useEffect, useState } from "react";
import { deleteAccount } from "../api";
import { extractError } from "../utilities";

export default function DeleteAccountModal({ onDeleted, onClose }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {                                              // Escape closes the dialog
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const confirm = async () => {
    setBusy(true);
    setError("");
    try {
      await deleteAccount();
      onDeleted();
    } catch (err) {
      setError(extractError(err));
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" onClick={onClose}>
      <div role="alertdialog" aria-modal="true" aria-labelledby="delete-account-title" aria-describedby="delete-account-text"
        onClick={(e) => e.stopPropagation()} className="flex w-full max-w-md flex-col gap-3 rounded bg-white p-6">
        <h2 id="delete-account-title" className="text-xl font-bold">Delete your account?</h2>
        <p id="delete-account-text">This permanently deletes your account, all of your categories and all of their words. It cannot be undone.</p>
        {error && <p role="alert" className="text-red-600">{error}</p>}
        <div className="flex gap-3">
          <button onClick={confirm} disabled={busy} className="rounded bg-red-700 px-4 py-2 text-white">{busy ? "Deleting…" : "Delete my account"}</button>
          <button onClick={onClose} className="rounded border px-4 py-2">Cancel</button>
        </div>
      </div>
    </div>
  );
}
