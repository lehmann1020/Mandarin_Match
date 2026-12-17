import { useState } from "react";
import { Link } from "react-router-dom";
import { deleteCategory, updateCategory } from "../api";
import { extractError } from "../utilities";
import ConfirmDeleteModal from "./ConfirmDeleteModal";

const UTM = "?utm_source=mandarin_match&utm_medium=referral";

export default function CategoryCard({ category, onChange, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(category.name);
  const [photoSearch, setPhotoSearch] = useState(category.photo_search ?? "");
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState("");

  const save = async () => {                                   // UPDATE
    try {
      onChange(await updateCategory(category.id, { name, photo_search: photoSearch }));
      setEditing(false);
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
            <input className="flex-1 rounded border p-1" placeholder="Photo search (optional)" value={photoSearch}
              onChange={(e) => setPhotoSearch(e.target.value)} />
            <button onClick={save} className="underline">Save</button>
            <button onClick={() => { setEditing(false); setName(c.name); setPhotoSearch(c.photo_search ?? ""); setError(""); }} className="underline">Cancel</button>
          </div>
        ) : (
          <Link to={`/categories/${c.id}`} className="text-lg font-semibold">{c.name}</Link>
        )}
        {error && <p className="text-sm text-red-600">{error}</p>}
        <p className="text-sm text-gray-600">{c.description}</p>
        <p className="text-sm">{c.word_count} words</p>
        <div className="mt-2 flex gap-3 text-sm">
          <Link to={`/categories/${c.id}/play`} className="underline">Play</Link>
          <button onClick={() => setEditing(true)} className="underline">Edit</button>
          <button onClick={() => setConfirming(true)} className="underline text-red-700">Delete</button>
        </div>
      </div>
      {confirming && (
        <ConfirmDeleteModal title={c.name} onCancel={() => setConfirming(false)} onConfirm={remove} />
      )}
    </li>
  );
}