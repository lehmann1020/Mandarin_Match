import { useState } from "react";
import { deleteWord, getWordPhoto, updateWord } from "../api";
import { extractError } from "../utilities";
import ConfirmDeleteModal from "./ConfirmDeleteModal";

// Phones (max-sm) only: bigger tap targets. From 640px up these add nothing.
const ACTION = "underline max-sm:inline-flex max-sm:min-h-11 max-sm:items-center max-sm:pr-2";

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
      const saved = await updateWord(word.id, { english });
      if (saved.english !== word.english) { setShowPhoto(false); setPhoto(null); }   // a new meaning is a new search
      onChange(saved);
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

  const changePhoto = async () => {                            // cycles through the photos already found, so it costs no new search
    try {
      onChange(await updateWord(word.id, { photo_index: (photo.position + 1) % photo.total }));   // saved, like the category cards
      setPhoto(await getWordPhoto(word.id));
      setPhotoStatus("idle");
    } catch {
      setPhotoStatus("error");
    }
  };

  return (
    <>
      <tr className="border-t max-sm:flex max-sm:flex-wrap max-sm:items-baseline max-sm:gap-x-3 max-sm:py-3">
        <td className="py-1 text-xl max-sm:py-0">{word.hanzi}</td>
        <td>{word.pinyin}</td>
        <td className="max-sm:basis-full">
          {editing ? (
            <>
              <input className="rounded border p-1 max-sm:w-full max-sm:p-2" aria-label="English meaning" value={english} onChange={(e) => setEnglish(e.target.value)} />
              {error && <p className="mt-1 text-sm text-red-600">{error}</p>}
            </>
          ) : word.english}
        </td>
        <td className="max-sm:basis-full max-sm:text-sm max-sm:text-gray-500"><span className="sm:hidden">HSK </span>{word.hsk_level ?? "–"}</td>
        <td className="space-x-3 text-sm max-sm:flex max-sm:basis-full max-sm:flex-wrap max-sm:space-x-0">
          <button onClick={togglePhoto} className={ACTION}>{showPhoto ? "hide picture" : "click for picture"}</button>
          {showPhoto && photo?.total > 1 && <button onClick={changePhoto} className={ACTION}>Change photo</button>}
          {editing ? (
            <>
              <button onClick={save} className={ACTION}>Save</button>
              <button onClick={cancelEdit} className={ACTION}>Cancel</button>
            </>
          ) : <button onClick={() => setEditing(true)} className={ACTION}>Edit</button>}
          <button onClick={() => setConfirming(true)} className={`${ACTION} text-red-700`}>Delete</button>
          {confirming && <ConfirmDeleteModal title={word.hanzi} onCancel={() => setConfirming(false)} onConfirm={remove} />}
        </td>
      </tr>
      {showPhoto && (
        <tr>
          <td colSpan={5} className="pb-3 text-sm max-sm:block">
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
