import { useState } from "react";
import { Link, useLoaderData } from "react-router-dom";
import { createWord, lookupWord, searchHSK } from "../api";
import WordRow from "../components/WordRow";

export default function CategoryDetailPage() {
  const { category, words: loadedWords } = useLoaderData();
  const [words, setWords] = useState(loadedWords);
  const [search, setSearch] = useState("");
  const [pool, setPool] = useState(null);       // null = haven't searched yet
  const [lookup, setLookup] = useState(null);
  const [message, setMessage] = useState("");

  const searchPool = async (e) => {
    e.preventDefault();
    setLookup(null);
    setMessage("");
    setPool(await searchHSK(search));
  };

  const addWord = async (w) => {                                   // CREATE
    try {
      const created = await createWord(category.id, {
        hanzi: w.hanzi, pinyin: w.pinyin, english: w.english, hsk_level: w.hsk_level ?? null,
      });
      setWords([...words, created]);
      setMessage(`Added ${w.hanzi}`);
    } catch {
      setMessage("That word is already in this category.");
    }
  };

  const lookupOnline = async () => {
    setMessage("");
    try {
      setLookup(await lookupWord(search));
    } catch (err) {
      setMessage(err.response?.status === 404 ? "No translation found." : "Lookup service is unavailable.");
    }
  };

  return (
    <div>
      <Link to="/" className="text-sm underline">← All categories</Link>
      <h1 className="my-2 text-2xl font-bold">{category.name}</h1>
      <Link to={`/categories/${category.id}/play`} className="text-sm underline">Play match game</Link>

      <table className="my-4 w-full text-left max-sm:block">                    {/* READ */}
        <thead className="max-sm:hidden"><tr><th>Hanzi</th><th>Pinyin</th><th>English</th><th>HSK</th><th /></tr></thead>
        <tbody className="max-sm:block">
          {words.map((w) => (
            <WordRow key={w.id} word={w}
              onChange={(updated) => setWords(words.map((x) => (x.id === updated.id ? updated : x)))}
              onDelete={(id) => setWords(words.filter((x) => x.id !== id))} />
          ))}
        </tbody>
      </table>

      <h2 className="mt-6 font-semibold">Add a word</h2>
      <form onSubmit={searchPool} className="my-2 flex gap-2">
        <input className="flex-1 rounded border p-2" placeholder="Search in English (e.g. dog)"
          value={search} onChange={(e) => setSearch(e.target.value)} required />
        <button className="rounded bg-red-700 px-4 text-white">Search</button>
      </form>
      {message && <p className="text-sm">{message}</p>}

      {pool && pool.length > 0 && (
        <ul className="divide-y rounded border">
          {pool.map((w) => (
            <li key={w.id} className="flex items-center justify-between p-2">
              <span><span className="text-xl">{w.hanzi}</span> {w.pinyin} — {w.english} (HSK {w.hsk_level})</span>
              <button onClick={() => addWord(w)} className="underline">Add</button>
            </li>
          ))}
        </ul>
      )}
      {/* the online lookup is offered after every search, not only when the HSK list has no match */}
      {pool && (
        <p className="mt-2">
          {pool.length === 0 ? "Not in the HSK list." : "Not the word you wanted?"}{" "}
          <button onClick={lookupOnline} className="underline">Look it up online</button>
        </p>
      )}
      {lookup && (
        <p className="mt-2 rounded border p-2">
          Suggestion: <span className="text-xl">{lookup.hanzi}</span> {lookup.pinyin} — {lookup.english}{" "}
          <button onClick={() => addWord(lookup)} className="underline">Add</button>
        </p>
      )}
    </div>
  );
}