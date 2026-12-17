import { useState } from "react";
import { useLoaderData } from "react-router-dom";
import { createCategory } from "../api";
import CategoryCard from "../components/CategoryCard";
import { extractError } from "../utilities";

export default function CategoriesPage() {
  const [categories, setCategories] = useState(useLoaderData());
  const [form, setForm] = useState({ name: "", description: "", photo_search: "" });
  const [error, setError] = useState("");

  const create = async (e) => {                                // CREATE
    e.preventDefault();
    try {
      const created = await createCategory(form);
      setCategories([...categories, created]);
      setForm({ name: "", description: "", photo_search: "" });
      setError("");
    } catch (err) {
      setError(extractError(err));
    }
  };

  return (
    <div>
      <form onSubmit={create} className="mb-6 flex flex-wrap gap-2">
        <input className="rounded border p-2" placeholder="New category name" value={form.name}
          onChange={(e) => setForm({ ...form, name: e.target.value })} required />
        <input className="flex-1 rounded border p-2" placeholder="Description (optional)" value={form.description}
          onChange={(e) => setForm({ ...form, description: e.target.value })} />
        <input className="rounded border p-2" placeholder="Photo search (optional, e.g. cowboy hat)" value={form.photo_search}
          onChange={(e) => setForm({ ...form, photo_search: e.target.value })} />
        <button className="rounded bg-red-700 px-4 text-white">Add</button>
        {error && <p className="w-full text-red-600">{error}</p>}
      </form>

      <ul className="grid gap-4 sm:grid-cols-2">                {/* READ */}
        {categories.map((c) => (
          <CategoryCard key={c.id} category={c}
            onChange={(updated) => setCategories(categories.map((x) => (x.id === updated.id ? updated : x)))}
            onDelete={(id) => setCategories(categories.filter((x) => x.id !== id))} />
        ))}
      </ul>
    </div>
  );
}