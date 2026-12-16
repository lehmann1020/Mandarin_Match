import { redirect } from "react-router-dom";
import { getCategories, getCategory, getGameWords, getMe, getWords } from "./api";

// Root loader: the logged-in user, or null
export const userConfirmation = async () => await getMe();

// Pages that need a login send you to /auth
export const categoriesLoader = async () => {
  if (!(await getMe())) return redirect("/auth");
  return await getCategories();
};
export const categoryLoader = async ({ params }) => {
  if (!(await getMe())) return redirect("/auth");
  return { category: await getCategory(params.id), words: await getWords(params.id) };
};
export const gameLoader = async ({ params }) => {
  if (!(await getMe())) return redirect("/auth");
  try {
    return { words: await getGameWords(params.id) };
  } catch (err) {
    return { error: err.response?.data?.detail || "Could not start the game." };
  }
};
export const accountLoader = async () => ((await getMe()) ? null : redirect("/auth"));

// The auth page skips the form if you are already logged in
export const authLoader = async () => ((await getMe()) ? redirect("/") : null);

// Turn an axios/DRF error into a readable message
export const extractError = (err) => {
  const data = err.response?.data;
  if (!data) return err.message || "Something went wrong";
  if (typeof data === "string") return data;
  return Object.entries(data)
    .map(([field, msgs]) => `${field}: ${Array.isArray(msgs) ? msgs.join(" ") : msgs}`)
    .join(" | ");
};