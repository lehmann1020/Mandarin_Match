import { useState } from "react";
import { Link } from "react-router-dom";
import { deleteCategory, updateCategory } from "../api";
import { extractError } from "../utilities";
import ConfirmDeleteModal from "./ConfirmDeleteModal";

const ACTION = "underline max-sm:inline-flex max-sm:min-h-11 max-sm:items-center";   // bigger tap targets below 640px only
const UTM = "?utm_source=mandarin_match&utm_medium=referral";

export default function CategoryCard({ category, onChange, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(category.name);
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState("");

  const save = async () => {                                   // UPDATE
    try {
      onChange(await updateCategory(category.id, { name }));
      setEditing(false);
      setError("");
    } catch (err) {
      setError(extractError(err));
    }
  };

  const changePhoto = async () => {                            // cycles through the photos already found, so it costs no new search
    try {
      onChange(await updateCategory(category.id, { photo_index: (category.photo.position + 1) % category.photo.total }));
      setError("");
    } catch (err) {
      setError(extractError(err));
    }
  };

  const remove = async () => {                                 // DELETE
    await deleteCategory(category.id);
    onDelete(category.id);
  };

  const c = category;
  return (
    <li className="overflow-hidden rounded border">
      {c.photo && (
        <>
          <img src={c.photo.photo_url} alt="" className="aspect-[2/1] w-full object-cover" />
          <p className="px-3 pt-1 text-xs text-gray-500">
            Photo by <a className="underline" href={c.photo.photographer_url}>{c.photo.photographer_name}</a> on{" "}
            <a className="underline" href={`https://unsplash.com/${UTM}`}>Unsplash</a>
          </p>
        </>
      )}
      <div className="p-3">
        {editing ? (
          <div className="flex flex-wrap gap-2">
            <input className="flex-1 rounded border p-1" value={name} onChange={(e) => setName(e.target.value)} />
            <button onClick={save} className="underline">Save</button>
            <button onClick={() => { setEditing(false); setName(c.name); setError(""); }} className="underline">Cancel</button>
          </div>
        ) : (
          <Link to={`/categories/${c.id}`} className="text-lg font-semibold underline">{c.name}</Link>
        )}
        {error && <p className="text-sm text-red-600">{error}</p>}
        <p className="text-sm text-gray-600">{c.description}</p>
        <p className="text-sm">{c.word_count} words</p>
        <div className="mt-2 flex flex-wrap gap-x-4 text-sm">
          <Link to={`/categories/${c.id}/play`} className={ACTION}>Play</Link>
          <button onClick={() => setEditing(true)} className={ACTION}>Edit</button>
          {c.photo?.total > 1 && <button onClick={changePhoto} className={ACTION}>Change photo</button>}
          <button onClick={() => setConfirming(true)} className={`${ACTION} text-red-700`}>Delete</button>
        </div>
      </div>
      {confirming && (
        <ConfirmDeleteModal title={c.name} onCancel={() => setConfirming(false)} onConfirm={remove} />
      )}
    </li>
  );
}