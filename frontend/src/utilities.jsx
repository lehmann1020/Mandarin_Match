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
const FIELD_LABELS = {
  username: "Username", email: "Email", password: "Password", first_name: "First name", last_name: "Last name",
  name: "Name", description: "Description",
  hanzi: "Hanzi", pinyin: "Pinyin", english: "English meaning",
};
const friendlyMessage = (field, message) => {
  if (message.includes("must make a unique set")) {                       // a unique-together rule from the database
    return message.includes("hanzi") ? "That word is already in this category." : "You already have a category with that name.";
  }
  if (field === "detail" || field === "non_field_errors") return message;  // already a full sentence
  if (message.startsWith("Enter a valid")) return message;                 // "Enter a valid email address."
  const label = FIELD_LABELS[field] ?? field;
  if (message === "This field may not be blank.") return `${label} can't be blank.`;
  if (message === "This field is required.") return `${label} is required.`;
  return `${label}: ${message}`;
};
export const extractError = (err) => {
  const data = err.response?.data;
  if (!data) return err.message || "Something went wrong";
  if (typeof data === "string") return data;
  return Object.entries(data)
    .map(([field, msgs]) => friendlyMessage(field, Array.isArray(msgs) ? msgs.join(" ") : String(msgs)))
    .join(" ");
};


// The username a blank one defaults to: kim@x.com -> Kim, john.smith@x.com -> John.smith (matches the back end)
export const defaultUsername = (email) => {
  const local = email.split("@")[0];
  return local.charAt(0).toUpperCase() + local.slice(1).toLowerCase();
};
