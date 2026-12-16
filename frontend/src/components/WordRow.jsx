import { useState } from "react";
import { deleteWord, updateWord } from "../api";
import ConfirmDeleteModal from "./ConfirmDeleteModal";

export default function WordRow({ word, onChange, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [english, setEnglish] = useState(word.english);
  const [confirming, setConfirming] = useState(false);

  const save = async () => {                                   // UPDATE
    onChange(await updateWord(word.id, { english }));
    setEditing(false);
  };
  const remove = async () => {                                 // DELETE
    await deleteWord(word.id);
    onDelete(word.id);
  };

  return (
    <tr className="border-t">
      <td className="py-1 text-xl">{word.hanzi}</td>
      <td>{word.pinyin}</td>
      <td>
        {editing ? <input className="rounded border p-1" value={english} onChange={(e) => setEnglish(e.target.value)} />
                 : word.english}
      </td>
      <td>{word.hsk_level ?? "–"}</td>
      <td className="space-x-3 text-sm">
        {editing ? <button onClick={save} className="underline">Save</button>
                 : <button onClick={() => setEditing(true)} className="underline">Edit</button>}
        <button onClick={() => setConfirming(true)} className="underline text-red-700">Delete</button>
        {confirming && <ConfirmDeleteModal title={word.hanzi} onCancel={() => setConfirming(false)} onConfirm={remove} />}
      </td>
    </tr>
  );
}