import { useEffect, useState } from "react";
import { createCategory } from "../api";
import { extractError } from "../utilities";

const EMPTY = { name: "", description: "" };

export default function AddCategoryModal({ onCreated, onClose }) {
  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {                                              // Escape closes the dialog
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const submit = async (e) => {                                  // CREATE
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      onCreated(await createCategory(form));
      onClose();
    } catch (err) {
      setError(extractError(err));
      setBusy(false);
    }
  };

  const field = (name) => ({ value: form[name], onChange: (e) => setForm({ ...form, [name]: e.target.value }) });

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" onClick={onClose}>
      <form role="dialog" aria-modal="true" aria-labelledby="add-category-title" onSubmit={submit}
        onClick={(e) => e.stopPropagation()} className="flex w-full max-w-md flex-col gap-3 rounded bg-white p-6">
        <h2 id="add-category-title" className="text-xl font-bold">Add category</h2>
        <label className="flex flex-col gap-1 text-sm">Name
          <input className="rounded border p-2" autoFocus required {...field("name")} />
        </label>
        <label className="flex flex-col gap-1 text-sm">Description (optional)
          <input className="rounded border p-2" {...field("description")} />
        </label>
        {error && <p className="text-red-600">{error}</p>}
        <div className="flex gap-3">
          <button disabled={busy} className="rounded bg-red-700 px-4 py-2 text-white">{busy ? "Adding…" : "Add"}</button>
          <button type="button" onClick={onClose} className="rounded border px-4 py-2">Cancel</button>
        </div>
      </form>
    </div>
  );
}
