import { useEffect, useState } from "react";
import { createCategory } from "../api";
import { extractError } from "../utilities";

const EMPTY = { name: "", description: "", seed_words: false };

export default function AddCategoryModal({ onCreated, onClose }) {
  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");            // shown after creating when seeding found nothing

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
      const created = await createCategory(form);
      onCreated(created);
      if (form.seed_words && created.seeded === 0) {   // keep the dialog open so the user can read why the category is empty
        setNotice(`No HSK words matched "${form.name.trim()}", so the category starts empty. You can add words yourself.`);
        setBusy(false);
      } else onClose();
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
        <label className="flex items-start gap-2 text-sm">
          <input type="checkbox" className="mt-1" checked={form.seed_words} disabled={!!notice}
            onChange={(e) => setForm({ ...form, seed_words: e.target.checked })} />
          <span>Start with up to 10 HSK words that match the name
            <span className="block text-gray-500">Works for topics like food, animals, colors or family, and for words whose English meaning contains the name. Easiest first. No match means an empty category.</span>
          </span>
        </label>
        {error && <p className="text-red-600" role="alert">{error}</p>}
        {notice && <p className="text-gray-700" role="status">{notice}</p>}
        <div className="flex gap-3">
          {notice
            ? <button type="button" onClick={onClose} className="rounded bg-red-700 px-4 py-2 text-white">Done</button>
            : <>
                <button disabled={busy} className="rounded bg-red-700 px-4 py-2 text-white">{busy ? "Adding…" : "Add"}</button>
                <button type="button" onClick={onClose} className="rounded border px-4 py-2">Cancel</button>
              </>}
        </div>
      </form>
    </div>
  );
}
