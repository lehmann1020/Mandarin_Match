import { useState } from "react";
import { deleteWord, getWordPhoto, updateWord } from "../api";
import { extractError } from "../utilities";
import ConfirmDeleteModal from "./ConfirmDeleteModal";

const UNSPLASH_HOME = "https://unsplash.com/?utm_source=mandarin_match&utm_medium=referral";

export default function WordRow({ word, onChange, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [english, setEnglish] = useState(word.english);
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState("");
  const [showPhoto, setShowPhoto] = useState(false);
  const [photo, setPhoto] = useState(null);                    // loaded the first time the link is clicked
  const [photoStatus, setPhotoStatus] = useState("idle");      // idle | loading | missing | error

  const save = async () => {                                   // UPDATE
    try {
      onChange(await updateWord(word.id, { english }));
      setEditing(false);
      setError("");
    } catch (err) {
      setError(extractError(err));                             // e.g. a blank English meaning
    }
  };
  const cancelEdit = () => { setEditing(false); setEnglish(word.english); setError(""); };
  const remove = async () => {                                 // DELETE
    await deleteWord(word.id);
    onDelete(word.id);
  };
  const togglePhoto = async () => {                            // nothing is requested until the user clicks
    if (showPhoto) return setShowPhoto(false);
    setShowPhoto(true);
    if (photo || photoStatus === "loading") return;
    setPhotoStatus("loading");
    try {
      setPhoto(await getWordPhoto(word.id));
      setPhotoStatus("idle");
    } catch (err) {
      setPhotoStatus(err.response?.status === 404 ? "missing" : "error");
    }
  };

  return (
    <>
      <tr className="border-t">
        <td className="py-1 text-xl">{word.hanzi}</td>
        <td>{word.pinyin}</td>
        <td>
          {editing ? (
            <>
              <input className="rounded border p-1" aria-label="English meaning" value={english} onChange={(e) => setEnglish(e.target.value)} />
              {error && <p className="mt-1 text-sm text-red-600">{error}</p>}
            </>
          ) : word.english}
        </td>
        <td>{word.hsk_level ?? "–"}</td>
        <td className="space-x-3 text-sm">
          <button onClick={togglePhoto} className="underline">{showPhoto ? "hide picture" : "click for picture"}</button>
          {editing ? (
            <>
              <button onClick={save} className="underline">Save</button>
              <button onClick={cancelEdit} className="underline">Cancel</button>
            </>
          ) : <button onClick={() => setEditing(true)} className="underline">Edit</button>}
          <button onClick={() => setConfirming(true)} className="underline text-red-700">Delete</button>
          {confirming && <ConfirmDeleteModal title={word.hanzi} onCancel={() => setConfirming(false)} onConfirm={remove} />}
        </td>
      </tr>
      {showPhoto && (
        <tr>
          <td colSpan={5} className="pb-3 text-sm">
            {photoStatus === "loading" && <p>Loading picture…</p>}
            {photoStatus === "missing" && <p>No picture found for “{word.english}”.</p>}
            {photoStatus === "error" && <p>Could not load the picture. Try again later.</p>}
            {photo && (
              <figure>
                <img src={photo.photo_url} alt={word.english} className="h-40 rounded object-cover" />
                <figcaption className="mt-1">
                  Photo by <a href={photo.photographer_url} target="_blank" rel="noreferrer" className="underline">{photo.photographer_name}</a>
                  {" "}on <a href={UNSPLASH_HOME} target="_blank" rel="noreferrer" className="underline">Unsplash</a>
                </figcaption>
              </figure>
            )}
          </td>
        </tr>
      )}
    </>
  );
}
