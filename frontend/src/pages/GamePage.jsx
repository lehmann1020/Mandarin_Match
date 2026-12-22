import { useEffect, useRef, useState } from "react";
import { Link, useLoaderData, useOutletContext, useParams } from "react-router-dom";
import { getGameWords } from "../api";

const COLUMNS = ["hanzi", "pinyin", "english"];
const SHAKE_MS = 1000;                                          // a wrong pick stays red and shaking this long

const shuffle = (list) => {
  const copy = [...list];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
};
const makeColumns = (words) => Object.fromEntries(COLUMNS.map((c) => [c, shuffle(words)]));

// The board is saved in localStorage so a page refresh keeps it: loaded as the initial state, saved in an effect.
// The key holds the user id too, so two accounts in one browser never see each other's game.
const loadGame = (key) => {
  try {
    const game = JSON.parse(localStorage.getItem(key));
    const valid = game && Array.isArray(game.words) && game.words.length > 0 && COLUMNS.every((c) => Array.isArray(game.columns?.[c]));
    return valid ? game : null;
  } catch {
    return null;                                                // missing or damaged data: start a new game
  }
};

export default function GamePage() {
  const { id } = useParams();
  const { words: firstWords, error } = useLoaderData();
  const { user } = useOutletContext();
  const storageKey = `mandarin-match:game:${user?.id}:${id}`;
  const [saved] = useState(() => loadGame(storageKey));             // the game from before a refresh, if there is one
  const [words, setWords] = useState(saved?.words ?? firstWords ?? []);
  const [columns, setColumns] = useState(saved?.columns ?? makeColumns(firstWords ?? []));
  const [selected, setSelected] = useState(saved?.selected ?? {});  // { hanzi: wordId, pinyin: wordId, english: wordId }, the tiles picked so far (blue)
  const [cleared, setCleared] = useState(saved?.cleared ?? []);     // word ids that are fully matched (green)
  const [attempts, setAttempts] = useState(saved?.attempts ?? 0);
  const [easy, setEasy] = useState(saved?.easy ?? false);           // easy mode checks as soon as two tiles are picked
  const [pair, setPair] = useState(saved?.pair ?? null);            // easy mode: { id, columns } two tiles that are correct and wait for the third (green)
  const [miss, setMiss] = useState(null);           // the tiles that are red and shaking, [{ column, id }], or null
  const missTimer = useRef(null);

  useEffect(() => () => clearTimeout(missTimer.current), []);

  useEffect(() => {                                              // save after every change (the red "miss" flash is not worth saving)
    if (error) return;
    try {
      localStorage.setItem(storageKey, JSON.stringify({ words, columns, selected, cleared, attempts, easy, pair }));
    } catch { /* storage full or blocked: the game still works, it just won't survive a refresh */ }
  }, [error, storageKey, words, columns, selected, cleared, attempts, easy, pair]);

  // A refresh reloads the page and never runs this. Leaving the page inside the app does, so Play always starts a new board.
  useEffect(() => () => localStorage.removeItem(storageKey), [storageKey]);

  const resetPicks = () => {
    clearTimeout(missTimer.current);
    setSelected({}); setPair(null); setMiss(null);
  };
  const chooseMode = (wantEasy) => {                                // matched words stay matched
    if (wantEasy === easy) return;
    resetPicks();
    setEasy(wantEasy);
  };

  const playAgain = async () => {
    const next = await getGameWords(id);
    setWords(next);
    setColumns(makeColumns(next));
    resetPicks(); setCleared([]); setAttempts(0);
  };

  const flashMiss = (tiles) => {                                   // red and shaking for a second, then back to normal
    setAttempts((a) => a + 1);
    setSelected({});
    setMiss(tiles);
    missTimer.current = setTimeout(() => setMiss(null), SHAKE_MS);
  };

  const pick = (column, wordId) => {
    if (miss || cleared.includes(wordId)) return;                  // clicks are ignored while tiles are shaking
    if (pair) {                                                    // easy mode: two are correct, this is the third tile
      if (pair.columns.includes(column)) return;                   // those two columns are settled for this word
      if (wordId === pair.id) {
        setCleared((c) => [...c, wordId]);
        setPair(null);
        setAttempts((a) => a + 1);
      } else {
        flashMiss([{ column, id: wordId }]);                       // only the third tile goes red; the pair keeps its green
      }
      return;
    }
    const next = { ...selected, [column]: selected[column] === wordId ? undefined : wordId };
    setSelected(next);
    const picked = COLUMNS.filter((c) => next[c] !== undefined);
    const ids = picked.map((c) => next[c]);
    const allSame = ids.every((x) => x === ids[0]);
    if (easy && picked.length === 2) {
      if (allSame) { setPair({ id: ids[0], columns: picked }); setSelected({}); }       // a correct pair turns green and play goes on
      else flashMiss(picked.map((c) => ({ column: c, id: next[c] })));
    } else if (picked.length === COLUMNS.length) {                // normal mode: all three picked
      if (allSame) { setCleared((c) => [...c, ids[0]]); setSelected({}); setAttempts((a) => a + 1); }
      else flashMiss(picked.map((c) => ({ column: c, id: next[c] })));
    }
  };

  const isPairTile = (column, wordId) => pair && pair.id === wordId && pair.columns.includes(column);
  const tileClass = (column, wordId) => {
    const size = `min-h-14 rounded border p-2 ${column === "hanzi" ? "text-xl" : "text-sm"}`;
    if (cleared.includes(wordId) || isPairTile(column, wordId)) return `${size} border-green-500 bg-green-100 text-green-800`;   // matched
    if (miss?.some((t) => t.column === column && t.id === wordId)) return `${size} shake border-red-600 bg-red-100`;           // wrong
    if (selected[column] === wordId) return `${size} border-blue-600 bg-blue-100`;                                              // picked
    return `${size} bg-white`;
  };

  if (error) return <div><p className="text-red-600">{error}</p><Link to={`/categories/${id}`} className="underline">Back</Link></div>;
  const done = words.length > 0 && cleared.length === words.length;

  return (
    <div>
      <Link to={`/categories/${id}`} className="text-sm underline">← Back</Link>
      <div className="my-2 flex items-center justify-between">
        <p className="text-sm">Attempts: {attempts}</p>
        <div role="group" aria-label="Game mode" className="flex overflow-hidden rounded border text-sm">
          {[["Easy Mode", true], ["Normal Mode", false]].map(([label, wantEasy]) => (
            <button key={label} onClick={() => chooseMode(wantEasy)} aria-pressed={easy === wantEasy}
              className={`px-3 py-1 max-sm:py-2.5 ${easy === wantEasy ? "bg-green-700 text-white" : "bg-gray-100 text-gray-500"}`}>
              {label}
            </button>
          ))}
        </div>
      </div>
      {!done && (
        <p className="mb-2 text-sm text-gray-600">
          {easy
            ? "Easy mode: pick two tiles and a correct pair turns green at once."
            : "Normal mode: pick one tile from each column; a correct set of three turns green."}
        </p>
      )}
      {done ? (
        <div className="rounded border p-4 text-center">
          <p className="text-xl font-bold">All matched in {attempts} attempts!</p>
          <div className="mt-3 flex justify-center gap-3">
            <button onClick={playAgain} className="rounded bg-red-700 px-4 py-2 text-white">Play again</button>
            <Link to="/" className="rounded border px-4 py-2">Return to Home</Link>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-3 gap-2">
          {COLUMNS.map((column) => (
            <div key={column} className="flex flex-col gap-2">
              {columns[column].map((w) => (
                <button
                  key={w.id}
                  disabled={cleared.includes(w.id) || isPairTile(column, w.id)}
                  onClick={() => pick(column, w.id)}
                  aria-pressed={selected[column] === w.id}
                  className={tileClass(column, w.id)}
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
