import { useState } from "react";
import { Link, useLoaderData, useParams } from "react-router-dom";
import { getGameWords } from "../api";

const COLUMNS = ["hanzi", "pinyin", "english"];

const shuffle = (list) => {
  const copy = [...list];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
};
const makeColumns = (words) => Object.fromEntries(COLUMNS.map((c) => [c, shuffle(words)]));

export default function GamePage() {
  const { id } = useParams();
  const { words: firstWords, error } = useLoaderData();
  const [words, setWords] = useState(firstWords ?? []);
  const [columns, setColumns] = useState(makeColumns(firstWords ?? []));
  const [selected, setSelected] = useState({});     // { hanzi: wordId, pinyin: wordId, english: wordId }
  const [cleared, setCleared] = useState([]);       // word ids
  const [attempts, setAttempts] = useState(0);
  const [locked, setLocked] = useState(false);      // true while a wrong match is showing; clicks are ignored

  const playAgain = async () => {
    const next = await getGameWords(id);
    setWords(next);
    setColumns(makeColumns(next));
    setSelected({}); setCleared([]); setAttempts(0); setLocked(false);
  };

  const pick = (column, wordId) => {
    if (locked || cleared.includes(wordId)) return;
    const next = { ...selected, [column]: selected[column] === wordId ? undefined : wordId };
    setSelected(next);
    if (COLUMNS.every((c) => next[c] !== undefined)) {          // one tile from each column
      setAttempts((a) => a + 1);
      const ids = COLUMNS.map((c) => next[c]);
      if (ids.every((x) => x === ids[0])) {
        setCleared((c) => [...c, ids[0]]);                       // a match clears at once, so the next click is never lost
        setSelected({});
      } else {
        setLocked(true);                                         // a miss stays on screen briefly, ignoring clicks
        setTimeout(() => { setSelected({}); setLocked(false); }, 600);
      }
    }
  };

  if (error) return <div><p className="text-red-600">{error}</p><Link to={`/categories/${id}`} className="underline">Back</Link></div>;
  const done = words.length > 0 && cleared.length === words.length;

  return (
    <div>
      <Link to={`/categories/${id}`} className="text-sm underline">← Back</Link>
      <p className="my-2 text-sm">Attempts: {attempts}</p>
      {done ? (
        <div className="rounded border p-4 text-center">
          <p className="text-xl font-bold">All matched in {attempts} attempts!</p>
          <button onClick={playAgain} className="mt-3 rounded bg-red-700 px-4 py-2 text-white">Play again</button>
        </div>
      ) : (
        <div className="grid grid-cols-3 gap-2">
          {COLUMNS.map((column) => (
            <div key={column} className="flex flex-col gap-2">
              {columns[column].map((w) => (
                <button
                  key={w.id}
                  disabled={cleared.includes(w.id)}
                  onClick={() => pick(column, w.id)}
                  className={`min-h-14 rounded border p-2 ${
                    cleared.includes(w.id) ? "bg-green-100 text-gray-400"
                    : selected[column] === w.id ? "border-red-700 bg-red-50" : "bg-white"
                  } ${column === "hanzi" ? "text-xl" : "text-sm"}`}
                >
                  {w[column]}
                </button>
              ))}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}