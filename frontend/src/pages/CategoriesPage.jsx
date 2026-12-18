import { useState } from "react";
import { useLoaderData } from "react-router-dom";
import AddCategoryModal from "../components/AddCategoryModal";
import CategoryCard from "../components/CategoryCard";

export default function CategoriesPage() {
  const [categories, setCategories] = useState(useLoaderData());
  const [adding, setAdding] = useState(false);

  return (
    <div>
      <button onClick={() => setAdding(true)} className="mb-6 rounded bg-red-700 px-4 py-2 text-white">Add category</button>
      {adding && <AddCategoryModal onCreated={(created) => setCategories([created, ...categories])} onClose={() => setAdding(false)} />}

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
